# 🎨 Diseño de Interfaz Estilo Cómic y Componentes Interactivos (Español)

## 1. Filosofía de Diseño, Temas y Adaptación Móvil

La interfaz de **Pokédex Global Tracker** combina una estética de historieta clásica (*border-3/4 border-slate-950*, sombras sólidas de tinta sin difuminado, patrones de puntos Ben-Day, bocadillos de diálogo y `image-rendering: pixelated` en sprites retro) con soporte completo de **modo oscuro** y **navegación móvil nativa**.

### 1.1 Sistema de Color: Claro / Oscuro / Sistema
- Gestionado sin FOUC desde `tracker/templates/tracker/components/_theme_head.html` (inyectado en `<head>` antes del render) y las reglas de `tracker/static/tracker/css/pokedex.css` (2.193 líneas).
- Sincroniza la preferencia del servidor (`UserProfile.preferences.theme`), `localStorage` (`pokedex_theme_pref`), eventos entre pestañas (`storage`) y `prefers-color-scheme`.
- Incluye un interruptor rápido **Solrock / Lunatone** (`_theme_switch.html`) presente en la barra superior de escritorio y en el menú móvil que persiste el cambio por AJAX en `/profile/` para usuarios autenticados.
- **Paletas temáticas por edición:** Todas las 20 ediciones activas (Rojo a Blanco 2) disponen de acentos cromáticos específicos en encabezados, barras de progreso, botones activos y modales, con ajustes dedicados de contraste para modo oscuro.

### 1.2 Experiencia Móvil (`< 640px`)
- **Barra de Navegación Inferior (`_mobile_bottom_nav.html`):** Desplegada en las 4 vistas (`auth`, `game_hub`, `pokedex`, `profile`), con auto-ocultado suave al hacer scroll hacia abajo y menú contextual **«Más»** sobre un *bottom sheet* nativo con `popover="auto"` (más polyfill automático si el navegador no soporta Popover API).
- **Adaptación de Controles y Modales:** Cuadrícula compacta de 2 columnas en Game Hub móvil, acordeones de categorías de filtros en móvil, botones de acción fijos y pestañas responsivas en todos los modales (Cómic, Unown, Exclusivos, Transferencias, Piedras, Configuración de Partida, Mapa de Feebas y Bosque Blanco).

---

## 2. Vistas Principales

### 2.1 Portal de Acceso (`/`, `auth.html`)
- Diseño estilo consola/Pokédex física con pestañas **Iniciar Sesión** y **Crear Cuenta**, validación reactiva de nombre de usuario y criterios de contraseña (8–32 caracteres), acceso como **Invitado** y pantalla dedicada del segundo paso **2FA TOTP** (`?step=2fa`) con soporte para códigos de 6 dígitos o códigos de respaldo.

### 2.2 Game Hub (`/games/`, `game_selector.html` + `game_selector.js`)
- Catálogo visual de los **38 juegos de la saga principal (Gen 1–9)** organizados por generación en familias cronológicas (tríos, dúos y solitarios), diferenciando las **20 ediciones disponibles** de las tarjetas neutras «Próximamente» (ocultables desde el perfil).
- **Buscador Global de Pokémon en Vivo:** Al buscar cualquier especie, filtra y marca en qué ediciones disponibles se puede obtener nativamente junto con su insignia de método (`Salvaje`, `Inicial`, `Fósil Restaurado`, `Casino`, `Regalo`, `Intercambio NPC`, `Poké Radar`, `Inserción Dual (GBA)`, `Manada Diaria`, `Árbol de Miel`, `Jardín Trofeo`, `Concurso de Captura`, `Pokéwalker`, `Evolución`, `Crianza`, `Único`, `Evento`, `Método Externo`).
- **Filtrado Cruzado:** Panel desplegable cómic que combina simultáneamente búsqueda por Pokémon, **Generación (Gen 1–9)** y **Consola** (`GB`, `GBC`, `GBA`, `NDS`, `3DS`, `Switch`, incluyendo relanzamientos oficiales como Consola Virtual 3DS y FRLG en Switch).
- **Progreso Dual:** Barras independientes de Pokédex Regional y Pokédex Nacional por cartucho.

