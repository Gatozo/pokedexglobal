# 🛡️ Panel de Administración y Respaldo de Metadatos (Español)

## 1. Arquitectura del Panel de Administración

El portal administrativo de Django en `/admin/` permite gestionar el catálogo estructural de juegos y Pokédex, supervisar capturas registradas y administrar el estado de los perfiles de entrenador.

### 1.1 Modelos Registrados en `tracker/admin.py`
* **`GameAdmin` (`Game`):**
  * Columnas: `name`, `slug`, `generation`, `created_at`.
  * Autocompletado del `slug` a partir de `name`, filtro por `generation` y buscador por nombre.
* **`PokedexAdmin` (`Pokedex`):**
  * Columnas: `name`, `game`, `slug`, `is_national`, `pokeapi_name`.
  * Filtros por `game` e `is_national`; buscador por `name` y `game__name`.
* **`UserPokemonCatchAdmin` (`UserPokemonCatch`):**
  * Columnas: `id`, `user`, `session_key`, `game_slug`, `entry_number`, `entry_id`, `is_caught`, `is_shiny`, `caught_at`.
  * Filtros por `is_caught`, `is_shiny` y `game_slug`; buscador por usuario, clave de sesión, juego y número de entrada.
* **`UserProfileAdmin` (`UserProfile`):**
  * Columnas: `id`, `user`, `two_factor_enabled`, `email_verified`, `updated_at`.
  * Filtros por `two_factor_enabled` y `email_verified`; buscador por `user__username` y `user__email`.
  * Campos de solo lectura: `created_at`, `updated_at`.
  * **Seguridad:** excluye explícitamente `totp_secret` y `backup_codes` del formulario de edición para evitar exposición de secretos 2FA en el panel web.

---

## 2. Respaldo de Metadatos Estructurales (`tracker/fixtures_util.py`)

El módulo `tracker/fixtures_util.py` automatiza la exportación de las definiciones estructurales de juegos y sus Pokédex asociadas para control de versiones en Git.

> [!IMPORTANT]
> **Alcance del Respaldo:** `export_tracker_fixtures()` exporta únicamente `tracker.Game` y `tracker.Pokedex`.  
> No incluye capturas de usuarios (`UserPokemonCatch`), perfiles/secretos (`UserProfile`) ni datos de especies (gestionados como JSON inmutables en `tracker/data/catalogs/`).

### 2.1 Acordeón de Respaldo en la Barra Lateral del Admin
`tracker/admin.py` personaliza `admin.site.get_urls` y `admin.site.each_context` para inyectar `fixture_info` y exponer un acordeón colapsable **«Respaldo de Datos»** dentro de la barra lateral de navegación (`templates/admin/nav_sidebar.html`), visible únicamente para superusuarios:
* **Endpoint:** `/admin/tracker/export-fixtures/` (petición `POST` protegida por CSRF, restringida a `request.user.is_superuser`).
* **Archivo destino:** `tracker/fixtures/pokedex_entries.json` (UTF-8, sangrado de 2 espacios).
* **Indicadores mostrados:** estado (`Respaldo listo` / `Sin archivo previo`), nombre de archivo, total de registros exportados, tamaño formateado y fecha de última modificación.

### 2.2 Migraciones de Datos y Restauración desde Consola
Las ediciones más recientes (`soulsilver`, `black`, `white`, `black-2`, `white-2`) también cuentan con migraciones de datos dedicadas (`0011` a `0015`) que se ejecutan automáticamente con `python manage.py migrate`.

Para respaldar o restaurar el conjunto completo de metadatos estructurales de juegos y Pokédex:
```bash
# Exportar desde una base de datos actualizada (o usar el botón "Actualizar Fixture" en /admin/)
python manage.py dumpdata tracker.Game tracker.Pokedex --indent 2 -o tracker/fixtures/pokedex_entries.json

# Restaurar en una instancia limpia tras ejecutar migrate
python manage.py loaddata tracker/fixtures/pokedex_entries.json
```

> [!WARNING]
> Antes de ejecutar `loaddata` en un entorno nuevo, asegúrate de haber regenerado `tracker/fixtures/pokedex_entries.json` desde una base de datos actual mediante el botón **Actualizar Fixture** del panel de administración (o el comando `dumpdata` anterior) para garantizar que contiene exclusivamente modelos vigentes (`tracker.Game` y `tracker.Pokedex`) y todas las ediciones activas.
