/**
 * Pokédex Global - Módulo de Estado y Configuración (state.js)
 * Centraliza las variables de estado reactivo, temas visuales y configuración del servidor.
 */

export const config = window.POKEDEX_CONFIG || {};
export const currentGameSlug = config.gameSlug || '';
export const currentGameDisplayName = config.gameDisplayName || '';

// Constantes de estilo temático según el juego activo (Game Boy / GBA / DS Palette)
const THEME_ACTIVE_BTN_MAP = {
    yellow: 'bg-amber-400 text-slate-950 font-black',
    blue: 'bg-blue-600 text-white font-black',
    gold: 'bg-[#c59b27] text-slate-950 font-black',
    silver: 'bg-slate-500 text-white font-black',
    crystal: 'bg-sky-500 text-slate-950 font-black',
    ruby: 'bg-rose-900 text-rose-100 font-black',
    sapphire: 'bg-[#0f3870] text-sky-100 font-black',
    emerald: 'bg-[#059669] text-emerald-100 font-black',
    firered: 'bg-orange-600 text-white font-black',
    leafgreen: 'bg-[#16a34a] text-white font-black',
    diamond: 'bg-[#1e40af] text-blue-100 font-black',
    pearl: 'bg-[#be185d] text-pink-100 font-black',
    platinum: 'bg-[#475569] text-slate-100 font-black',
    heartgold: 'bg-[#b45309] text-white font-black',
    soulsilver: 'bg-[#475569] text-slate-100 font-black',
    black: 'bg-slate-900 text-white font-black',
    white: 'bg-slate-200 text-slate-950 font-black',
    'black-2': 'bg-[#0f172a] text-sky-300 font-black',
    'white-2': 'bg-gradient-to-r from-[#f8fafc] to-[#fee2e2] text-red-950 font-black',
};

export const THEME_ACTIVE_BTN = THEME_ACTIVE_BTN_MAP[currentGameSlug] || 'bg-red-600 text-white font-black';

export const THEME_STATUS_CAUGHT_CLASS = 'status-caught-active';
export const THEME_UNCAUGHT_BTN = 'card-action-btn mt-3 w-full h-9 px-3 rounded-xl text-xs font-black uppercase tracking-wider flex items-center justify-center gap-1.5 border-2 border-slate-950 shadow-[2px_2px_0px_0px_#0f172a] active:translate-x-0.5 active:translate-y-0.5 active:shadow-none transition-all cursor-pointer shrink-0 bg-emerald-500 hover:bg-emerald-400 text-white';
export const THEME_CAUGHT_BTN = 'card-action-btn mt-3 w-full h-9 px-3 rounded-xl text-xs font-black uppercase tracking-wider flex items-center justify-center gap-1.5 border-2 border-slate-950 shadow-[2px_2px_0px_0px_#0f172a] active:translate-x-0.5 active:translate-y-0.5 active:shadow-none transition-all cursor-pointer shrink-0 bg-rose-500 hover:bg-rose-600 text-white';

export const SEASON_TAG_MAP = {
    season_spring: 'spring',
    season_summer: 'summer',
    season_autumn: 'autumn',
    season_winter: 'winter',
};

// Estado mutable compartido
export const state = {
    currentStatusFilter: 'all',
    currentSpriteStyle: config.spriteStyle || 'retro',
    activeModalEntryId: null,
    isShinydexMode: !!config.isShinydexActive,
    selectedFilterTags: new Set(),
    selectedFilterTypes: new Set(),
    activeSeasonOrder: [],
    seasonFilterRevision: 0,
    isFilterPanelOpen: false,
    activeModalCryUrl: '',
    normalStats: {
        caught: (config.normalStats && config.normalStats.caught) || parseInt(document.getElementById('initial-normal-caught')?.value || 0, 10),
        percent: (config.normalStats && config.normalStats.percent) || parseFloat(document.getElementById('initial-normal-percent')?.value || 0.0)
    },
    shinyStats: {
        caught: (config.shinyStats && config.shinyStats.caught) || parseInt(document.getElementById('initial-shiny-caught')?.value || 0, 10),
        percent: (config.shinyStats && config.shinyStats.percent) || parseFloat(document.getElementById('initial-shiny-percent')?.value || 0.0)
    },
    unownStats: config.unownStats || {
        normal: { caught: 0, percent: 0.0 },
        shiny: { caught: 0, percent: 0.0 }
    },
    exclusiveCounterpartIds: new Set(config.exclusiveCounterpartEntryIds || []),
    exclusiveCounterpartCaughtIds: new Set(config.exclusiveCounterpartCaughtIds || []),
    exclusiveCounterpartShinyCaughtIds: new Set(config.exclusiveCounterpartShinyCaughtIds || []),
    transferIds: new Set(config.transferEntryIds || []),
    transferCaughtIds: new Set(config.transferCaughtIds || []),
};

