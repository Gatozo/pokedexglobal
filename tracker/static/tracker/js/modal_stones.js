/**
 * Pokédex Global - Modal de Ubicaciones de Piedras y Objetos Evolutivos (modal_stones.js)
 */

import { currentGameSlug, currentGameDisplayName, config } from './state.js';
import { 
    setModalUrlHash, 
    syncUrlToCurrentOpenModal, 
    releaseScrollIfNoModalOpen, 
    lockModalScroll,
    bringModalToFront,
    registerModalClose
} from './url_sync.js';

const _stonesCatalogCache = new Map();
const _stonesFetchInFlight = new Map();
let _stoneModalRequestToken = 0;

function getCleanGameSlug(gameSlug) {
    return (gameSlug || currentGameSlug || '').replace('_national', '').trim();
}

export function prefetchStonesCatalog(gameSlug) {
    const cleanSlug = getCleanGameSlug(gameSlug);
    if (!cleanSlug) return Promise.resolve({});
    if (_stonesCatalogCache.has(cleanSlug)) {
        return Promise.resolve(_stonesCatalogCache.get(cleanSlug));
    }
    if (_stonesFetchInFlight.has(cleanSlug)) {
        return _stonesFetchInFlight.get(cleanSlug);
    }

    const url = (cleanSlug === getCleanGameSlug(currentGameSlug) && config.stonesApiUrl)
        ? config.stonesApiUrl
        : `/api/catalog/${encodeURIComponent(cleanSlug)}/stones/`;

    const req = fetch(url)
        .then(res => {
            if (!res.ok) throw new Error(`HTTP ${res.status}`);
            return res.json();
        })
        .then(data => {
            const safeData = data && typeof data === 'object' ? data : {};
            _stonesCatalogCache.set(cleanSlug, safeData);
            return safeData;
        })
        .catch(err => {
            console.warn('Error al cargar catálogo de piedras evolutivas:', err);
            return {};
        })
        .finally(() => {
            _stonesFetchInFlight.delete(cleanSlug);
        });

    _stonesFetchInFlight.set(cleanSlug, req);
    return req;
}

const TRADE_EVOLUTION_SLUGS = new Set([
    'kings-rock', 'metal-coat', 'dragon-scale', 'up-grade', 'deep-sea-tooth', 'deep-sea-scale',
    'protector', 'electirizer', 'magmarizer', 'dubious-disc', 'reaper-cloth', 'prism-scale',
    'sachet', 'whipped-dream',
]);

function getStoneCategory(stone, stoneSlug) {
    if (stone.category === 'fossil' || stoneSlug.includes('fossil') || stoneSlug === 'old-amber') {
        return 'fossil';
    }
    if (stone.category === 'incense' || stoneSlug.includes('incense')) {
        return 'incense';
    }
    if (stone.category === 'trade' || TRADE_EVOLUTION_SLUGS.has(stoneSlug)) {
        return 'trade';
    }
    if (stoneSlug.endsWith('-stone')) {
        return 'stone';
    }
    return 'special';
}

