# 🌐 API Endpoints & Route Map (English)

## 1. Complete URL Route Map

Application routes are registered in `tracker/urls.py` (`tracker` namespace) and `pokedex/urls.py`:

| URL Pattern | View Function | Route Name | Methods | Purpose |
| :--- | :--- | :--- | :---: | :--- |
| `/` | `auth_portal_view` | `tracker:home` | `GET`, `POST` | Auth portal (hybrid login, registration, 2FA verification, guest access). |
| `/login/` | `auth_portal_view` | `tracker:login` | `GET`, `POST` | Direct alias to the auth portal and `?step=2fa` challenge. |
| `/register/` | `register_view` | `tracker:register` | `GET`, `POST` | Direct entry to the registration tab (`/?tab=register`). |
| `/guest/` | `guest_continue_view` | `tracker:guest_continue` | `GET` | Continues in guest mode and redirects to a validated target (`/games/` or `next`). |
| `/logout/` | `logout_view` | `tracker:logout` | **`POST`** | CSRF-protected logout (`@require_POST`) redirecting to `/`. |
| `/profile/` | `profile_view` | `tracker:profile` | `GET`, `POST` | **Trainer Profile** (`@login_required`): account, 2FA, preferences, and account deletion (HTML & AJAX). |
| `/games/` | `game_selector_view` | `tracker:game_selector` | `GET` | **Game Hub**: 38 main-series titles with dual progress meters and live Pokémon search. |
| `/<slug:game_slug>/` | `pokedex_view` | `tracker:pokedex_default` | `GET` | Regional Pokédex for the given edition (and AJAX partials). |
| `/<slug:game_slug>/<slug:pokedex_slug>/` | `pokedex_view` | `tracker:pokedex_detail` | `GET` | Specific Pokédex section (regional or `national`). |
| `/api/catch/toggle/` | `toggle_catch` | `tracker:toggle_catch` | **`POST`** | AJAX endpoint to toggle or set normal/shiny catch state. |
| `/api/unown-catch/toggle/` | `toggle_unown_catch` | `tracker:toggle_unown_catch` | **`POST`** | AJAX endpoint to toggle or set Unown form catches (normal/shiny). |
| `/api/auth/check-username/` | `check_username` | `tracker:check_username` | `GET` | Live username format and availability check (rate-limited to 20 req/min per IP). |
| `/api/catalog/entry/<int:entry_id>/modal/` | `catalog_entry_modal` | `tracker:catalog_entry_modal` | `GET` | On-demand JSON payload for the comic detail modal. |
| `/api/catalog/<slug:game_slug>/stones/` | `catalog_stones_api` | `tracker:catalog_stones_api` | `GET` | Cacheable (`max-age=86400`) catalog of evolution stones, fossils, incenses, and items. |
| `/admin/tracker/export-fixtures/` | `export_fixtures_admin_view` | `admin:export_fixtures` | **`POST`** | Admin export of `tracker.Game` and `tracker.Pokedex` to JSON (superusers only). |

---

## 2. Main View Specifications

### 2.1 `auth_portal_view` (`/` and `/login/`)
- **`POST` Actions (`action`):**
  - `login`: authenticates via username or email (`HybridLoginForm`) with brute-force lockout protection. If 2FA is active, initializes a 5-minute session challenge and redirects to `/login/?step=2fa`.
  - `verify_2fa`: validates a 6-digit TOTP code or single-use backup code (with dedicated lockout tracking), completes login, and merges guest catches.
  - `cancel_2fa`: clears pending 2FA session keys.
  - `register`: creates an account (`UserRegisterForm`, 8–32 character password), signs in, and merges guest catches.

### 2.2 `profile_view` (`/profile/`)
- **Access:** `@login_required`. Supports standard form `POST` redirects and **AJAX** (`X-Requested-With: XMLHttpRequest`), returning JSON `{ok, sectionId, sectionHtml, message, messageLevel, header, soundPrefs, themePref, pokedexPrefs}` (or `{ok, redirectUrl, message}` on account deletion).
- **Supported `POST` Actions (`action`):**
  - `update_username`, `update_email`, `update_password` (preserves active session via `update_session_auth_hash`).
  - `start_2fa`, `cancel_2fa_setup`, `confirm_2fa`, `regenerate_backup_codes`, `disable_2fa`.
  - `update_sound_preferences`, `update_theme_preferences`.
  - `update_pokedex_games`, `update_pokedex_filters`, `update_pokedex_captures`.
  - `delete_account` (requires current password, conditional 2FA code, explicit confirmation, and blocks web deletion for superusers).

### 2.3 `game_selector_view` (`/games/`)
- **Method:** `GET`.
- Loads all user/session catches in a single query, applies profile preferences (`hidden_games`, `hide_upcoming_games`), computes regional/national completion against LRU-cached catalog metadata, and emits `pokemon_search_json` for live species search with native obtaining badges.

