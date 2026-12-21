# 🧪 Testing Guide & Quality Assurance (English)

## 1. Testing Philosophy & Coverage

The automated test suite of **Pokédex Global Tracker** contains **302 unit and integration tests** organized across four modules in `tracker/tests/`:

* **Offline-First Network Isolation:** Every test runs against local compiled catalogs and the local test database with zero outbound HTTP calls to PokeAPI or WikiDex.
* **Optimized Speed (`MD5PasswordHasher` + `--keepdb`):** In `pokedex/settings.py`, whenever `'test' in sys.argv`, Django automatically switches to `MD5PasswordHasher` to dramatically accelerate auth tests, combined with `--keepdb` to reuse the test database schema.
* **Canonical Integrity (Gen 1–5):** Validates regional and national catalogs, historical typings, alternate forms, Gen 4+ gender differences, breeding rules (`is_hatchable`), version exclusives, transfers, and media asset paths.
* **Security, Profile & API Contracts:** Verifies hybrid login, TOTP 2FA and backup codes, brute-force lockouts, username rate-limiting (`429`), open-redirect protection, `POST`-only logout, profile preferences, on-demand modal APIs, and early frontend interactivity invariants.

---

## 2. Targeted Execution with `--keepdb`

Run only the module affected by your changes, always passing `--keepdb`:

* **Authentication, Sessions, Profile & 2FA (48 tests):**
  ```bash
  python manage.py test tracker.tests.test_auth --keepdb
  ```
* **Views, AJAX API, Game Hub & Interactivity (59 tests):**
  ```bash
  python manage.py test tracker.tests.test_views --keepdb
  ```
* **Compiled Catalogs, Forms, Gender & Gen 1–5 Canon (150 tests):**
  ```bash
  python manage.py test tracker.tests.test_catalogs --keepdb
  ```
* **Fixtures, Gen 2 Mechanics & Unown (45 tests):**
  ```bash
  python manage.py test tracker.tests.test_fixtures --keepdb
  ```

### Running a Specific Test Class or Method
```bash
# Frontend early interactivity invariants
python manage.py test tracker.tests.test_views.FrontendInteractivityInvariantsTests --keepdb

# Trainer profile & TOTP 2FA suite
python manage.py test tracker.tests.test_auth.ProfileAndTwoFactorTests --keepdb

# Single test method
python manage.py test tracker.tests.test_views.PokedexTrackerTests.test_toggle_catch_anonymous_user --keepdb
```

### Running the Full Test Suite (302 tests)
Reserved for cross-cutting changes (`settings.py`, global migrations, shared refactors, or final verification):
```bash
python manage.py test --keepdb
```

---

## 3. Test Suite Breakdown

| Module | File | Tests | Key Test Classes & Coverage Areas |
| :--- | :--- | :---: | :--- |
| **Authentication & Profile** | `tracker/tests/test_auth.py` | **48** | `AuthenticationBackendTests`, `AuthenticationFormsTests`, `ViewsAndFlowTests`, `ProfileAndTwoFactorTests`: hybrid login, registration, guests, atomic catch merge, brute-force lockouts, `check_username` rate limit, open-redirect blocking, `POST` logout, TOTP 2FA/QR/backup codes, sound/theme/Pokédex preferences, and account deletion. |
| **Views, API & UI** | `tracker/tests/test_views.py` | **59** | `PokedexTrackerTests`, `FrontendInteractivityInvariantsTests`, `NationalGenerationBarTests`, `GameSelectorHubTests`, `GameSelectorClassificationTests`: AJAX APIs (`toggle_catch`, `toggle_unown_catch`, `catalog_entry_modal`, `catalog_stones_api`), SSR sprite/Shinydex cookies, Regional/National switching, National region bar, 38-game Hub, and native obtaining classification. |
| **Catalogs & Canon** | `tracker/tests/test_catalogs.py` | **150** | `CompiledCatalogsAndServiceTests`, dedicated Gen 3 (`Ruby`–`LeafGreen`), Gen 4 (`Diamond`–`SoulSilver`), and Gen 5 (`Black`–`White 2`) suites, `GenderDifferencesAndModalDataTests`, `JohtoSafariZoneTests`, `HeartGoldAdvancedFiltersTests`, `GlobalFormContractInvariantsTests`: integrity of all 34 catalogs, alternate forms, gender differences, advanced filters, and global contracts. |
| **Fixtures & Mechanics** | `tracker/tests/test_fixtures.py` | **45** | `FixtureExportTests`, `Gen2MechanicsAndExclusivesTests`: structural fixture export (`export_tracker_fixtures`), superuser access restrictions, 26 Unown glyphs, evolution stones, exclusives, and Gen 2 breeding rules. |
