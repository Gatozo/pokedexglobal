# 🏛️ Arquitectura y Diseño del Sistema (Español)

## 1. Visión General del Sistema

**Pokédex Global Tracker** es una plataforma web Django orientada al seguimiento multigeneracional de capturas Pokémon y la preservación del canon histórico. Actualmente cubre **20 ediciones completas de 1.ª a 5.ª Generación** (34 catálogos JSON compilados) dentro de un Game Hub catalogado con los **38 títulos de la saga principal** (Gen 1–9).

La arquitectura desacopla de forma estricta los **datos canónicos inmutables** del **estado dinámico y de seguridad del usuario**:
1. **Catálogos Inmutables en Memoria (0 ms SQL)**: Especies, numeraciones regionales y nacionales, tipos históricos, formas alternas, dimorfismo sexual, textos de Pokédex y encuentros en español se sirven desde archivos JSON estáticos gestionados en memoria por `tracker.catalog_service`.
2. **Persistencia Relacional Ligera**: PostgreSQL almacena únicamente las entidades de juego (`Game`, `Pokedex`), el progreso transaccional de capturas (`UserPokemonCatch`) y la configuración de cuenta, seguridad 2FA y preferencias (`UserProfile`).
3. **Frontend Modular con Carga Bajo Demanda y SSR sin Parpadeo**: La interfaz combina plantillas Django con 22 módulos ES6, una capa temprana de despacho (`pokedex-early-dispatcher`), carga diferida por AJAX de modales/regiones y cookies SSR para preservar el estilo de sprites y el modo Shinydex sin FOUC.

---

## 2. Diagrama de Arquitectura del Sistema

