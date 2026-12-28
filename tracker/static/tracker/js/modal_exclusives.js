/**
 * Pokédex Global - Modal de Pokémon Exclusivos de Versión (modal_exclusives.js)
 */

import { state } from './state.js';
import { ensureLazyModal } from './api.js';
import { 
    setModalUrlHash, 
    syncUrlToCurrentOpenModal, 
    releaseScrollIfNoModalOpen, 
    lockModalScroll,
    bringModalToFront,
    registerModalClose
} from './url_sync.js';
import { toggleCatch } from './cards.js';

export async function openExclusivesModal(updateHistory = true) {
    const ready = await ensureLazyModal('exclusives', 'exclusives-modal', 'modal_exclusives');
    if (!ready) return;
    const modal = document.getElementById('exclusives-modal');
    const modalCard = document.getElementById('exclusives-modal-card');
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
    try {
        updateExclusivesModalUI();
    } catch (err) {
        console.error('Error updating exclusives modal UI:', err);
    }
    if (updateHistory) {
        setModalUrlHash('exclusivos');
    }
}

export function closeExclusivesModal(syncUrl = true) {
    const modal = document.getElementById('exclusives-modal');
    const modalCard = document.getElementById('exclusives-modal-card');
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

export function handleExclusivesBackdropClick(e) {
    if (e.target.id === 'exclusives-modal') {
        closeExclusivesModal();
    }
}

const EXCLUSIVES_TAB_ACTIVE_THEME = {
    gold_silver: 'bg-gradient-to-r from-amber-400 to-slate-200 text-slate-950 keep-dark-text',
    ruby_sapphire: 'bg-gradient-to-r from-rose-300 to-sky-300 text-slate-950 keep-dark-text',
    diamond_pearl: 'bg-gradient-to-r from-blue-200 to-pink-200 text-slate-950 keep-dark-text',
    white: 'bg-slate-200 text-slate-950',
    white2: 'bg-gradient-to-r from-[#f8fafc] to-[#fee2e2] text-red-950 keep-dark-text',
    black2: 'bg-sky-200 text-slate-950 keep-dark-text',
    x: 'bg-blue-600 text-white',
    y: 'bg-red-600 text-white',
    black: 'bg-slate-900 text-white',
    blue: 'bg-blue-600 text-white',
    diamond: 'bg-[#1e40af] text-blue-100',
    pearl: 'bg-[#be185d] text-pink-100',
    platinum: 'bg-[#475569] text-slate-100',
    ruby: 'bg-rose-900 text-rose-100',
    sapphire: 'bg-[#0f3870] text-sky-100',
    emerald: 'bg-[#059669] text-emerald-100',
    firered: 'bg-[#ea580c] text-white',
    leafgreen: 'bg-[#16a34a] text-emerald-100',
    crystal: 'bg-sky-500 text-slate-950 keep-dark-text',
    silver: 'bg-slate-500 text-white',
    gold: 'bg-[#c59b27] text-slate-950 keep-dark-text',
    amber: 'bg-amber-400 text-slate-950 keep-dark-text',
    red: 'bg-red-600 text-white',
};

const EXCLUSIVES_PROGRESS_COLOR_THEME = {
    gold_silver: 'text-amber-700',
    ruby_sapphire: 'text-rose-900',
    diamond_pearl: 'text-blue-700',
    ruby: 'text-rose-900',
    sapphire: 'text-[#0f3870]',
    emerald: 'text-emerald-700',
    leafgreen: 'text-emerald-700',
    firered: 'text-orange-600',
    diamond: 'text-blue-600',
    blue: 'text-blue-600',
    pearl: 'text-pink-600',
    platinum: 'text-[#475569]',
    amber: 'text-amber-600',
    silver: 'text-slate-600',
    soulsilver: 'text-slate-600',
    gold: 'text-[#9e7514]',
    heartgold: 'text-[#b45309]',
    crystal: 'text-sky-600',
    white: 'text-slate-800',
    black: 'text-slate-900',
    white2: 'text-red-700',
    black2: 'text-sky-700',
    x: 'text-blue-700',
    y: 'text-red-700',
    red: 'text-red-600',
};

const EXCLUSIVES_PROGRESS_BAR_THEME = {
    gold_silver: 'bg-gradient-to-r from-[#c59b27] to-[#94a3b8]',
    ruby_sapphire: 'bg-gradient-to-r from-rose-900 to-[#0f3870]',
    diamond_pearl: 'bg-gradient-to-r from-blue-700 to-pink-700',
    ruby: 'bg-rose-900',
    sapphire: 'bg-[#0f3870]',
    emerald: 'bg-emerald-600',
    leafgreen: 'bg-emerald-600',
    firered: 'bg-[#ea580c]',
    diamond: 'bg-blue-600',
    blue: 'bg-blue-600',
    pearl: 'bg-pink-500',
    platinum: 'bg-[#475569]',
    amber: 'bg-amber-500',
    silver: 'bg-slate-500',
    soulsilver: 'bg-slate-500',
    gold: 'bg-[#c59b27]',
    heartgold: 'bg-[#b45309]',
    crystal: 'bg-sky-500',
    white: 'bg-gradient-to-r from-slate-400 to-slate-200',
    black: 'bg-slate-900',
    white2: 'bg-red-600',
    black2: 'bg-sky-600',
    x: 'bg-blue-600',
    y: 'bg-red-600',
    red: 'bg-red-600',
};

const EXCLUSIVES_PROGRESS_DOT_THEME = {
    gold_silver: 'bg-gradient-to-r from-[#d4af37] to-[#94a3b8]',
    ruby_sapphire: 'bg-gradient-to-r from-rose-900 to-[#0f3870]',
    diamond_pearl: 'bg-[linear-gradient(90deg,#1e40af_50%,#be185d_50%)]',
    ruby: 'bg-rose-900',
    sapphire: 'bg-[#0f3870]',
    emerald: 'bg-emerald-600',
    leafgreen: 'bg-emerald-600',
    firered: 'bg-[#ea580c]',
    diamond: 'bg-blue-500',
    blue: 'bg-blue-500',
    pearl: 'bg-pink-500',
    platinum: 'bg-[#475569]',
    amber: 'bg-amber-500',
    silver: 'bg-slate-400',
    soulsilver: 'bg-slate-400',
    gold: 'bg-[#c59b27]',
    heartgold: 'bg-[#b45309]',
    crystal: 'bg-sky-500',
    white: 'bg-white',
    black: 'bg-slate-900',
    white2: 'bg-red-600',
    black2: 'bg-sky-500',
    x: 'bg-blue-500',
    y: 'bg-red-500',
    red: 'bg-red-500',
};

export function switchExclusivesTab(tab) {
    const panelCounterpart = document.getElementById('exclusives-panel-counterpart');
    const panelOwn = document.getElementById('exclusives-panel-own');
    const btnCounterpart = document.getElementById('tab-btn-counterpart');
    const btnOwn = document.getElementById('tab-btn-own');

    if (!panelCounterpart || !panelOwn) return;

    const modal = document.getElementById('exclusives-modal');
    const counterpartTheme = modal ? modal.dataset.counterpartTheme : 'red';
    const ownTheme = modal ? modal.dataset.ownTheme : 'red';
    const counterpartActiveClasses = EXCLUSIVES_TAB_ACTIVE_THEME[counterpartTheme] || 'bg-amber-400 text-slate-950 keep-dark-text';
    const ownActiveClasses = EXCLUSIVES_TAB_ACTIVE_THEME[ownTheme] || 'bg-amber-400 text-slate-950 keep-dark-text';

    const baseTabCls = 'w-full min-h-[44px] sm:min-h-0 py-2 px-2 sm:px-3 rounded-lg text-[11px] sm:text-xs font-black uppercase tracking-normal sm:tracking-wider border-2 border-slate-950 shadow-[2px_2px_0px_0px_#0f172a] transition-all flex items-center justify-center gap-1.5 sm:gap-2 leading-tight text-center cursor-pointer';
    const inactiveTabCls = `${baseTabCls} bg-white hover:bg-slate-50 text-slate-700`;

    if (tab === 'counterpart') {
        panelCounterpart.classList.remove('hidden');
        panelOwn.classList.add('hidden');
        if (btnCounterpart) {
            btnCounterpart.className = `${baseTabCls} ${counterpartActiveClasses}`;
            btnCounterpart.setAttribute('aria-selected', 'true');
        }
        if (btnOwn) {
            btnOwn.className = inactiveTabCls;
            btnOwn.setAttribute('aria-selected', 'false');
        }
    } else {
        panelOwn.classList.remove('hidden');
        panelCounterpart.classList.add('hidden');
        if (btnOwn) {
            btnOwn.className = `${baseTabCls} ${ownActiveClasses}`;
            btnOwn.setAttribute('aria-selected', 'true');
        }
        if (btnCounterpart) {
            btnCounterpart.className = inactiveTabCls;
            btnCounterpart.setAttribute('aria-selected', 'false');
        }
    }
    if (panelCounterpart.parentElement) {
        panelCounterpart.parentElement.scrollTop = 0;
    }
    const mobileScrollBody = document.getElementById('exclusives-scroll-body');
    if (mobileScrollBody) {
        mobileScrollBody.scrollTop = 0;
    }
}

export async function toggleExclusiveCatch(entryId, nationalNumber) {
    await toggleCatch(entryId);
}

export function updateExclusivesProgressUI() {
    const counterpartCards = document.querySelectorAll("#exclusives-panel-counterpart [id^='excl-card-']");
    if (counterpartCards.length === 0) {
        const badgeElem = document.getElementById('exclusives-counterpart-caught-badge');
        if (badgeElem && state.exclusiveCounterpartIds && state.exclusiveCounterpartIds.size > 0) {
            const activeSet = state.isShinydexMode
                ? state.exclusiveCounterpartShinyCaughtIds
                : state.exclusiveCounterpartCaughtIds;
            badgeElem.textContent = activeSet ? activeSet.size : 0;
        }
        return;
    }

    let caughtCount = 0;
    counterpartCards.forEach(c => {
        const isCaught = state.isShinydexMode ? (c.dataset.shinyCaught === 'true') : (c.dataset.caught === 'true');
        if (isCaught) caughtCount++;
    });
    const totalCount = counterpartCards.length;
    const percent = Math.round((caughtCount / totalCount) * 100);

    const badgeElem = document.getElementById('exclusives-counterpart-caught-badge');
    if (badgeElem) badgeElem.textContent = caughtCount;

    const modal = document.getElementById('exclusives-modal');
    const counterpartTheme = modal ? modal.dataset.counterpartTheme : 'red';
    const themeColorClass = EXCLUSIVES_PROGRESS_COLOR_THEME[counterpartTheme] || 'text-red-600';
    const themeBarClass = EXCLUSIVES_PROGRESS_BAR_THEME[counterpartTheme] || 'bg-red-600';
    const themeDotClass = EXCLUSIVES_PROGRESS_DOT_THEME[counterpartTheme] || 'bg-red-500';

    const caughtElem = document.getElementById('excl-progress-caught');
    if (caughtElem) {
        caughtElem.textContent = caughtCount;
        caughtElem.className = (state.isShinydexMode ? 'text-amber-600' : themeColorClass) + ' font-black';
    }

    const percentElem = document.getElementById('excl-progress-percent');
    if (percentElem) percentElem.textContent = percent;

    const barElem = document.getElementById('excl-progress-bar');
    if (barElem) {
        barElem.style.width = `${percent}%`;
        barElem.className = state.isShinydexMode 
            ? 'bg-gradient-to-r from-amber-400 to-yellow-300 shadow-[0_0_8px_rgba(251,191,36,0.6)] h-full rounded-full transition-all duration-300'
            : `${themeBarClass} h-full rounded-full transition-all duration-300`;
    }

    const dotElem = document.getElementById('excl-progress-dot');
    if (dotElem) {
        dotElem.className = 'w-3.5 h-3.5 rounded-full border border-slate-950 shrink-0 mt-0.5 sm:mt-0 ' + (state.isShinydexMode ? 'bg-amber-400' : themeDotClass);
    }

    const titleElem = document.getElementById('excl-progress-title');
    if (titleElem) {
        const cpName = modal ? modal.dataset.counterpartShortName : '';
        titleElem.textContent = state.isShinydexMode 
            ? `Exclusivos shiny de ${cpName} obtenidos:` 
            : `Exclusivos de ${cpName} obtenidos en tu partida:`;
    }
}

function applyExclusiveCardStatusUI(nationalNum, isCaught) {
    const badge = document.getElementById(`excl-status-badge-${nationalNum}`);
    const btn = document.getElementById(`excl-btn-${nationalNum}`);
    const btnText = document.getElementById(`excl-btn-text-${nationalNum}`);

    if (badge) {
        const baseBadgeCls = 'order-2 sm:order-3 px-1.5 py-0.5 rounded text-[8.5px] sm:text-[9px] font-black uppercase tracking-tight border border-slate-950 shrink-0 text-center';
        badge.className = isCaught
            ? `${baseBadgeCls} bg-emerald-400 text-slate-950`
            : `${baseBadgeCls} bg-slate-200 text-slate-600`;
        badge.textContent = isCaught ? '✓ Atrapado' : 'Pendiente';
    }

    if (btn) {
        const baseBtnCls = 'mt-2 sm:mt-2.5 w-full py-1.5 px-2 rounded-lg text-[11px] sm:text-xs font-black uppercase tracking-wider border-2 border-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] transition-all flex items-center justify-center gap-1';
        btn.className = isCaught
            ? `${baseBtnCls} bg-rose-500 hover:bg-rose-600 text-white`
            : `${baseBtnCls} bg-emerald-500 hover:bg-emerald-600 text-white`;
        if (btnText) btnText.textContent = isCaught ? 'Liberar' : 'Capturar';
    }
}

export function updateExclusivesModalUI() {
    const counterpartCards = document.querySelectorAll("#exclusives-panel-counterpart [id^='excl-card-']");
    if (counterpartCards.length === 0) return;

    counterpartCards.forEach(card => {
        const nationalNum = card.id.replace('excl-card-', '');
        const img = document.getElementById(`excl-img-${nationalNum}`);
        const isCaught = state.isShinydexMode 
            ? (card.dataset.shinyCaught === 'true')
            : (card.dataset.caught === 'true');

        if (img) {
            if (state.isShinydexMode) {
                if (state.currentSpriteStyle === 'retro') {
                    img.src = card.dataset.spriteRetroShiny || card.dataset.spriteModernShiny;
                    img.classList.add('pixel-art');
                } else {
                    img.src = card.dataset.spriteModernShiny || card.dataset.spriteRetroShiny;
                    img.classList.remove('pixel-art');
                }
            } else {
                if (state.currentSpriteStyle === 'retro') {
                    img.src = card.dataset.spriteRetro;
                    img.classList.add('pixel-art');
                } else {
                    img.src = card.dataset.spriteModern;
                    img.classList.remove('pixel-art');
                }
            }
        }

        applyExclusiveCardStatusUI(nationalNum, isCaught);
    });

    updateExclusivesProgressUI();
}

export function updateExclusivesCardStatus(entryId, isCaught) {
    const card = document.querySelector(`[id^='excl-card-'][data-entry-id='${entryId}']`);
    if (card) {
        if (state.isShinydexMode) {
            card.dataset.shinyCaught = isCaught ? 'true' : 'false';
        } else {
            card.dataset.caught = isCaught ? 'true' : 'false';
        }
        const nationalNum = card.id.replace('excl-card-', '');
        applyExclusiveCardStatusUI(nationalNum, isCaught);
    }

    updateExclusivesProgressUI();
}

export function toggleExclusivesAccordion(panelKey) {
    const btn = document.getElementById(`exclusives-${panelKey}-accordion-btn`);
    const content = document.getElementById(`exclusives-${panelKey}-accordion-content`);
    const icon = document.getElementById(`exclusives-${panelKey}-accordion-icon`);
    const label = document.getElementById(`exclusives-${panelKey}-accordion-label`);
    if (!btn || !content) return;

    const isExpanded = btn.getAttribute('aria-expanded') === 'true';
    if (isExpanded) {
        content.classList.add('hidden');
        btn.setAttribute('aria-expanded', 'false');
        if (icon) icon.classList.remove('rotate-180');
        if (label) label.textContent = 'Mostrar aviso';
    } else {
        content.classList.remove('hidden');
        btn.setAttribute('aria-expanded', 'true');
        if (icon) icon.classList.add('rotate-180');
        if (label) label.textContent = 'Ocultar aviso';
    }
}
