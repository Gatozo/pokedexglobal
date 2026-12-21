# 🎨 Comic-Book UI Design & Interactive Components (English)

## 1. Visual System, Themes & Mobile-First Ergonomics

**Pokédex Global Tracker** blends classic comic-book styling (thick ink borders `border-3/4 border-slate-950`, hard non-blurred drop shadows, Ben-Day dot backgrounds, speech bubbles, and `image-rendering: pixelated` on retro sprites) with full **dark mode** support and **mobile-first navigation**.

### 1.1 Color Theme System: Light / Dark / System
- Initialized without FOUC via `tracker/templates/tracker/components/_theme_head.html` (in `<head>` prior to body paint) backed by `tracker/static/tracker/css/pokedex.css` (2,193 lines).
- Synchronizes server preference (`UserProfile.preferences.theme`), `localStorage` (`pokedex_theme_pref`), cross-tab `storage` events, and `prefers-color-scheme`.
- Includes a quick **Solrock / Lunatone** toggle (`_theme_switch.html`) in desktop headers and the mobile bottom sheet that persists changes via AJAX to `/profile/` for authenticated users.
- **Per-Edition Palettes:** All 20 active editions (Red through White 2) have custom accent themes across headers, progress meters, active controls, and modals with dedicated dark-mode contrast tuning.

### 1.2 Mobile Experience (`< 640px`)
- **Mobile Bottom Navigation (`_mobile_bottom_nav.html`):** Rendered across all four views (`auth`, `game_hub`, `pokedex`, `profile`) with scroll-aware auto-hiding and a contextual **"Más" (More)** menu rendered in a native `popover="auto"` bottom sheet (with automatic polyfill fallback).
- **Responsive Layouts & Modals:** Compact 2-column grid in the mobile Game Hub, collapsible filter category accordions on narrow viewports, sticky action footers, and responsive tabs/grids across every modal (Comic, Unown, Exclusives, Transfers, Stones, Game Config, Feebas Map, and White Forest).

---

## 2. Main Pages & Views

### 2.1 Auth Portal (`/`, `auth.html`)
- Physical Pokédex-styled console card with **Sign In** and **Create Account** tabs, live username availability checks, password criteria checklist (8–32 chars), **Guest Mode**, and a dedicated **TOTP 2FA** second-step view (`?step=2fa`) accepting 6-digit codes or backup codes.

### 2.2 Game Hub (`/games/`, `game_selector.html` + `game_selector.js`)
- Displays all **38 main-series titles (Gen 1–9)** grouped by generation into canonical release families (trios, duos, solos), distinguishing the **20 active editions** from neutral "Coming Soon" cards (which users can hide via profile settings).
- **Live Global Pokémon Search:** Searching any Pokémon filters editions where it is natively obtainable and displays its acquisition method badge (`Salvaje`, `Inicial`, `Fósil Restaurado`, `Casino`, `Regalo`, `Intercambio NPC`, `Poké Radar`, `Inserción Dual (GBA)`, `Manada Diaria`, `Árbol de Miel`, `Jardín Trofeo`, `Concurso de Captura`, `Pokéwalker`, `Evolución`, `Crianza`, `Único`, `Evento`, `Método Externo`).
- **Cross-Filtering Panel:** Combines live Pokémon query, **Generation (Gen 1–9)**, and **Console** (`GB`, `GBC`, `GBA`, `NDS`, `3DS`, `Switch`, including official re-releases like 3DS Virtual Console and Switch FRLG).
- **Dual Progress Bars:** Separate Regional and National completion bars per cartridge.

### 2.3 Trainer Profile (`/profile/`, `profile.html` + 10 `_profile_section_*.html` partials)
Organized into **4 tabs** with reload-free AJAX section updates:
1. **Account:** Trainer username update (with live availability check), email update, password change (keeping the session authenticated), and full **TOTP 2FA** lifecycle (offline SVG QR setup wizard, activation, 8 backup code regeneration, and disablement).
2. **Preferences:** Global audio mixer (mute switch, master volume, and cry volume with live test playback) and **Light / Dark / System** color theme selector.
3. **Pokédex:** Collapsible per-generation game visibility matrix (requiring at least one visible game), toggle to hide "Coming Soon" games, filter persistence on reload, always-start-Regional toggle, and release confirmation toggle.
4. **Delete Account:** Protected by current password, conditional 2FA code, and an irreversible confirmation modal (`_modal_confirm_delete_account.html`).

### 2.4 Pokédex Detail View (`/<slug>/`, `pokedex_detail.html`)
Built from header (`_header.html`), hero shell (`_pokedex_hero_shell.html` combining `_hero_banner.html`, `_national_generation_bar.html`, and `_toolbar.html`), and card grid (`_pokemon_card.html`).
- **Reload-Free Regional ↔ National Switching (`pokedex_mode.js`)** and **National Region Bar** (`national_bar.js`, Gen 3+: Kanto, Johto, Hoenn, Sinnoh, Unova, and *All*).
- **Retro vs. Modern (HOME) Toggle:** Server-side rendered via `pokedex_sprite_style` cookie with zero reload flicker.
- **Shinydex Mode:** Switches sprites, golden styling, and shiny-specific completion counters (`pokedex_shinydex_<slug>`).
- **Dual Audio Engine (`audio.js`):** Plays 8-bit vintage chiptune cries (Gen 1–5) and modern orchestrated cries (Gen 6+), applying profile mute/volume preferences.

---

## 3. Interactive Modals & In-Game Calculators