```mermaid
graph TB
    subgraph Cliente ["Capa Cliente (Navegador — Desktop y Móvil)"]
        DOM["DOM Estilo Cómic + Tema Claro/Oscuro"]
        Early["Capa Temprana (pokedex-early-dispatcher)"]
        Modules["22 Módulos ES6 (main.js, modal_comic.js, game_config.js...)"]
        AudioEngine["Motor de Audio HTML5 (Gritos 8-bit / Modernos)"]
        MobileNav["Navegación Móvil Inferior + Popover Bottom Sheet"]
    end

    subgraph Django ["Servidor Django 6.1 (Backend)"]
        subgraph Middleware
            GZipMid["GZipMiddleware"]
            SecMid["Security + CSRF + Session + Auth Middleware"]
        end

        subgraph Controladores ["Vistas y Endpoints"]
            AuthView["auth_portal_view / register / guest / logout (POST)"]
            ProfileView["profile_view (/profile/ — HTML y AJAX)"]
            HubView["game_selector_view (/games/)"]
            DexView["pokedex_view (HTML y parciales AJAX)"]
            ApiEndpoints["API AJAX (catch, unown, modal, stones, check_username)"]
            AdminSite["Django Admin + Respaldo Lateral"]
        end

        subgraph Servicios ["Servicios de Dominio"]
            CatService["catalog_service.py + pokemon_forms.py + gender_differences.py"]
            ExclNav["exclusives.py + national_dex.py + unown_data.py"]
            SecuritySvc["security.py (TOTP 2FA, Lockouts, Rate Limit) + backends.py"]
            FixtureUtil["fixtures_util.py (Exportador JSON)"]
        end
    end

    subgraph Almacenamiento ["Almacenamiento y Persistencia"]
        subgraph PostgreSQL ["Base de Datos PostgreSQL"]
            T_Game[("tracker_game")]
            T_Dex[("tracker_pokedex")]
            T_Catch[("tracker_userpokemoncatch")]
            T_Profile[("tracker_userprofile")]
        end

        subgraph Disco ["Almacenamiento Local Offline-First"]
            CatalogsJSON["tracker/data/catalogs/*.json (34 catálogos)"]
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

## 3. Arquitectura de Catálogos Precompilados en Memoria (0 ms SQL)

> [!NOTE]
> **Decisión de Diseño:** En versiones iniciales, las especies y entradas residían en tablas ORM (`Pokemon`, `PokedexEntry`, `Move`), generando miles de filas estáticas, consultas `N+1` y migraciones frecuentes. Esas tablas fueron retiradas en la migración `0009` en favor de catálogos JSON compilados.

1. **Catálogos Compilados por Edición (`tracker/data/catalogs/`)**:
   * **Gen 1 y Gen 2 (6 archivos):** `<slug>.json` (`red`, `blue`, `yellow`, `gold`, `silver`, `crystal`). En modo Nacional se reordenan en memoria por número nacional.
   * **Gen 3, Gen 4 y Gen 5 (28 archivos):** `<slug>.json` (Regional) + `<slug>_national.json` (Nacional) para `ruby`, `sapphire`, `emerald`, `firered`, `leafgreen`, `diamond`, `pearl`, `platinum`, `heartgold`, `soulsilver`, `black`, `white`, `black-2` y `white-2`.
2. **Índices en Memoria `O(1)` (`tracker/catalog_service.py`)**:
   * Mantiene diccionarios globales (`_CATALOG_CACHE`, `_ENTRY_BY_ID_CACHE`, `_ENTRY_BY_GAME_ID_CACHE`, `_ENTRY_BY_GAME_MODE_ID_CACHE`, `_POKEMON_BY_NATIONAL_CACHE`, `_ENTRY_ID_TO_NATIONAL_CACHE`, `_NATIONAL_TO_ENTRY_IDS_CACHE`, `_GAME_EVO_SETS`).
   * En desarrollo (`DEBUG=True`), verifica el `mtime` del archivo JSON para recarga automática en caliente; en producción (`DEBUG=False`), sirve directamente desde memoria sin llamadas `stat()` a disco.
3. **Enriquecimiento de Dominio en Memoria**:
   * `tracker/pokemon_forms.py`: formas alternas canónicas por edición (Castform, Deoxys, Burmy, Wormadam, Cherrim, Shellos, Gastrodon, Rotom, Giratina, Shaymin, Arceus, Pichu Picoreja, Basculin, Darmanitan, Deerling, Sawsbuck, Meloetta, Genesect, etc.).
   * `tracker/gender_differences.py`: registro canónico de dimorfismo sexual visual de Gen 4+, especies de género único y sin género.
   * `tracker/exclusives.py`, `tracker/unown_data.py` y `tracker/national_dex.py`: exclusivos de versión contraparte, transferencias intergeneracionales, cámaras de Unown y partición regional de la Pokédex Nacional.

---

## 4. Identidad, Seguridad y Autenticación (`tracker/security.py` y `tracker/backends.py`)

### 4.1 Autenticación Híbrida y Doble Factor (2FA TOTP)
* **`EmailOrUsernameModelBackend`**: Permite iniciar sesión indistintamente con nombre de usuario o correo electrónico (búsqueda *case-insensitive*).
* **Flujo 2FA TOTP (RFC 6238)**:
  * Implementado con `pyotp` y generación offline de códigos QR en SVG (`qrcode`), sin enviar secretos a servicios externos.
  * El secreto TOTP se almacena cifrado en `UserProfile.totp_secret` con prefijo `enc1:` (flujo derivado de `SECRET_KEY` + autenticación de integridad `HMAC-SHA256`).
  * Al activar o regenerar 2FA se generan **8 códigos de respaldo** de un solo uso (`XXXX-XXXX`) almacenados como hashes de Django (`make_password`).
  * Durante el login con 2FA activo, el usuario pasa por un paso temporal en sesión con caducidad estricta de **5 minutos** (`pending_2fa_expires_at`).

### 4.2 Endurecimiento y Protecciones Activas
* **Bloqueo Anti Fuerza Bruta**: 5 intentos fallidos activan un bloqueo de **10 minutos** por dirección IP y por cuenta/usuario en tres ámbitos independientes: Login, verificación 2FA y Eliminación de cuenta.
* **Rate-Limiting de Disponibilidad**: `/api/auth/check-username/` limita a **20 peticiones/minuto por IP** devolviendo HTTP `429`.
* **Protección contra Open Redirect**: `_sanitize_next_url()` valida `next` con `url_has_allowed_host_and_scheme` y rechaza barras invertidas o esquemas externos.
* **Cierre de Sesión Seguro**: `/logout/` exige estrictamente método `POST` con token CSRF (`@require_POST`).
* **Políticas de Producción (`pokedex/settings.py`)**:
  * Arranque *fail-fast* (`ImproperlyConfigured`) si `DEBUG=False` y faltan `SECRET_KEY` o `ALLOWED_HOSTS`.
  * Cookies `HttpOnly` en sesión, `SameSite='Lax'`, `X_FRAME_OPTIONS='DENY'`, `SECURE_CONTENT_TYPE_NOSNIFF=True`, `SECURE_REFERRER_POLICY='same-origin'`, y cabeceras HTTPS/HSTS configurables por variables de entorno en producción.

---

## 5. Ciclo de Vida del Seguimiento de Capturas

### 5.1 Identidad Dual y Fusión de Sesiones
El usuario puede capturar como **invitado anónimo** (identificado por `session_key`) o como **entrenador autenticado** (`user`). Al iniciar sesión o registrarse, `merge_session_catches_to_user()` transfiere y fusiona de forma atómica (`transaction.atomic()`) todas las capturas normales, shinies y formas de Unown de la sesión previa a la cuenta del usuario.

### 5.2 Unificación Canónica Regional / Nacional
En ediciones con Pokédex Regional y Nacional, `_get_or_migrate_canonical_catch()` normaliza los registros de `UserPokemonCatch` usando el **`national_number`** de la especie como clave lógica en `entry_number`, unificando el estado de captura entre ambos modos y migrando de forma transparente posibles IDs legados (`crystal` y `soulsilver`).

```mermaid
sequenceDiagram
    autonumber
    actor Usuario as Navegador
    participant Vista as views.toggle_catch
    participant Cat as catalog_service
    participant BD as UserPokemonCatch (PostgreSQL)

    Usuario->>Vista: POST /api/catch/toggle/ {"entry_id": 25, "game_slug": "red", "is_shiny": false, "target_status": true}
    Vista->>Cat: get_catalog_entry_by_id(25, game_slug="red", is_national=...)
    Cat-->>Vista: CatalogEntry (game_slug="red", national_number=25)
    Vista->>Vista: Resolver (user | session_key) y verificar juego no oculto
    Vista->>BD: atomic() -> _get_or_migrate_canonical_catch(owner, entry, create=True)
    Vista->>BD: Actualizar is_caught (o is_shiny) de forma idempotente
    Vista->>BD: _compute_active_catalog_catch_stats(owner, game_slug, is_national, is_shiny)
    Vista-->>Usuario: 200 OK JSON {success, entry_id, national_number, is_caught, is_shiny, caught_count, total_count, percent}
