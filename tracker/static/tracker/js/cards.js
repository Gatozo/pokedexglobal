/**
 * Pokédex Global - Módulo de Tarjetas y Capturas (cards.js)
 * Sincronización de tarjetas de Pokémon, progreso global, modo Shinydex y estilos de sprite (Retro/Moderno).
 */

import { state, currentGameSlug, THEME_ACTIVE_BTN, THEME_STATUS_CAUGHT_CLASS, THEME_UNCAUGHT_BTN, THEME_CAUGHT_BTN, getActiveSeasonFormKey } from './state.js';
import { getCsrfToken } from './api.js';
import { filterCards } from './filters.js';
import { updateModalCatchStatus, updateModalSpriteDisplay, getEntryData, syncEntryDataCatchStatus } from './modal_comic.js';
import { updateExclusivesCardStatus, updateExclusivesModalUI } from './modal_exclusives.js';
import { updateTransfersCardStatus } from './modal_transfers.js';
import { updateUnownModalUI } from './modal_unown.js';
import { updateVivillonModalUI } from './modal_vivillon.js';
import { updateMegasModalUI } from './modal_megas.js';
import { invalidateNationalRegionCache } from './national_bar.js';
import { invalidatePokedexModeCache } from './pokedex_mode.js';
import { isReleaseConfirmationEnabled, requestReleaseConfirmation } from './confirm_release.js';

export function toggleShinydexMode() {
    state.isShinydexMode = !state.isShinydexMode;
    try {
        localStorage.setItem('pokedex_shinydex_' + currentGameSlug, state.isShinydexMode ? '1' : '0');
        document.cookie = 'pokedex_shinydex_' + currentGameSlug + '=' + (state.isShinydexMode ? '1' : '0') + '; path=/; max-age=31536000; SameSite=Lax';
    } catch (e) {}
    applyShinydexMode(state.isShinydexMode);
}

const PROGRESS_BAR_THEME = {
    blue: 'bg-blue-600',
    yellow: 'bg-amber-400',
    gold: 'bg-[#c59b27]',
    silver: 'bg-slate-500',
    crystal: 'bg-sky-500',
    ruby: 'bg-rose-900',
    sapphire: 'bg-[#0f3870]',
    emerald: 'bg-[#059669]',
    firered: 'bg-[#ea580c]',
    leafgreen: 'bg-[#16a34a]',
    diamond: 'bg-[#1e40af]',
    pearl: 'bg-[#be185d]',
    platinum: 'bg-[#475569]',
    heartgold: 'bg-[#b45309]',
    soulsilver: 'bg-slate-500',
    black: 'bg-slate-900',
    white: 'bg-slate-400',
    'black-2': 'bg-sky-600',
    'white-2': 'bg-red-600',
    x: 'bg-blue-600',
};

const PROGRESS_DOT_THEME = {
    blue: 'bg-blue-600',
    yellow: 'bg-amber-500',
    gold: 'bg-[#c59b27]',
    silver: 'bg-slate-400',
    crystal: 'bg-sky-500',
    ruby: 'bg-rose-900',
    sapphire: 'bg-[#0f3870]',
    emerald: 'bg-[#059669]',
    firered: 'bg-[#ea580c]',
    leafgreen: 'bg-[#16a34a]',
    diamond: 'bg-[#1e40af]',
    pearl: 'bg-[#be185d]',
    platinum: 'bg-[#475569]',
    heartgold: 'bg-[#b45309]',
    soulsilver: 'bg-slate-400',
    black: 'bg-slate-900',
    white: 'bg-slate-300 border border-slate-950',
    'black-2': 'bg-sky-500',
    'white-2': 'bg-red-600',
    x: 'bg-blue-500',
};