### 2.4 `pokedex_view` (`/<slug:game_slug>/` and `/<slug:game_slug>/<slug:pokedex_slug>/`)
- **Method:** `GET`.
- Returns `404` if the game does not exist or is hidden in the user's `hidden_games` preference.
- Redirects full page requests for a National Dex back to Regional when `always_start_regional` is enabled.
- Reads `pokedex_sprite_style` (`retro`/`modern`) and `pokedex_shinydex_<slug>` (`1`) cookies server-side to eliminate flicker.
- **Query Parameters:**
  - `?gen=<slug>`: selects the active National Dex region tab (`kanto`, `johto`, `hoenn`, `sinnoh`, `unova`, `all`, etc.), stored in session.
  - `?partial=grid` (or `X-Requested-With: XMLHttpRequest`): renders `_pokemon_grid_partial.html` with header `X-Active-Slug`.
  - `?partial=pokedex_mode`: returns JSON with `heroHtml`, `modalsHtml`, `gridHtml`, normal/shiny/Unown stats, and exclusives/transfers lists for reload-free Regional ↔ National switching.
  - `?partial=modal_exclusives` | `modal_transfers` | `modal_unown`: returns the requested modal HTML fragment on demand.
  - `?refresh=1` or `?nocache=1`: forces disk reload of the compiled catalog.

---

## 3. AJAX API Contracts (`/api/*`)

### 3.1 `toggle_catch` — `POST /api/catch/toggle/`
Protected by `@require_POST` and `X-CSRFToken`.

#### Request Payload:
```json
{
  "entry_id": 25,
  "game_slug": "red",
  "is_national": false,
  "is_shiny": false,
  "target_status": true
}
```
* `entry_id` (int, required): Entry ID in the compiled catalog.
* `game_slug` (str, optional, recommended): Disambiguates `O(1)` catalog lookup.
* `is_national` (bool, optional): Identifies active mode for stats calculation and lookup.
* `is_shiny` (bool, optional, default `false`): Targets shiny status instead of regular catch status.
* `target_status` (bool, optional): Explicitly sets catch state for idempotent operations; toggles current value when omitted.

#### Successful Response (`200 OK`):
```json
{
  "success": true,
  "entry_id": 25,
  "national_number": 25,
  "is_caught": true,
  "is_shiny": false,
  "caught_count": 12,
  "total_count": 151,
  "percent": 7.9
}
```
* Returns `400` on invalid JSON and `404` if the entry does not exist or the game is hidden in user preferences.

---

### 3.2 `toggle_unown_catch` — `POST /api/unown-catch/toggle/`
Protected by `@require_POST` and `X-CSRFToken`.

#### Request Payload:
```json
{
  "entry_id": 850,
  "letter": "a",
  "is_shiny": false,
  "target_status": true,
  "game_slug": "crystal",
  "is_national": false
}
```
* `entry_id` (int, **required**): Unown catalog entry ID for the active game.
* `letter` (str, **required**): Normalized to lowercase; valid values are `'a'`–`'z'`, `'exclamation'`, `'question'`.
* `is_shiny` (bool, optional, default `false`), `target_status` (bool, optional), `game_slug` (str, optional), `is_national` (bool, optional).

#### Successful Response (`200 OK`):
```json
{
  "success": true,
  "entry_id": 850,
  "letter": "a",
  "is_shiny": false,
  "is_caught": true,
  "unown_normal_count": 2,
  "unown_normal_percent": 7.7,
  "unown_shiny_count": 0,
  "unown_shiny_percent": 0.0,
  "unown_total_forms": 26,
  "entry_is_caught": true,
  "entry_is_shiny": false,
  "global_normal_caught": 12,
  "global_normal_percent": 4.8,
  "global_shiny_caught": 0,
  "global_shiny_percent": 0.0
}
```

---

### 3.3 `check_username` — `GET /api/auth/check-username/?username=<value>`
Rate-limited to **20 requests/minute per IP**.

#### Response (`200 OK`):
```json
{
  "available": true,
  "valid_format": true,
  "message": "¡Nombre de entrenador disponible!"
}
```
* Includes `"is_current": true` when an authenticated user checks their own username (exact match or case change).
* Returns **`429 Too Many Requests`** with `{"available": false, "valid_format": false, "message": "..."}` when rate-limited.

---

### 3.4 `catalog_entry_modal` — `GET /api/catalog/entry/<int:entry_id>/modal/`
Returns on-demand JSON detail to populate the Comic Modal.
- **Optional Query Params:** `?game=<game_slug>&national=<true|false>`.
- **Response (`200 OK`):** JSON payload with `id`, `number`, `name`, `category`, `primary_type`, `primary_type_es`, `secondary_type`, `secondary_type_es`, front/back sprites (retro, modern, shiny), `pc_icon_url`, `height`, `weight`, `flavor_text`, `obtaining`, `notes`, `evolution_stone`, `is_caught`, `is_shiny_caught`, `cry_url`, `forms`, and `gender_info` (Gen 4+).
- Returns `404` if not found or if the game is hidden for the current user.

---

### 3.5 `catalog_stones_api` — `GET /api/catalog/<slug:game_slug>/stones/`
Returns the evolution stones, fossils, incenses, and evolution items dictionary filtered for the requested edition (sourced from `tracker/data/evolution_stones.json`, cached by file `mtime`).
- **Response Header:** `Cache-Control: public, max-age=86400`.
- Returns `404` if the edition does not exist or is hidden in the user's profile.
