/**
 * Pokédex Global - Modal de Colección de Motivos de Vivillon (modal_vivillon.js)
 * Utiliza el endpoint genérico /api/form-catch/toggle/ respaldado por UserPokemonCatch.forms_caught.
 */

import { state } from './state.js';
import { getCsrfToken, ensureLazyModal } from './api.js';
import {
    setModalUrlHash,
    syncUrlToCurrentOpenModal,
    bringModalToFront,
    registerModalClose
} from './url_sync.js';
import { updateCardUI, updateProgressBarUI, updateNationalRegionsBadgeUI } from './cards.js';
import { invalidateNationalRegionCache } from './national_bar.js';
import { invalidatePokedexModeCache } from './pokedex_mode.js';
import { openPokemonModalDirect, closePokemonModal } from './modal_comic.js';
import { isReleaseConfirmationEnabled, requestReleaseConfirmation } from './confirm_release.js';

export async function openVivillonModal(updateHistory = true) {
    const ready = await ensureLazyModal('vivillon', 'vivillon-modal', 'modal_vivillon');
    if (!ready) return;
    const modal = document.getElementById('vivillon-modal');
    const card = document.getElementById('vivillon-modal-card');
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
        updateVivillonModalUI();
    } catch (err) {
        console.error('Error updating Vivillon modal UI:', err);
    }
    if (updateHistory) {
        setModalUrlHash('vivillon');
    }
}