export async function openStoneModal(stoneSlug, stoneName, updateHistory = true) {
    if (!stoneSlug) return;
    const reqToken = ++_stoneModalRequestToken;
    const cleanGameSlug = getCleanGameSlug(currentGameSlug);

    // Abrir el modal de inmediato con los datos básicos mientras carga el JSON si aún no está en caché
    const modal = document.getElementById('stone-location-modal');
    const modalCard = document.getElementById('stone-modal-card');
    const stoneTitle = document.getElementById('stone-modal-name');
    const headerIcon = document.getElementById('stone-modal-icon-header');
    const stoneImg = document.getElementById('stone-modal-img');
    const badgeName = document.getElementById('stone-modal-badge-name');
    const descEl = document.getElementById('stone-modal-description');
    const locContainer = document.getElementById('stone-modal-locations-list');
    const notesSection = document.getElementById('stone-modal-notes-section');
    const scrollBody = document.getElementById('stone-modal-scroll-body');
    if (scrollBody) scrollBody.scrollTop = 0;

    const fallbackName = stoneName || stoneSlug.replace(/-/g, ' ').toUpperCase();
    const fallbackIcon = `/media/items/${stoneSlug}.png`;
    if (stoneTitle) stoneTitle.textContent = fallbackName.toUpperCase();
    if (headerIcon) headerIcon.src = fallbackIcon;
    if (stoneImg) stoneImg.src = fallbackIcon;
    if (badgeName) badgeName.textContent = fallbackName;

    if (!_stonesCatalogCache.has(cleanGameSlug)) {
        if (descEl) descEl.textContent = '';
        if (notesSection) notesSection.classList.add('hidden');
        if (locContainer) {
            locContainer.innerHTML = '<div class="p-3 text-xs text-slate-500 font-bold bg-slate-50 rounded-lg border border-slate-200">Cargando ubicaciones...</div>';
        }
    }

    if (modal) {
        modal.style.display = 'flex';
        modal.classList.remove('hidden', 'opacity-0', 'pointer-events-none');
        modal.classList.add('opacity-100', 'pointer-events-auto');
        bringModalToFront(modal);
    }
    if (modalCard) {
        modalCard.classList.remove('scale-95');
        modalCard.classList.add('scale-100');
    }
    if (updateHistory) {
        setModalUrlHash('objeto-' + stoneSlug);
    }

    const catalog = _stonesCatalogCache.has(cleanGameSlug)
        ? _stonesCatalogCache.get(cleanGameSlug)
        : await prefetchStonesCatalog(cleanGameSlug);

    if (reqToken !== _stoneModalRequestToken) return;

    const stone = (catalog && catalog[stoneSlug]) || {};
    const name = stone.name_es || stoneName || stoneSlug.replace(/-/g, ' ').toUpperCase();
    const iconUrl = stone.icon_url || `/media/items/${stoneSlug}.png`;
    const desc = stone.description_es || 'Objeto evolutivo especial.';
    const isPurchasable = stone.is_purchasable;
    const price = stone.price;
    const category = getStoneCategory(stone, stoneSlug);

    // 1. Textos y cabecera
    if (stoneTitle) stoneTitle.textContent = name.toUpperCase();
    if (headerIcon) headerIcon.src = iconUrl;

    const categoryBadges = {
        fossil: 'Fósil Restaurable',
        incense: 'Incienso Especial',
        trade: 'Objeto de Intercambio',
        stone: 'Piedra Evolutiva',
        special: 'Objeto Evolutivo',
    };
    const guideTypes = {
        fossil: 'fósiles y restauración',
        incense: 'inciensos y crianza especial',
        trade: 'objetos de intercambio',
        stone: 'piedras evolutivas',
        special: 'objetos especiales',
    };

    const catBadge = document.getElementById('stone-modal-category-badge');
    if (catBadge) {
        catBadge.textContent = `${categoryBadges[category]} • ${currentGameDisplayName.toUpperCase()}`;
    }

    const footerText = document.getElementById('stone-modal-footer-text');
    if (footerText) {
        footerText.textContent = `Guía de ${guideTypes[category]} • ${currentGameDisplayName}`;
    }

    // 2. Ficha del objeto
    if (stoneImg) stoneImg.src = iconUrl;
    if (badgeName) badgeName.textContent = name;
    if (descEl) descEl.textContent = `"${desc}"`;

    // Discriminación de compra en tienda según la versión activa (solo en Kanto Gen 1 y RF/VH se compran en tiendas)
    const gamesSellingStones = ['red', 'blue', 'yellow', 'firered', 'leafgreen'];
    const isPurchasableInCurrentGame = isPurchasable && gamesSellingStones.includes(cleanGameSlug);

    const priceBadge = document.getElementById('stone-modal-price-badge');
    if (priceBadge) {
        const isFossil = stone.category === 'fossil' || stoneSlug.includes('fossil') || stoneSlug === 'old-amber';
        if (isFossil) {
            priceBadge.className = 'border border-amber-950 bg-amber-200 text-amber-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
            priceBadge.textContent = 'Fósil Restaurable';
        } else if (isPurchasableInCurrentGame) {
            priceBadge.className = 'border border-emerald-950 bg-emerald-200 text-emerald-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
            priceBadge.textContent = price ? `En tienda: ${price.toLocaleString('es-ES')} ₽` : 'Compra en tienda';
        } else if (['black', 'white', 'black-2', 'white-2', 'black2', 'white2'].includes(cleanGameSlug)) {
            if (stoneSlug.endsWith('-incense')) {
                priceBadge.className = 'border border-emerald-950 bg-emerald-200 text-emerald-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Mercado Fayenza: 9 600 ₽';
            } else if (['razor-claw', 'razor-fang'].includes(stoneSlug)) {
                priceBadge.className = 'border border-sky-950 bg-sky-200 text-sky-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                if (['black-2', 'white-2', 'black2', 'white2'].includes(cleanGameSlug)) {
                    priceBadge.textContent = 'Metro Batalla / PWT (8 PB)';
                } else {
                    priceBadge.textContent = 'Metro Batalla (48 PB)';
                }
            } else if (stoneSlug.endsWith('-stone')) {
                priceBadge.className = 'border border-sky-950 bg-sky-200 text-sky-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                if (cleanGameSlug === 'white') {
                    priceBadge.textContent = 'Nubes de polvo / Bosque Blanco';
                } else if (cleanGameSlug === 'black') {
                    priceBadge.textContent = 'Nubes de polvo / Ciudad Negra';
                } else if (stoneSlug === 'oval-stone') {
                    priceBadge.textContent = ['black-2', 'black2'].includes(cleanGameSlug)
                        ? 'Nubes de polvo / Festival Nexo'
                        : 'Nubes de polvo / Bosque Blanco';
                } else {
                    priceBadge.textContent = 'Nubes de polvo / Galería Unión';
                }
            } else {
                priceBadge.className = 'border border-amber-950 bg-amber-200 text-amber-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Objeto Especial';
            }
        } else if (['razor-claw', 'razor-fang'].includes(stoneSlug) && ['diamond', 'pearl', 'platinum', 'heartgold', 'soulsilver'].includes(cleanGameSlug)) {
            priceBadge.className = 'border border-sky-950 bg-sky-200 text-sky-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
            priceBadge.textContent = 'Frente de Batalla (48 PB)';
        } else if (['x', 'y'].includes(cleanGameSlug)) {
            if (['fire-stone', 'water-stone', 'leaf-stone'].includes(stoneSlug)) {
                priceBadge.className = 'border border-emerald-950 bg-emerald-200 text-emerald-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Boutique Piedra: 2 100 ₽';
            } else if (stoneSlug.endsWith('-incense')) {
                priceBadge.className = 'border border-emerald-950 bg-emerald-200 text-emerald-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Ciudad Témpera: 9 600 ₽';
            } else if (['sachet', 'whipped-dream', 'protector', 'electirizer', 'magmarizer', 'dubious-disc', 'reaper-cloth', 'up-grade'].includes(stoneSlug)) {
                priceBadge.className = 'border border-sky-950 bg-sky-200 text-sky-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Mansión Batalla (32 PB)';
            } else if (['razor-claw', 'razor-fang'].includes(stoneSlug)) {
                priceBadge.className = 'border border-sky-950 bg-sky-200 text-sky-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Mansión Batalla (48 PB)';
            } else if (['moon-stone', 'sun-stone', 'thunder-stone', 'shiny-stone', 'dusk-stone', 'dawn-stone'].includes(stoneSlug)) {
                priceBadge.className = 'border border-sky-950 bg-sky-200 text-sky-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Superentrenamiento / Kalos';
            } else {
                priceBadge.className = 'border border-amber-950 bg-amber-200 text-amber-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
                priceBadge.textContent = 'Objeto Especial';
            }
        } else {
            priceBadge.className = 'border border-amber-950 bg-amber-200 text-amber-950 text-[10px] font-extrabold uppercase px-1.5 py-0.5 rounded shadow-sm leading-tight';
            priceBadge.textContent = 'Objeto Limitado';
        }
    }

    // 3. Localizaciones y notas de versión para la versión actual
    const notesContainer = document.getElementById('stone-modal-notes-list');
    const gamesMap = stone.games || {};
    const allEntries = gamesMap[cleanGameSlug] || gamesMap[currentGameSlug] || [];
    const locations = allEntries.filter(loc => !loc.is_note && loc.area !== 'Nota de versión');
    const versionNotes = allEntries.filter(loc => loc.is_note || loc.area === 'Nota de versión');

    if (locContainer) {
        locContainer.innerHTML = '';

        if (locations.length === 0) {
            const emptyMsg = document.createElement('div');
            emptyMsg.className = 'p-3 text-xs text-slate-500 font-semibold italic bg-slate-50 rounded-lg border border-slate-200';
            emptyMsg.textContent = 'Sin ubicaciones específicas registradas para esta edición.';
            locContainer.appendChild(emptyMsg);
        } else {
            locations.forEach((loc, index) => {
                const locItem = document.createElement('div');
                locItem.className = 'bg-white border-2 border-slate-950 rounded-xl p-2.5 shadow-[1.5px_1.5px_0px_0px_#0f172a] flex items-start gap-2.5';

                const numBadge = document.createElement('span');
                numBadge.className = 'hidden sm:flex w-6 h-6 rounded-full bg-amber-300 border border-slate-950 font-black text-xs text-slate-950 items-center justify-center shrink-0 mt-0.5 shadow-sm';
                numBadge.textContent = String(index + 1);

                const body = document.createElement('div');
                body.className = 'space-y-1 min-w-0 flex-1';

                const heading = document.createElement('h5');
                heading.className = 'text-xs font-black text-slate-900 uppercase flex items-center gap-1.5 leading-snug';
                const numBadgeMobile = document.createElement('span');
                numBadgeMobile.className = 'sm:hidden w-5 h-5 rounded-full bg-amber-300 border border-slate-950 font-black text-[11px] text-slate-950 inline-flex items-center justify-center shrink-0 shadow-sm';
                numBadgeMobile.textContent = String(index + 1);
                const mapIcon = document.createElement('img');
                mapIcon.src = '/media/items/town-map.png';
                mapIcon.alt = '';
                mapIcon.className = 'w-3.5 h-3.5 object-contain pixel-art inline-block shrink-0';
                heading.appendChild(numBadgeMobile);
                heading.appendChild(mapIcon);
                heading.appendChild(document.createTextNode(loc.area || ''));

                const detailP = document.createElement('p');
                detailP.className = 'text-[11px] text-slate-600 font-medium leading-relaxed';
                detailP.textContent = loc.detail || '';

                body.appendChild(heading);
                body.appendChild(detailP);

                if (Array.isArray(loc.extra_areas) && loc.extra_areas.length > 0) {
                    const toggleBtn = document.createElement('button');
                    toggleBtn.type = 'button';
                    toggleBtn.className = 'inline-flex items-center gap-1.5 min-h-[36px] sm:min-h-0 px-2.5 py-1 sm:px-0 sm:py-0 sm:pt-0.5 rounded-lg sm:rounded-none border border-sky-300 sm:border-0 bg-sky-50 sm:bg-transparent hover:bg-sky-100 sm:hover:bg-transparent text-[11px] font-black uppercase text-sky-700 hover:text-sky-900 cursor-pointer select-none transition-colors';
                    toggleBtn.setAttribute('aria-expanded', 'false');

                    const labelText = loc.extra_label || `Ver las ${loc.extra_areas.length} zonas posibles`;
                    const labelSpan = document.createElement('span');
                    labelSpan.textContent = labelText;

                    const chevron = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
                    chevron.setAttribute('class', 'w-3.5 h-3.5 transition-transform duration-150 shrink-0');
                    chevron.setAttribute('fill', 'none');
                    chevron.setAttribute('stroke', 'currentColor');
                    chevron.setAttribute('viewBox', '0 0 24 24');
                    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
                    path.setAttribute('stroke-linecap', 'round');
                    path.setAttribute('stroke-linejoin', 'round');
                    path.setAttribute('stroke-width', '2.5');
                    path.setAttribute('d', 'M19 9l-7 7-7-7');
                    chevron.appendChild(path);

                    toggleBtn.appendChild(labelSpan);
                    toggleBtn.appendChild(chevron);

                    const extraList = document.createElement('div');
                    extraList.className = 'hidden mt-1.5 pt-1.5 border-t border-slate-200 flex flex-wrap gap-1';
                    loc.extra_areas.forEach(areaName => {
                        const chip = document.createElement('span');
                        chip.className = 'px-1.5 py-0.5 rounded bg-slate-100 border border-slate-300 text-[10px] font-bold text-slate-700';
                        chip.textContent = areaName;
                        extraList.appendChild(chip);
                    });

                    toggleBtn.addEventListener('click', () => {
                        const willOpen = extraList.classList.contains('hidden');
                        extraList.classList.toggle('hidden', !willOpen);
                        chevron.classList.toggle('rotate-180', willOpen);
                        toggleBtn.setAttribute('aria-expanded', willOpen ? 'true' : 'false');
                        labelSpan.textContent = willOpen ? 'Ocultar zonas' : labelText;
                    });

                    body.appendChild(toggleBtn);
                    body.appendChild(extraList);
                }

                locItem.appendChild(numBadge);
                locItem.appendChild(body);
                locContainer.appendChild(locItem);
            });
        }
    }

    if (notesSection && notesContainer) {
        notesContainer.innerHTML = '';
        if (versionNotes.length === 0) {
            notesSection.classList.add('hidden');
        } else {
            notesSection.classList.remove('hidden');
            versionNotes.forEach(note => {
                const noteCard = document.createElement('div');
                noteCard.className = 'bg-amber-50/90 border-2 border-slate-950 rounded-xl p-2.5 shadow-[1.5px_1.5px_0px_0px_#0f172a] flex items-start gap-2.5';

                const iconWrap = document.createElement('div');
                iconWrap.className = 'w-6 h-6 flex items-center justify-center shrink-0 mt-0.5';
                const noteIcon = document.createElement('img');
                noteIcon.src = '/media/items/rule-book.png';
                noteIcon.alt = '';
                noteIcon.className = 'w-5 h-5 object-contain pixel-art drop-shadow-sm';
                iconWrap.appendChild(noteIcon);

                const body = document.createElement('div');
                body.className = 'space-y-0.5 min-w-0 flex-1';

                const heading = document.createElement('h5');
                heading.className = 'text-xs font-black text-slate-900 uppercase';
                heading.textContent = note.area || 'Nota de versión';

                const detailP = document.createElement('p');
                detailP.className = 'text-[11px] text-slate-700 font-medium';
                detailP.textContent = note.detail || '';

                body.appendChild(heading);
                body.appendChild(detailP);
                noteCard.appendChild(iconWrap);
                noteCard.appendChild(body);
                notesContainer.appendChild(noteCard);
            });
        }
    }
}

export function closeStoneModal(syncUrl = true) {
    const modal = document.getElementById('stone-location-modal');
    const modalCard = document.getElementById('stone-modal-card');
    if (modal) {
        modal.classList.remove('backdrop-blur-sm', 'opacity-100', 'pointer-events-auto');
        modal.classList.add('hidden', 'opacity-0', 'pointer-events-none');
        modal.style.display = 'none';
        registerModalClose(modal);
    }
    if (modalCard) {
        modalCard.classList.remove('scale-100');
        modalCard.classList.add('scale-95');
    }
    if (syncUrl) syncUrlToCurrentOpenModal();
}

export function handleStoneModalBackdropClick(e) {
    if (e.target.id === 'stone-location-modal') {
        closeStoneModal();
    }
}
