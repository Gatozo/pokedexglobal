/**
 * Pokédex Global - Cambio SPA entre Pokédex Regional y Nacional (pokedex_mode.js)
 * Carga parcial sin recarga completa del documento, caché en memoria con invalidación,
 * prefetch en hover y transición limpia reutilizando el indicador de carga.
 */

import { state, syncPokedexModeState } from './state.js';
import { clearLazyModalCache } from './api.js';
import { setSpriteStyle, applyShinydexMode } from './cards.js';
import { resetFilterStateMemory, restoreFilterState, updateFilterUI, filterCards } from './filters.js';
import { initNationalGenerationBar, destroyNationalGenerationBar } from './national_bar.js';
import { closeExclusivesModal } from './modal_exclusives.js?v=20261214_excl_layout';
import { closeTransfersModal } from './modal_transfers.js';
import { closeUnownModal } from './modal_unown.js';
import { closePokemonModal } from './modal_comic.js';
import { closeStoneModal } from './modal_stones.js';

const _modeCache = new Map();
const _prefetchInFlight = new Map();
let _activeAbortController = null;
let _currentRequestId = 0;
let _activePathname = window.location.pathname;
let _activePokedexSlug = (window.POKEDEX_CONFIG && window.POKEDEX_CONFIG.pokedexSlug) || '';

export function getActivePokedexPathname() {
    return _activePathname;
}

function getNavSlugForPath(targetPath) {
    const link = Array.from(document.querySelectorAll('#pokedex-mode-switch a'))
        .find(a => normalizePathname(a.href) === targetPath);
    return link ? (link.dataset.pokedexSlug || '') : '';
}

export function invalidatePokedexModeCache() {
    _modeCache.clear();
    _prefetchInFlight.clear();
}

function normalizePathname(rawUrl) {
    try {
        return new URL(rawUrl, window.location.origin).pathname;
    } catch (e) {
        return window.location.pathname;
    }
}

function buildPartialUrl(targetUrl) {
    const url = new URL(targetUrl, window.location.origin);
    url.searchParams.set('partial', 'pokedex_mode');
    return url.toString();
}

function updateModeSwitchUI(targetPathname) {
    const nav = document.getElementById('pokedex-mode-switch');
    if (!nav) return;

    const activeCls = ['bg-amber-400', 'text-slate-950', 'shadow-xs'];
    const inactiveCls = ['text-slate-300', 'hover:text-white', 'hover:bg-slate-700/70'];

    nav.querySelectorAll('a').forEach(link => {
        const linkPath = normalizePathname(link.href);
        const isTarget = linkPath === targetPathname;
        if (isTarget) {
            link.classList.remove(...inactiveCls);
            link.classList.add(...activeCls);
            link.setAttribute('aria-current', 'page');
        } else {
            link.classList.remove(...activeCls);
            link.classList.add(...inactiveCls);
            link.removeAttribute('aria-current');
        }
    });
}

function closeOpenModalsBeforeSwitch() {
    try { closePokemonModal(false); } catch (e) {}
    try { closeStoneModal(false); } catch (e) {}
    try { closeExclusivesModal(false); } catch (e) {}
    try { closeTransfersModal(false); } catch (e) {}
    try { closeUnownModal(false); } catch (e) {}
}

export function prefetchPokedexMode(targetUrl) {
    const targetPath = normalizePathname(targetUrl);
    const targetSlug = getNavSlugForPath(targetPath);
    if (!targetPath || targetPath === _activePathname || (targetSlug && targetSlug === _activePokedexSlug)) {
        return null;
    }
    if (_modeCache.has(targetPath)) return Promise.resolve(_modeCache.get(targetPath));
    if (_prefetchInFlight.has(targetPath)) return _prefetchInFlight.get(targetPath);

    const req = fetch(buildPartialUrl(targetUrl), {
        headers: { 'X-Requested-With': 'XMLHttpRequest' }
    })
        .then(resp => {
            if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
            return resp.json();
        })
        .then(payload => {
            _modeCache.set(targetPath, payload);
            return payload;
        })
        .catch(() => null)
        .finally(() => {
            _prefetchInFlight.delete(targetPath);
        });

    _prefetchInFlight.set(targetPath, req);
    return req;
}