export function closeVivillonModal(syncUrl = true) {
    const modal = document.getElementById('vivillon-modal');
    const card = document.getElementById('vivillon-modal-card');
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

export function openClassicVivillonModal() {
    closeVivillonModal(false);
    const vivCard = document.querySelector(".pokemon-card[data-name='vivillon']");
    const modalEl = document.getElementById('vivillon-modal');
    const entryId = vivCard
        ? parseInt(vivCard.dataset.entryId, 10)
        : parseInt(modalEl?.dataset?.vivillonEntryId || 0, 10);
    if (entryId) {
        openPokemonModalDirect(entryId);
    }
}

export function openVivillonFormCard(formKey) {
    closeVivillonModal(false);
    const vivCard = document.querySelector(".pokemon-card[data-name='vivillon']");
    const modalEl = document.getElementById('vivillon-modal');
    const entryId = vivCard
        ? parseInt(vivCard.dataset.entryId, 10)
        : parseInt(modalEl?.dataset?.vivillonEntryId || 0, 10);
    if (!entryId) return;
    openPokemonModalDirect(entryId, { selectedFormKey: formKey });
}

export async function switchToVivillonModal() {
    closePokemonModal();
    await openVivillonModal();
}

export function filterVivillonTab(tabKey) {
    const baseTabCls = 'vivillon-tab px-2.5 sm:px-3 py-1.5 sm:py-1 rounded-xl text-[11px] sm:text-xs font-black uppercase border-2 cursor-pointer shrink-0';
    document.querySelectorAll('.vivillon-tab').forEach(tab => {
        tab.className = `${baseTabCls} border-transparent text-slate-600 hover:text-slate-950 hover:bg-slate-200/60`;
        tab.setAttribute('aria-selected', 'false');
    });
    const activeTab = document.getElementById(`vivillon-tab-${tabKey}`);
    if (activeTab) {
        activeTab.className = `${baseTabCls} border-slate-950 shadow-[1.5px_1.5px_0px_#0f172a] bg-pink-300 text-slate-950`;
        activeTab.setAttribute('aria-selected', 'true');
    }

    const secRegional = document.getElementById('vivillon-section-regional');
    const secEvent = document.getElementById('vivillon-section-event');
    if (secRegional) {
        secRegional.classList.toggle('hidden', tabKey === 'event');
    }
    if (secEvent) {
        secEvent.classList.toggle('hidden', tabKey === 'regional');
    }

    const hintTitle = document.getElementById('vivillon-hint-title');
    const hintText = document.getElementById('vivillon-hint-text');
    if (hintTitle && hintText) {
        if (tabKey === 'regional') {
            hintTitle.textContent = 'Motivos Regionales:';
            hintText.textContent = 'Se determinan por la región configurada en la Nintendo 3DS al iniciar la partida.';
        } else if (tabKey === 'event') {
            hintTitle.textContent = 'Motivos de Evento:';
            hintText.textContent = 'Fantasía (100 millones de intercambios en GTS) y Poké Ball (distribución oficial de evento).';
        } else {
            hintTitle.textContent = 'Patrones de Vivillon:';
            hintText.textContent = 'El motivo depende de la región configurada en la Nintendo 3DS al iniciar la partida. Los motivos Fantasía y Poké Ball son distribuciones de evento.';
        }
    }
}

export function updateVivillonModalUI() {
    const modal = document.getElementById('vivillon-modal');
    if (!modal) return;

    const isShiny = Boolean(state.isShinydexMode);
    const isModern = Boolean(state.isModernMode || window.POKEDEX_CONFIG?.isModernActive);
    const totalForms = parseInt(modal.dataset.vivillonTotalForms || '20', 10) || 20;

    const modePill = document.getElementById('vivillon-mode-pill');
    if (modePill) {
        modePill.textContent = isShiny ? '✨ Shiny' : 'Normal';
    }

    let caughtCount = 0;
    document.querySelectorAll('.vivillon-card').forEach(btn => {
        const isFormCaught = isShiny ? (btn.dataset.shinyCaught === 'true') : (btn.dataset.caught === 'true');
        if (isFormCaught) caughtCount++;

        const isEvent = btn.dataset.formGroup === 'event';
        btn.classList.remove('bg-emerald-50', 'border-emerald-700', 'bg-white', 'hover:bg-slate-50', 'bg-amber-50/70', 'hover:bg-amber-50');
        if (isFormCaught) {
            btn.classList.add('bg-emerald-50', 'border-emerald-700');
        } else if (isEvent) {
            btn.classList.add('bg-amber-50/70', 'hover:bg-amber-50');
        } else {
            btn.classList.add('bg-white', 'hover:bg-slate-50');
        }

        const badge = btn.querySelector('.vivillon-badge');
        if (badge) {
            badge.textContent = isFormCaught ? '✓ Atrapado' : 'Falta';
            badge.className = isFormCaught
                ? 'vivillon-badge px-1.5 py-0.5 rounded-md text-[8px] font-black uppercase tracking-wider border border-slate-950 bg-emerald-500 text-white'
                : 'vivillon-badge px-1.5 py-0.5 rounded-md text-[8px] font-black uppercase tracking-wider border border-slate-950 bg-slate-100 text-slate-500';
        }

        const actionBtn = btn.querySelector('.vivillon-action-btn');
        if (actionBtn) {
            const actionText = actionBtn.querySelector('.vivillon-action-text');
            if (actionText) actionText.textContent = isFormCaught ? 'Liberar' : 'Capturar';
            actionBtn.className = isFormCaught
                ? 'vivillon-action-btn mt-1.5 w-full py-1 px-1.5 rounded-lg text-[9.5px] font-black uppercase tracking-wider border-2 border-slate-950 shadow-[1.5px_1.5px_0px_#0f172a] bg-rose-500 hover:bg-rose-600 text-white flex items-center justify-center gap-1 cursor-pointer transition-colors'
                : 'vivillon-action-btn mt-1.5 w-full py-1 px-1.5 rounded-lg text-[9.5px] font-black uppercase tracking-wider border-2 border-slate-950 shadow-[1.5px_1.5px_0px_#0f172a] bg-emerald-500 hover:bg-emerald-400 text-white flex items-center justify-center gap-1 cursor-pointer transition-colors';
        }

        const img = btn.querySelector('.vivillon-sprite');
        if (img) {
            const targetSrc = isShiny
                ? (isModern ? btn.dataset.spriteModernShiny : btn.dataset.spriteRetroShiny)
                : (isModern ? btn.dataset.spriteModern : btn.dataset.spriteRetro);
            if (targetSrc && img.getAttribute('src') !== targetSrc) {
                img.setAttribute('src', targetSrc);
            }
        }
    });

    const pct = totalForms > 0 ? Math.round((caughtCount / totalForms) * 1000) / 10 : 0;
    const countEl = document.getElementById('vivillon-progress-count');
    const pctEl = document.getElementById('vivillon-progress-percent');
    const barEl = document.getElementById('vivillon-progress-bar');
    if (countEl) countEl.textContent = `${caughtCount} / ${totalForms}`;
    if (pctEl) pctEl.textContent = `${pct}%`;
    if (barEl) barEl.style.width = `${pct}%`;
}

export async function toggleVivillonCatch(formKey) {
    const modal = document.getElementById('vivillon-modal');
    const vivCard = document.querySelector(".pokemon-card[data-name='vivillon']");
    const entryId = vivCard
        ? parseInt(vivCard.dataset.entryId, 10)
        : parseInt(modal?.dataset?.vivillonEntryId || 0, 10);
    if (!entryId || !formKey) return;

    const btn = document.getElementById(`vivillon-card-${formKey}`);
    const isShiny = Boolean(state.isShinydexMode);
    const currentlyCaught = btn
        ? (isShiny ? btn.dataset.shinyCaught === 'true' : btn.dataset.caught === 'true')
        : false;

    if (currentlyCaught && isReleaseConfirmationEnabled()) {
        const label = btn?.querySelector('span')?.textContent?.trim() || formKey;
        const confirmed = await requestReleaseConfirmation({
            name: `Vivillon (${label})`,
            isShiny
        });
        if (!confirmed) return;
    }

    const config = window.POKEDEX_CONFIG || {};
    const targetStatus = !currentlyCaught;

    try {
        const resp = await fetch('/api/form-catch/toggle/', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json',
                'X-CSRFToken': getCsrfToken()
            },
            body: JSON.stringify({
                entry_id: entryId,
                form_key: formKey,
                is_shiny: isShiny,
                target_status: targetStatus,
                game_slug: config.gameSlug,
                is_national: Boolean(config.isNational)
            })
        });
        if (!resp.ok) throw new Error(`HTTP ${resp.status}`);
        const data = await resp.json();
        if (!data.success) return;

        if (btn) {
            if (isShiny) {
                btn.dataset.shinyCaught = data.is_caught ? 'true' : 'false';
            } else {
                btn.dataset.caught = data.is_caught ? 'true' : 'false';
            }
        }

        if (window.POKEDEX_CONFIG) {
            window.POKEDEX_CONFIG.vivillonStats = {
                normal: { caught: data.forms_normal_count, percent: data.forms_normal_percent },
                shiny: { caught: data.forms_shiny_count, percent: data.forms_shiny_percent }
            };
            window.POKEDEX_CONFIG.normalStats = {
                caught: data.global_normal_caught,
                percent: data.global_normal_percent
            };
            window.POKEDEX_CONFIG.shinyStats = {
                caught: data.global_shiny_caught,
                percent: data.global_shiny_percent
            };
        }

        updateVivillonModalUI();

        if (vivCard) {
            vivCard.dataset.caught = data.entry_is_caught ? 'true' : 'false';
            vivCard.dataset.shinyCaught = data.entry_is_shiny ? 'true' : 'false';
            if (typeof updateCardUI === 'function') {
                updateCardUI(vivCard);
            }
        }
        if (typeof updateProgressBarUI === 'function') {
            updateProgressBarUI(
                isShiny ? data.global_shiny_caught : data.global_normal_caught,
                isShiny ? data.global_shiny_percent : data.global_normal_percent
            );
        }
        if (typeof invalidateNationalRegionCache === 'function') invalidateNationalRegionCache();
        if (typeof invalidatePokedexModeCache === 'function') invalidatePokedexModeCache();
        if (typeof updateNationalRegionsBadgeUI === 'function') updateNationalRegionsBadgeUI();
    } catch (err) {
        console.error('Error toggling Vivillon form catch:', err);
    }
}
