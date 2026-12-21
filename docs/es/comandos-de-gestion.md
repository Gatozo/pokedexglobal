# ⚙️ Referencia de Comandos de Gestión y Scripts de Catálogo (Español)

Los comandos de gestión personalizados de Django residen en `tracker/management/commands/` (**25 comandos**) y se encargan de la descarga, espejado idempotente y normalización de activos multimedia offline (sprites estáticos/animados, iconos, ítems, gritos y textos de WikiDex).

Por su parte, la extracción de datos canónicos, sincronización de descripciones y compilación de los **34 catálogos JSON** (20 ediciones de Gen 1 a Gen 5) reside en `tracker/scripts/` (**55 scripts**).

---

## 1. Comandos de Gestión Django (`python manage.py <comando>`)

### 1.1 Activos Globales Compartidos (Audio, Iconos, Ítems, Unown y Textos)

| Comando | Propósito | Destino Principal |
| :--- | :--- | :--- |
| `sync_pokemon_cries` | Descarga y organiza los gritos sonoros vintage (8 bits) y modernos en formato OGG. | `media/pokemon/cries/` |
| `sync_pokemon_icons` | Sincroniza los iconos de menú/PC estándar por generación. | `media/pokemon/icons/` |
| `sync_classic_icons` | Descarga y procesa los iconos clásicos de menú originales de Game Boy (Gen 1) y Game Boy Color (Gen 2). | `media/pokemon/icons/classic_gen1/`, `classic_gen2/` |
| `sync_items` | Sincroniza los iconos oficiales de piedras evolutivas, fósiles, inciensos y objetos clave. | `media/items/` |
| `sync_unown_sprites` | Descarga las 26 a 28 formas alfabéticas de Unown (normales y variocolor). | `media/pokemon/sprites/unown/` |
| `sync_wikidex_flavor_texts` | Extrae y consolida descripciones oficiales de la Pokédex en español desde WikiDex con *rate-limiting*. | `tracker/data/flavor_texts/` |

### 1.2 Sprites por Generación y Edición (Gen 1 a Gen 5)

| Generación | Comando | Propósito | Destino Principal |
| :---: | :--- | :--- | :--- |
| **Gen 1** | `normalize_gen1_sprites` | Normaliza los sprites frontales de Rojo, Azul y Amarillo a 56×56 px sin marco transparente. | `media/pokemon/sprites/{red,blue,yellow}/` |
| **Gen 2** | `sync_gold_shiny_sprites` | Descarga, procesa transparencia y alinea a 56×56 los sprites shiny de Pokémon Oro. | `media/pokemon/sprites/gold_shiny/` |
| **Gen 2** | `sync_silver_sprites` | Sincroniza los sprites estáticos de Pokémon Plata. | `media/pokemon/sprites/silver/` |
| **Gen 2** | `sync_crystal_sprites` | Descarga y alinea a 56×56 los sprites normales y shiny de Pokémon Cristal (incluye Unown). | `media/pokemon/sprites/crystal/` |
| **Gen 2** | `sync_crystal_animated_sprites` | Descarga los sprites animados (`.gif`) normales y shiny de Pokémon Cristal. | `media/pokemon/sprites/crystal_animated/` |
| **Gen 3** | `sync_emerald_animated_sprites` | Descarga los sprites animados (`.gif`) normales y shiny de Pokémon Esmeralda (1–386). | `media/pokemon/sprites/emerald_animated/` |
| **Gen 4** | `sync_diamond_animated_sprites` | Descarga los sprites animados (`APNG`) de Pokémon Diamante para el modal cómic. | `media/pokemon/sprites/diamond_animated/` |
| **Gen 4** | `sync_pearl_animated_sprites` | Descarga/espeja los sprites animados (`APNG`) de Pokémon Perla. | `media/pokemon/sprites/pearl_animated/` |
| **Gen 4** | `sync_platinum_animated_sprites` | Descarga los sprites animados (`APNG`) de Pokémon Platino. | `media/pokemon/sprites/platinum_animated/` |
| **Gen 4** | `sync_heartgold_animated_sprites` | Descarga los sprites animados (`APNG`) de Pokémon Oro HeartGold. | `media/pokemon/sprites/heartgold_animated/` |
| **Gen 4** | `sync_soulsilver_animated_sprites` | Descarga los sprites animados (`APNG`) de Pokémon Plata SoulSilver. | `media/pokemon/sprites/soulsilver_animated/` |
| **Gen 5** | `sync_black_sprites` | Descarga sprites estáticos (`.png`) de Pokémon Negro (1–649, hembras y formas). | `media/pokemon/sprites/black/` |
| **Gen 5** | `sync_black_animated_sprites` | Descarga sprites animados (`.gif`) de Pokémon Negro (1–649, frentes, espaldas, hembras y formas). | `media/pokemon/sprites/black_animated/` |
| **Gen 5** | `sync_white_sprites` | Espeja localmente de forma idempotente los sprites estáticos de Negro a Pokémon Blanco. | `media/pokemon/sprites/white/` |
| **Gen 5** | `sync_white_animated_sprites` | Espeja localmente de forma idempotente los sprites animados de Negro a Pokémon Blanco. | `media/pokemon/sprites/white_animated/` |
| **Gen 5** | `sync_black2_sprites` | Sincroniza sprites estáticos (`.png`) de Pokémon Negro 2 aplicando overrides exclusivos de B2W2. | `media/pokemon/sprites/black-2/` |
| **Gen 5** | `sync_black2_animated_sprites` | Sincroniza sprites animados (`.gif`) de Pokémon Negro 2 con overrides exclusivos de B2W2. | `media/pokemon/sprites/black-2_animated/` |
| **Gen 5** | `sync_white2_sprites` | Sincroniza sprites estáticos (`.png`) de Pokémon Blanco 2 con overrides de B2W2. | `media/pokemon/sprites/white-2/` |
| **Gen 5** | `sync_white2_animated_sprites` | Sincroniza sprites animados (`.gif`) de Pokémon Blanco 2 con overrides de B2W2. | `media/pokemon/sprites/white-2_animated/` |

