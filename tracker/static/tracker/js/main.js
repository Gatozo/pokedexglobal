/**
 * Pokédex Global - Entrada Principal (main.js)
 * Orquestador de módulos ES6, registro de eventos globales y compatibilidad con templates HTML.
 */

import { state, config, currentGameSlug, UNOWN_CHAMBER_HINTS } from './state.js';
import { getCsrfToken, postJson, prefetchLazyModal } from './api.js';
import { playPokemonCry, playModalCry, setActiveModalCryUrl } from './audio.js';
import { 
    toggleShinydexMode, 
    updateProgressBarUI, 
    updateCardUI, 
    applyShinydexMode, 
    setSpriteStyle, 
    toggleCatch,
    updateNationalRegionsBadgeUI
} from './cards.js';
import { 
    switchNationalRegion, 
    updateBarButtonsUI, 
    initNationalGenerationBar 
} from './national_bar.js';
import {
    switchPokedexMode,
    initPokedexModeSwitcher,
    getActivePokedexPathname
} from './pokedex_mode.js';
import { 
    setStatusFilter, 
    normalizeSearchText, 
    matchesLocationQuery, 
    toggleFilterPanel, 
    toggleFilterSection,
    updateFilterUI, 
    toggleFilterTag, 
    toggleSafariTag,
    toggleFilterType, 
    clearAllFilters, 
    filterCards,
    restoreFilterState,
    isFilterPersistenceEnabled,
    clearSavedFilterStorageForGame
} from './filters.js';
import {
    isConfirmReleaseModalOpen,
    resolveReleaseConfirmation
} from './confirm_release.js';
import { 
    openStoneModal, 
    closeStoneModal, 
    handleStoneModalBackdropClick 
} from './modal_stones.js';
import { 
    openExclusivesModal, 
    closeExclusivesModal, 
    handleExclusivesBackdropClick, 
    switchExclusivesTab, 
    toggleExclusiveCatch, 
    updateExclusivesProgressUI, 
    updateExclusivesModalUI, 
    updateExclusivesCardStatus,
    toggleExclusivesAccordion
} from './modal_exclusives.js';
import { 
    openTransfersModal, 
    closeTransfersModal, 
    handleTransfersBackdropClick, 
    toggleTransferCatch, 
    updateTransfersCardStatus,
    toggleTransfersInfoAccordion
} from './modal_transfers.js';
import { 
    openUnownModal, 
    closeUnownModal, 
    openClassicUnownModal, 
    openUnownLetterCard,
    switchToUnownModal, 
    filterUnownChamber, 
    updateUnownModalUI, 
    toggleUnownFormCatch,
    toggleUnownHistoricalAccordion,
    toggleUnownHgssAccordion,
    toggleUnownSinnohAccordion,
    initUnownMarquees
} from './modal_unown.js';
import {
    openVivillonModal,
    closeVivillonModal,
    openClassicVivillonModal,
    openVivillonFormCard,
    switchToVivillonModal,
    filterVivillonTab,
    updateVivillonModalUI,
    toggleVivillonCatch
} from './modal_vivillon.js';
import {
    openMegasModal,
    closeMegasModal,
    openMegaFormCard,
    filterMegasTab,
    updateMegasModalUI,
    toggleMegaStone
} from './modal_megas.js';
import { 
    openPokemonModal, 
    openPokemonModalDirect, 
    closePokemonModal, 
    handleModalBackdropClick, 
    updateModalCatchStatus, 
    modalToggleCatch, 
    updateModalNavButtons, 
    getModalNavigableCards, 
    navigatePokemonModal, 
    updateRotateButtonUI, 
    updateModalSpriteDisplay, 
    toggleModalSpriteOrientation, 
    getEntryData, 
    applyCardForm, 
    cycleCardPokemonForm, 
    applyModalForm, 
    cycleModalPokemonForm,
    toggleComicCaveAccordion,
    toggleModalNotesAccordion,
    renderModalNotes,
    resetModalNotesAccordion,
    toggleModalObtainingAccordion,
    resetModalObtainingAccordion,
    renderModalGender,
    toggleModalGender
} from './modal_comic.js';
import { 
    setModalUrlHash, 
    clearModalUrlHash, 
    syncUrlToCurrentOpenModal, 
    syncModalFromUrlHash, 
    closeAllModals, 
    releaseScrollIfNoModalOpen,
    bringModalToFront,
    registerModalClose 
} from './url_sync.js';
import {
    openGameConfigModal,
    closeGameConfigModal,
    handleGameConfigBackdropClick,
    saveGameConfig,
    resetGameConfig,
    renderConfigPreview,
    initGameConfig,
    toggleFeebasPhraseAccordion,
    toggleFeebasGen4LottoAccordion,
    togglePrimoAccordion,
    openFeebasMapModal,
    closeFeebasMapModal,
    handleFeebasMapBackdropClick,
    scrollFeebasMapTo,
    highlightFeebasSpot,
    toggleFeebasMapGrid,
    openWhiteForestModal,
    closeWhiteForestModal,
    handleWhiteForestBackdropClick,
    switchWhiteForestTab,
    toggleWhiteForestResident,
    filterWhiteForestResidents,
    clearWhiteForestSearch,
    clearWhiteForestSelection,
    saveWhiteForestConfig
} from './game_config.js';

