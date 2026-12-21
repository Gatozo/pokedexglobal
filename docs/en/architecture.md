# 🏛️ System Architecture & Design (English)

## 1. System Overview

**Pokédex Global Tracker** is a Django web platform designed for multi-generational Pokémon catch tracking and historical canon preservation. It currently covers **20 fully compiled editions across Generations I through V** (34 static JSON catalogs) inside a Game Hub listing all **38 main-series titles** (Gen 1–9).

The architecture strictly decouples **immutable canonical data** from **dynamic user state and security**:
1. **In-Memory Immutable Catalogs (0 ms SQL)**: Species, regional/national numbers, historical typings, alternate forms, gender differences, Pokédex descriptions, and Spanish encounter locations are served from static JSON files cached in memory by `tracker.catalog_service`.
2. **Lightweight Relational Persistence**: PostgreSQL exclusively stores game metadata (`Game`, `Pokedex`), transactional user catches (`UserPokemonCatch`), and trainer account, 2FA security, and preference settings (`UserProfile`).
3. **Modular Frontend with On-Demand Loading & Flicker-Free SSR**: Django templates pair with 22 ES6 modules, an early priority dispatcher (`pokedex-early-dispatcher`), AJAX on-demand modals/regions, and SSR cookies for sprite style and Shinydex mode without FOUC.

---

## 2. System Architecture Diagram

```mermaid
graph TB
    subgraph Client ["Client Layer (Browser — Desktop & Mobile)"]
        DOM["Comic-Book DOM + Light/Dark Theme"]
        Early["Early Dispatcher (pokedex-early-dispatcher)"]
        Modules["22 ES6 Modules (main.js, modal_comic.js, game_config.js...)"]
        AudioEngine["HTML5 Audio Engine (8-bit / Modern Cries)"]
        MobileNav["Mobile Bottom Nav + Popover Bottom Sheet"]
    end

    subgraph Django ["Django 6.1 Server (Backend)"]
        subgraph Middleware
            GZipMid["GZipMiddleware"]
            SecMid["Security + CSRF + Session + Auth Middleware"]
        end

        subgraph Controllers ["Views & Endpoints"]
            AuthView["auth_portal_view / register / guest / logout (POST)"]
            ProfileView["profile_view (/profile/ — HTML & AJAX)"]
            HubView["game_selector_view (/games/)"]
            DexView["pokedex_view (HTML & AJAX Partials)"]
            ApiEndpoints["AJAX API (catch, unown, modal, stones, check_username)"]
            AdminSite["Django Admin + Sidebar Backup"]
        end

        subgraph Services ["Domain Services"]
            CatService["catalog_service.py + pokemon_forms.py + gender_differences.py"]
            ExclNav["exclusives.py + national_dex.py + unown_data.py"]
            SecuritySvc["security.py (TOTP 2FA, Lockouts, Rate Limit) + backends.py"]
            FixtureUtil["fixtures_util.py (JSON Exporter)"]
        end
    end

    subgraph Storage ["Storage & Persistence"]
        subgraph PostgreSQL ["PostgreSQL Database"]
            T_Game[("tracker_game")]
            T_Dex[("tracker_pokedex")]
            T_Catch[("tracker_userpokemoncatch")]
            T_Profile[("tracker_userprofile")]
        end

        subgraph Disk ["Local Offline-First Storage"]
            CatalogsJSON["tracker/data/catalogs/*.json (34 catalogs)"]
            AuxJSON["tracker/data/evolution_stones.json"]
            MediaRoot["media/ (sprites, home, cries, icons, items, maps)"]
            FixturesJSON["tracker/fixtures/pokedex_entries.json"]
        end
    end

    DOM --> Early
    DOM --> Modules
    DOM --> AudioEngine
    DOM --> MobileNav

    Modules --> HubView
    Modules --> DexView
    Modules --> ProfileView
    Modules --> ApiEndpoints
    DOM --> AuthView

    AuthView --> SecuritySvc
    ProfileView --> SecuritySvc
    DexView --> CatService
    DexView --> ExclNav
    ApiEndpoints --> CatService
    CatService --> CatalogsJSON
    ApiEndpoints --> AuxJSON

    DexView --> T_Game
    DexView --> T_Dex
    DexView --> T_Catch
    ProfileView --> T_Profile
    ApiEndpoints --> T_Catch

    AdminSite --> FixtureUtil
    FixtureUtil --> T_Game
    FixtureUtil --> T_Dex
    FixtureUtil --> FixturesJSON
```