export function updateProgressBarUI() {
    const statCaught = document.getElementById('stat-caught');
    const statPercent = document.getElementById('stat-percent');
    const progressBar = document.getElementById('progress-bar');

    const currentStats = state.isShinydexMode ? state.shinyStats : state.normalStats;
    const pct = parseFloat(currentStats.percent) || 0;
    if (statCaught) statCaught.textContent = currentStats.caught;
    if (statPercent) statPercent.textContent = pct.toFixed(1);
    if (progressBar) {
        progressBar.style.width = `${currentStats.percent}%`;
        if (state.isShinydexMode) {
            const shinyGlow = pct > 0 ? ' shadow-[0_0_8px_rgba(251,191,36,0.6)]' : '';
            progressBar.className = `bg-gradient-to-r from-amber-400 to-yellow-300 h-full rounded-full transition-all duration-300${shinyGlow}`;
        } else {
            const barBg = PROGRESS_BAR_THEME[currentGameSlug] || 'bg-red-600';
            progressBar.className = `${barBg} h-full rounded-full transition-all duration-300`;
        }
    }
}

export function updateCardUI(card, isCaught) {
    const entryId = card.dataset.entryId;
    const btn = document.getElementById(`btn-${entryId}`);
    const btnText = document.getElementById(`btn-text-${entryId}`);
    const statusBadge = document.getElementById(`status-badge-${entryId}`);

    if (isCaught) {
        card.classList.remove('uncaught-card');
        card.classList.add('caught-card');
        if (btnText) btnText.textContent = 'Liberar';
        if (btn) btn.className = THEME_CAUGHT_BTN;
        if (statusBadge) {
            statusBadge.innerHTML = '<span class="status-check-box w-2.5 h-2.5 rounded-sm border border-current flex items-center justify-center text-[8px] leading-none shrink-0">✓</span><span class="status-text font-black">' + (state.isShinydexMode ? 'Variocolor' : 'Atrapado') + '</span>';
            statusBadge.className = 'card-status-indicator h-6 min-w-[78px] flex items-center justify-center gap-1 px-1.5 rounded-md text-[10px] font-black uppercase tracking-wider border-2 border-slate-950 shadow-[1px_1px_0px_#0f172a] shrink-0 ' + (state.isShinydexMode ? 'bg-amber-400 text-slate-950' : THEME_STATUS_CAUGHT_CLASS);
        }
    } else {
        card.classList.remove('caught-card');
        card.classList.add('uncaught-card');
        if (btnText) btnText.textContent = 'Capturar';
        if (btn) btn.className = THEME_UNCAUGHT_BTN;
        if (statusBadge) {
            statusBadge.innerHTML = '<span class="status-check-box w-2.5 h-2.5 rounded-sm border border-current flex items-center justify-center text-[8px] leading-none shrink-0"></span><span class="status-text font-black">Falta</span>';
            statusBadge.className = 'card-status-indicator h-6 min-w-[78px] flex items-center justify-center gap-1 px-1.5 rounded-md text-[10px] font-black uppercase tracking-wider border-2 border-slate-950 shadow-[1px_1px_0px_#0f172a] shrink-0 bg-slate-100 text-slate-500';
        }
    }
}

function getCardSeasonSprites(card) {
    if (!card || !card.dataset || !card.dataset.seasonSprites) return null;
    if (!card._seasonSpritesCache) {
        try {
            card._seasonSpritesCache = JSON.parse(card.dataset.seasonSprites);
        } catch (e) {
            card._seasonSpritesCache = null;
        }
    }
    return card._seasonSpritesCache;
}

export function setElementHomeOffset(img, offsetValue) {
    if (!img) return;
    const val = (offsetValue || '').trim();
    if (val) {
        img.dataset.homeY = val;
        img.style.setProperty('--pg-home-y', val);
    } else {
        delete img.dataset.homeY;
        img.style.removeProperty('--pg-home-y');
    }
}

