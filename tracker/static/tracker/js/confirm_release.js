/**
 * Pokédex Global - Confirmación de Seguridad al Liberar (confirm_release.js)
 * Muestra una alerta modal cómic antes de desmarcar un Pokémon o forma de Unown capturada.
 */

import { config } from './state.js';
import { bringModalToFront, registerModalClose } from './url_sync.js';

let _pendingResolve = null;

export function isReleaseConfirmationEnabled() {
    const runtimeCfg = (typeof window !== 'undefined' && window.POKEDEX_CONFIG) || config;
    return Boolean(runtimeCfg.confirmRelease);
}

export function isConfirmReleaseModalOpen() {
    const modal = document.getElementById('confirm-release-modal');
    return Boolean(modal && !modal.classList.contains('opacity-0') && !modal.classList.contains('hidden'));
}

export function resolveReleaseConfirmation(confirmed) {
    const modal = document.getElementById('confirm-release-modal');
    const card = document.getElementById('confirm-release-modal-card');

    if (modal) {
        modal.classList.remove('opacity-100', 'pointer-events-auto');
        modal.classList.add('hidden', 'opacity-0', 'pointer-events-none');
        modal.style.display = 'none';
        registerModalClose(modal);
    }
    if (card) {
        card.classList.remove('scale-100');
        card.classList.add('scale-95');
    }

    if (_pendingResolve) {
        const resolver = _pendingResolve;
        _pendingResolve = null;
        resolver(Boolean(confirmed));
    }
}

export function requestReleaseConfirmation({
    name = 'este Pokémon',
    number = '',
    spriteSrc = '',
    isShiny = false,
    isPixelArt = false,
    customMessage = '',
    customSubtext = '',
} = {}) {
    const modal = document.getElementById('confirm-release-modal');
    const card = document.getElementById('confirm-release-modal-card');
    const msgEl = document.getElementById('confirm-release-message');
    const subEl = document.getElementById('confirm-release-subtext');
    const spriteWrap = document.getElementById('confirm-release-sprite-wrap');
    const spriteEl = document.getElementById('confirm-release-sprite');
    const cancelBtn = document.getElementById('confirm-release-cancel-btn');
    const acceptBtn = document.getElementById('confirm-release-accept-btn');
    const closeBtn = document.getElementById('confirm-release-close-btn');

    if (!modal || !cancelBtn || !acceptBtn) {
        const fallbackMsg = customMessage || `¿Estás seguro de querer liberar a ${name}?`;
        return Promise.resolve(window.confirm(fallbackMsg));
    }

    if (_pendingResolve) {
        resolveReleaseConfirmation(false);
    }

    const numLabel = number ? ` (#${String(number).padStart(3, '0')})` : '';
    const shinyLabel = isShiny ? ' variocolor' : '';
    if (msgEl) {
        msgEl.textContent = customMessage || `¿Estás seguro de querer liberar a ${name}${numLabel}${shinyLabel}?`;
    }
    if (subEl) {
        subEl.textContent = customSubtext || (isShiny
            ? 'Dejará de estar registrado como variocolor capturado en esta Pokédex.'
            : 'Dejará de estar marcado como capturado en esta Pokédex.');
    }

    if (spriteWrap && spriteEl) {
        if (spriteSrc) {
            spriteEl.src = spriteSrc;
            spriteEl.alt = name;
            spriteEl.classList.toggle('pixel-art', Boolean(isPixelArt));
            spriteWrap.classList.remove('hidden');
        } else {
            spriteEl.src = '';
            spriteWrap.classList.add('hidden');
        }
    }

    if (!modal.dataset.boundEvents) {
        modal.dataset.boundEvents = '1';
        cancelBtn.addEventListener('click', () => resolveReleaseConfirmation(false));
        closeBtn?.addEventListener('click', () => resolveReleaseConfirmation(false));
        acceptBtn.addEventListener('click', () => resolveReleaseConfirmation(true));
        modal.addEventListener('click', (ev) => {
            if (ev.target === modal) {
                resolveReleaseConfirmation(false);
            }
        });
    }

    modal.style.display = 'flex';
    modal.classList.remove('hidden', 'opacity-0', 'pointer-events-none');
    modal.classList.add('opacity-100', 'pointer-events-auto');
    bringModalToFront(modal);
    if (card) {
        card.classList.remove('scale-95');
        card.classList.add('scale-100');
    }

    requestAnimationFrame(() => {
        cancelBtn.focus();
    });

    return new Promise((resolve) => {
        _pendingResolve = resolve;
    });
}