---

## 3. In-Memory Precompiled Catalogs Architecture (0 ms SQL)

> [!NOTE]
> **Design Rationale:** Early versions persisted species and entries in ORM tables (`Pokemon`, `PokedexEntry`, `Move`), causing thousands of static rows, `N+1` queries, and constant migrations. Those tables were removed in migration `0009` in favor of compiled JSON catalogs.

1. **Edition Catalogs (`tracker/data/catalogs/`)**:
   * **Gen 1 & Gen 2 (6 files):** `<slug>.json` (`red`, `blue`, `yellow`, `gold`, `silver`, `crystal`). National view reorders the base catalog in memory by national number.
   * **Gen 3, Gen 4 & Gen 5 (28 files):** `<slug>.json` (Regional) + `<slug>_national.json` (National) for `ruby`, `sapphire`, `emerald`, `firered`, `leafgreen`, `diamond`, `pearl`, `platinum`, `heartgold`, `soulsilver`, `black`, `white`, `black-2`, and `white-2`.
2. **`O(1)` In-Memory Indices (`tracker/catalog_service.py`)**:
   * Maintains module-level lookup maps (`_CATALOG_CACHE`, `_ENTRY_BY_ID_CACHE`, `_ENTRY_BY_GAME_ID_CACHE`, `_ENTRY_BY_GAME_MODE_ID_CACHE`, `_POKEMON_BY_NATIONAL_CACHE`, `_ENTRY_ID_TO_NATIONAL_CACHE`, `_NATIONAL_TO_ENTRY_IDS_CACHE`, `_GAME_EVO_SETS`).
   * In development (`DEBUG=True`), checks file `mtime` for transparent hot-reloading; in production (`DEBUG=False`), serves straight from memory without disk `stat()` overhead.
3. **In-Memory Domain Enrichment**:
   * `tracker/pokemon_forms.py`: canonical alternate forms per edition (Castform, Deoxys, Burmy, Wormadam, Cherrim, Shellos, Gastrodon, Rotom, Giratina, Shaymin, Arceus, Spiky-eared Pichu, Basculin, Darmanitan, Deerling, Sawsbuck, Meloetta, Genesect, etc.).
   * `tracker/gender_differences.py`: canonical Gen 4+ visual gender differences, single-gender species, and genderless species.
   * `tracker/exclusives.py`, `tracker/unown_data.py`, and `tracker/national_dex.py`: version exclusives, cross-gen transfers, Unown chambers, and National Dex region tabs.

---

## 4. Identity, Security & Authentication (`tracker/security.py` & `tracker/backends.py`)

### 4.1 Hybrid Authentication & Two-Factor Auth (TOTP 2FA)
* **`EmailOrUsernameModelBackend`**: Supports case-insensitive sign-in with either username or email address.
* **TOTP 2FA Flow (RFC 6238)**:
  * Powered by `pyotp` with offline SVG QR generation (`qrcode`), keeping secrets completely local.
  * TOTP secrets are stored encrypted in `UserProfile.totp_secret` with an `enc1:` envelope (keystream derived from `SECRET_KEY` + `HMAC-SHA256` integrity tag).
  * Enabling or regenerating 2FA produces **8 single-use backup codes** (`XXXX-XXXX`) stored as Django password hashes (`make_password`).
  * Login with 2FA enabled uses a session-scoped challenge with a strict **5-minute expiration** (`pending_2fa_expires_at`).

### 4.2 Active Security Hardening
* **Brute-Force Lockouts**: 5 failed attempts trigger a **10-minute lockout** per IP and per account/user across three independent scopes: Login, 2FA verification, and Account Deletion.
* **Username Check Rate-Limiting**: `/api/auth/check-username/` enforces **20 requests/minute per IP**, returning HTTP `429` when exceeded.
* **Open Redirect Prevention**: `_sanitize_next_url()` validates `next` targets with `url_has_allowed_host_and_scheme` and blocks backslashes or external schemes.
* **CSRF-Protected Logout**: `/logout/` strictly requires `POST` (`@require_POST`).
* **Production Hardening (`pokedex/settings.py`)**:
  * Fail-fast startup (`ImproperlyConfigured`) when `DEBUG=False` and `SECRET_KEY` or `ALLOWED_HOSTS` are missing.
  * `HttpOnly` session cookies, `SameSite='Lax'`, `X_FRAME_OPTIONS='DENY'`, `SECURE_CONTENT_TYPE_NOSNIFF=True`, `SECURE_REFERRER_POLICY='same-origin'`, and environment-configurable HTTPS/HSTS headers in production.

