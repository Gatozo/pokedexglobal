import re
from django import forms
from django.contrib.auth import authenticate, get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from .security import is_login_locked_out, record_failed_login, reset_login_attempts

User = get_user_model()


class HybridLoginForm(forms.Form):
    """
    Formulario de inicio de sesión que acepta indistintamente
    nombre de usuario o correo electrónico junto con la contraseña.
    """
    identifier = forms.CharField(
        label="Usuario o Correo Electrónico",
        max_length=150,
        widget=forms.TextInput(attrs={
            "id": "id_login_identifier",
            "placeholder": "Ej. red_kanto o ash@pueblopaleta.com",
            "autocomplete": "username",
            "class": "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all placeholder:text-slate-400 font-sans",
        })
    )
    password = forms.CharField(
        label="Contraseña",
        widget=forms.PasswordInput(attrs={
            "id": "id_login_password",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all placeholder:text-slate-400 font-sans",
        })
    )

    def __init__(self, *args, request=None, **kwargs):
        self.request = request
        self.user_cache = None
        super().__init__(*args, **kwargs)

    def clean(self):
        cleaned_data = super().clean()
        identifier = cleaned_data.get("identifier")
        password = cleaned_data.get("password")

        if identifier and password:
            identifier = identifier.strip()

            if is_login_locked_out(self.request, identifier):
                raise ValidationError(
                    "Demasiados intentos fallidos. Por motivos de seguridad, el acceso ha sido bloqueado temporalmente durante 10 minutos. Por favor inténtalo más tarde.",
                    code="locked_out"
                )

            self.user_cache = authenticate(self.request, username=identifier, password=password)
            if self.user_cache is None:
                record_failed_login(self.request, identifier)
                raise ValidationError(
                    "Usuario/correo o contraseña incorrectos. Por favor verifica tus credenciales.",
                    code="invalid_login"
                )

            # Restablecer intentos fallidos tras login correcto
            reset_login_attempts(self.request, identifier)

            if not self.user_cache.is_active:
                raise ValidationError(
                    "Esta cuenta de entrenador está desactivada.",
                    code="inactive"
                )
        return cleaned_data

    def get_user(self):
        return self.user_cache


class UserRegisterForm(forms.Form):
    """
    Formulario de registro bajo estándares de seguridad:
    - Nombre de usuario único (case-insensitive) y con caracteres alfanuméricos seguros.
    - Correo electrónico obligatorio, con validación de unicidad.
    - Contraseña validada con las directivas de seguridad nativas de Django (longitud, similitud, etc.).
    - Confirmación de contraseña para evitar errores tipográficos.
    """
    username = forms.CharField(
        label="Nombre de Entrenador (Usuario)",
        min_length=3,
        max_length=25,
        widget=forms.TextInput(attrs={
            "id": "id_reg_username",
            "placeholder": "Ej. RedKanto, Blue_Rival, Cynthia",
            "autocomplete": "username",
            "class": "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all placeholder:text-slate-400 font-sans",
        }),
        help_text="Entre 3 y 25 caracteres. Letras, números y guiones bajos (_)."
    )
    email = forms.EmailField(
        label="Correo Electrónico",
        max_length=254,
        widget=forms.EmailInput(attrs={
            "id": "id_reg_email",
            "placeholder": "entrenador@ejemplo.com",
            "autocomplete": "email",
            "class": "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all placeholder:text-slate-400 font-sans",
        }),
        help_text="Te permitirá iniciar sesión y recuperar tu cuenta de forma independiente."
    )
    password = forms.CharField(
        label="Contraseña",
        min_length=8,
        max_length=32,
        widget=forms.PasswordInput(attrs={
            "id": "id_reg_password",
            "maxlength": "32",
            "placeholder": "••••••••",
            "autocomplete": "new-password",
            "class": "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all placeholder:text-slate-400 font-sans",
        }),
        help_text="Entre 8 y 32 caracteres. Elige la clave que prefieras."
    )
    password_confirm = forms.CharField(
        label="Confirmar Contraseña",
        max_length=32,
        widget=forms.PasswordInput(attrs={
            "id": "id_reg_password_confirm",
            "maxlength": "32",
            "placeholder": "••••••••",
            "autocomplete": "new-password",
            "class": "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all placeholder:text-slate-400 font-sans",
        }),
        help_text="Repite la contraseña exactamente igual."
    )

    def clean_username(self):
        username = self.cleaned_data.get("username", "").strip()
        if not re.match(r'^[a-zA-Z0-9_]+$', username):
            raise ValidationError(
                "El nombre de usuario solo puede contener letras, números y guiones bajos (_), sin espacios ni símbolos especiales.",
                code="invalid_username"
            )
        if User.objects.filter(username__iexact=username).exists():
            raise ValidationError(
                "Ese nombre de entrenador ya está registrado. Por favor elige otro diferente.",
                code="username_taken"
            )
        return username

    def clean_email(self):
        email = self.cleaned_data.get("email", "").strip().lower()
        if not email:
            raise ValidationError("El correo electrónico es obligatorio.", code="required")
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError(
                "Ya existe una cuenta registrada con este correo electrónico.",
                code="email_taken"
            )
        return email

    def clean(self):
        cleaned_data = super().clean()
        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password_confirm:
            if password != password_confirm:
                self.add_error("password_confirm", "Las contraseñas no coinciden. Por favor verifícalas.")

        return cleaned_data


    def save(self):
        username = self.cleaned_data["username"]
        email = self.cleaned_data["email"]
        password = self.cleaned_data["password"]

        user = User.objects.create_user(
            username=username,
            email=email,
            password=password
        )
        return user


