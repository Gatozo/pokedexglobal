/**
 * Pokédex Global - Reproductor de Sonidos y Gritos Pokémon (audio.js)
 */

export const AUDIO_PREFS_STORAGE_KEY = 'pokedex_audio_prefs';
export const DEFAULT_AUDIO_PREFERENCES = {
    muted: false,
    master_volume: 100,
    cries_volume: 60,
    music_volume: 50,
    sfx_volume: 70,
};

let currentCryAudio = null;
export let activeModalCryUrl = '';

function clampPercent(value, fallback) {
    const parsed = Number.parseInt(value, 10);
    if (!Number.isFinite(parsed)) return fallback;
    return Math.max(0, Math.min(100, parsed));
}

export function getAudioPreferences() {
    try {
        const raw = localStorage.getItem(AUDIO_PREFS_STORAGE_KEY);
        if (!raw) return { ...DEFAULT_AUDIO_PREFERENCES };
        const parsed = JSON.parse(raw);
        return {
            muted: Boolean(parsed.muted),
            master_volume: clampPercent(parsed.master_volume, DEFAULT_AUDIO_PREFERENCES.master_volume),
            cries_volume: clampPercent(parsed.cries_volume, DEFAULT_AUDIO_PREFERENCES.cries_volume),
            music_volume: clampPercent(parsed.music_volume, DEFAULT_AUDIO_PREFERENCES.music_volume),
            sfx_volume: clampPercent(parsed.sfx_volume, DEFAULT_AUDIO_PREFERENCES.sfx_volume),
        };
    } catch {
        return { ...DEFAULT_AUDIO_PREFERENCES };
    }
}

export function getEffectiveVolume(channel = 'cries') {
    const prefs = getAudioPreferences();
    if (prefs.muted) return 0;
    const channelMap = {
        cries: prefs.cries_volume,
        music: prefs.music_volume,
        sfx: prefs.sfx_volume,
    };
    const channelVolume = channelMap[channel] ?? prefs.cries_volume;
    const linear = Math.max(0, Math.min(1, (prefs.master_volume / 100) * (channelVolume / 100)));
    // Curva cuadrática para compensar la percepción logarítmica del oído humano
    return linear * linear;
}

export function setActiveModalCryUrl(url) {
    activeModalCryUrl = url || '';
    globalThis.__pokedexActiveModalCryUrl = activeModalCryUrl;
}

export function playPokemonCry(cryUrl, btnElem) {
    if (!cryUrl) return;
    const volume = getEffectiveVolume('cries');
    if (volume <= 0) return;

    try {
        if (currentCryAudio) {
            currentCryAudio.pause();
            currentCryAudio.currentTime = 0;
        }
        currentCryAudio = new Audio(cryUrl);
        currentCryAudio.volume = volume;
        currentCryAudio.play().catch(err => console.log("Audio play error:", err));

        if (btnElem) {
            btnElem.classList.add('text-amber-400', 'scale-125');
            setTimeout(() => {
                btnElem.classList.remove('text-amber-400', 'scale-125');
            }, 400);
        }
    } catch (err) {
        console.error("Error al reproducir audio:", err);
    }
}

export function playModalCry(btnElem) {
    const activeEntryCry = globalThis.__activeModalEntryId
        ? document.querySelector(`#card-${globalThis.__activeModalEntryId} [data-cry-url]`)?.dataset?.cryUrl
        : '';
    const cryUrl = activeModalCryUrl
        || globalThis.__pokedexActiveModalCryUrl
        || btnElem?.dataset?.cryUrl
        || activeEntryCry
        || '';
    if (cryUrl) {
        playPokemonCry(cryUrl, btnElem);
    }
}
