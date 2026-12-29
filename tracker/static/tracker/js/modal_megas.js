/**
 * Pokédex Global - Modal de Megaevoluciones y Megapiedras (modal_megas.js)
 * Persiste en la tabla genérica UserGameItem mediante POST /api/game-item/toggle/
 * sin alterar UserPokemonCatch (`is_caught` / `is_shiny`).
 */

import { state } from './state.js';
import { getCsrfToken, ensureLazyModal } from './api.js';
import {
    setModalUrlHash,
    syncUrlToCurrentOpenModal,
    bringModalToFront,
    registerModalClose
} from './url_sync.js';
import { openPokemonModalDirect } from './modal_comic.js';

export async function openMegasModal(updateHistory = true) {
    const ready = await ensureLazyModal('megas', 'megas-modal', 'modal_megas');
    if (!ready) return;
    const modal = document.getElementById('megas-modal');
    const card = document.getElementById('megas-modal-card');
    if (modal) {
        modal.style.display = 'flex';
        modal.classList.remove('hidden', 'opacity-0', 'pointer-events-none');
        modal.classList.add('opacity-100', 'pointer-events-auto');
        bringModalToFront(modal);
    }
    if (card) {
        card.classList.remove('scale-95');
        card.classList.add('scale-100');
    }
    try {
        updateMegasModalUI();
    } catch (err) {
        console.error('Error updating Megas modal UI:', err);
    }
    if (updateHistory) {
        setModalUrlHash('megas');
    }
}

export function closeMegasModal(syncUrl = true) {
    const modal = document.getElementById('megas-modal');
    const card = document.getElementById('megas-modal-card');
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
    if (syncUrl) syncUrlToCurrentOpenModal();
}

export function openMegaFormCard(entryId, formKey, forceNational = false) {
    const parsedId = parseInt(entryId || 0, 10);
    if (!parsedId) return;
    closeMegasModal(false);
    openPokemonModalDirect(parsedId, {
        selectedFormKey: formKey || 'mega',
        forceNational: Boolean(forceNational)
    });
}

export function filterMegasTab(tabKey) {
    const baseTabCls = 'megas-tab px-2.5 sm:px-3 py-1.5 sm:py-1 rounded-xl text-[11px] sm:text-xs font-black uppercase border-2 cursor-pointer shrink-0';
    document.querySelectorAll('.megas-tab').forEach(tab => {
        tab.className = `${baseTabCls} border-transparent text-slate-600 hover:text-slate-950 hover:bg-slate-200/60`;
        tab.setAttribute('aria-selected', 'false');
    });
    const activeTab = document.getElementById(`megas-tab-${tabKey}`);
    if (activeTab) {
        activeTab.className = `${baseTabCls} border-slate-950 shadow-[1.5px_1.5px_0px_#0f172a] bg-fuchsia-200 text-slate-950`;
        activeTab.setAttribute('aria-selected', 'true');
    }

    document.querySelectorAll('.mega-card').forEach(card => {
        const obtainable = card.dataset.obtainable === 'true';
        let visible = true;
        if (tabKey === 'obtainable') visible = obtainable;
        else if (tabKey === 'other') visible = !obtainable;
        card.classList.toggle('hidden', !visible);
    });
}