// Exposición al objeto window para compatibilidad total con eventos inline onclick="..." de los templates
window.toggleShinydexMode = toggleShinydexMode;
window.updateProgressBarUI = updateProgressBarUI;
window.updateCardUI = updateCardUI;
window.applyShinydexMode = applyShinydexMode;
window.setSpriteStyle = setSpriteStyle;
window.toggleCatch = toggleCatch;
window.updateNationalRegionsBadgeUI = updateNationalRegionsBadgeUI;
window.switchNationalRegion = switchNationalRegion;
window.switchPokedexMode = switchPokedexMode;
window.updateBarButtonsUI = updateBarButtonsUI;

window.setStatusFilter = setStatusFilter;
window.normalizeSearchText = normalizeSearchText;
window.matchesLocationQuery = matchesLocationQuery;
window.toggleFilterPanel = toggleFilterPanel;
window.toggleFilterSection = toggleFilterSection;
window.updateFilterUI = updateFilterUI;
window.toggleFilterTag = toggleFilterTag;
window.toggleSafariTag = toggleSafariTag;
window.toggleFilterType = toggleFilterType;
window.clearAllFilters = clearAllFilters;
window.filterCards = filterCards;

window.playPokemonCry = playPokemonCry;
window.playModalCry = playModalCry;

window.openStoneModal = openStoneModal;
window.closeStoneModal = closeStoneModal;
window.handleStoneModalBackdropClick = handleStoneModalBackdropClick;

window.openExclusivesModal = openExclusivesModal;
window.closeExclusivesModal = closeExclusivesModal;
window.handleExclusivesBackdropClick = handleExclusivesBackdropClick;
window.switchExclusivesTab = switchExclusivesTab;
window.toggleExclusiveCatch = toggleExclusiveCatch;
window.updateExclusivesProgressUI = updateExclusivesProgressUI;
window.updateExclusivesModalUI = updateExclusivesModalUI;
window.updateExclusivesCardStatus = updateExclusivesCardStatus;
window.toggleExclusivesAccordion = toggleExclusivesAccordion;

window.openTransfersModal = openTransfersModal;
window.closeTransfersModal = closeTransfersModal;
window.handleTransfersBackdropClick = handleTransfersBackdropClick;
window.toggleTransferCatch = toggleTransferCatch;
window.updateTransfersCardStatus = updateTransfersCardStatus;
window.toggleTransfersInfoAccordion = toggleTransfersInfoAccordion;