export function syncPokedexModeState(meta = {}) {
    if (typeof meta.isNational === 'boolean') {
        config.isNational = meta.isNational;
        if (window.POKEDEX_CONFIG) {
            window.POKEDEX_CONFIG.isNational = meta.isNational;
        }
    }
    if (typeof meta.hasUnownModal === 'boolean') {
        config.hasUnownModal = meta.hasUnownModal;
        if (window.POKEDEX_CONFIG) {
            window.POKEDEX_CONFIG.hasUnownModal = meta.hasUnownModal;
        }
    }
    if (Array.isArray(meta.exclusiveCounterpartEntryIds)) {
        state.exclusiveCounterpartIds = new Set(meta.exclusiveCounterpartEntryIds);
    }
    if (Array.isArray(meta.exclusiveCounterpartCaughtIds)) {
        state.exclusiveCounterpartCaughtIds = new Set(meta.exclusiveCounterpartCaughtIds);
    }
    if (Array.isArray(meta.exclusiveCounterpartShinyCaughtIds)) {
        state.exclusiveCounterpartShinyCaughtIds = new Set(meta.exclusiveCounterpartShinyCaughtIds);
    }
    if (Array.isArray(meta.transferEntryIds)) {
        state.transferIds = new Set(meta.transferEntryIds);
    }
    if (Array.isArray(meta.transferCaughtIds)) {
        state.transferCaughtIds = new Set(meta.transferCaughtIds);
    }
    if (meta.pokedexSlug && window.POKEDEX_CONFIG) {
        config.pokedexSlug = meta.pokedexSlug;
        window.POKEDEX_CONFIG.pokedexSlug = meta.pokedexSlug;
    }
    if (meta.normalStats) {
        state.normalStats.caught = parseInt(meta.normalStats.caught ?? 0, 10) || 0;
        state.normalStats.percent = parseFloat(meta.normalStats.percent ?? 0) || 0;
    }
    if (meta.shinyStats) {
        state.shinyStats.caught = parseInt(meta.shinyStats.caught ?? 0, 10) || 0;
        state.shinyStats.percent = parseFloat(meta.shinyStats.percent ?? 0) || 0;
    }
    if (meta.unownStats) {
        state.unownStats = {
            normal: {
                caught: parseInt(meta.unownStats.normal?.caught ?? 0, 10) || 0,
                percent: parseFloat(meta.unownStats.normal?.percent ?? 0) || 0,
            },
            shiny: {
                caught: parseInt(meta.unownStats.shiny?.caught ?? 0, 10) || 0,
                percent: parseFloat(meta.unownStats.shiny?.percent ?? 0) || 0,
            },
        };
    }
    state.activeModalEntryId = null;
}

export function getActiveSeasonFormKey() {
    if (!state.activeSeasonOrder || state.activeSeasonOrder.length === 0) {
        return null;
    }
    return state.activeSeasonOrder[state.activeSeasonOrder.length - 1];
}

// Pistas oficiales y metadatos de las cámaras de Unown (Ruinas Alfa en Gen 2 y Ruinas Sete en Rojo Fuego / Verde Hoja)
export const HGSS_UNOWN_CHAMBER_HINTS = {
    kabuto: {
        title: "Cámara de Kabuto (Noreste - Entrada Principal)",
        text: "Alberga las formas A - J. Sala secreta: Usar Cuerda Huida (Escape Rope) frente a la inscripción trasera."
    },
    aerodactyl: {
        title: "Cámara de Aerodactyl (Sureste - Surf)",
        text: "Alberga las formas R - V. Sala secreta: Usar Destello (Flash) frente a la inscripción trasera."
    },
    omanyte: {
        title: "Cámara de Omanyte (Suroeste - Cueva Unión)",
        text: "Alberga las formas K - Q. Sala secreta: Usar Piedra Agua (Water Stone) frente a la inscripción trasera."
    },
    ho_oh: {
        title: "Cámara de Ho-Oh (Noroeste - Cueva Unión)",
        text: "Alberga las formas W - Z. Sala secreta: Llevar a Ho-Oh de acompañante frente a la inscripción trasera."
    },
    secret_entrance: {
        title: "Sala Secreta de Entrada (Ruinas Alfa)",
        text: "Alberga a Unown ! (50%) y Unown ? (50%). Requiere registrar las 26 formas A-Z y abrir las 4 salas secretas tras los rompecabezas para abrir la trampilla en el suelo de la entrada."
    }
};

