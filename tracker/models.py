from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone


GAME_NAMES_ES = {
    # Gen 1
    'red': 'Pokémon Rojo',
    'blue': 'Pokémon Azul',
    'yellow': 'Pokémon Amarillo',
    # Gen 2
    'gold': 'Pokémon Oro',
    'silver': 'Pokémon Plata',
    'crystal': 'Pokémon Cristal',
    # Gen 3
    'ruby': 'Pokémon Rubí',
    'sapphire': 'Pokémon Zafiro',
    'emerald': 'Pokémon Esmeralda',
    'firered': 'Pokémon Rojo Fuego',
    'leafgreen': 'Pokémon Verde Hoja',
    # Gen 4
    'diamond': 'Pokémon Diamante',
    'pearl': 'Pokémon Perla',
    'platinum': 'Pokémon Platino',
    'heartgold': 'Pokémon Oro HeartGold',
    'soulsilver': 'Pokémon Plata SoulSilver',
    # Gen 5
    'black': 'Pokémon Negro',
    'white': 'Pokémon Blanco',
    'black-2': 'Pokémon Negro 2',
    'white-2': 'Pokémon Blanco 2',
    # Gen 6
    'x': 'Pokémon X',
    'y': 'Pokémon Y',
    'omega-ruby': 'Pokémon Rubí Omega',
    'alpha-sapphire': 'Pokémon Zafiro Alfa',
    # Gen 7
    'sun': 'Pokémon Sol',
    'moon': 'Pokémon Luna',
    'ultra-sun': 'Pokémon Ultra Sol',
    'ultra-moon': 'Pokémon Ultra Luna',
    'lets-go-pikachu': "Pokémon: Let's Go, Pikachu!",
    'lets-go-eevee': "Pokémon: Let's Go, Eevee!",
    # Gen 8
    'sword': 'Pokémon Espada',
    'shield': 'Pokémon Escudo',
    'brilliant-diamond': 'Pokémon Diamante Brillante',
    'shining-pearl': 'Pokémon Perla Reluciente',
    'legends-arceus': 'Leyendas Pokémon: Arceus',
    # Gen 9
    'scarlet': 'Pokémon Escarlata',
    'violet': 'Pokémon Púrpura',
    'legends-za': 'Leyendas Pokémon: Z-A',
}

TYPE_NAMES_ES = {
    'normal': 'Normal',
    'fire': 'Fuego',
    'water': 'Agua',
    'grass': 'Planta',
    'electric': 'Eléctrico',
    'ice': 'Hielo',
    'fighting': 'Lucha',
    'poison': 'Veneno',
    'ground': 'Tierra',
    'flying': 'Volador',
    'psychic': 'Psíquico',
    'bug': 'Bicho',
    'rock': 'Roca',
    'ghost': 'Fantasma',
    'dragon': 'Dragón',
    'steel': 'Acero',
    'fairy': 'Hada',
    'dark': 'Siniestro',
}


from .utils import resolve_game_display_name