window.openUnownModal = openUnownModal;
window.closeUnownModal = closeUnownModal;
window.openClassicUnownModal = openClassicUnownModal;
window.openUnownLetterCard = openUnownLetterCard;
window.switchToUnownModal = switchToUnownModal;
window.filterUnownChamber = filterUnownChamber;
window.updateUnownModalUI = updateUnownModalUI;
window.toggleUnownFormCatch = toggleUnownFormCatch;
window.toggleUnownHistoricalAccordion = toggleUnownHistoricalAccordion;
window.toggleUnownHgssAccordion = toggleUnownHgssAccordion;
window.toggleUnownSinnohAccordion = toggleUnownSinnohAccordion;
window.initUnownMarquees = initUnownMarquees;

window.openVivillonModal = openVivillonModal;
window.closeVivillonModal = closeVivillonModal;
window.openClassicVivillonModal = openClassicVivillonModal;
window.openVivillonFormCard = openVivillonFormCard;
window.switchToVivillonModal = switchToVivillonModal;
window.filterVivillonTab = filterVivillonTab;
window.updateVivillonModalUI = updateVivillonModalUI;
window.toggleVivillonCatch = toggleVivillonCatch;

window.openMegasModal = openMegasModal;
window.closeMegasModal = closeMegasModal;
window.openMegaFormCard = openMegaFormCard;
window.filterMegasTab = filterMegasTab;
window.updateMegasModalUI = updateMegasModalUI;
window.toggleMegaStone = toggleMegaStone;

window.openPokemonModal = openPokemonModal;
window.openPokemonModalDirect = openPokemonModalDirect;
window.closePokemonModal = closePokemonModal;
window.handleModalBackdropClick = handleModalBackdropClick;
window.updateModalCatchStatus = updateModalCatchStatus;
window.modalToggleCatch = modalToggleCatch;
window.navigatePokemonModal = navigatePokemonModal;
window.updateRotateButtonUI = updateRotateButtonUI;
window.updateModalSpriteDisplay = updateModalSpriteDisplay;
window.toggleModalSpriteOrientation = toggleModalSpriteOrientation;
window.applyCardForm = applyCardForm;
window.cycleCardPokemonForm = cycleCardPokemonForm;
window.applyModalForm = applyModalForm;
window.cycleModalPokemonForm = cycleModalPokemonForm;
window.toggleComicCaveAccordion = toggleComicCaveAccordion;
window.toggleModalNotesAccordion = toggleModalNotesAccordion;
window.resetModalNotesAccordion = resetModalNotesAccordion;
window.renderModalNotes = renderModalNotes;
window.toggleModalObtainingAccordion = toggleModalObtainingAccordion;
window.resetModalObtainingAccordion = resetModalObtainingAccordion;
window.renderModalGender = renderModalGender;
window.toggleModalGender = toggleModalGender;

window.setModalUrlHash = setModalUrlHash;
window.clearModalUrlHash = clearModalUrlHash;
window.syncModalFromUrlHash = syncModalFromUrlHash;
window.closeAllModals = closeAllModals;
window.getCsrfToken = getCsrfToken;
window.bringModalToFront = bringModalToFront;
window.registerModalClose = registerModalClose;

// Funciones de configuración de partida (Munchlax y Feebas)
window.openGameConfigModal = openGameConfigModal;
window.closeGameConfigModal = closeGameConfigModal;
window.handleGameConfigBackdropClick = handleGameConfigBackdropClick;
window.saveGameConfig = saveGameConfig;
window.resetGameConfig = resetGameConfig;
window.renderConfigPreview = renderConfigPreview;
window.toggleFeebasPhraseAccordion = toggleFeebasPhraseAccordion;
window.toggleFeebasGen4LottoAccordion = toggleFeebasGen4LottoAccordion;
window.togglePrimoAccordion = togglePrimoAccordion;
window.openFeebasMapModal = openFeebasMapModal;
window.closeFeebasMapModal = closeFeebasMapModal;
window.handleFeebasMapBackdropClick = handleFeebasMapBackdropClick;
window.scrollFeebasMapTo = scrollFeebasMapTo;
window.highlightFeebasSpot = highlightFeebasSpot;
window.toggleFeebasMapGrid = toggleFeebasMapGrid;
window.openWhiteForestModal = openWhiteForestModal;
window.closeWhiteForestModal = closeWhiteForestModal;
window.handleWhiteForestBackdropClick = handleWhiteForestBackdropClick;
window.switchWhiteForestTab = switchWhiteForestTab;
window.toggleWhiteForestResident = toggleWhiteForestResident;
window.filterWhiteForestResidents = filterWhiteForestResidents;
window.clearWhiteForestSearch = clearWhiteForestSearch;
window.clearWhiteForestSelection = clearWhiteForestSelection;
window.saveWhiteForestConfig = saveWhiteForestConfig;