export const UNOWN_CHAMBER_HINTS = {
    // Ruinas Alfa (Johto - Gen 2)
    kabuto: {
        title: "Cámara de Kabuto (Entrada Principal)",
        text: "Alberga las formas A - K. Sala secreta: Usar Cuerda Huida (Escape Rope) frente a la inscripción trasera."
    },
    omanyte: {
        title: "Cámara de Omanyte (Noreste - Surf)",
        text: "Alberga las formas L - R. Sala secreta: Usar Piedra Agua (Water Stone) frente a la inscripción trasera."
    },
    aerodactyl: {
        title: "Cámara de Aerodactyl (Suroeste - Cueva Unión)",
        text: "Alberga las formas S - W. Sala secreta: Usar Destello (Flash) frente a la inscripción trasera."
    },
    ho_oh: {
        title: "Cámara de Ho-Oh (Noroeste - Cueva Unión)",
        text: "Alberga las formas X - Z. Sala secreta: Llevar a Ho-Oh de 1.º en el equipo frente a la inscripción trasera."
    },
    secret_entrance: {
        title: "Sala Secreta de Entrada (Ruinas Alfa)",
        text: "Alberga a Unown ! (50%) y Unown ? (50%). Requiere registrar las 26 formas A-Z y abrir las 4 salas secretas tras los rompecabezas para abrir la trampilla en el suelo de la entrada."
    },
    // Ruinas Sete / Cámaras Sete (Archi7 - Rojo Fuego / Verde Hoja)
    anemuna: {
        title: "Cámara Anémuna (Islote 1 - Sureste)",
        text: "Alberga a Unown A (99%) y Unown ? (1%). Requiere resolver el puzzle de la Llave Sete con Fuerza en Cañón Sétano."
    },
    tulipdos: {
        title: "Cámara Tulipdos (Islote 2)",
        text: "Alberga a Unown C (50%), D (30%), H (14%), U (5%) y O (1%). Requiere la Llave Sete."
    },
    trisante: {
        title: "Cámara Trisante (Islote 3)",
        text: "Alberga a Unown N (60%), S (30%), I (8%) y E (2%). Requiere la Llave Sete."
    },
    quarciso: {
        title: "Cámara Quarciso (Islote 4)",
        text: "Alberga a Unown P (40%), J (20%), L (20%), R (14%) y Q (6%). Requiere la Llave Sete."
    },
    hibinca: {
        title: "Cámara Hibinca (Islote 5)",
        text: "Alberga a Unown Y (40%), G (25%), T (20%), F (13%) y K (2%). Requiere la Llave Sete."
    },
    seiris: {
        title: "Cámara Seiris (Islote 6)",
        text: "Alberga a Unown V (50%), W (30%), X (10%), M (8%) y B (2%). Requiere la Llave Sete."
    },
    pasiete: {
        title: "Cámara Pasiete (Islote 7 - Norte de Seiris)",
        text: "Alberga a Unown Z (99%) y Unown ! (1%). Requiere la Llave Sete."
    },
    // Ruinas Sosiego (Sinnoh - Gen 4)
    friend: {
        title: "Ruta Central FRIEND (Ruinas Sosiego)",
        text: "Alberga las 6 letras de FRIEND (F, R, I, E, N, D), apareciendo al 100% en sus respectivas salas principales."
    },
    dead_ends: {
        title: "Salas Sin Salida (Ruinas Sosiego)",
        text: "Alberga las otras 20 formas del abecedario (5% cada una) al tomar escaleras secundarias que no siguen la ruta FRIEND."
    },
    secret: {
        title: "Cámara Superior Secreta (Ruinas Sosiego)",
        text: "Alberga a Unown ! (50%) y Unown ? (50%). Requiere registrar las 26 formas A-Z para que el Túnel Ruinamaniaco (Ruta 214) dé acceso a este balcón."
    }
};