export function applyCardSprite(card) {
    if (!card) return;
    const entryId = card.dataset.entryId;
    const img = document.getElementById(`img-${entryId}`);
    if (!img) return;

    const seasonMap = getCardSeasonSprites(card);
    const activeSeason = getActiveSeasonFormKey();
    const seasonEntry = (seasonMap && activeSeason && seasonMap[activeSeason]) ? seasonMap[activeSeason] : null;

    const retro = (seasonEntry && seasonEntry.retro) || card.dataset.spriteRetro;
    const modern = (seasonEntry && seasonEntry.modern) || card.dataset.spriteModern;
    const retroShiny = (seasonEntry && seasonEntry.retro_shiny) || card.dataset.spriteRetroShiny;
    const modernShiny = (seasonEntry && seasonEntry.modern_shiny) || card.dataset.spriteModernShiny;

    let targetSrc = '';
    if (state.isShinydexMode) {
        if (state.currentSpriteStyle === 'retro') {
            targetSrc = retroShiny || modernShiny;
            img.classList.add('pixel-art');
        } else {
            targetSrc = modernShiny || retroShiny;
            img.classList.remove('pixel-art');
        }
    } else {
        if (state.currentSpriteStyle === 'retro') {
            targetSrc = retro;
            img.classList.add('pixel-art');
        } else {
            targetSrc = modern;
            img.classList.remove('pixel-art');
        }
    }

    const homeY = (seasonEntry && Object.prototype.hasOwnProperty.call(seasonEntry, 'home_y'))
        ? seasonEntry.home_y
        : (card.dataset.homeY || '');
    setElementHomeOffset(img, (targetSrc && targetSrc.includes('/home/')) ? homeY : '');

    if (targetSrc && img.getAttribute('src') !== targetSrc) {
        img.src = targetSrc;
    }
}

export function applyAllSeasonalCardSprites() {
    document.querySelectorAll('.pokemon-card[data-season-sprites]').forEach(card => {
        applyCardSprite(card);
    });
}

export function applyShinydexMode(active, options = {}) {
    const btnToggle = document.getElementById('btn-toggle-shinydex');
    const icon = document.getElementById('shinydex-icon');
    const title = document.getElementById('progress-card-title');
    const dot = document.getElementById('progress-dot');
    const btnTransfers = document.getElementById('btn-transfers');

    if (active) {
        if (btnToggle) {
            btnToggle.setAttribute('title', 'Modo Shinydex activo (Clic para volver a la Pokédex normal)');
        }
        if (icon) {
            icon.className = 'w-7 h-7 sm:w-8 sm:h-8 object-contain pixel-art drop-shadow-[0_0_10px_rgba(245,158,11,1)]';
        }
        if (title) title.textContent = 'Progreso Shinydex';
        if (dot) dot.className = 'w-2 h-2 rounded-full bg-amber-400';

        // Ocultar botón de transferencias en Shinydex (los de Gen 1 no pueden ser shiny)
        if (btnTransfers) {
            btnTransfers.style.display = 'none';
        }
    } else {
        if (btnToggle) {
            btnToggle.setAttribute('title', 'Alternar entre Pokédex normal y Shinydex (Variocolor)');
        }
        if (icon) {
            icon.className = 'w-7 h-7 sm:w-8 sm:h-8 object-contain pixel-art drop-shadow';
        }
        if (title) title.textContent = 'Progreso de Captura';
        if (dot) {
            dot.className = 'w-2 h-2 rounded-full ' + (PROGRESS_DOT_THEME[currentGameSlug] || 'bg-red-600');
        }

        // Restaurar botón de transferencias si existe
        if (btnTransfers) {
            btnTransfers.style.display = '';
        }
    }

    // Actualizar métricas de progreso
    updateProgressBarUI();

    // Actualizar imágenes y estados de todas las tarjetas
    document.querySelectorAll('.pokemon-card').forEach(card => {
        const isCaught = active
            ? (card.dataset.shinyCaught === 'true')
            : (card.dataset.caught === 'true');

        applyCardSprite(card);
        updateCardUI(card, isCaught);
    });

    if (state.activeModalEntryId) {
        updateModalSpriteDisplay();
    }

    // Reevaluar filtro activo de estado (salvo cuando el orquestador de modo ya lo hará explícitamente)
    if (!options.skipFilter) {
        filterCards();
    }

    updateUnownModalUI();
    updateVivillonModalUI();
    updateMegasModalUI();
    updateExclusivesModalUI();
}