// Marcar el framework interactivo modular como 100% cargado y listo
window.__pokedexReady = true;

// Procesar inmediatamente la cola de acciones prioritarias solicitadas durante la carga inicial
if (window.__pokedexActionQueue && window.__pokedexActionQueue.length > 0) {
    const queue = window.__pokedexActionQueue.slice();
    window.__pokedexActionQueue = [];
    queue.forEach(item => {
        if (typeof window[item.fnName] === 'function') {
            try {
                window[item.fnName].apply(null, item.args);
            } catch (err) {
                console.error('Error al ejecutar acción diferida prioritaria:', item.fnName, err);
            }
        }
    });
}

// Atajos de teclado (Escape para cerrar modales, flechas ←/→ para navegar Pokémon)
document.addEventListener('keydown', (e) => {
    const comicModal = document.getElementById('comic-modal');
    const isComicOpen = comicModal && !comicModal.classList.contains('opacity-0');

    if (isComicOpen) {
        if (e.key === 'ArrowLeft') {
            e.preventDefault();
            navigatePokemonModal(-1);
            return;
        }
        if (e.key === 'ArrowRight') {
            e.preventDefault();
            navigatePokemonModal(1);
            return;
        }
    }

    if (e.key === 'Escape') {
        if (isConfirmReleaseModalOpen()) {
            e.preventDefault();
            resolveReleaseConfirmation(false);
            return;
        }
        const unownModal = document.getElementById('unown-modal');
        if (unownModal && !unownModal.classList.contains('opacity-0')) {
            closeUnownModal();
            return;
        }
        const stoneModal = document.getElementById('stone-location-modal');
        if (stoneModal && !stoneModal.classList.contains('opacity-0')) {
            closeStoneModal();
            return;
        }
        if (isComicOpen) {
            closePokemonModal();
            return;
        }
        const transModal = document.getElementById('transfers-modal');
        if (transModal && !transModal.classList.contains('opacity-0')) {
            closeTransfersModal();
            return;
        }
        closeExclusivesModal();
    }
});

// Interceptor de máxima prioridad en fase de captura (capture: true) para respuesta inmediata al hacer clic
document.addEventListener('click', (e) => {
    // 1. Clic en botón Exclusivos
    if (e.target.closest('#btn-exclusives')) {
        openExclusivesModal();
        e.stopPropagation();
        return;
    }
    // 2. Clic en botón Transferir
    if (e.target.closest('#btn-transfers')) {
        openTransfersModal();
        e.stopPropagation();
        return;
    }
    // 3. Clic en botón Filtros
    if (e.target.closest('#btn-filter-toggle')) {
        toggleFilterPanel();
        e.stopPropagation();
        return;
    }
    // 4. Clic en tarjeta de Pokémon (abre el modal cómic de inmediato sin esperar a otros eventos)
    const card = e.target.closest('.pokemon-card');
    if (card && !e.target.closest('button') && !e.target.closest('a') && !e.target.closest('input')) {
        const entryId = parseInt(card.dataset.entryId, 10);
        if (entryId) {
            openPokemonModal(entryId);
            e.stopPropagation();
            return;
        }
    }
}, { capture: true, passive: false });

// Navegación con historial del navegador (Atrás / Adelante con cambio de Pokédex, región y deep links)
window.addEventListener('popstate', async () => {
    const url = new URL(window.location.href);
    if (url.pathname !== getActivePokedexPathname()) {
        await switchPokedexMode(window.location.href, null, false);
    }
    syncModalFromUrlHash();
    const gen = url.searchParams.get('gen');
    if (gen && typeof window.switchNationalRegion === 'function') {
        window.switchNationalRegion(gen, null, false);
    }
});

