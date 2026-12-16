import base64
import hashlib
import hmac
import io
import logging
import secrets
import pyotp
import qrcode
import qrcode.image.svg
from django.conf import settings
from django.contrib.auth.hashers import check_password, make_password
from django.core.cache import cache

logger = logging.getLogger(__name__)

LOGIN_MAX_ATTEMPTS = 5
LOGIN_LOCKOUT_SECONDS = 600  # 10 minutos
TFA_MAX_ATTEMPTS = 5
TFA_LOCKOUT_SECONDS = 600  # 10 minutos
DELETE_ACCOUNT_MAX_ATTEMPTS = 5
DELETE_ACCOUNT_LOCKOUT_SECONDS = 600  # 10 minutos
CHECK_USERNAME_LIMIT = 20
CHECK_USERNAME_WINDOW = 60  # 60 segundos


def get_client_ip(request) -> str:
    """Extrae la IP real del cliente considerando cabeceras de proxy inverso."""
    if not request:
        return "127.0.0.1"
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR", "127.0.0.1")
    return ip


def _is_scope_locked_out(request, scope: str, identifier: str) -> bool:
    ip = get_client_ip(request)
    ident_slug = (identifier or "").strip().lower()
    if cache.get(f"{scope}:lockout:ip:{ip}"):
        return True
    if ident_slug and cache.get(f"{scope}:lockout:user:{ident_slug}"):
        return True
    return False


def _record_scope_failure(request, scope: str, identifier: str, max_attempts: int, lockout_seconds: int):
    ip = get_client_ip(request)
    ident_slug = (identifier or "").strip().lower()

    ip_key = f"{scope}:attempts:ip:{ip}"
    ip_attempts = (cache.get(ip_key) or 0) + 1
    cache.set(ip_key, ip_attempts, timeout=lockout_seconds)
    if ip_attempts >= max_attempts:
        cache.set(f"{scope}:lockout:ip:{ip}", True, timeout=lockout_seconds)
        logger.warning("Bloqueo [%s] activado por IP tras %d intentos: %s", scope, ip_attempts, ip)

    if ident_slug:
        user_key = f"{scope}:attempts:user:{ident_slug}"
        user_attempts = (cache.get(user_key) or 0) + 1
        cache.set(user_key, user_attempts, timeout=lockout_seconds)
        if user_attempts >= max_attempts:
            cache.set(f"{scope}:lockout:user:{ident_slug}", True, timeout=lockout_seconds)
            logger.warning("Bloqueo [%s] activado para cuenta tras %d intentos: %s", scope, user_attempts, ident_slug)


def _reset_scope_attempts(request, scope: str, identifier: str):
    ip = get_client_ip(request)
    ident_slug = (identifier or "").strip().lower()
    cache.delete(f"{scope}:attempts:ip:{ip}")
    cache.delete(f"{scope}:lockout:ip:{ip}")
    if ident_slug:
        cache.delete(f"{scope}:attempts:user:{ident_slug}")
        cache.delete(f"{scope}:lockout:user:{ident_slug}")


def is_login_locked_out(request, identifier: str) -> bool:
    """Comprueba si la IP o la cuenta han sido bloqueadas por exceso de intentos fallidos."""
    ip = get_client_ip(request)
    ident_slug = (identifier or "").strip().lower()

    if cache.get(f"lockout:ip:{ip}"):
        return True
    if ident_slug and cache.get(f"lockout:user:{ident_slug}"):
        return True
    return False