export function setSpriteStyle(style) {
    state.currentSpriteStyle = style;
    if (document.body) {
        document.body.dataset.spriteStyle = style;
    }
    const btnRetro = document.getElementById('btn-style-retro');
    const btnModern = document.getElementById('btn-style-modern');

    if (btnRetro && btnModern) {
        if (style === 'retro') {
            btnRetro.className = 'h-full w-[88px] text-xs font-black uppercase flex items-center justify-center gap-1.5 border-r-2 border-slate-950 transition-colors select-none ' + THEME_ACTIVE_BTN;
            btnModern.className = 'h-full w-[96px] text-xs font-black uppercase text-slate-700 hover:text-slate-950 hover:bg-slate-100 transition-colors flex items-center justify-center gap-1.5 select-none';
        } else {
            btnRetro.className = 'h-full w-[88px] text-xs font-black uppercase text-slate-700 hover:text-slate-950 hover:bg-slate-100 border-r-2 border-slate-950 transition-colors flex items-center justify-center gap-1.5 select-none';
            btnModern.className = 'h-full w-[96px] text-xs font-black uppercase flex items-center justify-center gap-1.5 transition-colors select-none ' + THEME_ACTIVE_BTN;
        }
    }

    document.querySelectorAll('.pokemon-card').forEach(card => {
        applyCardSprite(card);
    });

    if (state.activeModalEntryId) {
        updateModalSpriteDisplay();
    }

    document.querySelectorAll("img[id^='excl-img-']").forEach(img => {
        if (state.isShinydexMode) {
            if (style === 'retro') {
                img.src = img.dataset.spriteRetroShiny || img.dataset.spriteModernShiny;
                img.classList.add('pixel-art');
            } else {
                img.src = img.dataset.spriteModernShiny || img.dataset.spriteRetroShiny;
                img.classList.remove('pixel-art');
            }
        } else {
            if (style === 'retro') {
                img.src = img.dataset.spriteRetro;
                img.classList.add('pixel-art');
            } else {
                img.src = img.dataset.spriteModern;
                img.classList.remove('pixel-art');
            }
        }
    });

    document.querySelectorAll("img[id^='transfer-img-']").forEach(img => {
        if (style === 'retro') {
            img.src = img.dataset.spriteRetro;
            img.classList.add('pixel-art');
        } else {
            img.src = img.dataset.spriteModern;
            img.classList.remove('pixel-art');
        }
    });



    try {
        localStorage.setItem('pokedex_sprite_style', style);
        document.cookie = 'pokedex_sprite_style=' + style + '; path=/; max-age=31536000; SameSite=Lax';
    } catch (e) {}
}

const _catchInFlight = new Set();

function getCatchActionButtons(entryId) {
    const buttons = [];
    const mainBtn = document.getElementById(`btn-${entryId}`);
    if (mainBtn) buttons.push(mainBtn);
    if (state.activeModalEntryId === entryId) {
        const modalBtn = document.getElementById('modal-toggle-catch-btn');
        if (modalBtn) buttons.push(modalBtn);
    }
    document.querySelectorAll(`[data-entry-id="${entryId}"] button[id^="excl-btn-"], [data-entry-id="${entryId}"] button[id^="transfer-btn-"]`).forEach(b => {
        buttons.push(b);
    });
    return buttons;
}