### 3.1 Illustrated Comic Detail Modal (`_modal_comic.html` + `modal_comic.js`)
```mermaid
graph TD
    Click["Card Click (#card-id)"] --> Early["Immediate Optimistic Open\n(pokedex-early-dispatcher)"]
    Early --> Fetch["GET /api/catalog/entry/<id>/modal/\n(Map Cache + Adjacent Prefetch)"]
    Fetch --> Render["Render Full Card:\nTypes, Biometrics, WikiDex Speech Bubble"]
    Fetch --> Visuals["Animated Sprites (GIF/APNG) or HOME\nFront/Back Rotation + Forms + Gen 4+ Gender"]
    Fetch --> Obtaining["Collapsible Obtaining & Version Notes\nLinks to Stones / Feebas Map / Primo / HGSS Safari / White Forest"]
    Fetch --> Audio["Bind Cry to Audio Engine"]
```
- Supports Previous/Next navigation (buttons and keyboard), **Front / Back sprite rotation**, **alternate forms switcher** (syncing card previews and seasonal Deerling/Sawsbuck forms), **Gen 4+ visual gender switcher**, and dynamic integration with save-file calculators.

### 3.2 Companion Modals & Calculators
| Modal / Template | Core JS Modules | Functionality |
| :--- | :--- | :--- |
| **Game Config** (`_modal_game_config.html`) | `game_config.js`, `feebas_calculator.js`, `primo_calculator.js` | **Sinnoh (D/P/Pt):** Munchlax Honey Tree calculator (TID/SID) and daily Feebas tile calculator (Jubilife TV Lotto / Group Seed). **Hoenn (R/S/E):** Feebas tiles via TID + Dewford Trendy Phrase. **HG/SS:** Primo/Cástor password calculator (3 special eggs & 8 PC box wallpapers). **White:** Entry point to White Forest config. |
| **Feebas Fishing Map** (`_modal_feebas_map.html`) | `game_config.js`, `feebas_data.js` | Scrollable pixel-art map with optional tile grid, zone jump buttons, and calculated tile markers for Route 119 (Hoenn) and Mt. Coronet B1F (Sinnoh). |
| **White Forest Config** (`_modal_white_forest.html`) | `game_config.js`, `white_forest_data.js` | Exclusive to *Pokémon White*. Interactive picker for 1–10 of the 30 residents with live wild Pokémon and daily item calculations. |
| **Unown Album** (`_unown_modal.html`) | `modal_unown.js` | Individual Normal/Shiny tracking for 26–28 glyphs grouped by chamber: Ruins of Alph (Gen 2 & HG/SS), Tanoby Ruins (FR/LG), and Solaceon Ruins (Sinnoh). |
| **Version Exclusives** (`_modal_exclusives.html`) | `modal_exclusives.js` | Own vs. counterpart exclusive tabs with live catch toggling synced to the main grid. |
| **Cross-Gen Transfers** (`_modal_transfers.html`) | `modal_transfers.js` | Tracks species obtained via cross-generation transfer mechanics (Pal Park, Poké Transfer, Time Capsule, etc.). |
| **Evolution Stones & Items** (`_modal_stones.html`) | `modal_stones.js` | On-demand location guide for stones, fossils, incenses, and evolution items powered by `/api/catalog/<slug>/stones/`. |
| **Confirm Release** (`_modal_confirm_release.html`) | `confirm_release.js` | Safety alertdialog shown before uncatching a Pokémon when `confirm_release` is enabled in the profile. |

---

## 4. Real-Time Client-Side Filtering (`_toolbar.html` + `filters.js`)

Filters run instantaneously in the browser and optionally persist per game and mode in `sessionStorage` (`persist_filters`):
1. **Universal Search:** Filters by regional/national number, Spanish/English name, and **encounter route/area** (`data-locations`), intersecting route matches against exact per-location tags (`data-location-tags`) to prevent false positives.
2. **Catch Status:** `All`, `Caught`, `Pending`.
3. **Elemental Types:** Generation-accurate historical type badges.
4. **Generation-Specific Mechanics:** Fishing rods (Old, Good, Super, Any), Surf, NPC Gifts, Safari Zone (+ 12 HG/SS Johto biomes with block requirements from `safari_hgss_data.js`), Great Marsh, Honey Trees, Poké Radar, GBA Dual-Slot, Swarms, Headbutt, Bug-Catching Contest, Rock Smash, Pokéwalker, Hoenn/Sinnoh Radio Sounds, Time of Day (Morning/Day/Night), Seasons (Spring/Summer/Autumn/Winter), Unova Phenomena (rustling grass, dark grass, dust clouds, bridge shadows, water ripples), Hidden Grottos, White Forest, and Pokémon Dream Radar.
5. **Special Categories & Evolutions:** Starters, Fossils, Legendaries/Mythicals, Babies, Trade Evolutions, Stone Evolutions, and Friendship Evolutions.

---

## 5. Modular Frontend Architecture (`tracker/static/tracker/js/`)

The client layer is split into **22 ES6 modules** preloaded via `<link rel="modulepreload">` in `pokedex_detail.html`, backed by `pokedex-early-dispatcher` (`_scripts.html`) for instant responsiveness from millisecond zero:

- **Core & State:** `main.js`, `state.js`, `api.js`, `url_sync.js`, `audio.js`.
- **Grid & Navigation:** `cards.js`, `filters.js`, `national_bar.js`, `pokedex_mode.js`, `confirm_release.js`, `game_selector.js`.
- **Modals:** `modal_comic.js`, `modal_unown.js`, `modal_exclusives.js`, `modal_transfers.js`, `modal_stones.js`.
- **Calculators & Game Data:** `game_config.js`, `feebas_calculator.js`, `feebas_data.js`, `primo_calculator.js`, `safari_hgss_data.js`, `white_forest_data.js`.