### 2.3 Perfil de Entrenador (`/profile/`, `profile.html` + 10 parciales `_profile_section_*.html`)
Organizado en **4 pestañas** con guardado AJAX sin recarga por sección:
1. **Cuenta:** Cambio de nombre de entrenador (con comprobación en vivo), correo electrónico, contraseña (manteniendo la sesión activa) y gestión completa de **2FA TOTP** (asistente con QR SVG offline, activación, regeneración de 8 códigos de respaldo y desactivación).
2. **Preferencias:** Mezclador global de sonido (silenciar, volumen maestro y volumen de gritos con prueba instantánea) y selector de tema (**Claro**, **Oscuro**, **Sistema**).
3. **Pokédex:** Matriz colapsable por generación para activar/ocultar juegos visibles (exigiendo al menos 1 activo), interruptor para ocultar juegos «Próximamente», persistencia de filtros al recargar, arranque siempre en Pokédex Regional y confirmación obligatoria antes de liberar Pokémon capturados.
4. **Eliminar Cuenta:** Validación por contraseña actual, código 2FA condicional y modal de alerta irreversible (`_modal_confirm_delete_account.html`).

### 2.4 Vista de Pokédex (`/<slug>/`, `pokedex_detail.html`)
Compuesta por cabecera (`_header.html`), carcasa hero (`_pokedex_hero_shell.html` con `_hero_banner.html`, `_national_generation_bar.html` y `_toolbar.html`) y cuadrícula de tarjetas (`_pokemon_card.html`).
- **Conmutador Regional ↔ Nacional sin Recarga (`pokedex_mode.js`)** y **Barra de Regiones Nacionales** (`national_bar.js`, para Gen 3+: Kanto, Johto, Hoenn, Sinnoh, Teselia y *Todas*).
- **Modo Retro vs. Moderno (HOME):** Controlado por cookie SSR `pokedex_sprite_style` para evitar parpadeos al recargar.
- **Modo Shinydex:** Alterna sprites, bordes dorados y estadísticas independientes de capturas variocolor (`pokedex_shinydex_<slug>`).
- **Motor de Audio Dual (`audio.js`):** Gritos 8-bit chiptune (Gen 1–5) y modernos (Gen 6+), respetando el volumen maestro, volumen de gritos y silencio configurados en el perfil.

---

## 3. Catálogo de Modales y Calculadoras Interactivas

### 3.1 Modal Ilustrado de Detalle (`_modal_comic.html` + `modal_comic.js`)
```mermaid
graph TD
    Click["Clic en tarjeta (#card-id)"] --> Early["Apertura optimista inmediata\n(pokedex-early-dispatcher)"]
    Early --> Fetch["GET /api/catalog/entry/<id>/modal/\n(Caché Map + Prefetch adyacentes)"]
    Fetch --> Render["Renderizar ficha completa:\nTipos, biometría, bocadillo WikiDex"]
    Fetch --> Visuals["Sprites animados (GIF/APNG) o HOME\nRotación Frente/Espalda + Formas + Género Gen 4+"]
    Fetch --> Obtaining["Acordeón de obtención y notas de versión\nEnlaces a Piedras / Mapa Feebas / Cástor / Safari HGSS / Bosque Blanco"]
    Fetch --> Audio["Cargar grito en Audio Engine"]
```
- Soporta navegación con botones Anterior/Siguiente y teclado, rotación **Frente / Espalda**, selector de **formas alternas** (con persistencia en tarjeta y actualización por estación para Deerling/Sawsbuck), selector de **género / dimorfismo sexual** en Gen 4+, y avisos dinámicos enlazados con las calculadoras de partida.