def record_failed_login(request, identifier: str):
    """
    Incrementa el contador de intentos fallidos de login por IP e identificador.
    Si se alcanzan 5 intentos fallidos, activa un bloqueo temporal de 10 minutos.
    """
    ip = get_client_ip(request)
    ident_slug = (identifier or "").strip().lower()

    # Rastrear por IP
    ip_key = f"attempts:ip:{ip}"
    ip_attempts = (cache.get(ip_key) or 0) + 1
    cache.set(ip_key, ip_attempts, timeout=LOGIN_LOCKOUT_SECONDS)
    if ip_attempts >= LOGIN_MAX_ATTEMPTS:
        cache.set(f"lockout:ip:{ip}", True, timeout=LOGIN_LOCKOUT_SECONDS)
        logger.warning("Bloqueo de login activado por IP tras %d intentos: %s", ip_attempts, ip)

    # Rastrear por usuario/correo si se proporcionó
    if ident_slug:
        user_key = f"attempts:user:{ident_slug}"
        user_attempts = (cache.get(user_key) or 0) + 1
        cache.set(user_key, user_attempts, timeout=LOGIN_LOCKOUT_SECONDS)
        if user_attempts >= LOGIN_MAX_ATTEMPTS:
            cache.set(f"lockout:user:{ident_slug}", True, timeout=LOGIN_LOCKOUT_SECONDS)
            logger.warning("Bloqueo de login activado para cuenta tras %d intentos: %s", user_attempts, ident_slug)


def reset_login_attempts(request, identifier: str):
    """Restablece los contadores de fallos y bloqueos tras un inicio de sesión exitoso."""
    ip = get_client_ip(request)
    ident_slug = (identifier or "").strip().lower()

    cache.delete(f"attempts:ip:{ip}")
    cache.delete(f"lockout:ip:{ip}")
    if ident_slug:
        cache.delete(f"attempts:user:{ident_slug}")
        cache.delete(f"lockout:user:{ident_slug}")


def is_2fa_locked_out(request, user_id) -> bool:
    """Comprueba si la verificación 2FA está bloqueada temporalmente por demasiados intentos."""
    return _is_scope_locked_out(request, "2fa", str(user_id or ""))


def record_failed_2fa(request, user_id):
    """Registra un intento fallido de verificación 2FA."""
    _record_scope_failure(request, "2fa", str(user_id or ""), TFA_MAX_ATTEMPTS, TFA_LOCKOUT_SECONDS)


def reset_2fa_attempts(request, user_id):
    """Restablece los contadores de fallos 2FA tras verificación exitosa."""
    _reset_scope_attempts(request, "2fa", str(user_id or ""))


def is_delete_account_locked_out(request, user_id) -> bool:
    """Comprueba si la eliminación de cuenta está bloqueada temporalmente por demasiados fallos."""
    return _is_scope_locked_out(request, "delete_account", str(user_id or ""))


def record_failed_delete_account(request, user_id):
    """Registra un intento fallido de verificación al intentar eliminar la cuenta."""
    _record_scope_failure(
        request,
        "delete_account",
        str(user_id or ""),
        DELETE_ACCOUNT_MAX_ATTEMPTS,
        DELETE_ACCOUNT_LOCKOUT_SECONDS,
    )


def reset_delete_account_attempts(request, user_id):
    """Restablece los contadores de fallos tras una eliminación de cuenta exitosa."""
    _reset_scope_attempts(request, "delete_account", str(user_id or ""))


def check_username_rate_limit(request) -> bool:
    """
    Limita las consultas de disponibilidad de nombres de usuario a un máximo
    de 20 consultas por minuto por dirección IP.
    Retorna True si la petición es permitida, False si se superó el límite.
    """
    ip = get_client_ip(request)
    key = f"rate:check_user:{ip}"
    count = cache.get(key) or 0
    if count >= CHECK_USERNAME_LIMIT:
        return False
    cache.set(key, count + 1, timeout=CHECK_USERNAME_WINDOW)
    return True


def _derive_totp_keys():
    master = settings.SECRET_KEY.encode("utf-8")
    enc_key = hashlib.sha256(b"pokedex_totp_enc_v1:" + master).digest()
    mac_key = hashlib.sha256(b"pokedex_totp_mac_v1:" + master).digest()
    return enc_key, mac_key


def _xor_keystream(enc_key: bytes, nonce: bytes, length: int) -> bytes:
    blocks = []
    counter = 0
    while sum(len(b) for b in blocks) < length:
        blocks.append(hashlib.sha256(enc_key + nonce + counter.to_bytes(4, "big")).digest())
        counter += 1
    return b"".join(blocks)[:length]