export async function switchPokedexMode(targetUrl, ev = null, pushState = true) {
    if (ev) {
        if (ev.metaKey || ev.ctrlKey || ev.shiftKey || ev.altKey || ev.button !== 0) {
            return true;
        }
        ev.preventDefault();
    }

    const targetParsed = new URL(targetUrl, window.location.origin);
    const targetPath = targetParsed.pathname;
    const targetSlug = getNavSlugForPath(targetPath);

    if ((targetPath === _activePathname || (targetSlug && targetSlug === _activePokedexSlug)) && pushState) {
        return false;
    }

    const heroShell = document.getElementById('pokedex-hero-shell');
    const modalsContainer = document.getElementById('pokedex-mode-modals');
    const grid = document.getElementById('pokemon-grid');
    if (!heroShell || !modalsContainer || !grid) {
        window.location.href = targetParsed.toString();
        return false;
    }

    const requestId = ++_currentRequestId;
    if (_activeAbortController) {
        _activeAbortController.abort();
        _activeAbortController = null;
    }

    const navLink = Array.from(document.querySelectorAll('#pokedex-mode-switch a'))
        .find(a => normalizePathname(a.href) === targetPath);
    const targetIsNational = navLink
        ? navLink.dataset.isNational === 'true'
        : targetPath.endsWith('/national/');

    // Actualización optimista inmediata del switch superior
    updateModeSwitchUI(targetPath);

    // Mostrar el indicador limpio únicamente si la carga supera 120ms (evita parpadeo en caché/prefetch)
    let loadingShown = false;
    const loadingTimer = setTimeout(() => {
        if (requestId !== _currentRequestId) return;
        loadingShown = true;
        const label = document.getElementById('pokedex-loading-label');
        if (label) {
            label.textContent = targetIsNational
                ? 'Cargando Pokédex Nacional...'
                : 'Cargando Pokédex Regional...';
        }
        document.documentElement.classList.remove('pokedex-filters-revealed');
        document.documentElement.classList.add('pokedex-switching-mode');
    }, 120);

    try {
        let payload = _modeCache.get(targetPath);
        if (!payload && _prefetchInFlight.has(targetPath)) {
            payload = await _prefetchInFlight.get(targetPath);
        }

        if (!payload) {
            _activeAbortController = new AbortController();
            const resp = await fetch(buildPartialUrl(targetParsed.toString()), {
                headers: { 'X-Requested-With': 'XMLHttpRequest' },
                signal: _activeAbortController.signal,
            });
            if (!resp.ok) {
                throw new Error(`HTTP ${resp.status}`);
            }
            payload = await resp.json();
            _modeCache.set(targetPath, payload);
        }

        if (requestId !== _currentRequestId) return false;

        closeOpenModalsBeforeSwitch();
        destroyNationalGenerationBar();

        document.documentElement.classList.remove('pokedex-filters-revealed');
        heroShell.innerHTML = payload.heroHtml;
        modalsContainer.innerHTML = payload.modalsHtml;
        clearLazyModalCache();
        grid.innerHTML = payload.gridHtml;

        syncPokedexModeState(payload);
        _activePathname = targetPath;
        _activePokedexSlug = payload.pokedexSlug || targetSlug || _activePokedexSlug;

        if (payload.title) {
            document.title = payload.title;
        }

        if (pushState) {
            const cleanUrl = `${targetParsed.pathname}${targetParsed.search}`;
            history.pushState({ pokedexUrl: cleanUrl }, payload.title || document.title, cleanUrl);
        }

        if (payload.isNational) {
            initNationalGenerationBar();
        }

        resetFilterStateMemory();
        restoreFilterState();
        updateFilterUI();

        if (state.currentSpriteStyle) {
            setSpriteStyle(state.currentSpriteStyle);
        }
        applyShinydexMode(state.isShinydexMode, { skipFilter: true });
        await filterCards();

        await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
        if (requestId !== _currentRequestId) return false;

        document.documentElement.classList.add('pokedex-filters-revealed');
    } catch (err) {
        if (err && err.name === 'AbortError') {
            return false;
        }
        console.error('Error al alternar modo de Pokédex:', err);
        window.location.href = targetParsed.toString();
    } finally {
        clearTimeout(loadingTimer);
        if (requestId === _currentRequestId) {
            _activeAbortController = null;
            document.documentElement.classList.remove('pokedex-switching-mode');
            const label = document.getElementById('pokedex-loading-label');
            if (label && loadingShown) {
                label.textContent = 'Aplicando filtros...';
            }
        }
    }

    return false;
}

export function initPokedexModeSwitcher() {
    const nav = document.getElementById('pokedex-mode-switch');
    if (!nav) return;

    _activePathname = window.location.pathname;
    nav.querySelectorAll('a').forEach(link => {
        link.addEventListener('mouseenter', () => prefetchPokedexMode(link.href));
        link.addEventListener('focus', () => prefetchPokedexMode(link.href));
    });
}