> [!TIP]
> La mayoría de los comandos `sync_*` son idempotentes (omiten archivos ya presentes en disco) y aceptan banderas habituales como `--force`, `--workers <N>` o `--start` / `--end`. Usa `python manage.py <comando> --help` para consultar las opciones exactas de cada uno.

---

## 2. Scripts de Datos y Compilación de Catálogos (`tracker/scripts/`)

Los **55 scripts** de `tracker/scripts/` se agrupan en cuatro categorías operativas:

### 2.1 Constructores de Catálogos Compilados (14 scripts)
Generan los archivos inmutables `<slug>.json` (Regional) y `<slug>_national.json` (Nacional) en `tracker/data/catalogs/`:
- **Gen 3:** `build_ruby_catalog.py`, `build_sapphire_catalog.py`, `build_emerald_catalog.py`, `build_firered_catalog.py`, `build_leafgreen_catalog.py`.
- **Gen 4:** `build_diamond_catalog.py`, `build_pearl_catalog.py`, `build_platinum_catalog.py`, `build_heartgold_catalog.py`, `build_soulsilver_catalog.py`.
- **Gen 5:** `build_black_catalog.py`, `build_white_catalog.py`, `build_black2_catalog.py`, `build_white2_catalog.py`.

### 2.2 Extractores de Encuentros, Especies y Evoluciones (14 scripts)
Alimentan las cachés JSON locales en `tracker/data/cache/` para compilar completamente offline:
- **Encuentros por edición:** `fetch_leafgreen_encounters.py`, `fetch_diamond_encounters.py`, `fetch_pearl_encounters.py`, `fetch_platinum_encounters.py`, `fetch_heartgold_encounters.py`, `fetch_soulsilver_encounters.py`, `fetch_black_encounters.py`, `fetch_white_encounters.py`, `fetch_black2_encounters.py`, `fetch_white2_encounters.py`.
- **Especies, evoluciones e índices regionales:** `fetch_gen4_species.py`, `fetch_gen4_evolutions.py`, `fetch_platinum_sinnoh_dex.py`, `fetch_heartgold_johto_dex.py`, `fetch_gen5_species.py`, `fetch_gen5_evolutions.py`, `fetch_unova_pokedex.py`.

### 2.3 Sincronizadores de Descripciones WikiDex y Sprites (24 scripts)
- **Descripciones oficiales en castellano (`sync_*_descriptions.py`):** `gen1`, `emerald`, `firered`, `leafgreen`, `diamond`, `pearl`, `platinum`, `heartgold`, `soulsilver`, `black`, `white`, `black2`, `white2`.
- **Sprites estáticos y colecciones globales:** `sync_all_artworks.py`, `sync_home_sprites.py`, `sync_leafgreen_sprites.py`, `sync_diamond_sprites.py`, `sync_pearl_sprites.py`, `sync_platinum_sprites.py`, `sync_heartgold_sprites.py`, `sync_soulsilver_sprites.py`.

### 2.4 Utilidades de Descarga Específicas (3 scripts)
- `download_back_sprites.py`: descarga sprites dorsales para el botón de rotación del modal.
- `download_firered_sprites.py`: descarga sprites específicos de Pokémon Rojo Fuego.
- `download_white_forest_trainers.py`: descarga sprites de los 30 entrenadores residentes del Bosque Blanco (Pokémon Blanco).

---

## 3. Flujo Operativo para Compilar un Catálogo

1. **Caché de datos base:** Ejecutar los `fetch_*` y `sync_*_descriptions.py` necesarios para poblar `tracker/data/cache/`.
2. **Adquisición de media:** Ejecutar los comandos `sync_*` correspondientes (respetando la política de no sobrescribir archivos existentes en `media/`).
3. **Compilación:** Ejecutar `python tracker/scripts/build_<slug>_catalog.py` para producir `tracker/data/catalogs/<slug>.json` y `<slug>_national.json` con toponimia oficial en castellano, tipos históricos y regla biológica de crianza (`is_hatchable`).
4. **Versionado:** Los archivos JSON compilados en `tracker/data/catalogs/` se versionan en Git; los binarios multimedia en `media/` permanecen excluidos por `.gitignore`.
