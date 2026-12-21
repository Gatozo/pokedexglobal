# 🌐 Endpoints de API y Mapa de Rutas (Español)

## 1. Mapa Completo de Rutas URL

Las rutas principales se definen en `tracker/urls.py` (espacio de nombres `tracker`) y en `pokedex/urls.py`:

| Patrón URL | Función de Vista | Nombre de Ruta | Métodos | Propósito |
| :--- | :--- | :--- | :---: | :--- |
| `/` | `auth_portal_view` | `tracker:home` | `GET`, `POST` | Portal de acceso (login híbrido, registro, verificación 2FA e invitado). |
| `/login/` | `auth_portal_view` | `tracker:login` | `GET`, `POST` | Alias directo del portal de autenticación y paso `?step=2fa`. |
| `/register/` | `register_view` | `tracker:register` | `GET`, `POST` | Acceso directo a la pestaña de registro (`/?tab=register`). |
| `/guest/` | `guest_continue_view` | `tracker:guest_continue` | `GET` | Continúa en modo invitado redirigiendo al destino seguro (`/games/` o `next`). |
| `/logout/` | `logout_view` | `tracker:logout` | **`POST`** | Cierre de sesión protegido por CSRF (`@require_POST`) y redirección a `/`. |
| `/profile/` | `profile_view` | `tracker:profile` | `GET`, `POST` | **Perfil de Entrenador** (`@login_required`): cuenta, 2FA, preferencias y eliminación de cuenta (HTML y AJAX). |
| `/games/` | `game_selector_view` | `tracker:game_selector` | `GET` | **Game Hub**: 38 juegos de la saga principal con progreso dual y buscador global de Pokémon. |
| `/<slug:game_slug>/` | `pokedex_view` | `tracker:pokedex_default` | `GET` | Pokédex regional de la edición indicada (y parciales AJAX). |
| `/<slug:game_slug>/<slug:pokedex_slug>/` | `pokedex_view` | `tracker:pokedex_detail` | `GET` | Sección específica (regional o `national`) del juego indicado. |
| `/api/catch/toggle/` | `toggle_catch` | `tracker:toggle_catch` | **`POST`** | Endpoint AJAX para alternar/fijar captura normal o shiny. |
| `/api/unown-catch/toggle/` | `toggle_unown_catch` | `tracker:toggle_unown_catch` | **`POST`** | Endpoint AJAX para alternar/fijar formas de Unown (normal o shiny). |
| `/api/auth/check-username/` | `check_username` | `tracker:check_username` | `GET` | Valida formato y disponibilidad de usuario en vivo (límite 20 req/min por IP). |
| `/api/catalog/entry/<int:entry_id>/modal/` | `catalog_entry_modal` | `tracker:catalog_entry_modal` | `GET` | Devuelve JSON completo bajo demanda para el modal cómic del Pokémon. |
| `/api/catalog/<slug:game_slug>/stones/` | `catalog_stones_api` | `tracker:catalog_stones_api` | `GET` | Catálogo cacheable (`max-age=86400`) de piedras, fósiles, inciensos y objetos evolutivos del juego. |
| `/admin/tracker/export-fixtures/` | `export_fixtures_admin_view` | `admin:export_fixtures` | **`POST`** | Exportación administrativa de `tracker.Game` y `tracker.Pokedex` a JSON (solo superusuarios). |

---

## 2. Especificación de Vistas Principales

### 2.1 `auth_portal_view` (`/` y `/login/`)
- **Acciones `POST` (`action`):**
  - `login`: autentica por usuario o correo (`HybridLoginForm`) con bloqueo anti fuerza bruta. Si el usuario tiene 2FA activo, inicia la ventana temporal de 5 minutos en sesión y redirige a `/login/?step=2fa`.
  - `verify_2fa`: valida código TOTP de 6 dígitos o código de respaldo de un solo uso (con bloqueo anti fuerza bruta propio), completa el login y fusiona capturas de invitado.
  - `cancel_2fa`: limpia el estado temporal de 2FA en sesión.
  - `register`: crea usuario (`UserRegisterForm`, contraseña de 8–32 caracteres), inicia sesión y fusiona capturas de invitado.

### 2.2 `profile_view` (`/profile/`)
- **Protección:** `@login_required`. Soporta envío tradicional (`POST` + redirect con hash) y **AJAX** (`X-Requested-With: XMLHttpRequest`), devolviendo JSON `{ok, sectionId, sectionHtml, message, messageLevel, header, soundPrefs, themePref, pokedexPrefs}` (o `{ok, redirectUrl, message}` al eliminar la cuenta).
- **Acciones `POST` soportadas (`action`):**
  - `update_username`, `update_email`, `update_password` (mantiene la sesión viva con `update_session_auth_hash`).
  - `start_2fa`, `cancel_2fa_setup`, `confirm_2fa`, `regenerate_backup_codes`, `disable_2fa`.
  - `update_sound_preferences`, `update_theme_preferences`.
  - `update_pokedex_games`, `update_pokedex_filters`, `update_pokedex_captures`.
  - `delete_account` (exige contraseña actual, código 2FA si está activo, confirmación explícita y bloquea superusuarios desde el perfil web).