### 3.2 Modales Especializados y Calculadoras de Partida
| Modal / Plantilla | Script Principal | Función |
| :--- | :--- | :--- |
| **Configuración de Partida** (`_modal_game_config.html`) | `game_config.js`, `feebas_calculator.js`, `primo_calculator.js` | **Sinnoh (D/P/Pt):** Calculadora de Árboles de Munchlax (TID/SID) y de casillas diarias de Feebas (Lotería Jubileo TV / Group Seed). **Hoenn (R/Z/E):** Casillas de Feebas por TID + Frase de Pueblo Azuliza. **HG/SS:** Calculadora de Cástor/Primo (3 huevos especiales y 8 fondos de PC). **Blanco:** Acceso al configurador del Bosque Blanco. |
| **Mapa de Feebas** (`_modal_feebas_map.html`) | `game_config.js`, `feebas_data.js` | Mapa scrollable con cuadrícula opcional, botones de salto por zona y marcadores exactos sobre Ruta 119 (Hoenn) y Monte Corona S1 (Sinnoh). |
| **Bosque Blanco** (`_modal_white_forest.html`) | `game_config.js`, `white_forest_data.js` | Exclusivo de *Pokémon Blanco*. Selector interactivo de 1 a 10 de los 30 residentes con cálculo en vivo de Pokémon salvajes y objetos disponibles. |
| **Álbum Unown** (`_unown_modal.html`) | `modal_unown.js` | Seguimiento individual Normal/Shiny de las 26–28 formas por cámara: Ruinas Alfa (Gen 2 y HG/SS), Ruinas Sete (RF/VH) y Ruinas Sosiego (Sinnoh). |
| **Exclusivos de Versión** (`_modal_exclusives.html`) | `modal_exclusives.js` | Pestañas de exclusivos propios vs. versión contraparte con marcación de captura sincronizada con el grid. |
| **Transferencias** (`_modal_transfers.html`) | `modal_transfers.js` | Listado de especies obtenibles mediante transferencia entre generaciones (Parque Compi, Pokétransfer, Cápsula del Tiempo, etc.). |
| **Piedras y Objetos Evolutivos** (`_modal_stones.html`) | `modal_stones.js` | Guía de obtención de piedras evolutivas, fósiles, inciensos y objetos de intercambio cargada bajo demanda desde `/api/catalog/<slug>/stones/`. |
| **Confirmar Liberación** (`_modal_confirm_release.html`) | `confirm_release.js` | Diálogo de seguridad al desmarcar una captura cuando `confirm_release` está activo en el perfil. |

---

## 4. Filtros Avanzados Reactivos (`_toolbar.html` + `filters.js`)

Los filtros se ejecutan en el cliente en tiempo real y se persisten opcionalmente en `sessionStorage` por edición y modo (controlado por `persist_filters`):
1. **Buscador Universal:** Filtra por número regional/nacional, nombre en español/inglés y **ruta o zona de encuentro** (`data-locations`), cruzando la ruta buscada con las etiquetas exactas de esa ubicación (`data-location-tags`) para evitar falsos positivos.
2. **Estado de Captura:** `Todos`, `Capturados`, `Pendientes`.
3. **Tipos Elementales:** Insignias canónicas acordes a la generación activa.
4. **Métodos y Mecánicas por Generación:** Cañas de pescar (Vieja, Buena, Súper, cualquiera), Surf, Regalo NPC, Zona Safari (+ 12 biomas de Johto en HG/SS con requisitos de bloques en `safari_hgss_data.js`), Gran Pantano, Árboles de Miel, Poké Radar, Inserción Dual GBA, Manadas, Golpe Cabeza, Concurso de Bichos, Golpe Roca, Pokéwalker, Sintonías Radio (Hoenn/Sinnoh), Franjas Horarias (Mañana/Día/Noche), Estaciones (Primavera/Verano/Otoño/Invierno), Fenómenos de Teselia (hierba movediza, hierba oscura, nube de polvo, puente, sombra de agua), Claros Ocultos, Bosque Blanco y RAdar Pokémon.
5. **Categorías y Evoluciones:** Iniciales, Fósiles, Legendarios/Singulares, Bebés, Evolución por Intercambio, por Piedra y por Amistad.

---

## 5. Arquitectura Frontend Modular (`tracker/static/tracker/js/`)

La capa cliente se organiza en **22 módulos ES6** precargados mediante `<link rel="modulepreload">` en `pokedex_detail.html`, precedidos por `pokedex-early-dispatcher` (`_scripts.html`) para garantizar interactividad desde el primer milisegundo:

- **Núcleo y Estado:** `main.js`, `state.js`, `api.js`, `url_sync.js`, `audio.js`.
- **Cuadrícula y Navegación:** `cards.js`, `filters.js`, `national_bar.js`, `pokedex_mode.js`, `confirm_release.js`, `game_selector.js`.
- **Modales:** `modal_comic.js`, `modal_unown.js`, `modal_exclusives.js`, `modal_transfers.js`, `modal_stones.js`.
- **Calculadoras y Datos de Juego:** `game_config.js`, `feebas_calculator.js`, `feebas_data.js`, `primo_calculator.js`, `safari_hgss_data.js`, `white_forest_data.js`.
