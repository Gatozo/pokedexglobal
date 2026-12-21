# ⚙️ Management Commands & Catalog Scripts Reference (English)

Custom Django management commands live in `tracker/management/commands/` (**25 commands**) and handle downloading, idempotent mirroring, and normalization of offline multimedia assets (static/animated sprites, icons, items, cries, and WikiDex texts).

Canonical data extraction, description synchronization, and compilation of the **34 JSON catalogs** (20 editions covering Gen 1 through Gen 5) live in `tracker/scripts/` (**55 scripts**).

---

## 1. Django Management Commands (`python manage.py <command>`)

### 1.1 Shared Global Assets (Audio, Icons, Items, Unown & Texts)

| Command | Purpose | Primary Target |
| :--- | :--- | :--- |
| `sync_pokemon_cries` | Downloads and organizes vintage 8-bit and modern OGG audio cries. | `media/pokemon/cries/` |
| `sync_pokemon_icons` | Synchronizes standard PC/menu icons per generation. | `media/pokemon/icons/` |
| `sync_classic_icons` | Downloads and processes classic Game Boy (Gen 1) and Game Boy Color (Gen 2) menu icons. | `media/pokemon/icons/classic_gen1/`, `classic_gen2/` |
| `sync_items` | Synchronizes official icons for evolution stones, fossils, incenses, and key items. | `media/items/` |
| `sync_unown_sprites` | Downloads all 26–28 Unown forms (normal and shiny). | `media/pokemon/sprites/unown/` |
| `sync_wikidex_flavor_texts` | Scrapes and consolidates official Spanish Pokédex descriptions from WikiDex with rate-limiting. | `tracker/data/flavor_texts/` |

### 1.2 Edition Sprite Commands (Gen 1 to Gen 5)

| Gen | Command | Purpose | Primary Target |
| :---: | :--- | :--- | :--- |
| **Gen 1** | `normalize_gen1_sprites` | Normalizes Red, Blue, and Yellow front sprites to 56×56 px removing transparent padding. | `media/pokemon/sprites/{red,blue,yellow}/` |
| **Gen 2** | `sync_gold_shiny_sprites` | Downloads, processes transparency, and aligns Pokémon Gold shiny sprites to 56×56 px. | `media/pokemon/sprites/gold_shiny/` |
| **Gen 2** | `sync_silver_sprites` | Synchronizes static sprites for Pokémon Silver. | `media/pokemon/sprites/silver/` |
| **Gen 2** | `sync_crystal_sprites` | Downloads and aligns normal/shiny static sprites for Pokémon Crystal (including Unown). | `media/pokemon/sprites/crystal/` |
| **Gen 2** | `sync_crystal_animated_sprites` | Downloads animated battle sprites (`.gif`, normal and shiny) for Pokémon Crystal. | `media/pokemon/sprites/crystal_animated/` |
| **Gen 3** | `sync_emerald_animated_sprites` | Downloads animated battle sprites (`.gif`, normal and shiny) for Pokémon Emerald (1–386). | `media/pokemon/sprites/emerald_animated/` |
| **Gen 4** | `sync_diamond_animated_sprites` | Downloads animated sprites (`APNG`) for Pokémon Diamond for the comic modal. | `media/pokemon/sprites/diamond_animated/` |
| **Gen 4** | `sync_pearl_animated_sprites` | Downloads/mirrors animated sprites (`APNG`) for Pokémon Pearl. | `media/pokemon/sprites/pearl_animated/` |
| **Gen 4** | `sync_platinum_animated_sprites` | Downloads animated sprites (`APNG`) for Pokémon Platinum. | `media/pokemon/sprites/platinum_animated/` |
| **Gen 4** | `sync_heartgold_animated_sprites` | Downloads animated sprites (`APNG`) for Pokémon HeartGold. | `media/pokemon/sprites/heartgold_animated/` |
| **Gen 4** | `sync_soulsilver_animated_sprites` | Downloads animated sprites (`APNG`) for Pokémon SoulSilver. | `media/pokemon/sprites/soulsilver_animated/` |
| **Gen 5** | `sync_black_sprites` | Downloads static sprites (`.png`) for Pokémon Black (1–649, females, and forms). | `media/pokemon/sprites/black/` |
| **Gen 5** | `sync_black_animated_sprites` | Downloads animated sprites (`.gif`) for Pokémon Black (1–649, front/back, females, and forms). | `media/pokemon/sprites/black_animated/` |
| **Gen 5** | `sync_white_sprites` | Idempotently mirrors local Pokémon Black static sprites to Pokémon White. | `media/pokemon/sprites/white/` |
| **Gen 5** | `sync_white_animated_sprites` | Idempotently mirrors local Pokémon Black animated sprites to Pokémon White. | `media/pokemon/sprites/white_animated/` |
| **Gen 5** | `sync_black2_sprites` | Synchronizes static sprites (`.png`) for Pokémon Black 2 with B2W2-specific overrides. | `media/pokemon/sprites/black-2/` |
| **Gen 5** | `sync_black2_animated_sprites` | Synchronizes animated sprites (`.gif`) for Pokémon Black 2 with B2W2 overrides. | `media/pokemon/sprites/black-2_animated/` |
| **Gen 5** | `sync_white2_sprites` | Synchronizes static sprites (`.png`) for Pokémon White 2 with B2W2 overrides. | `media/pokemon/sprites/white-2/` |
| **Gen 5** | `sync_white2_animated_sprites` | Synchronizes animated sprites (`.gif`) for Pokémon White 2 with B2W2 overrides. | `media/pokemon/sprites/white-2_animated/` |