def encrypt_totp_secret(secret: str) -> str:
    """Cifra un secreto TOTP con clave derivada de SECRET_KEY y etiqueta HMAC-SHA256."""
    if not secret:
        return ""
    enc_key, mac_key = _derive_totp_keys()
    nonce = secrets.token_bytes(16)
    plaintext = secret.encode("utf-8")
    stream = _xor_keystream(enc_key, nonce, len(plaintext))
    ciphertext = bytes(a ^ b for a, b in zip(plaintext, stream))
    tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
    payload = base64.urlsafe_b64encode(nonce + tag + ciphertext).decode("ascii")
    return f"enc1:{payload}"


def decrypt_totp_secret(token: str) -> str:
    """Descifra y verifica integridad de un secreto TOTP almacenado."""
    if not token:
        return ""
    if not token.startswith("enc1:"):
        return token
    raw = base64.urlsafe_b64decode(token[5:].encode("ascii"))
    if len(raw) < 48:
        raise ValueError("Token TOTP inválido")
    nonce, tag, ciphertext = raw[:16], raw[16:48], raw[48:]
    enc_key, mac_key = _derive_totp_keys()
    expected_tag = hmac.new(mac_key, nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected_tag):
        raise ValueError("Integridad del secreto TOTP comprometida")
    stream = _xor_keystream(enc_key, nonce, len(ciphertext))
    plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream))
    return plaintext.decode("utf-8")


def generate_totp_secret() -> str:
    """Genera un secreto Base32 criptográficamente seguro para TOTP."""
    return pyotp.random_base32()


def get_totp_provisioning_uri(secret: str, username: str, issuer: str = "Pokédex Global") -> str:
    """Genera el URI otpauth:// compatible con apps autenticadoras estándar."""
    totp = pyotp.TOTP(secret)
    return totp.provisioning_uri(name=username, issuer_name=issuer)


def generate_totp_qr_svg_data_uri(provisioning_uri: str) -> str:
    """Genera un código QR en SVG offline (sin enviar el secreto a servicios externos)."""
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(provisioning_uri)
    qr.make(fit=True)
    img = qr.make_image(image_factory=qrcode.image.svg.SvgPathImage)
    buffer = io.BytesIO()
    img.save(buffer)
    svg_b64 = base64.b64encode(buffer.getvalue()).decode("ascii")
    return f"data:image/svg+xml;base64,{svg_b64}"


def verify_totp_code(secret: str, raw_code: str) -> bool:
    """Verifica un código TOTP de 6 dígitos con tolerancia de ±1 ventana de 30s."""
    if not secret or not raw_code:
        return False
    clean_code = "".join(ch for ch in str(raw_code).strip() if ch.isdigit())
    if len(clean_code) != 6:
        return False
    totp = pyotp.TOTP(secret)
    return bool(totp.verify(clean_code, valid_window=1))


_BACKUP_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_backup_codes(count: int = 8) -> tuple[list[str], list[str]]:
    """Genera códigos de respaldo de un solo uso y sus hashes seguros para almacenar en BD."""
    plain_codes = []
    hashed_codes = []
    for _ in range(count):
        part1 = "".join(secrets.choice(_BACKUP_ALPHABET) for _ in range(4))
        part2 = "".join(secrets.choice(_BACKUP_ALPHABET) for _ in range(4))
        code = f"{part1}-{part2}"
        plain_codes.append(code)
        hashed_codes.append(make_password(code))
    return plain_codes, hashed_codes


def consume_backup_code(profile, raw_code: str) -> bool:
    """Verifica y consume un código de respaldo de un solo uso del perfil."""
    if not profile or not profile.backup_codes or not raw_code:
        return False
    cleaned = "".join(ch for ch in str(raw_code).strip().upper() if ch.isalnum())
    if len(cleaned) != 8:
        return False
    normalized = f"{cleaned[:4]}-{cleaned[4:]}"

    remaining = []
    matched = False
    for hashed in profile.backup_codes:
        if not matched and check_password(normalized, hashed):
            matched = True
            continue
        remaining.append(hashed)

    if matched:
        profile.backup_codes = remaining
        profile.save(update_fields=["backup_codes", "updated_at"])
        return True
    return False
