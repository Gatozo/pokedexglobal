# 🔴 Pokédex Global Tracker ⚪

[![Django](https://img.shields.io/badge/Django-6.1.1-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

> **Languages / Idiomas:**  
> 🇬🇧 **[English Documentation](#english-version)** (This Document)  
> 🇪🇸 **[Documentación en Español](README.es.md)** (Archivo Dedicado)

---

<a name="english-version"></a>
# 🇬🇧 English Version

## 📖 Overview

**Pokédex Global Tracker** is a full-featured web application built with **Django 6.1.1** and **PostgreSQL** designed for collectors and trainers to track Pokémon catching progress across main-series video game generations.

It currently includes **20 fully compiled editions covering Generations I through V** (34 static regional and national JSON catalogs) within a **38-game main-series Game Hub** (Gen 1–9). The system runs on an **In-Memory Precompiled Catalogs Architecture (0 ms SQL)** that serves canonical species data from memory while dedicating PostgreSQL strictly to edition metadata, trainer profiles, and user catch records.

---

### 🌟 Key Features

- **Immutable In-Memory Catalogs (0 ms SQL)**: **20 complete editions** from Gen 1 to Gen 5 (*Red, Blue, Yellow, Gold, Silver, Crystal, Ruby, Sapphire, Emerald, FireRed, LeafGreen, Diamond, Pearl, Platinum, HeartGold, SoulSilver, Black, White, Black 2, White 2*) served via `catalog_service.py` from static JSON files (`tracker/data/catalogs/`).
- **Interactive Game Hub (`/games/`)**: 38 main-series titles organized in canonical generational families (trios, duos, solos) with live cross-filtering by Generation (Gen 1–9), Console (`GB`, `GBC`, `GBA`, `NDS`, `3DS`, `Switch` including official re-releases), and a live Pokémon availability search showing native acquisition methods and dual regional/national progress bars.
- **Trainer Profile & Security (`/profile/`)**: Account management with hybrid username/email login, **TOTP 2FA** (`pyotp` + offline SVG QR codes via `qrcode` + 8 single-use hashed backup codes), brute-force lockout protection, permanent account deletion modal, global sound mixer, **Light / Dark / System theme**, and granular Pokédex preferences (hide games by generation, hide upcoming titles, filter persistence, regional-start toggle, release confirmation).
- **Generation-Accurate Canon**: Historical typings per edition (e.g., Magnemite is pure Electric in Gen 1, Electric/Steel in Gen 2+; Clefairy is Normal in Gen 1–5), official Spanish toponymy (WikiDex), alternate forms (`pokemon_forms.py`), and Gen 4+ visual gender differences (`gender_differences.py`).
- **Dual Visual Modes (Retro vs. Modern HOME) & Shinydex**: Cookie-driven SSR switching between native cartridge sprites (static in grid, animated GIF/APNG + front/back rotation in modal) and official **Pokémon HOME** renders, plus independent Normal vs. Shiny tracking.
- **In-Game Calculators & Interactive Companion Modals**:
  - **Game Config Modal**: Munchlax Honey Tree calculator (Sinnoh TID/SID), Feebas tile calculators for Hoenn (TID + Dewford Phrase) and Sinnoh (Jubilife TV Lotto / Group Seed), Primo/Cástor password calculator (HG/SS eggs & PC wallpapers), and White Forest resident selector (Pokémon White, 30 trainers).
  - **Interactive Feebas Fishing Map** (Route 119 & Mt. Coronet B1F), **Unown Ruins Album** (Ruins of Alph Gen 2 & HG/SS, Tanoby Ruins, Solaceon Ruins), **Version Exclusives**, **GBA/Cross-Gen Transfers**, and **Evolution Stones / Items** modals.
- **On-Demand AJAX Performance & Mobile-First UX**: Lazy-loaded comic modal (`/api/catalog/entry/<id>/modal/`) and stones catalog (`/api/catalog/<slug>/stones/`), reload-free Regional/National and National Region switching, auto-hiding mobile bottom navigation bar with native `popover="auto"` bottom sheet across all views, and responsive mobile modals.
- **Flexible User Identity**: Full catch tracking for both authenticated trainers and anonymous guest visitors (via Django sessions), with automatic atomic catch merging upon login or registration.

---

## 🏗️ Architecture Overview

```mermaid
flowchart TD
    subgraph Browser ["Frontend (Browser — Desktop & Mobile)"]
        UI["Comic-Book UI\n(Tailwind CSS + Dark Mode + Mobile Nav)"]
        Hub["Game Hub\n(38 Games, Live Search & Dual Progress)"]
        Modals["On-Demand Modals & Calculators\n(Comic, Unown, Feebas, White Forest, Stones)"]
        ProfileUI["Trainer Profile UI\n(Account, 2FA, Sound, Theme, Pokédex Prefs)"]
        Audio["HTML5 Audio Engine\n(8-bit Chiptune / Modern Cries)"]
        Ajax["AJAX Client\n(Catches, Modal JSON, Partial Grids)"]
    end

    subgraph Backend ["Django 6.1 Backend"]
        Views["Views & Controllers\n(auth_portal, profile, game_selector, pokedex)"]
        AjaxEndpoints["AJAX Endpoints\n(toggle_catch, unown, modal, stones, check_username)"]
        Security["Security Layer\n(tracker.security: TOTP 2FA, Lockout, Rate Limit)"]
        CatService["Catalog Service\n(tracker.catalog_service + forms + gender)"]
        AdminSite["Admin Panel\n(fixtures_util)"]
    end

    subgraph Storage ["Persistent Storage & Catalogs"]
        Postgres[("PostgreSQL: Game, Pokedex,\nUserPokemonCatch, UserProfile")]
        CatalogsJSON["Compiled Catalogs (34 JSON)\n(tracker/data/catalogs/*.json)"]
        MediaFiles["Local Media Files\n(sprites, HOME renders, cries, icons, items)"]
        FixturesJSON["Structural Fixtures\n(tracker/fixtures/pokedex_entries.json)"]
    end

    UI --> Hub
    UI --> Modals
    UI --> ProfileUI
    Modals --> Audio
    UI --> Ajax

    Hub --> Views
    ProfileUI --> Views
    Ajax --> AjaxEndpoints

    Views --> Security
    Views --> CatService
    AjaxEndpoints --> CatService
    CatService --> CatalogsJSON

    Views --> Postgres
    AjaxEndpoints --> Postgres

    AdminSite --> FixturesJSON
```

---

## 🚀 Getting Started & Installation

### Prerequisites
- **Python 3.12+**
- **PostgreSQL 16+**
- **Git**

### 1. Clone Repository & Setup Virtual Environment
```bash
git clone https://github.com/Jorge/PokedexGlobal.git
cd PokedexGlobal/pokedexglobal

# Create and activate virtual environment
python -m venv .venv
# On Windows (PowerShell):
.venv\Scripts\Activate.ps1
# On Linux/macOS:
source .venv/bin/activate
```

### 2. Install Dependencies
```bash
pip install -r requirements.txt
```

### 3. Environment Variables Configuration (`.env`)
Copy `.env.example` to `.env` in the project root and adjust for your environment:
```env
DEBUG=True
SECRET_KEY=your_insecure_development_secret_key
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=pokedex_db
DB_USER=postgres
DB_PASSWORD=your_password
DB_HOST=127.0.0.1
DB_PORT=5432
```
> [!NOTE]
> When `DEBUG=False`, Django fails fast (`ImproperlyConfigured`) if `SECRET_KEY` or `ALLOWED_HOSTS` are missing. Optional cache (`CACHE_BACKEND`, `CACHE_LOCATION`) and HTTPS/HSTS variables (`SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`) are documented in `.env.example`.

### 4. Run Migrations & Seed Edition Metadata
```bash
# Run database schema and data migrations
python manage.py migrate

# Load structural edition and Pokédex metadata (once exported from an updated DB)
python manage.py loaddata tracker/fixtures/pokedex_entries.json
```

---

## 💻 Running the Server

Start Django's development server:
```bash
python manage.py runserver 127.0.0.1:8000
```

Access in your browser:
- **Auth Portal / Landing**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Game Hub (Edition Selector)**: [http://127.0.0.1:8000/games/](http://127.0.0.1:8000/games/)
- **Trainer Profile**: [http://127.0.0.1:8000/profile/](http://127.0.0.1:8000/profile/)
- **Kanto Regional Pokédex (Red)**: [http://127.0.0.1:8000/red/](http://127.0.0.1:8000/red/)
- **Admin Dashboard**: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 🧪 Running Automated Tests

The test suite includes **302 unit and integration tests** organized across four modules in `tracker/tests/`. Run them reusing the test database via `--keepdb`:

```bash
# Targeted modular execution:
python manage.py test tracker.tests.test_auth --keepdb      # Auth, sessions, profile & 2FA (48 tests)
python manage.py test tracker.tests.test_views --keepdb     # Views, Game Hub, API & UI invariants (59 tests)
python manage.py test tracker.tests.test_catalogs --keepdb  # Compiled catalogs & Gen 1–5 canon (150 tests)
python manage.py test tracker.tests.test_fixtures --keepdb  # Fixtures, Gen 2 mechanics & Unown (45 tests)

# Full test suite:
python manage.py test --keepdb
```

---

## 📚 In-Depth Technical Documentation

For detailed architectural and subsystem specifications, explore the `docs/en/` directory:

- [English Documentation Index](docs/en/README.md)
  - [🏛️ System Architecture & Design](docs/en/architecture.md)
  - [🗄️ Database Models & Catalogs](docs/en/database-models.md)
  - [⚙️ Management Commands & Scripts](docs/en/management-commands.md)
  - [🌐 API Endpoints & Routes](docs/en/api-and-endpoints.md)
  - [🎨 Comic-Book UI & Components](docs/en/ui-and-components.md)
  - [🛡️ Admin Panel & Fixtures](docs/en/admin-and-fixtures.md)
  - [🧪 Testing & QA Guide](docs/en/testing-guide.md)
