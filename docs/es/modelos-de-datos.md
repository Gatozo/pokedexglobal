# 🗄️ Modelos de Base de Datos y Esquemas de Catálogo (Español)

## 1. Diagrama Entidad-Relación de Persistencia Activa

En **Pokédex Global Tracker**, PostgreSQL persiste exclusivamente las entidades estructurales de juego (`Game`, `Pokedex`), el progreso de captura (`UserPokemonCatch`) y la configuración de cuenta y seguridad del entrenador (`UserProfile`):

```mermaid
erDiagram
    User ||--o{ UserPokemonCatch : "registra"
    User ||--|| UserProfile : "posee"
    Game ||--o{ Pokedex : "contiene"

    Game {
        bigint id PK
        varchar name
        slug slug UK
        smallint generation
        varchar cover_image "nullable"
        timestamptz created_at
    }

    Pokedex {
        bigint id PK
        bigint game_id FK
        varchar name
        slug slug
        boolean is_national
        varchar pokeapi_name
        timestamptz created_at
    }

    UserPokemonCatch {
        bigint id PK
        bigint user_id FK "nullable"
        varchar session_key "nullable, db_index"
        varchar game_slug "db_index"
        integer entry_number "db_index (national_number unificado)"
        integer entry_id "db_index"
        boolean is_caught
        boolean is_shiny
        jsonb unown_forms_caught
        timestamptz caught_at "nullable"
    }

    UserProfile {
        bigint id PK
        bigint user_id FK "unique (OneToOne)"
        boolean two_factor_enabled
        varchar totp_secret "cifrado enc1:"
        jsonb backup_codes "hashes de 1 uso"
        boolean email_verified
        varchar pending_email
        jsonb preferences "sound, theme, pokedex"
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## 2. Especificación Detallada de Modelos ORM (`tracker/models.py`)

### 2.1 `Game` (Juego o Edición)
Representa un título oficial de la franquicia (ej. *Pokémon Rojo*, *Pokémon Cristal*, *Pokémon Platino*, *Pokémon Blanco 2*).

- **Tabla:** `tracker_game`
- **Orden por defecto:** `['generation', 'name']`
- **Campos:**
  - `id`: Clave primaria autoincremental (`BigAutoField`).
  - `name`: Nombre del juego (`CharField(max_length=100)`).
  - `slug`: Identificador único para URLs (`SlugField(unique=True)`).
  - `generation`: Número de generación canónica (`PositiveSmallIntegerField`, 1 a 9).
  - `cover_image`: URL opcional a la carátula (`URLField(blank=True, null=True)`).
  - `created_at`: Fecha y hora de creación (`DateTimeField(auto_now_add=True)`).
- **Propiedades de Presentación y Mecánicas:**
  - `display_name`: Resuelve el nombre oficial en castellano mediante `GAME_NAMES_ES` (fallback: `name` -> `slug`).
  - `swatch_class`: Devuelve la clase Tailwind de color del cartucho definida en `tracker.game_hub_data.GAME_SWATCH_CLASSES`.
  - `has_retro_sprites`: `True` para generaciones 2D (`generation <= 5`).
  - **Flags de mecánicas por edición** (usados por plantillas, filtros y modales):
    - Generales / Exploración: `has_safari_zone`, `has_rock_smash`, `has_swarms`, `has_regional_swarms`, `has_time_of_day`, `has_regional_babies`.
    - Johto / HGSS: `has_headbutt`, `has_bug_contest`, `has_johto_safari`, `has_pokewalker`, `has_regional_sounds`.
    - Sinnoh (Gen 4 / BDSP): `has_great_marsh`, `has_honey_trees`, `has_poke_radar`, `has_dual_slot`.
    - Teselia (Gen 5): `has_seasons`, `has_special_spots`, `has_hidden_grottos`, `has_dream_radar`.
- **Señales:** `post_save` y `post_delete` invalidan la clave de caché `all_games_catalog`.

### 2.2 `Pokedex` (Sección de Pokédex)
Define un listado regional o nacional perteneciente a un `Game`.

- **Tabla:** `tracker_pokedex`
- **Restricción:** `unique_together = ('game', 'slug')`
- **Campos:**
  - `game`: Clave foránea a `Game` (`CASCADE`, `related_name="pokedexes"`).
  - `name`: Nombre descriptivo (ej. `"Pokédex Regional de Teselia"`).
  - `slug`: Slug de la sección (ej. `"kanto"`, `"johto"`, `"hoenn"`, `"sinnoh"`, `"unova"`, `"national"`).
  - `is_national`: Booleano que indica si corresponde a la Pokédex Nacional.
  - `pokeapi_name`: Identificador técnico de referencia de PokeAPI v2.
  - `created_at`: Marca temporal de creación.

### 2.3 `UserPokemonCatch` (Registro Transaccional de Captura)
Registra el estado de captura de un usuario autenticado o una sesión anónima para una especie dentro de un juego.

- **Tabla:** `tracker_userpokemoncatch`
- **Campos:**
  - `user`: Clave foránea opcional a `auth.User` (`null=True, blank=True, on_delete=CASCADE, related_name="catches"`).
  - `session_key`: Clave de sesión Django para invitados (`CharField(max_length=50, null=True, blank=True, db_index=True)`).
  - `game_slug`: Slug de la edición (`CharField(max_length=30, db_index=True)`).
  - `entry_number`: Identificador numérico de especie unificado por **`national_number`** entre modo Regional y Nacional (`PositiveIntegerField, db_index=True`).
  - `entry_id`: ID de la entrada en el catálogo compilado (`PositiveIntegerField, db_index=True`).
  - `is_caught`: Estado de captura normal (`BooleanField(default=False)`).
  - `is_shiny`: Estado de captura variocolor (`BooleanField(default=False)`).
  - `unown_forms_caught`: `JSONField(default=dict)` con formas individuales de Unown (ej. `{"normal": ["a", "b"], "shiny": ["a"]}`).
  - `caught_at`: Marca temporal de la captura normal (`DateTimeField(null=True, blank=True)`).
- **Restricciones Únicas Condicionales:**
  - `unique_user_game_entry`: `(user, game_slug, entry_number)` cuando `user__isnull=False`.
  - `unique_session_game_entry`: `(session_key, game_slug, entry_number)` cuando `session_key__isnull=False`.
- **Índices Compuestos:** `[user, game_slug]`, `[session_key, game_slug]`, `[game_slug, entry_id]`, `[game_slug, entry_number]`.

### 2.4 `UserProfile` (Perfil, Seguridad 2FA y Preferencias)
Creado en las migraciones `0016_userprofile` y `0017_userprofile_preferences`, almacena la seguridad y personalización de cada entrenador autenticado.

- **Tabla:** `tracker_userprofile`
- **Creación automática:** Señal `post_save` en `User` (`_ensure_user_profile`) y helper seguro `get_user_profile(user)`.
- **Campos:**
  - `user`: `OneToOneField(User, on_delete=CASCADE, related_name="profile")`.
  - `two_factor_enabled`: Indica si el 2FA TOTP está activo (`BooleanField(default=False)`).
  - `totp_secret`: Secreto Base32 cifrado en reposo con prefijo `enc1:` (`CharField(max_length=255)`).
  - `backup_codes`: Lista JSON de hashes de códigos de respaldo de un solo uso (`JSONField(default=list)`).
  - `email_verified` / `pending_email`: Estado y correo pendiente para futura verificación por correo.
  - `preferences`: `JSONField(default=dict)` normalizado por helpers dedicados:
    - `sound` (`get_sound_preferences()`): `muted` (`false`), `master_volume` (`100`), `cries_volume` (`60`), `music_volume` (`50`), `sfx_volume` (`70`) — todos acotados entre `0` y `100`.
    - `theme` (`get_theme_preference()`): `"light"` (defecto), `"dark"` o `"system"`.
    - `pokedex` (`get_pokedex_preferences(valid_slugs)`):
      - `hidden_games`: lista de slugs de juegos desactivados por el entrenador.
      - `hide_upcoming_games`: ocultar tarjetas «Próximamente» en el Game Hub (`false`).
      - `persist_filters`: mantener filtros en `sessionStorage` al recargar (`true`).
      - `always_start_regional`: redirigir siempre a la Pokédex Regional al abrir la Nacional (`false`).
      - `confirm_release`: mostrar modal de confirmación antes de liberar un Pokémon (`false`).
  - `created_at` / `updated_at`: Marcas temporales automáticas.

---

## 3. Esquema de los Catálogos Precompilados en Memoria (0 ms SQL)

Los datos estáticos de las **20 ediciones activas (Gen 1–5)** residen en **34 archivos JSON** bajo `tracker/data/catalogs/`:
- Regionales base (`<slug>.json`): 20 archivos.
- Nacionales dedicados (`<slug>_national.json`): 14 archivos (Gen 3, Gen 4 y Gen 5).

### Objeto `CatalogEntry` (`tracker/catalog_service.py`)
Cada elemento se envuelve en `CatalogEntry` + `CatalogPokemon` y expone tanto los datos del JSON como propiedades calculadas en memoria:

```json
{
  "id": 1,
  "entry_number": 1,
  "display_number": "001",
  "game_slug": "red",
  "is_hatchable": true,
  "pokemon": {
    "national_number": 1,
    "name": "bulbasaur",
    "display_name": "Bulbasaur",
    "category": "Semilla",
    "height": 7,
    "weight": 69,
    "sprite_url": "/media/pokemon/home/1.png",
    "sprite_shiny_url": "/media/pokemon/home/shiny/1.png",
    "primary_type": "grass",
    "secondary_type": "poison"
  },
  "primary_type": "grass",
  "primary_type_display": "Grass",
  "primary_type_es": "Planta",
  "secondary_type": "poison",
  "secondary_type_display": "Poison",
  "secondary_type_es": "Veneno",
  "game_sprite_url": "/media/pokemon/sprites/red/1.png",
  "game_sprite_shiny_url": "/media/pokemon/sprites/red_shiny/1.png",
  "modern_sprite_shiny_url": "/media/pokemon/home/shiny/1.png",
  "modal_retro_sprite_url": "/media/pokemon/sprites/red/1.png",
  "modal_retro_sprite_shiny_url": "/media/pokemon/sprites/red_shiny/1.png",
  "game_sprite_back_url": "/media/pokemon/sprites/red/back/1.png",
  "pc_icon_url": "/media/pokemon/icons/gen1/1.png",
  "cry_url": "/media/pokemon/cries/legacy/1.ogg",
  "flavor_text": "Una rara semilla fue plantada en su lomo al nacer. La planta florece según crece.",
  "obtaining_info": {
    "type": "starter",
    "badge_label": "Inicial",
    "summary": "Entregado por el Profesor Oak en Pueblo Paleta.",
    "locations": [
      {
        "area": "Pueblo Paleta",
        "method": "Inicial entregado por el Profesor Oak",
        "detail": "Nivel 5"
      }
    ],
    "evolution_info": {}
  },
  "notes": [],
  "evolution_stone": null,
  "game_data": {}
}
```

### Propiedades Dinámicas Clave en `CatalogEntry`
- **Sprites Modo Moderno**: `CatalogPokemon.sprite_url` y `CatalogEntry.modern_sprite_shiny_url` apuntan a los renders oficiales de **Pokémon HOME** (`/media/pokemon/home/<id>.png` y `/media/pokemon/home/shiny/<id>.png`; Unown usa `201-f.png`).
- **Formas y Dimorfismo**: `entry.forms` consulta `tracker/pokemon_forms.py`; `modal_data_json` inyecta `gender_info` desde `tracker/gender_differences.py` para `gen >= 4` y `season_sprites_json` para Deerling/Sawsbuck en Gen 5.
- **Etiquetas de Filtrado Avanzado**: `filter_locations`, `filter_location_tags_json` (mapa `{área: "tag1 tag2"}` para cruzar búsqueda por ruta con método exacto) y `filter_tags` (cañas, surf, safari + 12 biomas HG/SS, gran pantano, miel, radar, inserción dual, manada, golpe cabeza, concurso de bichos, golpe roca, pokéwalker, sintonías radio, franjas horarias, estaciones, fenómenos de Teselia, claros ocultos, Bosque Blanco, RAdar Pokémon, fósiles, bebés, iniciales, legendarios, evoluciones por intercambio/piedra/amistad).

---

## 4. Shims de Retrocompatibilidad en `tracker/models.py`

Las clases no-modelo `MockCatalogManager`, `Pokemon`, `PokedexEntry` y `Move` permanecen en `tracker/models.py` únicamente para compatibilidad con scripts legacy sin crear tablas físicas en PostgreSQL. Toda lectura activa de especies debe efectuarse mediante `tracker.catalog_service`.