> [!TIP]
> Most `sync_*` commands are idempotent (skipping existing local files) and expose flags such as `--force`, `--workers <N>`, or `--start` / `--end`. Run `python manage.py <command> --help` for exact options.

---

## 2. Data & Catalog Compilation Scripts (`tracker/scripts/`)

The **55 scripts** in `tracker/scripts/` fall into four operational groups:

### 2.1 Compiled Catalog Builders (14 scripts)
Generate immutable `<slug>.json` (Regional) and `<slug>_national.json` (National) files in `tracker/data/catalogs/`:
- **Gen 3:** `build_ruby_catalog.py`, `build_sapphire_catalog.py`, `build_emerald_catalog.py`, `build_firered_catalog.py`, `build_leafgreen_catalog.py`.
- **Gen 4:** `build_diamond_catalog.py`, `build_pearl_catalog.py`, `build_platinum_catalog.py`, `build_heartgold_catalog.py`, `build_soulsilver_catalog.py`.
- **Gen 5:** `build_black_catalog.py`, `build_white_catalog.py`, `build_black2_catalog.py`, `build_white2_catalog.py`.

### 2.2 Encounter, Species & Evolution Scrapers (14 scripts)
Populate local JSON caches in `tracker/data/cache/` for offline compilation:
- **Per-edition encounters:** `fetch_leafgreen_encounters.py`, `fetch_diamond_encounters.py`, `fetch_pearl_encounters.py`, `fetch_platinum_encounters.py`, `fetch_heartgold_encounters.py`, `fetch_soulsilver_encounters.py`, `fetch_black_encounters.py`, `fetch_white_encounters.py`, `fetch_black2_encounters.py`, `fetch_white2_encounters.py`.
- **Species, evolutions & dex indices:** `fetch_gen4_species.py`, `fetch_gen4_evolutions.py`, `fetch_platinum_sinnoh_dex.py`, `fetch_heartgold_johto_dex.py`, `fetch_gen5_species.py`, `fetch_gen5_evolutions.py`, `fetch_unova_pokedex.py`.

### 2.3 WikiDex Descriptions & Sprite Sync Scripts (24 scripts)
- **Official Spanish descriptions (`sync_*_descriptions.py`):** `gen1`, `emerald`, `firered`, `leafgreen`, `diamond`, `pearl`, `platinum`, `heartgold`, `soulsilver`, `black`, `white`, `black2`, `white2`.
- **Static sprites & shared collections:** `sync_all_artworks.py`, `sync_home_sprites.py`, `sync_leafgreen_sprites.py`, `sync_diamond_sprites.py`, `sync_pearl_sprites.py`, `sync_platinum_sprites.py`, `sync_heartgold_sprites.py`, `sync_soulsilver_sprites.py`.

### 2.4 Specialized Download Utilities (3 scripts)
- `download_back_sprites.py`: downloads back sprites for modal sprite rotation.
- `download_firered_sprites.py`: downloads Pokémon FireRed-specific sprites.
- `download_white_forest_trainers.py`: downloads sprites for the 30 White Forest resident trainers (Pokémon White).

---

## 3. Catalog Compilation Workflow

1. **Populate Local Caches:** Run the required `fetch_*` and `sync_*_descriptions.py` scripts into `tracker/data/cache/`.
2. **Acquire Media Assets:** Run the corresponding `sync_*` management commands (preserving existing files in `media/`).
3. **Compile JSON Catalogs:** Run `python tracker/scripts/build_<slug>_catalog.py` to generate `tracker/data/catalogs/<slug>.json` and `<slug>_national.json` with official Spanish locations, historical typings, and the biological breeding rule (`is_hatchable`).
4. **Version Control:** Compiled JSON catalogs under `tracker/data/catalogs/` are tracked in Git; binary assets in `media/` remain excluded via `.gitignore`.