function resolveReleaseTargetInfo(entryId) {
    const card = document.getElementById(`card-${entryId}`);
    if (card) {
        const isCaught = state.isShinydexMode
            ? card.dataset.shinyCaught === 'true'
            : card.dataset.caught === 'true';
        const img = document.getElementById(`img-${entryId}`);
        const nameEl = document.getElementById(`card-name-${entryId}`);
        return {
            isCaught,
            name: nameEl ? nameEl.textContent.trim() : (card.dataset.display || card.dataset.name || 'este Pokémon'),
            number: card.dataset.number || '',
            spriteSrc: img ? img.getAttribute('src') || '' : '',
            isPixelArt: Boolean(img && img.classList.contains('pixel-art')),
        };
    }

    const exclCard = document.querySelector(`[id^='excl-card-'][data-entry-id='${entryId}']`);
    if (exclCard) {
        const nationalNum = exclCard.id.replace('excl-card-', '');
        const isCaught = state.isShinydexMode
            ? exclCard.dataset.shinyCaught === 'true'
            : exclCard.dataset.caught === 'true';
        const img = document.getElementById(`excl-img-${nationalNum}`);
        const nameEl = exclCard.querySelector('h4');
        return {
            isCaught,
            name: nameEl ? nameEl.textContent.trim() : 'este Pokémon',
            number: nationalNum,
            spriteSrc: img ? img.getAttribute('src') || '' : '',
            isPixelArt: Boolean(img && img.classList.contains('pixel-art')),
        };
    }

    const transferCard = document.querySelector(`[id^='transfer-card-'][data-entry-id='${entryId}']`);
    if (transferCard) {
        const nationalNum = transferCard.id.replace('transfer-card-', '');
        const isCaught = transferCard.dataset.caught === 'true';
        const img = document.getElementById(`transfer-img-${nationalNum}`);
        const nameEl = transferCard.querySelector('h4');
        return {
            isCaught,
            name: nameEl ? nameEl.textContent.trim() : 'este Pokémon',
            number: nationalNum,
            spriteSrc: img ? img.getAttribute('src') || '' : '',
            isPixelArt: Boolean(img && img.classList.contains('pixel-art')),
        };
    }

    const entryData = getEntryData(entryId);
    let isCaught = false;
    if (entryData) {
        isCaught = state.isShinydexMode ? Boolean(entryData.is_shiny_caught) : Boolean(entryData.is_caught);
    } else if (state.isShinydexMode) {
        isCaught = Boolean(state.exclusiveCounterpartShinyCaughtIds?.has(entryId));
    } else {
        isCaught = Boolean(
            state.exclusiveCounterpartCaughtIds?.has(entryId) || state.transferCaughtIds?.has(entryId)
        );
    }
    return {
        isCaught,
        name: entryData?.name || 'este Pokémon',
        number: entryData?.number || '',
        spriteSrc: '',
        isPixelArt: false,
    };
}

