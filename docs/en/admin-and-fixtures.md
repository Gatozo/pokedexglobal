# 🛡️ Admin Panel & Metadata Fixtures (English)

## 1. Django Admin Architecture

The administration portal at `/admin/` provides supervision of registered games and Pokédex sections, live user catch records, and trainer profile security flags.

### 1.1 Registered ModelAdmins in `tracker/admin.py`
* **`GameAdmin` (`Game`):**
  * List display: `name`, `slug`, `generation`, `created_at`.
  * Automatic `slug` pre-population from `name`, generation filter, and title search.
* **`PokedexAdmin` (`Pokedex`):**
  * List display: `name`, `game`, `slug`, `is_national`, `pokeapi_name`.
  * Filters by `game` and `is_national`; search by `name` and `game__name`.
* **`UserPokemonCatchAdmin` (`UserPokemonCatch`):**
  * List display: `id`, `user`, `session_key`, `game_slug`, `entry_number`, `entry_id`, `is_caught`, `is_shiny`, `caught_at`.
  * Filters by `is_caught`, `is_shiny`, and `game_slug`; search by username, session key, game slug, and entry number.
* **`UserProfileAdmin` (`UserProfile`):**
  * List display: `id`, `user`, `two_factor_enabled`, `email_verified`, `updated_at`.
  * Filters by `two_factor_enabled` and `email_verified`; search by `user__username` and `user__email`.
  * Read-only fields: `created_at`, `updated_at`.
  * **Security:** explicitly excludes `totp_secret` and `backup_codes` from admin forms so 2FA secrets are never exposed in the UI.

---

## 2. Structural Metadata Fixtures (`tracker/fixtures_util.py`)

`tracker/fixtures_util.py` automates exporting structural game and Pokédex definitions for Git version control.

> [!IMPORTANT]
> **Backup Scope:** `export_tracker_fixtures()` exports strictly `tracker.Game` and `tracker.Pokedex`.  
> It excludes user catches (`UserPokemonCatch`), trainer profiles/secrets (`UserProfile`), and species catalogs (managed as static JSON files under `tracker/data/catalogs/`).

### 2.1 Admin Sidebar Backup Accordion
`tracker/admin.py` wraps `admin.site.get_urls` and `admin.site.each_context` to inject `fixture_info` and render a collapsible **"Respaldo de Datos"** accordion in the navigation sidebar (`templates/admin/nav_sidebar.html`), visible only to superusers:
* **Endpoint:** `/admin/tracker/export-fixtures/` (CSRF-protected `POST`, restricted to `request.user.is_superuser`).
* **Target File:** `tracker/fixtures/pokedex_entries.json` (UTF-8, 2-space indentation).
* **Status Indicators:** file existence (`Respaldo listo` / `Sin archivo previo`), filename, exported record count, human-readable file size, and last modified timestamp.

### 2.2 Data Migrations & CLI Restoration
Recent editions (`soulsilver`, `black`, `white`, `black-2`, `white-2`) also include dedicated data migrations (`0011`–`0015`) executed automatically by `python manage.py migrate`.

To back up or restore the full set of structural game and Pokédex metadata:
```bash
# Export from an up-to-date database (or click "Actualizar Fixture" in /admin/)
python manage.py dumpdata tracker.Game tracker.Pokedex --indent 2 -o tracker/fixtures/pokedex_entries.json

# Restore into a clean database after running migrate
python manage.py loaddata tracker/fixtures/pokedex_entries.json
```

> [!WARNING]
> Before running `loaddata` on a fresh instance, make sure `tracker/fixtures/pokedex_entries.json` has been freshly exported from an up-to-date database via the admin **"Actualizar Fixture"** button (or the `dumpdata` command above) so it contains only current models (`tracker.Game` and `tracker.Pokedex`) and all active editions.