export function updateMegasModalUI() {
    const modal = document.getElementById('megas-modal');
    if (!modal) return;

    const isShiny = Boolean(state.isShinydexMode);
    const isModern = Boolean(state.isModernMode || window.POKEDEX_CONFIG?.isModernActive);
    const total = parseInt(modal.dataset.megasTotal || '28', 10) || 28;
    let obtainedCount = 0;

    document.querySelectorAll('.mega-card').forEach(card => {
        const isObtained = card.dataset.obtained === 'true';
        if (isObtained) obtainedCount++;

        card.classList.remove('bg-fuchsia-50/70', 'border-purple-700', 'bg-white', 'hover:bg-slate-50');
        if (isObtained) {
            card.classList.add('bg-fuchsia-50/70', 'border-purple-700');
        } else {
            card.classList.add('bg-white', 'hover:bg-slate-50');
        }

        const halo = card.querySelector('.mega-sprite-halo');
        if (halo) {
            halo.classList.remove('bg-fuchsia-100/80', 'border-fuchsia-300', 'bg-slate-100/80', 'border-slate-200/70');
            if (isObtained) {
                halo.classList.add('bg-fuchsia-100/80', 'border-fuchsia-300');
            } else {
                halo.classList.add('bg-slate-100/80', 'border-slate-200/70');
            }
        }

        const sprite = card.querySelector('.mega-sprite');
        if (sprite) {
            const targetSrc = isShiny
                ? (isModern ? card.dataset.spriteModernShiny : card.dataset.spriteRetroShiny)
                : (isModern ? card.dataset.spriteModern : card.dataset.spriteRetro);
            if (targetSrc && sprite.getAttribute('src') !== targetSrc) {
                sprite.setAttribute('src', targetSrc);
            }
        }

        const toggle = card.querySelector('.mega-stone-toggle');
        if (toggle) {
            toggle.setAttribute('aria-pressed', isObtained ? 'true' : 'false');
            toggle.className = isObtained
                ? 'mega-stone-toggle mt-2 w-full py-1 px-2 rounded-xl border-2 border-slate-950 shadow-[1.5px_1.5px_0px_#0f172a] flex items-center justify-between gap-1.5 cursor-pointer transition-colors bg-purple-600 hover:bg-purple-700 text-white'
                : 'mega-stone-toggle mt-2 w-full py-1 px-2 rounded-xl border-2 border-slate-950 shadow-[1.5px_1.5px_0px_#0f172a] flex items-center justify-between gap-1.5 cursor-pointer transition-colors bg-slate-100 hover:bg-slate-200 text-slate-700';
        }

        const label = card.querySelector('.mega-toggle-label');
        if (label) {
            label.textContent = isObtained ? 'Obtenida' : 'Falta';
        }

        const slot = card.querySelector('.mega-stone-slot');
        if (slot) {
            slot.className = isObtained
                ? 'mega-stone-slot w-7 h-7 rounded-full border-2 border-slate-950 flex items-center justify-center shrink-0 overflow-hidden transition-all bg-fuchsia-100 shadow-[0_0_8px_rgba(217,70,239,0.75)]'
                : 'mega-stone-slot w-7 h-7 rounded-full border-2 border-slate-950 flex items-center justify-center shrink-0 overflow-hidden transition-all bg-slate-800 shadow-inner';
        }

        const stoneIcon = card.querySelector('.mega-stone-icon');
        if (stoneIcon) {
            stoneIcon.className = isObtained
                ? 'mega-stone-icon w-7 h-7 max-w-none object-contain scale-[1.85] pixel-art transition-all duration-200 opacity-100'
                : 'mega-stone-icon w-7 h-7 max-w-none object-contain scale-[1.85] pixel-art transition-all duration-200 grayscale brightness-[0.42] contrast-125 opacity-90';
        }
    });

    const pct = total > 0 ? Math.round((obtainedCount / total) * 1000) / 10 : 0;
    const countEl = document.getElementById('megas-progress-count');
    const pctEl = document.getElementById('megas-progress-percent');
    const barEl = document.getElementById('megas-progress-bar');
    if (countEl) countEl.textContent = `${obtainedCount} / ${total}`;
    if (pctEl) pctEl.textContent = `${pct}%`;
    if (barEl) barEl.style.width = `${pct}%`;

    const heroBtn = document.getElementById('btn-open-megas');
    if (heroBtn) {
        heroBtn.title = `Megaevoluciones y Megapiedras (${obtainedCount} / ${total})`;
    }
}

export async function toggleMegaStone(stoneSlug) {
    if (!stoneSlug) return;
    const card = document.getElementById(`mega-card-${stoneSlug}`);
    const currentlyObtained = card ? card.dataset.obtained === 'true' : false;
    const config = window.POKEDEX_CONFIG || {};

    try {
        const resp = await fetch('/api/game-item/toggle/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                game_slug: config.gameSlug,
                item_type: 'megastone',
                item_key: stoneSlug,
                target_status: !currentlyObtained
            })
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        if (!data.success) return;

        if (card) {
            card.dataset.obtained = data.is_obtained ? 'true' : 'false';
        }
        if (window.POKEDEX_CONFIG) {
            window.POKEDEX_CONFIG.megasStats = {
                obtained: data.obtained_count,
                total: data.total_count,
                percent: data.obtained_percent
            };
        }
        updateMegasModalUI();
    } catch (err) {
        console.error('Error toggling megastone:', err);
    }
}
