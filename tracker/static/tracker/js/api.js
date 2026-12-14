/**
 * Pokédex Global - Módulo de Red y API (api.js)
 * Manejo de CSRF tokens y peticiones asíncronas hacia los endpoints de Django.
 */

export function getCsrfToken() {
    const input = document.querySelector('[name=csrfmiddlewaretoken]');
    return input ? input.value : '';
}

export async function postJson(url, data) {
    const response = await fetch(url, {
        method: 'POST',
        headers: {
            'Content-Type': 'application/json',
            'X-CSRFToken': getCsrfToken(),
        },
        body: JSON.stringify(data)
    });
    if (!response.ok) {
        throw new Error(`HTTP error ${response.status} en ${url}`);
    }
    return await response.json();
}

const _lazyModalInFlight = new Map();

export function clearLazyModalCache() {
    _lazyModalInFlight.clear();
}

function buildLazyModalUrl(partialParam) {
    const url = new URL(window.location.pathname, window.location.origin);
    url.searchParams.set('partial', partialParam);
    return url.toString();
}

export function prefetchLazyModal(slotKey, modalId, partialParam) {
    if (document.getElementById(modalId)) {
        return Promise.resolve(true);
    }
    const requestPath = window.location.pathname;
    const cacheKey = `${requestPath}::${slotKey}`;
    if (_lazyModalInFlight.has(cacheKey)) {
        return _lazyModalInFlight.get(cacheKey);
    }

    const req = fetch(buildLazyModalUrl(partialParam), {
        headers: { 'X-Requested-With': 'XMLHttpRequest' },
    })
        .then(res => {
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return res.text();
        })
        .then(html => {
            if (window.location.pathname !== requestPath) {
                return false;
            }
            if (!html || !html.trim()) {
                return false;
            }
            if (!document.getElementById(modalId)) {
                const container = document.getElementById('pokedex-mode-modals');
                if (!container) return false;
                const slot = document.createElement('div');
                slot.dataset.lazyModalSlot = slotKey;
                slot.innerHTML = html;
                container.appendChild(slot);
            }
            return Boolean(document.getElementById(modalId));
        })
        .catch(err => {
            console.warn(`Error al cargar modal bajo demanda (${partialParam}):`, err);
            return false;
        })
        .finally(() => {
            _lazyModalInFlight.delete(cacheKey);
        });

    _lazyModalInFlight.set(cacheKey, req);
    return req;
}

export async function ensureLazyModal(slotKey, modalId, partialParam) {
    if (document.getElementById(modalId)) {
        return true;
    }
    return await prefetchLazyModal(slotKey, modalId, partialParam);
}