---

## 5. Catch Tracking Lifecycle

### 5.1 Dual User Identity & Atomic Session Merging
Visitors can track catches immediately as **anonymous guests** (`session_key`) or as **authenticated trainers** (`user`). Upon login or registration, `merge_session_catches_to_user()` atomically (`transaction.atomic()`) merges normal catches, shiny flags, and Unown forms from the guest session into the user's account.

### 5.2 Canonical Regional / National Unification
For games with both Regional and National Pokédexes, `_get_or_migrate_canonical_catch()` normalizes `UserPokemonCatch` records using the species **`national_number`** as the canonical `entry_number`, unifying progress across modes and migrating legacy IDs (`crystal` and `soulsilver`) transparently.

```mermaid
sequenceDiagram
    autonumber
    actor User as Browser
    participant View as views.toggle_catch
    participant Cat as catalog_service
    participant DB as UserPokemonCatch (PostgreSQL)

    User->>View: POST /api/catch/toggle/ {"entry_id": 25, "game_slug": "red", "is_shiny": false, "target_status": true}
    View->>Cat: get_catalog_entry_by_id(25, game_slug="red", is_national=...)
    Cat-->>View: CatalogEntry (game_slug="red", national_number=25)
    View->>View: Resolve (user | session_key) and verify game is not hidden
    View->>DB: atomic() -> _get_or_migrate_canonical_catch(owner, entry, create=True)
    View->>DB: Update is_caught (or is_shiny) idempotently
    View->>DB: _compute_active_catalog_catch_stats(owner, game_slug, is_national, is_shiny)
    View-->>User: 200 OK JSON {success, entry_id, national_number, is_caught, is_shiny, caught_count, total_count, percent}
```

### 5.3 Shiny Mode & Unown Glyphs
* `is_caught` and `is_shiny` coexist on the same `UserPokemonCatch` record, enabling independent completion percentages for Normal and Shinydex modes.
* `/api/unown-catch/toggle/` updates `unown_forms_caught` (`{"normal": [...], "shiny": [...]}` using lowercase `'a'..'z'`, `'exclamation'`, `'question'`, 26 forms in Gen 2 and 28 in Gen 3+) and keeps `is_caught` / `is_shiny` synchronized automatically.

---

## 6. Performance Optimizations

1. **On-Demand Modal & Stones Fetching**: Grid cards no longer embed per-Pokémon JSON payloads, dramatically shrinking initial HTML. Opening a card queries `/api/catalog/entry/<id>/modal/` with client-side `Map` caching and adjacent-card prefetching; stones/items load from `/api/catalog/<slug>/stones/` with `Cache-Control: public, max-age=86400`.
2. **Reload-Free Mode & Region Switching**: Switching between Regional and National (`?partial=pokedex_mode`) or National regions (`?partial=grid&gen=...`) updates only targeted DOM fragments.
3. **Flicker-Free SSR Cookies**: `pokedex_view` reads `pokedex_sprite_style` (`retro`/`modern`) and `pokedex_shinydex_<slug>` from `request.COOKIES` server-side.
4. **Consolidated Queries & Memory Caches**:
   * `pokedex_view` retrieves normal, shiny, and Unown catches in a single indexed projection (`values(...)`).
   * `game_selector_view` uses in-memory LRU caches (`_get_game_catalog_metadata`, `_get_base_pokemon_search_index`) plus Django cache (`all_games_catalog`) invalidated via `post_save`/`post_delete` signals on `Game`.
   * HTTP response compression via `GZipMiddleware`.
5. **Immediate Interactivity**: `<link rel="modulepreload">` for ES6 modules in `<head>` paired with `pokedex-early-dispatcher` (`_scripts.html`) before the grid ensures instant click handling before `main.js` finishes loading asynchronously.
