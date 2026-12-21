# 🧪 Guía de Pruebas y Aseguramiento de Calidad (Español)

## 1. Filosofía de Pruebas y Cobertura

La suite automatizada de **Pokédex Global Tracker** cuenta actualmente con **302 pruebas unitarias y de integración** organizadas modularmente en `tracker/tests/`:

* **Aislamiento Total de Red (Offline-First):** Todas las pruebas operan contra catálogos compilados locales y la base de datos de pruebas sin emitir peticiones externas a PokeAPI ni WikiDex.
* **Velocidad Optimizada (`MD5PasswordHasher` + `--keepdb`):** En `pokedex/settings.py`, cuando `'test' in sys.argv`, se activa automáticamente `MD5PasswordHasher` para acelerar drásticamente las pruebas de autenticación, combinado con `--keepdb` para reutilizar el esquema de pruebas.
* **Integridad Canónica (Gen 1 a Gen 5):** Valida catálogos regionales y nacionales, tipos históricos, formas alternas, dimorfismo sexual Gen 4+, crianza (`is_hatchable`), exclusivos, transferencias y rutas de assets.
* **Seguridad, Perfil y Contratos API:** Comprueba login híbrido, 2FA TOTP y códigos de respaldo, bloqueos anti fuerza bruta, rate-limiting (`429`), protección *open redirect*, logout `POST`, preferencias de perfil, modales bajo demanda e invariantes de interactividad temprana del frontend.

---

## 2. Ejecución Focalizada con `--keepdb`

Se recomienda ejecutar únicamente el submódulo afectado por los cambios realizados, usando siempre `--keepdb`:

* **Autenticación, Sesiones, Perfil y 2FA (48 pruebas):**
  ```bash
  python manage.py test tracker.tests.test_auth --keepdb
  ```
* **Vistas, API AJAX, Game Hub e Interactividad (59 pruebas):**
  ```bash
  python manage.py test tracker.tests.test_views --keepdb
  ```
* **Catálogos Compilados, Formas, Género y Canon Gen 1–5 (150 pruebas):**
  ```bash
  python manage.py test tracker.tests.test_catalogs --keepdb
  ```
* **Fixtures, Mecánicas de Gen 2 y Unown (45 pruebas):**
  ```bash
  python manage.py test tracker.tests.test_fixtures --keepdb
  ```

### Ejecución de una Clase o Prueba Específica
```bash
# Invariantes de interactividad inmediata del frontend
python manage.py test tracker.tests.test_views.FrontendInteractivityInvariantsTests --keepdb

# Perfil de entrenador y doble factor 2FA
python manage.py test tracker.tests.test_auth.ProfileAndTwoFactorTests --keepdb

# Prueba individual
python manage.py test tracker.tests.test_views.PokedexTrackerTests.test_toggle_catch_anonymous_user --keepdb
```

### Ejecución de la Suite Completa (302 pruebas)
Reservada para cambios transversales (infraestructura, `settings.py`, migraciones globales o validaciones finales):
```bash
python manage.py test --keepdb
```

---

## 3. Desglose de Módulos y Clases de Prueba

| Módulo | Archivo | Tests | Clases Principales y Áreas Evaluadas |
| :--- | :--- | :---: | :--- |
| **Autenticación y Perfil** | `tracker/tests/test_auth.py` | **48** | `AuthenticationBackendTests`, `AuthenticationFormsTests`, `ViewsAndFlowTests`, `ProfileAndTwoFactorTests`: login híbrido, registro, invitados, fusión de capturas, bloqueos por fuerza bruta, rate-limit `check_username`, protección *open redirect*, logout `POST`, 2FA TOTP/QR/códigos de respaldo, preferencias de sonido/tema/Pokédex y eliminación de cuenta. |
| **Vistas, API e Interfaz** | `tracker/tests/test_views.py` | **59** | `PokedexTrackerTests`, `FrontendInteractivityInvariantsTests`, `NationalGenerationBarTests`, `GameSelectorHubTests`, `GameSelectorClassificationTests`: endpoints AJAX (`toggle_catch`, `toggle_unown_catch`, `catalog_entry_modal`, `catalog_stones_api`), cookies SSR de sprites/Shinydex, cambio de modo Regional/Nacional, Barra Nacional, Game Hub de 38 juegos y clasificación de métodos nativos. |
| **Catálogos y Canon** | `tracker/tests/test_catalogs.py` | **150** | `CompiledCatalogsAndServiceTests`, suites dedicadas de Gen 3 (`Ruby`–`LeafGreen`), Gen 4 (`Diamond`–`SoulSilver`) y Gen 5 (`Black`–`White 2`), `GenderDifferencesAndModalDataTests`, `JohtoSafariZoneTests`, `HeartGoldAdvancedFiltersTests`, `GlobalFormContractInvariantsTests`: integridad de los 34 catálogos, formas alternas, dimorfismo, filtros avanzados y contratos globales. |
| **Fixtures y Mecánicas** | `tracker/tests/test_fixtures.py` | **45** | `FixtureExportTests`, `Gen2MechanicsAndExclusivesTests`: exportación de respaldos (`export_tracker_fixtures`), acceso administrativo restringido, 26 glifos de Unown, piedras evolutivas, exclusivos y crianza de Gen 2. |
