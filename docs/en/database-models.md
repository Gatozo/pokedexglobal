# 🗄️ Database Models & Catalog Schemas (English)

## 1. Active Persistence Entity-Relationship Diagram

In **Pokédex Global Tracker**, PostgreSQL stores strictly structural game entities (`Game`, `Pokedex`), user catch progress (`UserPokemonCatch`), and trainer account, 2FA security, and preference settings (`UserProfile`):

```mermaid
erDiagram
    User ||--o{ UserPokemonCatch : "records"
    User ||--|| UserProfile : "owns"
    Game ||--o{ Pokedex : "contains"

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
        integer entry_number "db_index (unified national_number)"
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
        varchar totp_secret "encrypted enc1:"
        jsonb backup_codes "single-use hashes"
        boolean email_verified
        varchar pending_email
        jsonb preferences "sound, theme, pokedex"
        timestamptz created_at
        timestamptz updated_at
    }
```

---

## 2. ORM Model Specifications (`tracker/models.py`)

### 2.1 `Game` (Video Game Edition)
Represents an official franchise title (e.g., *Pokémon Red*, *Pokémon Crystal*, *Pokémon Platinum*, *Pokémon White 2*).

- **Table:** `tracker_game`
- **Default ordering:** `['generation', 'name']`
- **Fields:**
  - `id`: Auto-incrementing primary key (`BigAutoField`).
  - `name`: Edition title (`CharField(max_length=100)`).
  - `slug`: Unique URL slug (`SlugField(unique=True)`).
  - `generation`: Canonical generation number (`PositiveSmallIntegerField`, 1–9).
  - `cover_image`: Optional cover artwork URL (`URLField(blank=True, null=True)`).
  - `created_at`: Creation timestamp (`DateTimeField(auto_now_add=True)`).
- **Presentation & Mechanic Properties:**
  - `display_name`: Resolves the official Spanish edition title via `GAME_NAMES_ES` (fallback: `name` -> `slug`).
  - `swatch_class`: Returns the cartridge Tailwind color class from `tracker.game_hub_data.GAME_SWATCH_CLASSES`.
  - `has_retro_sprites`: `True` for 2D generations (`generation <= 5`).
  - **Per-edition mechanic flags** (consumed by templates, filters, and modals):
    - General / Exploration: `has_safari_zone`, `has_rock_smash`, `has_swarms`, `has_regional_swarms`, `has_time_of_day`, `has_regional_babies`.
    - Johto / HGSS: `has_headbutt`, `has_bug_contest`, `has_johto_safari`, `has_pokewalker`, `has_regional_sounds`.
    - Sinnoh (Gen 4 / BDSP): `has_great_marsh`, `has_honey_trees`, `has_poke_radar`, `has_dual_slot`.
    - Unova (Gen 5): `has_seasons`, `has_special_spots`, `has_hidden_grottos`, `has_dream_radar`.
- **Signals:** `post_save` and `post_delete` invalidate the `all_games_catalog` cache key.

### 2.2 `Pokedex` (Pokédex Section)
Defines a Regional or National section associated with a `Game`.

- **Table:** `tracker_pokedex`
- **Constraint:** `unique_together = ('game', 'slug')`
- **Fields:**
  - `game`: Foreign key to `Game` (`CASCADE`, `related_name="pokedexes"`).
  - `name`: Descriptive section title (e.g., `"Pokédex Regional de Teselia"`).
  - `slug`: Section slug (e.g., `"kanto"`, `"johto"`, `"hoenn"`, `"sinnoh"`, `"unova"`, `"national"`).
  - `is_national`: Boolean indicating National Pokédex mode.
  - `pokeapi_name`: PokeAPI v2 reference identifier.
  - `created_at`: Creation timestamp.

### 2.3 `UserPokemonCatch` (Transactional Catch Record)
Stores catch progress for an authenticated user or anonymous session for a species in a specific edition.

- **Table:** `tracker_userpokemoncatch`
- **Fields:**
  - `user`: Optional foreign key to `auth.User` (`null=True, blank=True, on_delete=CASCADE, related_name="catches"`).
  - `session_key`: Django session identifier for guests (`CharField(max_length=50, null=True, blank=True, db_index=True)`).
  - `game_slug`: Edition slug (`CharField(max_length=30, db_index=True)`).
  - `entry_number`: Species numeric key unified by **`national_number`** across Regional and National views (`PositiveIntegerField, db_index=True`).
  - `entry_id`: Entry identifier within the compiled catalog (`PositiveIntegerField, db_index=True`).
  - `is_caught`: Standard catch flag (`BooleanField(default=False)`).
  - `is_shiny`: Shiny variant catch flag (`BooleanField(default=False)`).
  - `unown_forms_caught`: `JSONField(default=dict)` storing captured Unown forms (e.g., `{"normal": ["a", "b"], "shiny": ["a"]}`).
  - `caught_at`: Timestamp when normal catch was recorded (`DateTimeField(null=True, blank=True)`).