// Sincronización inicial si la URL ya contiene un hash al cargar
if (window.location.hash) {
    syncModalFromUrlHash();
}

// Configuración inicial sincronizada sin salto de frame (soporta ejecución asíncrona)
function onDOMReady(fn) {
    if (document.readyState !== 'loading') {
        fn();
    } else {
        document.addEventListener('DOMContentLoaded', fn);
    }
}

onDOMReady(async () => {
    try {
        const savedStyle = localStorage.getItem('pokedex_sprite_style');
        const cookieMatch = document.cookie.match(/(?:^|;\s*)pokedex_sprite_style=([^;]*)/);
        const cookieStyle = cookieMatch ? cookieMatch[1] : null;

        if (savedStyle && savedStyle !== cookieStyle) {
            document.cookie = 'pokedex_sprite_style=' + savedStyle + '; path=/; max-age=31536000; SameSite=Lax';
        }

        const targetStyle = savedStyle || cookieStyle;
        if (targetStyle && targetStyle !== state.currentSpriteStyle && document.getElementById('btn-style-retro')) {
            setSpriteStyle(targetStyle);
        }
    } catch (e) {}

    try {
        const gameGen = parseInt(document.getElementById('game-generation')?.value || config.gameGeneration || 1, 10);
        if (gameGen >= 2) {
            const savedShinydex = localStorage.getItem('pokedex_shinydex_' + currentGameSlug);
            // Si la cookie no estaba sincronizada pero en localStorage sí
            if (savedShinydex === '1' && !state.isShinydexMode) {
                state.isShinydexMode = true;
                applyShinydexMode(true);
                document.cookie = 'pokedex_shinydex_' + currentGameSlug + '=1; path=/; max-age=31536000; SameSite=Lax';
            } else if (savedShinydex === '0' && state.isShinydexMode) {
                state.isShinydexMode = false;
                applyShinydexMode(false);
                document.cookie = 'pokedex_shinydex_' + currentGameSlug + '=0; path=/; max-age=31536000; SameSite=Lax';
            } else if (savedShinydex === null && state.isShinydexMode) {
                localStorage.setItem('pokedex_shinydex_' + currentGameSlug, '1');
            }
        }
    } catch (e) {}

    try {
        initNationalGenerationBar();
    } catch (e) {}

    try {
        initPokedexModeSwitcher();
    } catch (e) {}

    // Prefetch silencioso de modales secundarios y catálogo de piedras al pasar el ratón o enfocar
    try {
        const handlePrefetch = (e) => {
            const btnExcl = e.target.closest('#btn-exclusives');
            if (btnExcl) {
                prefetchLazyModal('exclusives', 'exclusives-modal', 'modal_exclusives');
                return;
            }
            const btnTrans = e.target.closest('#btn-transfers');
            if (btnTrans) {
                prefetchLazyModal('transfers', 'transfers-modal', 'modal_transfers');
            }
        };
        document.addEventListener('mouseover', handlePrefetch, { passive: true });
        document.addEventListener('focusin', handlePrefetch, { passive: true });
    } catch (e) {}

    try {
        initGameConfig();
    } catch (e) {}

    const wasRestoringFilters = document.documentElement.classList.contains('pokedex-restoring-filters');
    try {
        if (isFilterPersistenceEnabled()) {
            restoreFilterState();
            updateFilterUI();
            await filterCards();
        } else {
            clearSavedFilterStorageForGame();
            updateFilterUI();
        }
    } catch (e) {
    } finally {
        if (wasRestoringFilters) {
            await new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve)));
            document.documentElement.classList.add('pokedex-filters-revealed');
        }
        document.documentElement.classList.remove('pokedex-restoring-filters');
    }

    // Re-evaluar deep link por si la tarjeta se encontraba más abajo en el render inicial
    if (window.location.hash) {
        syncModalFromUrlHash();
    }
});