export async function toggleCatch(entryId) {
    if (_catchInFlight.has(entryId)) {
        return;
    }

    const card = document.getElementById(`card-${entryId}`);
    const actionButtons = getCatchActionButtons(entryId);
    const targetInfo = resolveReleaseTargetInfo(entryId);

    if (targetInfo.isCaught && isReleaseConfirmationEnabled()) {
        const confirmed = await requestReleaseConfirmation({
            name: targetInfo.name,
            number: targetInfo.number,
            spriteSrc: targetInfo.spriteSrc,
            isShiny: state.isShinydexMode,
            isPixelArt: targetInfo.isPixelArt,
        });
        if (!confirmed) {
            actionButtons.forEach(b => {
                b.disabled = false;
                b.classList.remove('opacity-50', 'pointer-events-none');
            });
            return;
        }
    }

    _catchInFlight.add(entryId);

    actionButtons.forEach(b => {
        b.disabled = true;
        b.classList.add('opacity-50', 'pointer-events-none');
    });

    const controller = new AbortController();
    const timeoutId = setTimeout(() => controller.abort(), 12000);

    try {
        const response = await fetch('/api/catch/toggle/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken(),
            },
            signal: controller.signal,
            body: JSON.stringify({ 
                entry_id: entryId,
                is_shiny: state.isShinydexMode,
                game_slug: currentGameSlug || (window.POKEDEX_CONFIG && window.POKEDEX_CONFIG.gameSlug) || undefined,
                is_national: Boolean(window.POKEDEX_CONFIG && window.POKEDEX_CONFIG.isNational)
            })
        });

        if (!response.ok) {
            throw new Error(`Error ${response.status} al registrar captura`);
        }

        const data = await response.json();
        if (data.success) {
            // Actualizar dataset y aspecto de la tarjeta
            if (card) {
                if (state.isShinydexMode) {
                    card.dataset.shinyCaught = data.is_caught ? 'true' : 'false';
                } else {
                    card.dataset.caught = data.is_caught ? 'true' : 'false';
                }
                updateCardUI(card, data.is_caught);
            }

            // Sincronizar con el modal y caché de ficha si existen para este Pokémon
            syncEntryDataCatchStatus(entryId, data.is_caught);
            if (state.activeModalEntryId === entryId) {
                updateModalCatchStatus(data.is_caught);
            }

            // Sincronizar exclusivos y transferencias (en estado y en DOM si ya fueron montados)
            if (state.exclusiveCounterpartIds && state.exclusiveCounterpartIds.has(entryId)) {
                const targetExclSet = state.isShinydexMode
                    ? state.exclusiveCounterpartShinyCaughtIds
                    : state.exclusiveCounterpartCaughtIds;
                if (targetExclSet) {
                    if (data.is_caught) targetExclSet.add(entryId);
                    else targetExclSet.delete(entryId);
                }
            }
            if (!state.isShinydexMode && state.transferIds && state.transferIds.has(entryId)) {
                if (state.transferCaughtIds) {
                    if (data.is_caught) state.transferCaughtIds.add(entryId);
                    else state.transferCaughtIds.delete(entryId);
                }
            }

            updateExclusivesCardStatus(entryId, data.is_caught);
            if (!state.isShinydexMode) {
                updateTransfersCardStatus(entryId, data.is_caught);
            }
            const modalCard = card ? null : document.querySelector(`[data-entry-id="${entryId}"][data-number]`);
            let natNum = data.national_number || card?.dataset?.nationalNumber || card?.dataset?.number || modalCard?.dataset?.number;
            if (!natNum) {
                const entryData = getEntryData(entryId);
                if (entryData && entryData.number) {
                    natNum = parseInt(entryData.number, 10);
                }
            }
            if (natNum) {
                const entryNum = card && card.dataset.entryNumber ? parseInt(card.dataset.entryNumber, 10) : null;
                updateNationalRegionsBadgeUI(natNum, data.is_caught, entryNum);
            }
            invalidateNationalRegionCache();
            invalidatePokedexModeCache();

            // Actualizar métricas globales de la barra activa
            if (state.isShinydexMode) {
                state.shinyStats.caught = data.caught_count;
                state.shinyStats.percent = data.percent;
            } else {
                state.normalStats.caught = data.caught_count;
                state.normalStats.percent = data.percent;
            }
            updateProgressBarUI();

            // Si hay filtro activo, evaluar visibilidad
            if (state.currentStatusFilter !== 'all') {
                filterCards();
            }
        }
    } catch (err) {
        console.error(err);
        if (err && err.name === 'AbortError') {
            alert('La petición tardó demasiado en responder. Verifica el servidor e intenta nuevamente.');
        } else {
            alert('No se pudo actualizar el estado de captura.');
        }
    } finally {
        clearTimeout(timeoutId);
        _catchInFlight.delete(entryId);
        actionButtons.forEach(b => {
            b.disabled = false;
            b.classList.remove('opacity-50', 'pointer-events-none');
        });
    }
}

export function updateNationalRegionsBadgeUI(nationalNumber, isCaught, entryNumber = null) {
    const bar = document.getElementById('national-generation-bar');
    const useEntryNum = bar && bar.dataset.filterBy === 'entry_number';
    const num = parseInt(useEntryNum && entryNumber ? entryNumber : nationalNumber, 10);
    if (!num || isNaN(num)) return;
    const regionButtons = document.querySelectorAll("[id^='btn-nat-gen-']");
    regionButtons.forEach(btn => {
        const start = parseInt(btn.dataset.start, 10);
        const end = parseInt(btn.dataset.end, 10);
        const slug = btn.dataset.slug;
        if (num >= start && num <= end) {
            const countEl = document.getElementById(`nat-reg-caught-${slug}`);
            let current = parseInt(btn.dataset.caught || (countEl ? countEl.textContent : 0), 10) || 0;
            current = isCaught ? current + 1 : Math.max(0, current - 1);
            btn.dataset.caught = current;
            if (countEl) {
                countEl.textContent = current;
            }
        }
    });
}