```

### 5.3 Modalidad Shiny y Glifos Unown
* `is_caught` e `is_shiny` coexisten en la misma fila `UserPokemonCatch`, permitiendo alternar entre Pokédex normal y Shinydex con porcentajes independientes.
* `/api/unown-catch/toggle/` gestiona `unown_forms_caught` (`{"normal": [...], "shiny": [...]}` con letras en minúsculas `'a'..'z'`, `'exclamation'`, `'question'`, 26 formas en Gen 2 y 28 en Gen 3+) y sincroniza automáticamente `is_caught` / `is_shiny` cuando existe al menos una forma registrada.

---

## 6. Optimizaciones de Rendimiento

1. **Carga Bajo Demanda de Modales (On-Demand Fetch)**: Las tarjetas del grid ya no incrustan bloques JSON por Pokémon, reduciendo drásticamente el HTML inicial. Al abrir una tarjeta se consulta `/api/catalog/entry/<id>/modal/` con caché en `Map` y precarga de especies adyacentes. El catálogo de piedras y objetos evolutivos se sirve desde `/api/catalog/<slug>/stones/` con cabecera `Cache-Control: public, max-age=86400`.
2. **Cambio de Modo y Región por AJAX**: Alternar entre Regional y Nacional (`?partial=pokedex_mode`) o entre regiones de la Pokédex Nacional (`?partial=grid&gen=...`) reemplaza únicamente los fragmentos necesarios sin recargar el documento completo.
3. **Cookies SSR sin FOUC**: `pokedex_view` lee `pokedex_sprite_style` (`retro`/`modern`) y `pokedex_shinydex_<slug>` desde `request.COOKIES` para renderizar el estado correcto desde el servidor.
4. **Consultas Consolidadas y Caché en Memoria**:
   * `pokedex_view` consolida capturas normales, shinies y Unown en una sola consulta indexada (`values(...)`).
   * `game_selector_view` usa cachés LRU en memoria (`_get_game_catalog_metadata` y `_get_base_pokemon_search_index`) y caché Django (`all_games_catalog`) invalidada por señales `post_save`/`post_delete` en `Game`.
   * Compresión HTTP habilitada mediante `GZipMiddleware`.
5. **Interactividad Inmediata**: `<link rel="modulepreload">` para los módulos ES6 en `<head>` y capa `pokedex-early-dispatcher` previa al grid en `_scripts.html` para responder a clics antes de terminar la carga asíncrona de `main.js`.
