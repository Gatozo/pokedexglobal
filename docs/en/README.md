# 📚 Pokédex Global Tracker — Technical Documentation (English)

Welcome to the technical documentation for **Pokédex Global Tracker**. Here you will find up-to-date specifications covering system architecture, data modeling, authentication and 2FA security, in-memory precompiled catalogs (Gen 1–5), UI components, the Trainer Profile, administrative tooling, and automated testing.

---

## 📑 Table of Contents

| Document | Description |
| :--- | :--- |
| **[1. Architecture & Design](architecture.md)** | High-level architecture, Offline-First strategy, in-memory precompiled catalogs (0 ms SQL), on-demand AJAX loading, SSR cookies, security layer (`tracker/security.py`), and concurrency model. |
| **[2. Database Models & Schemas](database-models.md)** | Relational ORM models (`Game`, `Pokedex`, `UserPokemonCatch`, `UserProfile`), per-edition mechanic flags, Regional/National catch unification, and the JSON `CatalogEntry` schema. |
| **[3. Management Commands & Scripts](management-commands.md)** | Operational reference for all 25 Django CLI commands (`manage.py`) for offline multimedia assets (static/animated sprites, icons, items, cries) and the 55 catalog/data scripts in `tracker/scripts/`. |
| **[4. API Endpoints & Routes](api-and-endpoints.md)** | Full 15-route URL map, 2FA authentication portal, Trainer Profile (`/profile/`), Game Hub (`/games/`), AJAX partials, and JSON contracts for all `/api/*` endpoints. |
| **[5. Comic-Book UI & Components](ui-and-components.md)** | Comic visual system, Light/Dark/System theme, mobile bottom navigation with native bottom sheet, 38-game Hub, Trainer Profile, interactive modals, in-game calculators (Munchlax, Feebas, Primo, White Forest), and 22-module ES6 frontend architecture. |
| **[6. Admin Panel & Fixtures](admin-and-fixtures.md)** | Django Admin customizations (`Game`, `Pokedex`, `UserPokemonCatch`, `UserProfile`), sidebar backup accordion, and structural metadata export/restore (`fixtures_util.py`). |
| **[7. Testing & Quality Assurance](testing-guide.md)** | Targeted execution of the **302-test** modular suite, network isolation, `--keepdb` workflow, test hasher optimizations, and coverage breakdown (Gen 1–5, 2FA, security, views, and frontend invariants). |

---

## 🧭 Core Architectural Pillars

1. **Django 6.1.1 + Python 3.12+**: Modern Django architecture, native `psycopg3` driver, GZip compression, and pinned dependencies.
2. **In-Memory Precompiled Catalogs (0 ms SQL)**: **20 complete editions (Gen 1–5)** across 34 JSON files served in memory via `catalog_service.py`, paired with on-demand modal loading and metadata caching.
3. **Lean Relational Persistence & Hardened Security**: PostgreSQL dedicated to catch tracking (`UserPokemonCatch`) and trainer profiles (`UserProfile`), featuring encrypted offline TOTP 2FA, brute-force lockouts, and atomic guest-session catch merging.
4. **Canonical Fidelity & Cross-Device UX**: Official Spanish toponymy (WikiDex), historical typings, alternate forms, Gen 4+ gender differences, Pokémon HOME renders, dark mode, and mobile-first navigation.