class Game(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField(unique=True)
    generation = models.PositiveSmallIntegerField(default=1)
    cover_image = models.URLField(blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Juego"
        verbose_name_plural = "Juegos"
        ordering = ['generation', 'name']

    @property
    def display_name(self):
        """Devuelve el nombre oficial del juego con fallback idiomático (es -> custom/en -> slug)."""
        return resolve_game_display_name(
            game_slug=self.slug,
            custom_name=self.name,
            game_translations_map=GAME_NAMES_ES
        )

    @property
    def swatch_class(self):
        """Devuelve la clase Tailwind de color representativo del cartucho para selectores."""
        from .game_hub_data import GAME_SWATCH_CLASSES
        return GAME_SWATCH_CLASSES.get(self.slug, "bg-red-600")

    def __str__(self):
        return f"{self.display_name} (Gen {self.generation})"

    @property
    def region_name(self):
        """Retorna el nombre canónico en español de la región principal del cartucho."""
        region_by_slug = {
            "red": "Kanto", "blue": "Kanto", "yellow": "Kanto",
            "firered": "Kanto", "leafgreen": "Kanto",
            "lets-go-pikachu": "Kanto", "lets-go-eevee": "Kanto",
            "gold": "Johto", "silver": "Johto", "crystal": "Johto",
            "heartgold": "Johto", "soulsilver": "Johto",
            "ruby": "Hoenn", "sapphire": "Hoenn", "emerald": "Hoenn",
            "omega-ruby": "Hoenn", "alpha-sapphire": "Hoenn",
            "diamond": "Sinnoh", "pearl": "Sinnoh", "platinum": "Sinnoh",
            "brilliant-diamond": "Sinnoh", "shining-pearl": "Sinnoh",
            "black": "Teselia", "white": "Teselia", "black-2": "Teselia", "white-2": "Teselia",
            "x": "Kalos", "y": "Kalos", "legends-za": "Kalos",
            "sun": "Alola", "moon": "Alola", "ultra-sun": "Alola", "ultra-moon": "Alola",
            "sword": "Galar", "shield": "Galar",
            "legends-arceus": "Hisui",
            "scarlet": "Paldea", "violet": "Paldea",
        }
        if self.slug in region_by_slug:
            return region_by_slug[self.slug]
        gen_defaults = {
            1: "Kanto", 2: "Johto", 3: "Hoenn", 4: "Sinnoh",
            5: "Teselia", 6: "Kalos", 7: "Alola", 8: "Galar", 9: "Paldea",
        }
        return gen_defaults.get(self.generation, "Kanto")

    @property
    def has_national_dex(self):
        """Indica si el cartucho dispone de Pokédex Nacional independiente (Gen 3–6, SM/USUM y BDSP)."""
        return (
            self.generation in (3, 4, 5, 6)
            or self.slug in ["sun", "moon", "ultra-sun", "ultra-moon", "brilliant-diamond", "shining-pearl"]
        )

    @property
    def has_classic_rods(self):
        """Indica si el juego dispone de las 3 cañas clásicas (Vieja, Buena y Supercaña)."""
        return (
            self.generation <= 4
            or self.slug in ["x", "y", "omega-ruby", "alpha-sapphire", "brilliant-diamond", "shining-pearl"]
        )

    @property
    def has_single_super_rod(self):
        """Indica si el juego dispone únicamente de Supercaña (post-game / Nacional en Gen 5)."""
        return self.slug in ["black", "white", "black-2", "white-2"]

    @property
    def has_retro_sprites(self):
        """Hasta la Gen 5 (Blanco/Negro 2) los juegos usaban sprites 2D pixel-art."""
        return self.generation <= 5

    @property
    def has_native_sprites(self):
        """Indica si el cartucho dispone de sprites nativos propios (2D Retro Gen 1-5 o 3DS Gen 6+)."""
        return self.generation <= 5 or self.slug in ["x", "y"]

    @property
    def has_safari_zone(self):
        """Determina si este juego cuenta con Zona Safari clásica activa."""
        return self.slug in [
            "red", "blue", "yellow",
            "firered", "leafgreen",
            "ruby", "sapphire", "emerald",
            "heartgold", "soulsilver"
        ]

    @property
    def has_johto_safari(self):
        """Determina si el juego cuenta con la Zona Safari modular de Johto (HG/SS)."""
        return self.slug in ["heartgold", "soulsilver"]

    @property
    def has_great_marsh(self):
        """Determina si este juego cuenta con Gran Pantano (Sinnoh)."""
        return self.slug in [
            "diamond", "pearl", "platinum",
            "brilliant-diamond", "shining-pearl"
        ]

    @property
    def has_honey_trees(self):
        """Determina si este juego cuenta con Árboles de Miel (Sinnoh)."""
        return self.slug in [
            "diamond", "pearl", "platinum",
            "brilliant-diamond", "shining-pearl"
        ]

    @property
    def has_poke_radar(self):
        """Determina si este juego cuenta con Poké Radar (Sinnoh o Kalos)."""
        return self.slug in [
            "diamond", "pearl", "platinum",
            "x", "y",
            "brilliant-diamond", "shining-pearl"
        ]

    @property
    def has_hordes(self):
        """Determina si este juego cuenta con encuentros en Horda de 5 Pokémon (Gen 6)."""
        return self.slug in ["x", "y"]

    @property
    def has_friend_safari(self):
        """Determina si este juego cuenta con Safari Amistad en Ciudad Batik (X/Y)."""
        return self.slug in ["x", "y"]

    @property
    def has_dream_radar(self):
        """Determina si este juego es compatible con RAdar Pokémon (Nintendo 3DS)."""
        return self.slug in ["black-2", "white-2"]

    @property
    def has_dual_slot(self):
        """Determina si este juego cuenta con Inserción Dual de cartuchos GBA (Sinnoh DS)."""
        return self.slug in [
            "diamond", "pearl", "platinum"
        ]

    @property
    def has_swarms(self):
        """Determina si este juego cuenta con mecánicas de Manadas Pokémon / Brotes diarios."""
        return self.slug in [
            "gold", "silver", "crystal",
            "ruby", "sapphire", "emerald",
            "diamond", "pearl", "platinum",
            "heartgold", "soulsilver",
            "black", "white", "black-2", "white-2",
            "brilliant-diamond", "shining-pearl"
        ]

    @property
    def has_regional_swarms(self):
        """Determina si las manadas / brotes están disponibles desde la Pokédex Regional."""
        return self.slug in [
            "gold", "silver", "crystal",
            "heartgold", "soulsilver"
        ]

    @property
    def has_headbutt(self):
        """Determina si este juego cuenta con la mecánica de árboles con Golpe Cabeza."""
        return self.slug in [
            "gold", "silver", "crystal",
            "heartgold", "soulsilver"
        ]

    @property
    def has_bug_contest(self):
        """Determina si este juego cuenta con el Concurso de Captura de Bichos en el Parque Nacional."""
        return self.slug in [
            "gold", "silver", "crystal",
            "heartgold", "soulsilver"
        ]

    @property
    def has_rock_smash(self):
        """Determina si este juego cuenta con encuentros o fósiles mediante Golpe Roca."""
        return self.slug in [
            "gold", "silver", "crystal",
            "ruby", "sapphire", "emerald",
            "firered", "leafgreen",
            "diamond", "pearl", "platinum",
            "heartgold", "soulsilver",
            "x", "y"
        ]

    @property
    def has_pokewalker(self):
        """Determina si el juego cuenta con soporte para paseos en el Pokéwalker."""
        return self.slug in ["heartgold", "soulsilver"]

    @property
    def has_regional_sounds(self):
        """Determina si el juego cuenta con sintonías de Hoenn y Sinnoh en la radio del Pokégear."""
        return self.slug in ["heartgold", "soulsilver"]

    @property
    def has_regional_babies(self):
        """Determina si la Pokédex regional de este juego incluye Pokémon Bebés nativos."""
        return (
            (2 <= self.generation < 5)
            or self.slug in ["black-2", "white-2"]
            or (self.generation >= 6 and self.slug not in ["lets-go-pikachu", "lets-go-eevee"])
        )

    @property
    def has_seasons(self):
        """Determina si el juego cuenta con ciclo de estaciones (Primavera, Verano, Otoño, Invierno)."""
        return self.slug in ["black", "white", "black-2", "white-2"]

    @property
    def has_special_spots(self):
        """Determina si el juego cuenta con fenómenos de encuentros especiales en Teselia."""
        return self.slug in ["black", "white", "black-2", "white-2"]

    @property
    def has_hidden_grottos(self):
        """Determina si el juego cuenta con la mecánica de Claros Ocultos (Teselia 2)."""
        return self.slug in ["black-2", "white-2"]

    @property
    def has_time_of_day(self):
        """Determina si el juego cuenta con encuentros diferenciados por franjas horarias (Mañana, Día, Noche)."""
        return self.slug in [
            "gold", "silver", "crystal",
            "diamond", "pearl", "platinum",
            "heartgold", "soulsilver",
            "brilliant-diamond", "shining-pearl"
        ]


class Pokedex(models.Model):
    game = models.ForeignKey(Game, on_delete=models.CASCADE, related_name="pokedexes")
    name = models.CharField(max_length=100)
    slug = models.SlugField()
    is_national = models.BooleanField(default=False)
    pokeapi_name = models.CharField(max_length=50, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Pokédex"
        verbose_name_plural = "Pokédexes"
        unique_together = ('game', 'slug')
        ordering = ['game', 'id']

    def __str__(self):
        return f"{self.name} - {self.game.name}"


def _get_existing_icons():
    from .catalog_service import get_existing_icons
    return get_existing_icons()


def _get_existing_cries():
    from .catalog_service import get_existing_cries
    return get_existing_cries()


class UserPokemonCatch(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="catches")
    session_key = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    game_slug = models.CharField(max_length=30, default="", db_index=True)
    entry_number = models.PositiveIntegerField(default=0, db_index=True)
    entry_id = models.PositiveIntegerField(default=0, db_index=True)
    is_caught = models.BooleanField(default=False)
    is_shiny = models.BooleanField(default=False)
    unown_forms_caught = models.JSONField(default=dict, blank=True, help_text="Formas capturadas de Unown: {'normal': [...], 'shiny': [...]}")
    forms_caught = models.JSONField(default=dict, blank=True, help_text="Colección genérica de formas capturadas por Pokémon (ej. Vivillon, Furfrou): {'normal': [...], 'shiny': [...]}")
    caught_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Captura de Usuario"
        verbose_name_plural = "Capturas de Usuarios"
        indexes = [
            models.Index(fields=['user', 'game_slug']),
            models.Index(fields=['session_key', 'game_slug']),
            models.Index(fields=['game_slug', 'entry_id']),
            models.Index(fields=['game_slug', 'entry_number']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'game_slug', 'entry_number'],
                condition=models.Q(user__isnull=False),
                name='unique_user_game_entry',
            ),
            models.UniqueConstraint(
                fields=['session_key', 'game_slug', 'entry_number'],
                condition=models.Q(session_key__isnull=False),
                name='unique_session_game_entry',
            ),
        ]

    def __str__(self):
        owner = self.user.username if self.user else f"Anon ({self.session_key[:8]})"
        status = "Capturado" if self.is_caught else "Pendiente"
        return f"{owner} - [{self.game_slug}] #{self.entry_number} [{status}]"

    def mark_caught(self, caught=True):
        self.is_caught = caught
        self.caught_at = timezone.now() if caught else None
        self.save(update_fields=['is_caught', 'caught_at'])


class UserGameItem(models.Model):
    """
    Registro genérico de objetos coleccionables por juego (Megapiedras, Cristales Z, etc.)
    independiente de la captura del Pokémon base en UserPokemonCatch.
    Soporta tanto usuarios autenticados (`user`) como invitados (`session_key`).
    """
    user = models.ForeignKey(User, on_delete=models.CASCADE, null=True, blank=True, related_name="game_items")
    session_key = models.CharField(max_length=50, null=True, blank=True, db_index=True)
    game_slug = models.CharField(max_length=30, default="", db_index=True)
    item_type = models.CharField(max_length=30, default="megastone", db_index=True)
    item_key = models.CharField(max_length=60, db_index=True)
    obtained_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name = "Objeto de Juego de Usuario"
        verbose_name_plural = "Objetos de Juego de Usuarios"
        indexes = [
            models.Index(fields=['user', 'game_slug', 'item_type']),
            models.Index(fields=['session_key', 'game_slug', 'item_type']),
        ]
        constraints = [
            models.UniqueConstraint(
                fields=['user', 'game_slug', 'item_type', 'item_key'],
                condition=models.Q(user__isnull=False),
                name='unique_user_game_item',
            ),
            models.UniqueConstraint(
                fields=['session_key', 'game_slug', 'item_type', 'item_key'],
                condition=models.Q(session_key__isnull=False),
                name='unique_session_game_item',
            ),
        ]

    def __str__(self):
        owner = self.user.username if self.user else f"Anon ({self.session_key[:8]})"
        return f"{owner} - [{self.game_slug}] {self.item_type}:{self.item_key}"


DEFAULT_SOUND_PREFERENCES = {
    "muted": False,
    "master_volume": 100,
    "cries_volume": 60,
    "music_volume": 50,
    "sfx_volume": 70,
}

DEFAULT_THEME_PREFERENCE = "light"
VALID_THEME_PREFERENCES = ("light", "dark", "system")

DEFAULT_POKEDEX_PREFERENCES = {
    "hidden_games": [],
    "hide_upcoming_games": False,
    "persist_filters": True,
    "always_start_regional": False,
    "confirm_release": False,
}


def _clamp_volume(value, default):
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return default
    return max(0, min(100, parsed))


def normalize_sound_preferences(raw_prefs):
    """Normaliza las preferencias de sonido garantizando valores válidos y futuros canales."""
    sound = raw_prefs.get("sound") if isinstance(raw_prefs, dict) else {}
    if not isinstance(sound, dict):
        sound = {}
    return {
        "muted": bool(sound.get("muted", DEFAULT_SOUND_PREFERENCES["muted"])),
        "master_volume": _clamp_volume(sound.get("master_volume"), DEFAULT_SOUND_PREFERENCES["master_volume"]),
        "cries_volume": _clamp_volume(sound.get("cries_volume"), DEFAULT_SOUND_PREFERENCES["cries_volume"]),
        "music_volume": _clamp_volume(sound.get("music_volume"), DEFAULT_SOUND_PREFERENCES["music_volume"]),
        "sfx_volume": _clamp_volume(sound.get("sfx_volume"), DEFAULT_SOUND_PREFERENCES["sfx_volume"]),
    }


def normalize_theme_preference(raw_prefs):
    """Normaliza el modo de color del entrenador ('light', 'dark' o 'system')."""
    if not isinstance(raw_prefs, dict):
        return DEFAULT_THEME_PREFERENCE
    theme = str(raw_prefs.get("theme") or DEFAULT_THEME_PREFERENCE).strip().lower()
    return theme if theme in VALID_THEME_PREFERENCES else DEFAULT_THEME_PREFERENCE


def normalize_pokedex_preferences(raw_prefs, valid_slugs=None):
    """Normaliza las preferencias específicas de funcionamiento y visualización de las Pokédex."""
    dex = raw_prefs.get("pokedex") if isinstance(raw_prefs, dict) else {}
    if not isinstance(dex, dict):
        dex = {}

    raw_hidden = dex.get("hidden_games", [])
    if not isinstance(raw_hidden, list):
        raw_hidden = []

    allowed = set(valid_slugs) if valid_slugs is not None else None
    hidden_games = []
    seen = set()
    for slug in raw_hidden:
        clean = str(slug or "").strip().lower()
        if not clean or clean in seen:
            continue
        if allowed is not None and clean not in allowed:
            continue
        seen.add(clean)
        hidden_games.append(clean)

    return {
        "hidden_games": hidden_games,
        "hide_upcoming_games": bool(
            dex.get("hide_upcoming_games", DEFAULT_POKEDEX_PREFERENCES["hide_upcoming_games"])
        ),
        "persist_filters": bool(
            dex.get("persist_filters", DEFAULT_POKEDEX_PREFERENCES["persist_filters"])
        ),
        "always_start_regional": bool(
            dex.get("always_start_regional", DEFAULT_POKEDEX_PREFERENCES["always_start_regional"])
        ),
        "confirm_release": bool(
            dex.get("confirm_release", DEFAULT_POKEDEX_PREFERENCES["confirm_release"])
        ),
    }


class UserProfile(models.Model):
    """Perfil de cuenta y seguridad del entrenador (2FA TOTP, estado de verificación de correo y preferencias)."""

    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name="profile")
    two_factor_enabled = models.BooleanField(default=False)
    totp_secret = models.CharField(max_length=255, blank=True, default="")
    backup_codes = models.JSONField(default=list, blank=True)
    email_verified = models.BooleanField(default=False)
    pending_email = models.EmailField(max_length=254, blank=True, default="")
    preferences = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        verbose_name = "Perfil de Entrenador"
        verbose_name_plural = "Perfiles de Entrenadores"

    def get_sound_preferences(self):
        """Retorna las preferencias de sonido normalizadas del entrenador."""
        return normalize_sound_preferences(self.preferences)

    def get_theme_preference(self):
        """Retorna el modo de color normalizado del entrenador."""
        return normalize_theme_preference(self.preferences)

    def get_pokedex_preferences(self, valid_slugs=None):
        """Retorna las preferencias de Pokédex normalizadas del entrenador."""
        return normalize_pokedex_preferences(self.preferences, valid_slugs=valid_slugs)

    def __str__(self):
        return f"Perfil de {self.user.username}"


def get_user_profile(user):
    """Obtiene o crea de forma segura el UserProfile asociado a un usuario autenticado."""
    profile, _ = UserProfile.objects.get_or_create(user=user)
    return profile


from django.db.models.signals import post_save, post_delete
from django.dispatch import receiver
from django.core.cache import cache


@receiver(post_save, sender=User)
def _ensure_user_profile(sender, instance, created, raw=False, **kwargs):
    if created and not raw:
        UserProfile.objects.get_or_create(user=instance)


@receiver([post_save, post_delete], sender=Game)
def _invalidate_games_cache(sender, **kwargs):
    cache.delete("all_games_catalog")


# Clases shim no-modelo para retrocompatibilidad con scripts legacy (cero impacto en base de datos)
class MockCatalogManager:
    def __init__(self):
        self._items = []
    def get(self, *args, **kwargs):
        raise NotImplementedError("Las tablas del catálogo fueron migradas a JSON estáticos en memoria. Usa catalog_service.")
    def filter(self, *args, **kwargs):
        return self
    def select_related(self, *args, **kwargs):
        return self
    def order_by(self, *args, **kwargs):
        return self
    def defer(self, *args, **kwargs):
        return self
    def all(self):
        return self
    def count(self):
        return 0
    def exists(self):
        return False
    def first(self):
        return None
    def __iter__(self):
        return iter(self._items)
    def __len__(self):
        return 0


class Pokemon:
    objects = MockCatalogManager()


class PokedexEntry:
    objects = MockCatalogManager()


class Move:
    objects = MockCatalogManager()