### 2.3 `game_selector_view` (`/games/`)
- **Método:** `GET`.
- Carga en una sola consulta las capturas del usuario/sesión, respeta las preferencias `hidden_games` y `hide_upcoming_games` del perfil, calcula progreso regional y nacional contra catálogos en caché LRU y construye `pokemon_search_json` para el buscador en vivo por especie y método de obtención.

### 2.4 `pokedex_view` (`/<slug:game_slug>/` y `/<slug:game_slug>/<slug:pokedex_slug>/`)
- **Método:** `GET`.
- Responde `404` si el juego no existe o está desactivado en `hidden_games` del usuario.
- Si `always_start_regional` está activo en preferencias y se entra directamente a la URL nacional sin ser petición parcial/AJAX, redirige a la Pokédex regional.
- Lee las cookies `pokedex_sprite_style` (`retro`/`modern`) y `pokedex_shinydex_<slug>` (`1`) para SSR sin parpadeo.
- **Parámetros de consulta especiales:**
  - `?gen=<slug>`: selecciona región en la Barra de Pokédex Nacional (`kanto`, `johto`, `hoenn`, `sinnoh`, `unova`, `all`, etc.), persistiendo la última región en sesión.
  - `?partial=grid` (o cabecera `X-Requested-With: XMLHttpRequest`): devuelve solo `_pokemon_grid_partial.html` con cabecera `X-Active-Slug`.
  - `?partial=pokedex_mode`: devuelve JSON con `heroHtml`, `modalsHtml`, `gridHtml`, estadísticas normal/shiny/Unown y listas de exclusivos/transferencias para cambiar entre Regional y Nacional sin recargar.
  - `?partial=modal_exclusives` | `modal_transfers` | `modal_unown`: devuelve el HTML parcial del modal correspondiente bajo demanda.
  - `?refresh=1` o `?nocache=1`: fuerza recarga del catálogo compilado desde disco.

---

## 3. Contratos de Endpoints AJAX (`/api/*`)

### 3.1 `toggle_catch` — `POST /api/catch/toggle/`
Requiere `@require_POST` y cabecera `X-CSRFToken`.

#### Payload de Petición:
```json
{
  "entry_id": 25,
  "game_slug": "red",
  "is_national": false,
  "is_shiny": false,
  "target_status": true
}
```
* `entry_id` (int, obligatorio): ID de la entrada en el catálogo compilado.
* `game_slug` (str, opcional pero recomendado): desambigua la resolución del catálogo en `O(1)`.
* `is_national` (bool, opcional): indica el modo activo para el cálculo de porcentaje y desambiguación.
* `is_shiny` (bool, opcional, defecto `false`): alterna estado variocolor en lugar de normal.
* `target_status` (bool, opcional): fija el estado explícitamente para idempotencia; si se omite, invierte el estado actual.

#### Respuesta Exitosa (`200 OK`):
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
* Devuelve `400` si el JSON es inválido y `404` si la entrada no existe o el juego está oculto en preferencias.

---

### 3.2 `toggle_unown_catch` — `POST /api/unown-catch/toggle/`
Requiere `@require_POST` y cabecera `X-CSRFToken`.

#### Payload de Petición:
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
* `entry_id` (int, **obligatorio**): ID de la entrada de Unown en el catálogo del juego.
* `letter` (str, **obligatorio**): se normaliza a minúsculas; valores válidos `'a'`–`'z'`, `'exclamation'`, `'question'`.
* `is_shiny` (bool, opcional, defecto `false`), `target_status` (bool, opcional), `game_slug` (str, opcional), `is_national` (bool, opcional).

#### Respuesta Exitosa (`200 OK`):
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

### 3.3 `check_username` — `GET /api/auth/check-username/?username=<valor>`
Protegido con límite de tasa de **20 peticiones/minuto por IP**.

#### Respuesta (`200 OK`):
```json
{
  "available": true,
  "valid_format": true,
  "message": "¡Nombre de entrenador disponible!"
}
```
* Si el usuario está autenticado y consulta su propio nombre (exacto o con distinta capitalización), incluye `"is_current": true`.
* Ante exceso de peticiones responde **`429 Too Many Requests`** con `{"available": false, "valid_format": false, "message": "..."}`.

---

### 3.4 `catalog_entry_modal` — `GET /api/catalog/entry/<int:entry_id>/modal/`
Devuelve el detalle JSON completo bajo demanda para poblar el Modal Cómic.
- **Parámetros opcionales de consulta:** `?game=<game_slug>&national=<true|false>`.
- **Respuesta (`200 OK`):** objeto con `id`, `number`, `name`, `category`, `primary_type`, `primary_type_es`, `secondary_type`, `secondary_type_es`, sprites frontales/dorsales (retro, moderno, shiny), `pc_icon_url`, `height`, `weight`, `flavor_text`, `obtaining`, `notes`, `evolution_stone`, `is_caught`, `is_shiny_caught`, `cry_url`, `forms` y `gender_info` (Gen 4+).
- Devuelve `404` si la entrada no existe o la edición está oculta para el usuario.

---

### 3.5 `catalog_stones_api` — `GET /api/catalog/<slug:game_slug>/stones/`
Devuelve el diccionario de piedras evolutivas, fósiles, inciensos y objetos de evolución filtrado para la edición solicitada (desde `tracker/data/evolution_stones.json`, cacheado por `mtime`).
- **Cabecera HTTP:** `Cache-Control: public, max-age=86400`.
- Devuelve `404` si el juego no existe o está desactivado en el perfil del usuario.