- **Conditional Unique Constraints:**
  - `unique_user_game_entry`: `(user, game_slug, entry_number)` where `user__isnull=False`.
  - `unique_session_game_entry`: `(session_key, game_slug, entry_number)` where `session_key__isnull=False`.
- **Composite Indices:** `[user, game_slug]`, `[session_key, game_slug]`, `[game_slug, entry_id]`, `[game_slug, entry_number]`.

### 2.4 `UserProfile` (Trainer Profile, 2FA Security & Preferences)
Introduced in migrations `0016_userprofile` and `0017_userprofile_preferences`, storing security state and user customization.

- **Table:** `tracker_userprofile`
- **Auto-creation:** `post_save` signal on `User` (`_ensure_user_profile`) plus safe helper `get_user_profile(user)`.
- **Fields:**
  - `user`: `OneToOneField(User, on_delete=CASCADE, related_name="profile")`.
  - `two_factor_enabled`: Whether TOTP 2FA is active (`BooleanField(default=False)`).
  - `totp_secret`: Base32 secret encrypted at rest with `enc1:` prefix (`CharField(max_length=255)`).
  - `backup_codes`: JSON list of hashed single-use backup codes (`JSONField(default=list)`).
  - `email_verified` / `pending_email`: Email verification state and pending address placeholder.
  - `preferences`: `JSONField(default=dict)` normalized by dedicated helpers:
    - `sound` (`get_sound_preferences()`): `muted` (`false`), `master_volume` (`100`), `cries_volume` (`60`), `music_volume` (`50`), `sfx_volume` (`70`) — clamped to `0–100`.
    - `theme` (`get_theme_preference()`): `"light"` (default), `"dark"`, or `"system"`.
    - `pokedex` (`get_pokedex_preferences(valid_slugs)`):
      - `hidden_games`: list of edition slugs hidden by the trainer.
      - `hide_upcoming_games`: hide "Coming Soon" cards in the Game Hub (`false`).
      - `persist_filters`: preserve active filters in `sessionStorage` on reload (`true`).
      - `always_start_regional`: redirect National URLs back to Regional on full page loads (`false`).
      - `confirm_release`: require confirmation dialog before uncatching a Pokémon (`false`).
  - `created_at` / `updated_at`: Automatic timestamps.

---

## 3. In-Memory Precompiled Catalogs Schema (0 ms SQL)

Static species data for all **20 active editions (Gen 1–5)** lives across **34 JSON files** in `tracker/data/catalogs/`:
- Base regional catalogs (`<slug>.json`): 20 files.
- Dedicated national catalogs (`<slug>_national.json`): 14 files (Gen 3, Gen 4, and Gen 5).

### `CatalogEntry` Structure (`tracker/catalog_service.py`)
Each record is wrapped in `CatalogEntry` + `CatalogPokemon`, exposing both raw JSON fields and computed in-memory properties:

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

### Key Dynamic Properties on `CatalogEntry`
- **Modern Mode Sprites**: `CatalogPokemon.sprite_url` and `CatalogEntry.modern_sprite_shiny_url` resolve to official **Pokémon HOME** renders (`/media/pokemon/home/<id>.png` and `/media/pokemon/home/shiny/<id>.png`; Unown uses `201-f.png`).
- **Alternate Forms & Gender Differences**: `entry.forms` reads from `tracker/pokemon_forms.py`; `modal_data_json` attaches `gender_info` via `tracker/gender_differences.py` for `gen >= 4` and `season_sprites_json` for Gen 5 Deerling/Sawsbuck.
- **Advanced Filter Metadata**: `filter_locations`, `filter_location_tags_json` (`{area: "tag1 tag2"}` map to intersect location search with exact encounter methods), and `filter_tags` (fishing rods, surf, safari + 12 HG/SS biomes, great marsh, honey trees, radar, dual-slot, swarms, headbutt, bug contest, rock smash, Pokéwalker, Hoenn/Sinnoh radio sounds, time of day, seasons, Unova phenomena, hidden grottos, White Forest, Dream Radar, fossils, babies, starters, legendaries, trade/stone/friendship evolutions).

---

## 4. Backwards-Compatibility Shims in `tracker/models.py`

Non-model shim classes (`MockCatalogManager`, `Pokemon`, `PokedexEntry`, `Move`) remain in `tracker/models.py` purely for legacy script compatibility without creating physical PostgreSQL tables. All active species reads should go through `tracker.catalog_service`.
