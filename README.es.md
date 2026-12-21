# 🔴 Pokédex Global Tracker ⚪ (Español)

[![Django](https://img.shields.io/badge/Django-6.1.1-092E20?style=for-the-badge&logo=django&logoColor=white)](https://www.djangoproject.com/)
[![Python](https://img.shields.io/badge/Python-3.12+-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16+-4169E1?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/)
[![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-3.4-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)](https://tailwindcss.com/)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg?style=for-the-badge)](https://opensource.org/licenses/MIT)

> **Idiomas disponibles:**  
> 🇬🇧 [English Version (Primary README)](README.md)  
> 🇪🇸 **Español (Este documento)**

---

## 📖 Descripción General

**Pokédex Global Tracker** es una plataforma web completa desarrollada con **Django 6.1.1** y **PostgreSQL**, diseñada para coleccionistas y entrenadores que desean registrar y monitorear su progreso de captura Pokémon a través de las ediciones de la saga principal.

Actualmente incorpora **20 ediciones completamente compiladas de 1.ª a 5.ª Generación** (34 catálogos JSON regionales y nacionales) dentro de un **Game Hub de 38 juegos de la saga principal** (Gen 1–9). Opera bajo una **Arquitectura de Catálogos Precompilados en Memoria (0 ms SQL)** que sirve los datos canónicos de especies con latencia cero, reservando PostgreSQL exclusivamente para metadatos de juegos, perfiles de entrenador y seguimiento de capturas.

---

### 🌟 Características Principales

- **Catálogos Inmutables en Memoria (0 ms SQL)**: **20 ediciones completas** de Gen 1 a Gen 5 (*Rojo, Azul, Amarillo, Oro, Plata, Cristal, Rubí, Zafiro, Esmeralda, Rojo Fuego, Verde Hoja, Diamante, Perla, Platino, Oro HeartGold, Plata SoulSilver, Negro, Blanco, Negro 2 y Blanco 2*) servidas desde JSON estáticos (`tracker/data/catalogs/`) mediante `catalog_service.py`.
- **Game Hub Interactivo (`/games/`)**: 38 títulos de la saga principal agrupados por familias generacionales (tríos, dúos y solitarios) con filtrado cruzado por Generación (Gen 1–9) y Consola (`GB`, `GBC`, `GBA`, `NDS`, `3DS`, `Switch`, incluyendo relanzamientos oficiales), buscador en vivo de Pokémon por edición con método nativo de obtención y barras duales de progreso regional y nacional.
- **Perfil de Entrenador y Seguridad (`/profile/`)**: Gestión integral de cuenta con inicio de sesión híbrido (usuario o correo), **doble factor 2FA TOTP** (`pyotp` + QR SVG offline vía `qrcode` + 8 códigos de respaldo de un solo uso), protección contra fuerza bruta, modal de eliminación permanente de cuenta, mezclador global de sonido, **tema Claro / Oscuro / Sistema** y preferencias de Pokédex (visibilidad de juegos por generación, ocultar «Próximamente», persistencia de filtros, inicio en regional y confirmación al liberar).
- **Fidelidad Canónica e Histórica**: Tipos elementales exactos según la generación (ej. Magnemite Eléctrico puro en Gen 1, Eléctrico/Acero en Gen 2+; Clefairy Normal en Gen 1–5), toponimia oficial en español (WikiDex), formas alternativas (`pokemon_forms.py`) y dimorfismo sexual visual desde Gen 4 (`gender_differences.py`).
- **Modo Retro vs. Moderno (HOME) y Shinydex**: Conmutación SSR sin parpadeo mediante cookie entre sprites nativos del cartucho (estáticos en cuadrícula, animados GIF/APNG + rotación frente/espalda en modal) y renders oficiales de **Pokémon HOME**, además de seguimiento independiente Normal vs. Variocolor (Shiny).
- **Calculadoras de Partida y Modales Especializados**:
  - **Configuración de Partida**: Calculadora de Árboles de Munchlax (Sinnoh TID/SID), casillas de Feebas en Hoenn (TID + Frase de Pueblo Azuliza) y Sinnoh (Lotería de Jubileo TV / Group Seed), calculadora de Cástor/Primo (HG/SS: 3 huevos + 8 fondos del PC) y selector de residentes del Bosque Blanco (Pokémon Blanco, 30 entrenadores).
  - **Mapa Interactivo de Feebas** (Ruta 119 y Monte Corona S1), **Álbum de Ruinas Unown** (Ruinas Alfa Gen 2 y HG/SS, Ruinas Sete y Ruinas Sosiego), **Exclusivos de Versión**, **Transferencias entre Generaciones** y **Piedras / Objetos Evolutivos**.
- **Rendimiento AJAX Bajo Demanda y Experiencia Móvil**: Carga diferida del modal cómic (`/api/catalog/entry/<id>/modal/`) y del catálogo de piedras (`/api/catalog/<slug>/stones/`), cambio Regional/Nacional y de regiones nacionales sin recarga, barra inferior móvil con auto-ocultado y menú desplegable nativo (`popover="auto"`) en todas las vistas.
- **Identidad Flexible de Usuario**: Seguimiento completo tanto para usuarios registrados como para invitados anónimos (sesiones Django), con fusión atómica automática de capturas al iniciar sesión o registrarse.

---

## 🏗️ Arquitectura del Sistema

```mermaid
flowchart TD
    subgraph Cliente ["Navegador Web (Desktop y Móvil)"]
        UI["Interfaz Estilo Cómic\n(Tailwind CSS + Modo Oscuro + Nav Móvil)"]
        Hub["Game Hub\n(38 Juegos, Buscador Vivo y Progreso Dual)"]
        Modals["Modales y Calculadoras\n(Cómic, Unown, Feebas, Bosque Blanco, Piedras)"]
        ProfileUI["Perfil de Entrenador\n(Cuenta, 2FA, Sonido, Tema, Prefs Pokédex)"]
        Audio["Motor de Audio HTML5\n(Gritos Chiptune 8-bit / Modernos)"]
        Ajax["Cliente AJAX\n(Capturas, JSON Modal, Parciales)"]
    end

    subgraph Backend ["Aplicación Django 6.1 (Backend)"]
        Vistas["Vistas y Controladores\n(auth_portal, profile, game_selector, pokedex)"]
        AjaxEndpoints["Endpoints AJAX\n(toggle_catch, unown, modal, stones, check_username)"]
        Security["Capa de Seguridad\n(tracker.security: 2FA TOTP, Lockout, Rate Limit)"]
        CatService["Servicio de Catálogos\n(tracker.catalog_service + forms + gender)"]
        AdminSite["Panel de Administración\n(fixtures_util)"]
    end

    subgraph Datos ["Almacenamiento y Persistencia"]
        Postgres[("PostgreSQL: Game, Pokedex,\nUserPokemonCatch, UserProfile")]
        CatalogsJSON["Catálogos JSON Compilados (34)\n(tracker/data/catalogs/*.json)"]
        MediaFiles["Archivos Multimedia Locales\n(sprites, HOME, cries, icons, items)"]
        FixturesJSON["Fixtures Estructurales\n(tracker/fixtures/pokedex_entries.json)"]
    end

    UI --> Hub
    UI --> Modals
    UI --> ProfileUI
    Modals --> Audio
    UI --> Ajax

    Hub --> Vistas
    ProfileUI --> Vistas
    Ajax --> AjaxEndpoints

    Vistas --> Security
    Vistas --> CatService
    AjaxEndpoints --> CatService
    CatService --> CatalogsJSON

    Vistas --> Postgres
    AjaxEndpoints --> Postgres

    AdminSite --> FixturesJSON
```

---

## 🚀 Requisitos Previos e Instalación

### Requisitos del Sistema
- **Python 3.12+**
- **PostgreSQL 16+**
- **Git**

### 1. Clonar el Repositorio y Configurar Entorno Virtual
```bash
git clone https://github.com/Jorge/PokedexGlobal.git
cd PokedexGlobal/pokedexglobal

# Crear y activar entorno virtual
python -m venv .venv
# En Windows (PowerShell):
.venv\Scripts\Activate.ps1
# En Linux/macOS:
source .venv/bin/activate
```

### 2. Instalar Dependencias
```bash
pip install -r requirements.txt
```

### 3. Configurar Variables de Entorno (`.env`)
Copia `.env.example` como `.env` en la raíz del proyecto y ajusta tus valores locales:
```env
DEBUG=True
SECRET_KEY=clave_secreta_de_desarrollo_insegura
ALLOWED_HOSTS=127.0.0.1,localhost

DB_NAME=pokedex_db
DB_USER=postgres
DB_PASSWORD=tu_contraseña
DB_HOST=127.0.0.1
DB_PORT=5432
```
> [!NOTE]
> Cuando `DEBUG=False`, Django falla en el arranque (`ImproperlyConfigured`) si faltan `SECRET_KEY` o `ALLOWED_HOSTS`. Las variables opcionales de caché (`CACHE_BACKEND`, `CACHE_LOCATION`) y HTTPS/HSTS (`SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SECURE_HSTS_INCLUDE_SUBDOMAINS`, `SECURE_HSTS_PRELOAD`) están documentadas en `.env.example`.

### 4. Ejecutar Migraciones y Cargar Metadatos de Juegos
```bash
# Aplicar migraciones estructurales y de datos
python manage.py migrate

# Cargar metadatos estructurales de ediciones y Pokédex (una vez exportados desde BD actualizada)
python manage.py loaddata tracker/fixtures/pokedex_entries.json
```

---

## 💻 Ejecución del Servidor

Inicia el servidor de desarrollo integrado de Django:
```bash
python manage.py runserver 127.0.0.1:8000
```

Accede desde tu navegador web:
- **Portal de Acceso / Inicio**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Game Hub (Selector de Juegos)**: [http://127.0.0.1:8000/games/](http://127.0.0.1:8000/games/)
- **Perfil de Entrenador**: [http://127.0.0.1:8000/profile/](http://127.0.0.1:8000/profile/)
- **Pokédex Regional de Kanto (Rojo)**: [http://127.0.0.1:8000/red/](http://127.0.0.1:8000/red/)
- **Panel Administrativo**: [http://127.0.0.1:8000/admin/](http://127.0.0.1:8000/admin/)

---

## 🧪 Ejecución de Pruebas Automatizadas

El proyecto cuenta con **302 pruebas unitarias y de integración** organizadas modularmente en `tracker/tests/`. Se ejecutan reutilizando la base de datos de pruebas mediante `--keepdb`:

```bash
# Ejecución focalizada por módulo:
python manage.py test tracker.tests.test_auth --keepdb      # Autenticación, sesiones, perfil y 2FA (48 tests)
python manage.py test tracker.tests.test_views --keepdb     # Vistas, Game Hub, API e interactividad (59 tests)
python manage.py test tracker.tests.test_catalogs --keepdb  # Catálogos y canon Gen 1–5 (150 tests)
python manage.py test tracker.tests.test_fixtures --keepdb  # Fixtures y mecánicas de Gen 2 (45 tests)

# Ejecución de la suite completa:
python manage.py test --keepdb
```

---

## 📚 Documentación Técnica Detallada

Para profundizar en cada subsistema, consulta los manuales especializados de la carpeta `docs/es/`:

- [Índice General de Documentación](docs/es/README.md)
  - [🏛️ Arquitectura y Diseño del Sistema](docs/es/arquitectura.md)
  - [🗄️ Modelos de Base de Datos y Catálogos](docs/es/modelos-de-datos.md)
  - [⚙️ Comandos de Gestión y Scripts](docs/es/comandos-de-gestion.md)
  - [🌐 Endpoints de API y Rutas](docs/es/api-y-endpoints.md)
  - [🎨 Interfaz Estilo Cómic y Componentes](docs/es/interfaz-y-componentes.md)
  - [🛡️ Panel de Administración y Fixtures](docs/es/administracion-y-fixtures.md)
  - [🧪 Guía de Pruebas Automatizadas](docs/es/guia-de-pruebas.md)