COMIC_INPUT_CLASS = (
    "w-full px-3.5 py-2.5 text-sm font-bold text-slate-900 bg-white border-2 "
    "border-slate-950 rounded-xl shadow-[2.5px_2.5px_0px_#0f172a] focus:outline-none "
    "focus:border-red-600 focus:ring-2 focus:ring-red-400/50 transition-all "
    "placeholder:text-slate-400 font-sans"
)

USERNAME_FORMAT_REGEX = re.compile(r"^[a-zA-Z0-9_]+$")


class _CurrentPasswordCheckMixin:
    """Mixin para validar la contraseña actual del usuario en cambios sensibles de cuenta."""

    def __init__(self, *args, user=None, **kwargs):
        self.user = user
        super().__init__(*args, **kwargs)

    def clean_current_password(self):
        pwd = self.cleaned_data.get("current_password") or ""
        if not self.user or not self.user.check_password(pwd):
            raise ValidationError(
                "La contraseña actual ingresada es incorrecta.",
                code="invalid_current_password",
            )
        return pwd


class UpdateUsernameForm(_CurrentPasswordCheckMixin, forms.Form):
    """Formulario para cambiar el nombre de entrenador validando formato y disponibilidad."""

    username = forms.CharField(
        label="Nuevo Nombre de Entrenador",
        min_length=3,
        max_length=25,
        widget=forms.TextInput(attrs={
            "id": "id_profile_username",
            "placeholder": "Ej. RedKanto, Cynthia_Sinnoh",
            "autocomplete": "username",
            "class": COMIC_INPUT_CLASS,
        }),
        help_text="Entre 3 y 25 caracteres. Letras, números y guiones bajos (_).",
    )
    current_password = forms.CharField(
        label="Contraseña Actual",
        widget=forms.PasswordInput(attrs={
            "id": "id_username_current_password",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )

    def clean_username(self):
        username = (self.cleaned_data.get("username") or "").strip()
        if not USERNAME_FORMAT_REGEX.match(username):
            raise ValidationError(
                "El nombre de usuario solo puede contener letras, números y guiones bajos (_), sin espacios ni símbolos especiales.",
                code="invalid_username",
            )
        if self.user and username == self.user.username:
            raise ValidationError(
                "Ese ya es tu nombre de entrenador actual.",
                code="unchanged_username",
            )
        qs = User.objects.filter(username__iexact=username)
        if self.user:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise ValidationError(
                "Ese nombre de entrenador ya está registrado por otro usuario. Elige uno diferente.",
                code="username_taken",
            )
        return username


class UpdateEmailForm(_CurrentPasswordCheckMixin, forms.Form):
    """Formulario para actualizar directamente el correo electrónico validando contraseña actual."""

    email = forms.EmailField(
        label="Nuevo Correo Electrónico",
        max_length=254,
        widget=forms.EmailInput(attrs={
            "id": "id_profile_email",
            "placeholder": "nuevo_correo@ejemplo.com",
            "autocomplete": "email",
            "class": COMIC_INPUT_CLASS,
        }),
    )
    current_password = forms.CharField(
        label="Contraseña Actual",
        widget=forms.PasswordInput(attrs={
            "id": "id_email_current_password",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )

    def clean_email(self):
        email = (self.cleaned_data.get("email") or "").strip().lower()
        if not email:
            raise ValidationError("El correo electrónico es obligatorio.", code="required")
        if self.user and email == (self.user.email or "").strip().lower():
            raise ValidationError(
                "Ese ya es tu correo electrónico actual.",
                code="unchanged_email",
            )
        qs = User.objects.filter(email__iexact=email)
        if self.user:
            qs = qs.exclude(pk=self.user.pk)
        if qs.exists():
            raise ValidationError(
                "Ya existe otra cuenta registrada con este correo electrónico.",
                code="email_taken",
            )
        return email


class TrainerPasswordChangeForm(_CurrentPasswordCheckMixin, forms.Form):
    """Formulario para cambiar la contraseña del entrenador bajo la política de 8-32 caracteres."""

    current_password = forms.CharField(
        label="Contraseña Actual",
        widget=forms.PasswordInput(attrs={
            "id": "id_pwd_current_password",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )
    new_password = forms.CharField(
        label="Nueva Contraseña",
        min_length=8,
        max_length=32,
        widget=forms.PasswordInput(attrs={
            "id": "id_profile_new_password",
            "maxlength": "32",
            "placeholder": "••••••••",
            "autocomplete": "new-password",
            "class": COMIC_INPUT_CLASS,
        }),
        help_text="Entre 8 y 32 caracteres.",
    )
    new_password_confirm = forms.CharField(
        label="Confirmar Nueva Contraseña",
        max_length=32,
        widget=forms.PasswordInput(attrs={
            "id": "id_profile_new_password_confirm",
            "maxlength": "32",
            "placeholder": "••••••••",
            "autocomplete": "new-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )

    def clean(self):
        cleaned_data = super().clean()
        current_pwd = cleaned_data.get("current_password")
        new_pwd = cleaned_data.get("new_password")
        confirm_pwd = cleaned_data.get("new_password_confirm")

        if new_pwd and confirm_pwd and new_pwd != confirm_pwd:
            self.add_error("new_password_confirm", "Las contraseñas nuevas no coinciden. Por favor verifícalas.")
        if current_pwd and new_pwd and current_pwd == new_pwd:
            self.add_error("new_password", "La nueva contraseña debe ser distinta a tu contraseña actual.")
        return cleaned_data


class TwoFactorActivationForm(_CurrentPasswordCheckMixin, forms.Form):
    """Confirma la activación de 2FA TOTP validando un código de 6 dígitos y la contraseña actual."""

    code = forms.CharField(
        label="Código de Verificación (6 dígitos)",
        max_length=12,
        widget=forms.TextInput(attrs={
            "id": "id_2fa_setup_code",
            "inputmode": "numeric",
            "autocomplete": "one-time-code",
            "placeholder": "123456",
            "class": COMIC_INPUT_CLASS + " font-mono tracking-[0.25em] text-center",
        }),
    )
    current_password = forms.CharField(
        label="Contraseña Actual",
        widget=forms.PasswordInput(attrs={
            "id": "id_2fa_setup_password",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )

    def clean_code(self):
        raw = (self.cleaned_data.get("code") or "").strip()
        digits = "".join(ch for ch in raw if ch.isdigit())
        if len(digits) != 6:
            raise ValidationError("Ingresa el código numérico de 6 dígitos de tu app autenticadora.")
        return digits


class TwoFactorManageForm(_CurrentPasswordCheckMixin, forms.Form):
    """Valida contraseña actual + código TOTP o de respaldo para regenerar códigos o desactivar 2FA."""

    code = forms.CharField(
        label="Código de Verificación o Respaldo",
        max_length=16,
        widget=forms.TextInput(attrs={
            "placeholder": "123456",
            "autocomplete": "one-time-code",
            "class": COMIC_INPUT_CLASS + " font-mono uppercase tracking-wider text-center",
        }),
    )
    current_password = forms.CharField(
        label="Contraseña Actual",
        widget=forms.PasswordInput(attrs={
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip()
        if not code:
            raise ValidationError("Ingresa un código de tu app autenticadora o un código de respaldo.")
        return code


class TwoFactorLoginVerifyForm(forms.Form):
    """Formulario del segundo paso de inicio de sesión para código TOTP o de respaldo."""

    code = forms.CharField(
        label="Código de Doble Factor (2FA)",
        max_length=16,
        widget=forms.TextInput(attrs={
            "id": "id_login_2fa_code",
            "placeholder": "123456",
            "autocomplete": "one-time-code",
            "autofocus": "autofocus",
            "class": COMIC_INPUT_CLASS + " font-mono uppercase tracking-[0.2em] text-center text-base",
        }),
    )

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip()
        if not code:
            raise ValidationError("Ingresa el código de 6 dígitos o un código de respaldo.")
        return code


class DeleteAccountForm(_CurrentPasswordCheckMixin, forms.Form):
    """Valida contraseña actual, código 2FA condicional y confirmación explícita para eliminar la cuenta."""

    current_password = forms.CharField(
        label="Contraseña Actual",
        widget=forms.PasswordInput(attrs={
            "id": "id_delete_account_password",
            "placeholder": "••••••••",
            "autocomplete": "current-password",
            "class": COMIC_INPUT_CLASS,
        }),
    )
    code = forms.CharField(
        label="Código de Doble Factor (2FA) o Respaldo",
        max_length=16,
        required=False,
        widget=forms.TextInput(attrs={
            "id": "id_delete_account_2fa_code",
            "placeholder": "123456",
            "autocomplete": "one-time-code",
            "class": COMIC_INPUT_CLASS + " font-mono uppercase tracking-wider text-center",
        }),
    )
    confirm_delete = forms.CharField(
        required=False,
        widget=forms.HiddenInput(attrs={
            "id": "id_delete_account_confirm",
            "value": "0",
        }),
    )

    def __init__(self, *args, user=None, require_2fa=False, **kwargs):
        self.require_2fa = bool(require_2fa)
        super().__init__(*args, user=user, **kwargs)
        if self.require_2fa:
            self.fields["code"].required = True

    def clean_code(self):
        code = (self.cleaned_data.get("code") or "").strip()
        if self.require_2fa and not code:
            raise ValidationError(
                "Ingresa el código de 6 dígitos de tu app autenticadora o un código de respaldo.",
                code="2fa_required",
            )
        return code

    def clean_confirm_delete(self):
        val = (self.cleaned_data.get("confirm_delete") or "").strip().lower()
        if val not in ("1", "true", "yes"):
            raise ValidationError(
                "Debes confirmar la eliminación en la alerta de seguridad antes de continuar.",
                code="confirm_required",
            )
        return val


class SoundPreferencesForm(forms.Form):
    """Formulario para configurar las preferencias globales de sonido del entrenador."""

    muted = forms.BooleanField(
        label="Silenciar todo el audio",
        required=False,
        widget=forms.CheckboxInput(attrs={
            "id": "id_sound_muted",
            "role": "switch",
            "class": "sr-only peer",
        }),
    )
    master_volume = forms.IntegerField(
        label="Volumen Maestro",
        min_value=0,
        max_value=100,
        initial=100,
        widget=forms.NumberInput(attrs={
            "type": "range",
            "id": "id_master_volume",
            "min": "0",
            "max": "100",
            "step": "1",
            "class": "w-full h-2.5 bg-slate-200 rounded-lg cursor-pointer accent-sky-600",
        }),
        error_messages={
            "min_value": "El volumen maestro debe estar entre 0 y 100.",
            "max_value": "El volumen maestro debe estar entre 0 y 100.",
            "invalid": "Ingresa un valor entero válido entre 0 y 100.",
        },
    )
    cries_volume = forms.IntegerField(
        label="Gritos de Pokémon",
        min_value=0,
        max_value=100,
        initial=60,
        widget=forms.NumberInput(attrs={
            "type": "range",
            "id": "id_cries_volume",
            "min": "0",
            "max": "100",
            "step": "1",
            "class": "w-full h-2.5 bg-slate-200 rounded-lg cursor-pointer accent-amber-500",
        }),
        error_messages={
            "min_value": "El volumen de gritos debe estar entre 0 y 100.",
            "max_value": "El volumen de gritos debe estar entre 0 y 100.",
            "invalid": "Ingresa un valor entero válido entre 0 y 100.",
        },
    )


class ThemePreferencesForm(forms.Form):
    """Formulario para elegir el modo de color global de la aplicación."""

    THEME_CHOICES = [
        ("light", "Claro"),
        ("dark", "Oscuro"),
        ("system", "Sistema"),
    ]

    theme = forms.ChoiceField(
        label="Modo de Color",
        choices=THEME_CHOICES,
        initial="light",
        error_messages={
            "required": "Selecciona un modo de color válido.",
            "invalid_choice": "El modo de color seleccionado no es válido.",
        },
    )


class PokedexGamesVisibilityForm(forms.Form):
    """Formulario para gestionar qué juegos están activos/visibles y si ocultar los 'Próximamente'."""

    visible_games = forms.MultipleChoiceField(
        label="Juegos Visibles",
        required=False,
        widget=forms.CheckboxSelectMultiple,
    )
    hide_upcoming_games = forms.BooleanField(
        label="Ocultar juegos 'Próximamente'",
        required=False,
        widget=forms.CheckboxInput(attrs={
            "id": "id_hide_upcoming_games",
            "role": "switch",
            "class": "sr-only peer",
        }),
    )

    def __init__(self, *args, available_slugs=None, **kwargs):
        self.available_slugs = [str(s) for s in (available_slugs or [])]
        super().__init__(*args, **kwargs)
        self.fields["visible_games"].choices = [(slug, slug) for slug in self.available_slugs]

    def clean_visible_games(self):
        selected = self.cleaned_data.get("visible_games") or []
        if self.available_slugs and not selected:
            raise ValidationError(
                "Debes mantener al menos un juego visible para evitar errores en el Selector y el Game Hub.",
                code="at_least_one_game",
            )
        return selected


class PokedexFilterPreferencesForm(forms.Form):
    """Formulario para configurar la persistencia de filtros y el modo inicial al recargar la Pokédex."""

    persist_filters = forms.BooleanField(
        label="Mantener filtros aplicados al recargar",
        required=False,
        initial=True,
        widget=forms.CheckboxInput(attrs={
            "id": "id_persist_filters",
            "role": "switch",
            "class": "sr-only peer",
        }),
    )
    always_start_regional = forms.BooleanField(
        label="Cargar siempre en Pokédex Regional al recargar",
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={
            "id": "id_always_start_regional",
            "role": "switch",
            "class": "sr-only peer",
        }),
    )


class PokedexCapturePreferencesForm(forms.Form):
    """Formulario para opciones de seguridad e interacción al capturar o liberar Pokémon."""

    confirm_release = forms.BooleanField(
        label="Confirmar antes de liberar un Pokémon capturado",
        required=False,
        initial=False,
        widget=forms.CheckboxInput(attrs={
            "id": "id_confirm_release",
            "role": "switch",
            "class": "sr-only peer",
        }),
    )
