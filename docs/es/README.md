# 📚 Pokédex Global Tracker — Documentación Técnica (Español)

Bienvenido a la documentación técnica detallada de **Pokédex Global Tracker**. Aquí encontrarás guías actualizadas sobre la arquitectura del sistema, el modelado de datos, la seguridad y 2FA, el servicio de catálogos en memoria (Gen 1–5), los componentes de interfaz, el Perfil de Entrenador, las herramientas de administración y las pruebas automatizadas.

---

## 📑 Tabla de Contenidos

| Documento | Descripción |
| :--- | :--- |
| **[1. Arquitectura y Diseño](arquitectura.md)** | Arquitectura de alto nivel, estrategia Offline-First, catálogos precompilados en memoria (0 ms SQL), carga bajo demanda por AJAX, cookies SSR, capa de seguridad (`tracker/security.py`) y modelo de concurrencia. |
| **[2. Modelos de Base de Datos y Esquemas](modelos-de-datos.md)** | Modelos ORM relacionales (`Game`, `Pokedex`, `UserPokemonCatch`, `UserProfile`), propiedades de mecánicas por edición, unificación de capturas Regional/Nacional y estructura JSON de `CatalogEntry`. |
| **[3. Comandos de Gestión y Scripts](comandos-de-gestion.md)** | Referencia operativa de los 25 comandos CLI (`manage.py`) para activos multimedia offline (sprites estáticos/animados, iconos, ítems y gritos) y los 55 scripts de compilación/extracción en `tracker/scripts/`. |
| **[4. Endpoints de API y Mapa de Rutas](api-y-endpoints.md)** | Mapa completo de las 15 rutas URL, portal de autenticación con 2FA, Perfil de Entrenador (`/profile/`), Game Hub (`/games/`), parciales AJAX y contratos JSON de todos los endpoints `/api/*`. |
| **[5. Diseño de Interfaz Estilo Cómic](interfaz-y-componentes.md)** | Sistema visual cómic/retro, tema Claro/Oscuro/Sistema, navegación móvil con *bottom sheet*, Game Hub de 38 títulos, Perfil de Entrenador, modales interactivos, calculadoras de partida (Munchlax, Feebas, Cástor, Bosque Blanco) y arquitectura modular de 22 scripts JS. |
| **[6. Panel de Administración y Respaldo](administracion-y-fixtures.md)** | Personalizaciones de Django Admin (`Game`, `Pokedex`, `UserPokemonCatch`, `UserProfile`), acordeón lateral de respaldo y exportación/restauración de metadatos estructurales (`fixtures_util.py`). |
| **[7. Guía de Pruebas y Calidad](guia-de-pruebas.md)** | Ejecución quirúrgica de la suite modular de **302 pruebas**, aislamiento de red, `--keepdb`, optimización de hashers y cobertura por módulo (Gen 1–5, 2FA, seguridad, vistas e invariantes frontend). |

---

## 🧭 Pilares Técnicos del Proyecto

1. **Django 6.1.1 + Python 3.12+**: Patrones modernos de Django, conector nativo `psycopg3`, compresión GZip y dependencias pineadas.
2. **Catálogos Precompilados en Memoria (0 ms SQL)**: **20 ediciones completas (Gen 1–5)** en 34 archivos JSON servidos en memoria vía `catalog_service.py`, con carga diferida de modales y caché de metadatos.
3. **Persistencia Relacional y Seguridad Robusta**: PostgreSQL enfocado en capturas (`UserPokemonCatch`) y perfil/seguridad (`UserProfile`), con 2FA TOTP cifrado offline, bloqueos anti fuerza bruta y fusión atómica de sesiones de invitados.
4. **Fidelidad Canónica y Experiencia Multidispositivo**: Toponimia oficial en español (WikiDex), tipos históricos, formas alternas, dimorfismo sexual Gen 4+, renders Pokémon HOME, modo oscuro y navegación móvil nativa.
