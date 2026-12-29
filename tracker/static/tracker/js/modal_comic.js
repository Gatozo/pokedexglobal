/**
 * Pokédex Global - Modal Estilo Cómic del Pokémon (modal_comic.js)
 * Visualización de biometría, textos de Pokédex, sprites con rotación y formas alternas.
 */

import { state, config, getActiveSeasonFormKey } from './state.js';
import { setActiveModalCryUrl } from './audio.js';
import { 
    setModalUrlHash, 
    syncUrlToCurrentOpenModal, 
    releaseScrollIfNoModalOpen, 
    lockModalScroll,
    bringModalToFront,
    registerModalClose
} from './url_sync.js';
import { openStoneModal, prefetchStonesCatalog } from './modal_stones.js';
import { openUnownModal } from './modal_unown.js';
import { openVivillonModal } from './modal_vivillon.js';
import { toggleCatch, setElementHomeOffset } from './cards.js';
import { loadGameConfig, getMunchlaxTreeNames } from './game_config.js';
import { calculatePrimoWords } from './primo_calculator.js';
import { getWhiteForestPokemonStatus } from './white_forest_data.js';
import { getSafariHgssRequirements } from './safari_hgss_data.js';

const _entryDataCache = new Map();
const _cardFormIndex = new Map();
const _cardSeasonRevision = new Map();
let activeModalFormIndex = 0;
let isModalBackView = false;
let activeModalGender = 'male';

export async function openPokemonModal(entryId, updateHistory = true) {
    const card = document.getElementById(`card-${entryId}`);
    const anyCard = card || document.querySelector(`[data-entry-id="${entryId}"]`);
    const cardName = (anyCard && anyCard.dataset && anyCard.dataset.name) || '';
    if (cardName === 'unown' && (config.hasUnownModal || document.getElementById('unown-modal'))) {
        await openUnownModal(updateHistory);
        return;
    }
    if (cardName === 'vivillon' && (config.hasVivillonModal || document.getElementById('vivillon-modal'))) {
        await openVivillonModal(updateHistory);
        return;
    }
    await openPokemonModalDirect(entryId);
    if (updateHistory) {
        let slug = null;
        if (anyCard && (anyCard.dataset.name || anyCard.dataset.number)) {
            slug = anyCard.dataset.name || String(anyCard.dataset.number);
        } else {
            const data = getEntryData(entryId);
            if (data) {
                slug = (data.name ? data.name.toLowerCase().replace(/[^a-z0-9]/g, '') : '') || String(data.number);
            }
        }
        if (slug) {
            setModalUrlHash(slug);
        }
    }
}

const BACK_SUPPORTED_MODERN_SPECIES = new Set([255, 399, 418, 419]);

export function updateRotateButtonUI() {
    const rotateBtn = document.getElementById('modal-rotate-sprite-btn');
    const btnText = document.getElementById('modal-rotate-btn-text');
    const btnIcon = document.getElementById('modal-rotate-btn-icon');

    const data = state.activeModalEntryId ? getEntryData(state.activeModalEntryId) : null;
    const num = data ? parseInt(data.number, 10) : 0;
    const hasModernBack = Boolean(data && (BACK_SUPPORTED_MODERN_SPECIES.has(num) || data.sprite_modern_back));

    // En modo moderno, solo se activa el giro para las especies con renders de espalda oficiales (Torchic, Bidoof, Buizel, Floatzel)
    if (state.currentSpriteStyle === 'modern' && !hasModernBack) {
        if (rotateBtn) rotateBtn.classList.add('hidden');
        isModalBackView = false;
        return;
    }

    if (rotateBtn) {
        rotateBtn.classList.remove('hidden');
    }

    if (btnText) {
        btnText.textContent = isModalBackView ? 'Frente' : 'Girar';
    }
    if (btnIcon) {
        if (isModalBackView) {
            btnIcon.classList.add('rotate-180');
        } else {
            btnIcon.classList.remove('rotate-180');
        }
    }
}

const GEN5_CROPPED_ANIM_RE = /\/(black|white|black-2|white-2|x|y)_animated(_shiny)?\//;
let _modalSpriteRequestToken = 0;

function isCroppedGen5AnimSrc(src) {
    return GEN5_CROPPED_ANIM_RE.test(src || '');
}

/**
 * Ajusta el tamaño del sprite en el modal para los GIFs animados de Gen 5
 * (black_animated / white_animated / black-2_animated / white-2_animated y sus variantes _shiny),
 * que vienen recortados al bounding box en lugar de usar un lienzo fijo de 96x96.
 */
function syncModalSpriteScale(modalImg) {
    if (!modalImg) return;
    const src = modalImg.currentSrc || modalImg.src || '';
    const isCroppedGen5Anim = isCroppedGen5AnimSrc(src);

    if (!isCroppedGen5Anim || !modalImg.naturalWidth || !modalImg.naturalHeight) {
        modalImg.style.width = '';
        modalImg.style.height = '';
        return;
    }

    const maxBox = window.innerWidth >= 640 ? 128 : 112;
    const scale = maxBox / 96;
    let targetW = Math.round(modalImg.naturalWidth * scale);
    let targetH = Math.round(modalImg.naturalHeight * scale);

    if (targetW > maxBox || targetH > maxBox) {
        const clamp = Math.min(maxBox / targetW, maxBox / targetH);
        targetW = Math.round(targetW * clamp);
        targetH = Math.round(targetH * clamp);
    }

    modalImg.style.width = `${targetW}px`;
    modalImg.style.height = `${targetH}px`;
}

export function updateModalSpriteDisplay() {
    if (!state.activeModalEntryId) return;
    const data = getEntryData(state.activeModalEntryId);
    if (!data) return;

    const modalImg = document.getElementById('modal-pokemon-img');
    if (!modalImg) return;

    const hasForms = data.forms && data.forms.length > 1;
    const form = (hasForms && data.forms) ? (data.forms[activeModalFormIndex] || data.forms[0]) : null;
    let targetSrc = '';

    if (hasForms && form) {
        if (isModalBackView) {
            if (state.isShinydexMode) {
                targetSrc = (state.currentSpriteStyle === 'modern' && form.sprite_modern_shiny_back)
                    ? form.sprite_modern_shiny_back
                    : (state.currentSpriteStyle === 'retro' && form.modal_retro_sprite_shiny_back_url)
                        ? form.modal_retro_sprite_shiny_back_url
                        : (form.sprite_retro_shiny_back || form.modal_retro_sprite_shiny_back_url || form.sprite_retro_shiny);
            } else {
                targetSrc = (state.currentSpriteStyle === 'modern' && form.sprite_modern_back)
                    ? form.sprite_modern_back
                    : (state.currentSpriteStyle === 'retro' && form.modal_retro_sprite_back_url)
                        ? form.modal_retro_sprite_back_url
                        : (form.sprite_retro_back || form.modal_retro_sprite_back_url || form.sprite_retro);
            }
        } else {
            if (state.isShinydexMode) {
                if (state.currentSpriteStyle === 'retro') {
                    targetSrc = form.modal_retro_sprite_shiny_url || form.sprite_retro_shiny || data.sprite_retro_shiny;
                } else {
                    targetSrc = form.sprite_modern_shiny || form.modal_retro_sprite_shiny_url || form.sprite_retro_shiny || form.sprite_modern;
                }
            } else {
                if (state.currentSpriteStyle === 'retro') {
                    targetSrc = form.modal_retro_sprite_url || form.sprite_retro || data.sprite_retro;
                } else {
                    targetSrc = form.sprite_modern || form.modal_retro_sprite_url || form.sprite_retro;
                }
            }
        }
        modalImg.alt = `${form.display_name || form.name || data.name} (${isModalBackView ? 'Espalda' : 'Frente'})`;
    } else {
        const isFemale = (activeModalGender === 'female');
        const femaleSprites = (isFemale && data.gender_info && data.gender_info.female_sprites) ? data.gender_info.female_sprites : null;

        if (isModalBackView) {
            if (state.currentSpriteStyle === 'modern') {
                if (state.isShinydexMode) {
                    targetSrc = (femaleSprites && femaleSprites.modern_shiny_back) || data.sprite_modern_shiny_back || (femaleSprites && femaleSprites.retro_shiny_back) || data.sprite_retro_shiny_back;
                } else {
                    targetSrc = (femaleSprites && femaleSprites.modern_back) || data.sprite_modern_back || (femaleSprites && femaleSprites.retro_back) || data.sprite_retro_back;
                }
            } else {
                if (state.isShinydexMode) {
                    targetSrc = (femaleSprites && (femaleSprites.retro_shiny_animated_back || femaleSprites.retro_shiny_back)) || data.modal_retro_sprite_shiny_back_url || data.sprite_retro_shiny_back || data.sprite_retro_shiny;
                } else {
                    targetSrc = (femaleSprites && (femaleSprites.retro_animated_back || femaleSprites.retro_back)) || data.modal_retro_sprite_back_url || data.sprite_retro_back || data.sprite_retro;
                }
            }
        } else {
            if (state.isShinydexMode) {
                if (state.currentSpriteStyle === 'retro' && ((femaleSprites && femaleSprites.retro_shiny) || data.sprite_retro_shiny)) {
                    targetSrc = (femaleSprites && femaleSprites.retro_shiny) || data.sprite_retro_shiny;
                } else {
                    targetSrc = (femaleSprites && femaleSprites.modern_shiny) || (femaleSprites && femaleSprites.retro_shiny) || data.sprite_modern_shiny || data.sprite_retro_shiny || data.sprite_modern;
                }
            } else {
                if (state.currentSpriteStyle === 'retro' && ((femaleSprites && femaleSprites.retro) || data.sprite_retro)) {
                    targetSrc = (femaleSprites && femaleSprites.retro) || data.sprite_retro;
                } else {
                    targetSrc = (femaleSprites && femaleSprites.modern) || (femaleSprites && femaleSprites.retro) || data.sprite_modern;
                }
            }
        }
        const genderText = isFemale ? 'Hembra' : 'Macho';
        modalImg.alt = `${data.name} (${genderText}, ${isModalBackView ? 'Espalda' : 'Frente'})`;
    }

    if (targetSrc) {
        let targetHomeY = '';
        if (targetSrc.includes('/home/')) {
            if (hasForms && form) {
                targetHomeY = isModalBackView ? (form.home_y_back || '') : (form.home_y || '');
            } else {
                const isFemale = (activeModalGender === 'female');
                const femaleSprites = (isFemale && data.gender_info && data.gender_info.female_sprites) ? data.gender_info.female_sprites : null;
                if (isModalBackView) {
                    targetHomeY = (femaleSprites && femaleSprites.modern_back)
                        ? (femaleSprites.home_y_back || '')
                        : (data.home_y_back || '');
                } else {
                    targetHomeY = (femaleSprites && (state.isShinydexMode ? femaleSprites.modern_shiny : femaleSprites.modern))
                        ? (femaleSprites.home_y || '')
                        : (data.home_y || '');
                }
            }
        }
        setElementHomeOffset(modalImg, targetHomeY);

        const requestToken = ++_modalSpriteRequestToken;
        const needsPreScale = isCroppedGen5AnimSrc(targetSrc);
        const currentAttrSrc = modalImg.getAttribute('src') || '';
        const isSameAlreadyReady = (currentAttrSrc === targetSrc) && modalImg.complete && modalImg.naturalWidth > 0;

        const revealModalSprite = () => {
            if (requestToken !== _modalSpriteRequestToken) return;
            syncModalSpriteScale(modalImg);
            modalImg.style.opacity = '';
        };

        modalImg.onerror = () => {
            modalImg.onerror = null;
            if (requestToken !== _modalSpriteRequestToken) return;
            const isFemale = (activeModalGender === 'female');
            const femaleSprites = (isFemale && data.gender_info && data.gender_info.female_sprites) ? data.gender_info.female_sprites : null;
            let fallback;
            if (hasForms && form) {
                if (isModalBackView) {
                    fallback = state.isShinydexMode
                        ? (form.sprite_retro_shiny_back || form.sprite_modern_shiny_back || form.sprite_retro_shiny || form.sprite_retro)
                        : (form.sprite_retro_back || form.sprite_modern_back || form.sprite_retro || form.sprite_modern);
                } else {
                    fallback = state.isShinydexMode
                        ? (form.sprite_retro_shiny || form.sprite_modern_shiny || form.sprite_retro)
                        : (form.sprite_retro || form.sprite_modern);
                }
            } else if (isModalBackView) {
                fallback = state.isShinydexMode
                    ? ((femaleSprites && (femaleSprites.retro_shiny_back || femaleSprites.modern_shiny_back)) || data.sprite_retro_shiny_back || data.sprite_modern_shiny_back || data.sprite_retro_shiny)
                    : ((femaleSprites && (femaleSprites.retro_back || femaleSprites.modern_back)) || data.sprite_retro_back || data.sprite_modern_back || data.sprite_retro);
            } else {
                fallback = (femaleSprites && (femaleSprites.retro_static || femaleSprites.retro)) || data.sprite_modern || data.sprite_retro;
            }
            if (fallback && fallback === targetSrc) {
                fallback = isModalBackView
                    ? (state.isShinydexMode ? (data.sprite_retro_shiny_back || data.sprite_retro_shiny) : (data.sprite_retro_back || data.sprite_retro))
                    : (state.isShinydexMode ? (data.sprite_retro_shiny || data.sprite_modern_shiny) : (data.sprite_retro || data.sprite_modern));
            }
            if (fallback && modalImg.getAttribute('src') !== fallback && modalImg.src !== fallback) {
                if (!fallback.includes('/home/')) {
                    setElementHomeOffset(modalImg, '');
                }
                if (!isCroppedGen5AnimSrc(fallback)) {
                    modalImg.style.width = '';
                    modalImg.style.height = '';
                }
                modalImg.onload = revealModalSprite;
                modalImg.src = fallback;
                if (modalImg.complete && modalImg.naturalWidth > 0) {
                    revealModalSprite();
                } else if (!isCroppedGen5AnimSrc(fallback)) {
                    modalImg.style.opacity = '';
                }
            } else {
                modalImg.style.width = '';
                modalImg.style.height = '';
                modalImg.style.opacity = '';
            }
        };

        if (isSameAlreadyReady) {
            revealModalSprite();
        } else {
            // Ocultar temporalmente los GIFs recortados de Gen 5 hasta conocer naturalWidth/naturalHeight
            // para evitar que se pinten estirados a 128x128 antes de ajustar la escala.
            modalImg.style.width = '';
            modalImg.style.height = '';
            modalImg.style.opacity = needsPreScale ? '0' : '';
            modalImg.onload = revealModalSprite;
            modalImg.src = targetSrc;
            if (modalImg.complete && modalImg.naturalWidth > 0) {
                revealModalSprite();
            }
        }
    }

    const isCurrentModernBack = (state.currentSpriteStyle === 'modern' && isModalBackView && targetSrc && targetSrc.includes('/home/'));
    if (state.currentSpriteStyle === 'retro' || (isModalBackView && !isCurrentModernBack)) {
        modalImg.classList.add('pixel-art');
    } else {
        modalImg.classList.remove('pixel-art');
    }

    updateRotateButtonUI();
    renderModalGender(data);
}

export function toggleModalSpriteOrientation() {
    isModalBackView = !isModalBackView;
    updateModalSpriteDisplay();
}

const GENDER_ICON_MALE_SVG = `<svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="9.5" cy="14.5" r="5.5"></circle><path d="M13.5 10.5L20 4M14.5 4H20v5.5"></path></svg>`;
const GENDER_ICON_FEMALE_SVG = `<svg class="w-4 h-4 shrink-0" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.8" stroke-linecap="round" stroke-linejoin="round"><circle cx="12" cy="9" r="5.5"></circle><path d="M12 14.5V21M8.5 18h7"></path></svg>`;

export function renderModalGender(data) {
    const container = document.getElementById('modal-gender-container');
    const btn = document.getElementById('modal-gender-btn');
    const icon = document.getElementById('modal-gender-icon');
    const label = document.getElementById('modal-gender-label');
    const notice = document.getElementById('modal-gender-notice');
    if (!container || !btn || !icon || !label || !notice) return;

    const gInfo = data ? data.gender_info : null;
    if (!gInfo || gInfo.gender_type === 'genderless') {
        container.classList.add('hidden');
        return;
    }

    container.classList.remove('hidden');

    if (gInfo.gender_type === 'female_only') {
        activeModalGender = 'female';
        btn.className = 'w-7 h-7 rounded-lg border-[1.5px] border-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] flex items-center justify-center select-none cursor-default bg-pink-300 text-pink-950 pointer-events-none shrink-0';
        btn.title = 'Solo hembra';
        btn.setAttribute('aria-label', 'Solo hembra');
        icon.innerHTML = GENDER_ICON_FEMALE_SVG;
        label.textContent = 'Hembra';
        notice.className = 'absolute top-[calc(100%+4px)] right-0 text-[8px] sm:text-[8.5px] font-black tracking-wider uppercase text-pink-950 bg-pink-100/95 px-1.5 py-0.5 rounded border border-slate-950 shadow-[1px_1px_0px_0px_#0f172a] whitespace-nowrap select-none pointer-events-none z-30';
        notice.classList.remove('hidden');
        notice.textContent = 'Solo hembra';
        return;
    }

    if (gInfo.gender_type === 'male_only') {
        activeModalGender = 'male';
        btn.className = 'w-7 h-7 rounded-lg border-[1.5px] border-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] flex items-center justify-center select-none cursor-default bg-sky-200 text-sky-950 pointer-events-none shrink-0';
        btn.title = 'Solo macho';
        btn.setAttribute('aria-label', 'Solo macho');
        icon.innerHTML = GENDER_ICON_MALE_SVG;
        label.textContent = 'Macho';
        notice.className = 'absolute top-[calc(100%+4px)] right-0 text-[8px] sm:text-[8.5px] font-black tracking-wider uppercase text-sky-950 bg-sky-100/95 px-1.5 py-0.5 rounded border border-slate-950 shadow-[1px_1px_0px_0px_#0f172a] whitespace-nowrap select-none pointer-events-none z-30';
        notice.classList.remove('hidden');
        notice.textContent = 'Solo macho';
        return;
    }

    // Especies con ambos géneros (con o sin diferencias visuales)
    if (activeModalGender === 'female') {
        btn.className = 'w-7 h-7 rounded-lg border-[1.5px] border-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] flex items-center justify-center transition-all select-none cursor-pointer bg-pink-300 text-pink-950 hover:bg-pink-400 shrink-0';
        btn.title = 'Cambiar género (Hembra)';
        btn.setAttribute('aria-label', 'Cambiar género');
        icon.innerHTML = GENDER_ICON_FEMALE_SVG;
        label.textContent = 'Hembra';
        if (!gInfo.has_visual_differences) {
            notice.className = 'absolute top-[calc(100%+4px)] right-0 text-[8px] sm:text-[8.5px] font-black tracking-wider uppercase text-slate-800 bg-white/95 px-1.5 py-0.5 rounded border border-slate-950 shadow-[1px_1px_0px_0px_#0f172a] whitespace-nowrap select-none pointer-events-none z-30';
            notice.classList.remove('hidden');
            notice.textContent = 'Sin cambios';
        } else {
            notice.classList.add('hidden');
        }
    } else {
        btn.className = 'w-7 h-7 rounded-lg border-[1.5px] border-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] flex items-center justify-center transition-all select-none cursor-pointer bg-sky-200 text-sky-950 hover:bg-sky-300 shrink-0';
        btn.title = 'Cambiar género (Macho)';
        btn.setAttribute('aria-label', 'Cambiar género');
        icon.innerHTML = GENDER_ICON_MALE_SVG;
        label.textContent = 'Macho';
        notice.classList.add('hidden');
    }
}

export function toggleModalGender() {
    if (!state.activeModalEntryId) return;
    const data = getEntryData(state.activeModalEntryId);
    if (!data || !data.gender_info || !data.gender_info.can_toggle) return;

    activeModalGender = (activeModalGender === 'male') ? 'female' : 'male';
    renderModalGender(data);
    updateModalSpriteDisplay();
}
window.toggleModalGender = toggleModalGender;

function getScopedEntryCacheKey(entryId) {
    const cfg = window.POKEDEX_CONFIG || {};
    const gSlug = cfg.gameSlug || '';
    const isNat = cfg.isNational ? '1' : '0';
    return `${gSlug}:${isNat}:${entryId}`;
}

export function getEntryData(entryId) {
    const cacheKey = getScopedEntryCacheKey(entryId);
    let data = _entryDataCache.get(cacheKey) || _entryDataCache.get(`${cacheKey}:nat`);
    if (!data) {
        const dataScript = document.getElementById(`entry-data-${entryId}`);
        if (!dataScript) return null;
        try {
            data = JSON.parse(dataScript.textContent);
            _entryDataCache.set(cacheKey, data);
        } catch (e) {
            console.error("Error al parsear datos del Pokémon", e);
            return null;
        }
    }
    return data;
}

export async function getEntryDataAsync(entryId, options = {}) {
    const forceNational = Boolean(options && options.forceNational);
    const cacheKey = forceNational
        ? `${getScopedEntryCacheKey(entryId)}:nat`
        : getScopedEntryCacheKey(entryId);
    let data = _entryDataCache.get(cacheKey);
    if (data) return data;

    const dataScript = !forceNational ? document.getElementById(`entry-data-${entryId}`) : null;
    if (dataScript) {
        try {
            data = JSON.parse(dataScript.textContent);
            _entryDataCache.set(cacheKey, data);
            return data;
        } catch (e) {
            console.error("Error al parsear datos locales del Pokémon", e);
        }
    }

    try {
        const cfg = window.POKEDEX_CONFIG || {};
        const params = new URLSearchParams();
        if (cfg.gameSlug) params.set('game', cfg.gameSlug);
        if (forceNational) {
            params.set('national', '1');
        } else if (typeof cfg.isNational === 'boolean') {
            params.set('national', cfg.isNational ? '1' : '0');
        }
        const qs = params.toString();
        const res = await fetch(`/api/catalog/entry/${entryId}/modal/${qs ? `?${qs}` : ''}`);
        if (res.ok) {
            data = await res.json();
            _entryDataCache.set(cacheKey, data);
            return data;
        }
    } catch (e) {
        console.error("Error al obtener detalle del Pokémon bajo demanda", e);
    }
    return null;
}

export function syncEntryDataCatchStatus(entryId, isCaught) {
    const cacheKey = getScopedEntryCacheKey(entryId);
    const cached = _entryDataCache.get(cacheKey);
    if (cached) {
        if (state.isShinydexMode) {
            cached.is_shiny_caught = Boolean(isCaught);
        } else {
            cached.is_caught = Boolean(isCaught);
        }
    }
}

export function applyCardForm(entryId, formIdx) {
    const data = getEntryData(entryId);
    if (!data || !data.forms || !data.forms.length) return;
    const form = data.forms[formIdx];
    if (!form) return;

    _cardFormIndex.set(entryId, formIdx);

    // 1. Imagen en la tarjeta
    const img = document.getElementById(`img-${entryId}`);
    if (img) {
        let targetSrc = '';
        if (state.isShinydexMode) {
            if (state.currentSpriteStyle === 'retro' && form.sprite_retro_shiny) {
                targetSrc = form.sprite_retro_shiny;
                img.classList.add('pixel-art');
            } else {
                targetSrc = form.sprite_modern_shiny || form.sprite_retro_shiny || form.sprite_modern;
                img.classList.remove('pixel-art');
            }
        } else {
            if (state.currentSpriteStyle === 'retro' && form.sprite_retro) {
                targetSrc = form.sprite_retro;
                img.classList.add('pixel-art');
            } else {
                targetSrc = form.sprite_modern || form.sprite_retro;
                img.classList.remove('pixel-art');
            }
        }

        img.onerror = () => {
            img.onerror = null;
            const fallback = (state.isShinydexMode ? (form.modal_retro_sprite_shiny_url || form.sprite_modern_shiny || data.sprite_modern_shiny) : null)
                || form.modal_retro_sprite_url
                || form.sprite_modern
                || form.sprite_retro
                || data.sprite_modern
                || data.sprite_retro;
            if (fallback && img.src !== fallback) {
                img.src = fallback;
            }
        };

        if (targetSrc) {
            const formHomeY = Object.prototype.hasOwnProperty.call(form, 'home_y') ? form.home_y : (data.home_y || '');
            setElementHomeOffset(img, targetSrc.includes('/home/') ? formHomeY : '');
            img.src = targetSrc;
        }
        img.alt = form.display_name || form.name || data.name;
    }

    // 2. Tipos elementales en la tarjeta
    const cardTypes = document.getElementById(`card-types-${entryId}`);
    if (cardTypes) {
        cardTypes.innerHTML = '';
        const t1 = document.createElement('span');
        const pType = String(form.primary_type || '').toLowerCase();
        t1.className = `type-${pType} border border-slate-950 px-2 py-0.5 rounded text-[9px] font-black uppercase shadow-sm`;
        t1.textContent = form.primary_type_es;
        cardTypes.appendChild(t1);

        if (form.secondary_type && form.secondary_type_es) {
            const t2 = document.createElement('span');
            const sType = String(form.secondary_type || '').toLowerCase();
            t2.className = `type-${sType} border border-slate-950 px-2 py-0.5 rounded text-[9px] font-black uppercase shadow-sm`;
            t2.textContent = form.secondary_type_es;
            cardTypes.appendChild(t2);
        }
    }

    // 3. Nombre en la tarjeta: siempre se mantiene el nombre normal de la especie
    const cardName = document.getElementById(`card-name-${entryId}`);
    if (cardName) {
        cardName.textContent = data.name;
    }
}

export function cycleCardPokemonForm(entryId, direction) {
    const data = getEntryData(entryId);
    if (!data || !data.forms || data.forms.length <= 1) return;
    const curIdx = _cardFormIndex.get(entryId) || 0;
    const newIdx = (curIdx + direction + data.forms.length) % data.forms.length;
    applyCardForm(entryId, newIdx);

    // Si el modal está abierto con este mismo Pokémon, sincronizar también el modal
    if (state.activeModalEntryId === entryId) {
        applyModalForm(newIdx);
    }
}

export function getObtainingCtaHtml(isOpen) {
    const label = isOpen ? 'Ocultar detalles' : 'Ver detalles';
    const chevronClass = isOpen ? 'rotate-180' : '';
    return `<span id="modal-obtaining-cta" class="inline-flex items-center gap-1.5 whitespace-nowrap text-[10px] sm:text-xs font-black text-slate-950 bg-emerald-400 hover:bg-emerald-300 border-2 border-slate-950 rounded px-2.5 py-0.5 shadow-[1.5px_1.5px_0px_0px_#0f172a] select-none transition-all cursor-pointer"><span class="cta-label">${label}</span><svg class="cta-icon w-3.5 h-3.5 text-slate-950 transform transition-transform duration-200 ${chevronClass}" viewBox="0 0 20 20" fill="currentColor"><path fill-rule="evenodd" d="M5.293 7.293a1 1 0 011.414 0L10 10.586l3.293-3.293a1 1 0 111.414 1.414l-4 4a1 1 0 01-1.414 0l-4-4a1 1 0 010-1.414z" clip-rule="evenodd" /></svg></span>`;
}

export function getMobileObtainingBadgeLabel(fullLabel) {
    const raw = String(fullLabel || 'Desconocido').trim();
    const primary = raw.split('/')[0].trim();
    const lower = primary.toLowerCase();

    if (lower.startsWith('exclusivo')) return 'Exclusivo';
    if (lower.includes('legendario')) return 'Legendario';
    if (lower.includes('errante')) return 'Errante';
    if (lower.includes('mítico') || lower.includes('mitico')) return 'Mítico';
    if (lower.includes('evento')) return 'Evento';
    if (lower.startsWith('intercambio')) return 'Intercambio';
    if (lower.includes('transfer') || lower.includes('trasladador')) return 'Transfer.';
    if (lower.startsWith('fósil') || lower.startsWith('fosil')) return 'Fósil';
    if (lower.startsWith('regalo')) return 'Regalo';
    if (lower.includes('casino')) return 'Casino';
    if (lower.startsWith('premio')) return lower.includes('dojo') ? 'Dojo' : 'Premio';
    if (lower.startsWith('crianza') || lower.startsWith('cría') || lower.startsWith('cria')) return 'Crianza';
    if (lower.startsWith('evolución') || lower.startsWith('evolucion')) return 'Evolución';
    if (lower.startsWith('salvaje')) return 'Salvaje';
    if (lower.startsWith('safari')) return 'Safari';
    if (lower.startsWith('huevo')) return 'Huevo';
    if (lower.startsWith('estático') || lower.startsWith('estatico') || lower.startsWith('encuentro fijo')) return 'Estático';
    if (lower.includes('variocolor')) return 'Variocolor';
    if (lower.startsWith('edición') || lower.startsWith('edicion')) return 'Edición';
    if (lower.startsWith('ruinas')) return 'Ruinas';
    if (lower.includes('ranger')) return 'Ranger';
    if (lower.startsWith('mascota')) return 'Mascota';
    if (lower.startsWith('parque nacional')) return 'Parque';
    return primary;
}

export function renderModalObtaining(data, activeForm = null) {
    const isUnownWithForm = (data.name && data.name.toLowerCase() === 'unown') && activeForm && activeForm.locations;
    const hasFormObtaining = Boolean(activeForm && (activeForm.locations || activeForm.summary));

    let obt;
    if (isUnownWithForm) {
        obt = {
            type: activeForm.type || (data.obtaining ? data.obtaining.type : 'wild'),
            summary: activeForm.summary || (data.obtaining ? data.obtaining.summary : `Exclusivo de ${activeForm.chamber_name || 'su cámara'}.`),
            locations: activeForm.locations || (data.obtaining ? data.obtaining.locations : []),
            badge_label: activeForm.badge_label || (data.obtaining ? data.obtaining.badge_label : 'Salvaje'),
            badge_color: activeForm.badge_color || (data.obtaining ? data.obtaining.badge_color : 'emerald'),
            is_unique: activeForm.is_unique || (data.obtaining ? data.obtaining.is_unique : false),
        };
    } else if (hasFormObtaining) {
        obt = {
            type: activeForm.type || (data.obtaining ? data.obtaining.type : 'wild'),
            summary: activeForm.summary || (data.obtaining ? data.obtaining.summary : ''),
            locations: activeForm.locations || (data.obtaining ? data.obtaining.locations : []),
            badge_label: activeForm.badge_label || (data.obtaining ? data.obtaining.badge_label : 'Salvaje'),
            badge_color: activeForm.badge_color || (data.obtaining ? data.obtaining.badge_color : 'emerald'),
            is_unique: activeForm.is_unique || (data.obtaining ? data.obtaining.is_unique : false),
        };
    } else {
        obt = data.obtaining || {};
    }

    const uniqueBadgeElem = document.getElementById('modal-unique-badge');
    if (uniqueBadgeElem) {
        if (obt.is_unique) {
            uniqueBadgeElem.classList.add('hidden', 'sm:inline-block');
        } else {
            uniqueBadgeElem.classList.add('hidden');
            uniqueBadgeElem.classList.remove('sm:inline-block');
        }
    }

    const badgeElem = document.getElementById('modal-obtaining-badge');
    if (badgeElem) {
        const fullLabel = obt.badge_label || 'Desconocido';
        const mobileLabel = getMobileObtainingBadgeLabel(fullLabel);
        const mobileSpan = document.createElement('span');
        mobileSpan.className = 'sm:hidden';
        mobileSpan.textContent = mobileLabel;
        const desktopSpan = document.createElement('span');
        desktopSpan.className = 'hidden sm:inline';
        desktopSpan.textContent = fullLabel;
        badgeElem.replaceChildren(mobileSpan, desktopSpan);

        const badgeColorMap = {
            'emerald': 'bg-emerald-400 text-slate-950',
            'amber': 'bg-amber-400 text-slate-950',
            'indigo': 'bg-indigo-400 text-white',
            'sky': 'bg-sky-400 text-slate-950',
            'rose': 'bg-rose-500 text-white',
            'violet': 'bg-purple-400 text-white',
            'pink': 'bg-pink-400 text-slate-950',
            'slate': 'bg-slate-300 text-slate-900',
        };
        const badgeColorClass = badgeColorMap[obt.badge_color] || 'bg-amber-300 text-slate-950';
        badgeElem.className = `border-2 border-slate-950 font-black text-[9.5px] sm:text-xs uppercase px-1.5 sm:px-2.5 py-0.5 rounded shadow-[1.5px_1.5px_0px_0px_#0f172a] whitespace-nowrap max-w-[140px] sm:max-w-none truncate ${badgeColorClass}`;
    }

    const summaryEl = document.getElementById('modal-obtaining-summary');
    const ctaContainer = document.getElementById('modal-obtaining-cta-container');
    const detailsContainer = document.getElementById('modal-obtaining-details');
    const isDetailsOpen = Boolean(detailsContainer && !detailsContainer.classList.contains('hidden'));

    // Filtrado dinámico especial para Munchlax según configuración de partida del usuario (Gen 4)
    let displayLocations = obt.locations ? [...obt.locations] : [];
    let isMunchlaxConfigured = false;
    let munchlaxTreeCount = 0;

    const isMunchlaxSpecies = (data.name && data.name.toLowerCase() === 'munchlax') || (parseInt(data.number, 10) === 446);
    if (isMunchlaxSpecies) {
        const gameCfg = loadGameConfig();
        if (gameCfg && (gameCfg.tid !== undefined && gameCfg.tid !== null)) {
            const calculatedTreeNames = getMunchlaxTreeNames(gameCfg.tid, gameCfg.sid);
            if (calculatedTreeNames && calculatedTreeNames.length > 0) {
                isMunchlaxConfigured = true;
                munchlaxTreeCount = calculatedTreeNames.length;
                displayLocations = displayLocations.filter(loc => {
                    // Mantener crianza u otros métodos no relacionados con árboles
                    if (loc.method && !loc.method.includes('Árboles de Miel') && !loc.method.includes('Miel')) {
                        return true;
                    }
                    // Mantener únicamente los árboles coincidentes con los calculados
                    return calculatedTreeNames.includes(loc.area);
                });
            }
        }
    }

    // Detección especial de Feebas en Rubí, Zafiro y Esmeralda (Gen 3 Hoenn) o Diamante, Perla y Platino (Gen 4 Sinnoh)
    const activeGameSlug = (window.POKEDEX_CONFIG && window.POKEDEX_CONFIG.gameSlug) || '';
    const isGen3Hoenn = ['ruby', 'sapphire', 'emerald'].includes(activeGameSlug);
    const isGen4Sinnoh = ['diamond', 'pearl', 'platinum'].includes(activeGameSlug);
    const isGen4HGSS = activeGameSlug.startsWith('heartgold') || activeGameSlug.startsWith('soulsilver');
    const isGen5Unova = ['black', 'white', 'black-2', 'white-2'].includes(activeGameSlug);
    const isFeebasSpecies = (data.name && data.name.toLowerCase() === 'feebas') || (parseInt(data.number, 10) === 349);
    let isFeebasConfigured = false;
    let feebasSpotCount = 0;
    let feebasLocationName = isGen4Sinnoh ? 'Monte Corona (Sótano)' : 'Ruta 119';
    let feebasEditActionName = isGen4Sinnoh ? 'Editar Lotería' : 'Editar Frase';

    if (isFeebasSpecies) {
        const gameCfg = loadGameConfig(activeGameSlug);
        if (isGen3Hoenn && gameCfg && gameCfg.spots && gameCfg.spots.length > 0) {
            isFeebasConfigured = true;
            feebasSpotCount = gameCfg.spots.length;
        } else if (isGen4Sinnoh && gameCfg && ((gameCfg.feebasSpots && gameCfg.feebasSpots.length > 0) || Boolean(gameCfg.groupSeed) || (gameCfg.lottoToday !== undefined && gameCfg.lottoToday !== null))) {
            isFeebasConfigured = true;
            feebasSpotCount = (gameCfg.feebasSpots && gameCfg.feebasSpots.length) ? gameCfg.feebasSpots.length : 4;
        }
    }

    // Detección especial de Huevos de Cástor en HeartGold y SoulSilver (Gen 4 HGSS)
    const natNumber = parseInt(data.number, 10);
    const pokemonName = (data.name || '').toLowerCase();
    const isMareep = pokemonName === 'mareep' || [53, 179].includes(natNumber);
    const isWooper = pokemonName === 'wooper' || [56, 194].includes(natNumber);
    const isSlugma = pokemonName === 'slugma' || [216, 218].includes(natNumber);
    const isPrimoEggSpecies = isGen4HGSS && (isMareep || isWooper || isSlugma);
    let primoRewardId = null;
    let primoCalc = null;
    let isPrimoConfigured = false;
    let hgssCfg = null;

    if (isPrimoEggSpecies) {
        if (isMareep) primoRewardId = 8;
        else if (isWooper) primoRewardId = 9;
        else if (isSlugma) primoRewardId = 10;
        const baseHgssSlug = activeGameSlug.startsWith('soulsilver') ? 'soulsilver' : 'heartgold';
        hgssCfg = loadGameConfig(baseHgssSlug);
        if (hgssCfg && hgssCfg.tid !== undefined && hgssCfg.tid !== null && hgssCfg.tid !== '') {
            primoCalc = calculatePrimoWords(hgssCfg.tid, primoRewardId, hgssCfg.primoLang || 'es');
            isPrimoConfigured = Boolean(primoCalc);
        }
    }

    // Detección especial de Bosque Blanco en Pokémon Blanco (Gen 5)
    const isWhiteGame = activeGameSlug === 'white';
    const hasWhiteForestLocation = isWhiteGame && displayLocations.some(loc => (loc.area || '').toLowerCase().includes('bosque blanco'));
    let whiteForestStatus = null;
    if (hasWhiteForestLocation) {
        const wfCfg = loadGameConfig('white');
        const wfIds = (wfCfg && Array.isArray(wfCfg.whiteForestResidents)) ? wfCfg.whiteForestResidents : [];
        whiteForestStatus = getWhiteForestPokemonStatus(natNumber, wfIds);
    }

    const formatWfMissingResidentMessage = (status) => {
        if (!status) return '';
        const gRes = status.requiredGrassResident;
        const sList = status.requiredSurfResidents || [];
        if (gRes && sList.length > 0) {
            const surfNames = sList.map(r => `${r.trainerClass} ${r.name}`).join(', ');
            return `Para que aparezca en tu Bosque Blanco debe venir <strong>${gRes.trainerClass} ${gRes.name}</strong> (Hierba alta) o alguno de estos residentes para Surf: <strong>${surfNames}</strong>.`;
        }
        if (gRes) {
            return `Para que aparezca en tu Bosque Blanco debe venir <strong>${gRes.trainerClass} ${gRes.name}</strong>.`;
        }
        if (sList.length > 0) {
            const surfNames = sList.map(r => `${r.trainerClass} ${r.name}`).join(', ');
            return `Para que aparezca surfeando en tu Bosque Blanco debe venir al menos uno de estos residentes: <strong>${surfNames}</strong>.`;
        }
        return '';
    };

    if (summaryEl) {
        const hasDetails = (displayLocations && displayLocations.length > 0) || Boolean(obt.evolution_info) || Boolean(data.evolution_stone) || Boolean(obt.historical_note);

        if (isMunchlaxConfigured) {
            summaryEl.innerHTML = `<span class="text-amber-800 font-black">Árboles de tu Partida:</span> Disponible en tus <span class="text-emerald-700 font-black underline decoration-emerald-400 underline-offset-2">${munchlaxTreeCount} árboles de miel configurados</span> (y crianza con Incienso Lento).`;
        } else if (isFeebasConfigured) {
            summaryEl.innerHTML = `
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                        <span class="text-sky-900 font-black">Casillas de Pesca Calculadas:</span> Pesca en tus <span class="text-sky-700 font-black underline decoration-sky-400 underline-offset-2">${feebasSpotCount} casillas de ${feebasLocationName}</span>.
                    </div>
                    <button 
                        type="button" 
                        onclick="event.stopPropagation(); openFeebasMapModal();" 
                        class="px-2.5 py-1 rounded-lg text-xs font-black uppercase tracking-wider border-2 border-slate-950 bg-amber-400 hover:bg-amber-300 text-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] transition-all cursor-pointer inline-flex items-center gap-1.5 shrink-0 self-start sm:self-auto"
                        title="Abrir mapa interactivo de casillas de Feebas en ${feebasLocationName}"
                    >
                        <span>🗺️ Ver Mapa</span>
                    </button>
                </div>
            `;
        } else if (whiteForestStatus && whiteForestStatus.isConfigured && whiteForestStatus.isActive) {
            const parts = [];
            if (whiteForestStatus.grassMatch) {
                const gm = whiteForestStatus.grassMatch;
                parts.push(`Hierba alta (<span class="text-emerald-700 font-black underline decoration-emerald-400 underline-offset-2">${gm.percentLabel}</span>)`);
            }
            if (whiteForestStatus.surfMatch) {
                const sm = whiteForestStatus.surfMatch;
                parts.push(`Surfeando (<span class="text-sky-700 font-black underline decoration-sky-400 underline-offset-2">${sm.percentLabel}</span>)`);
            }
            summaryEl.innerHTML = `
                <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                    <div>
                        <span class="text-emerald-800 font-black">Bosque Blanco:</span> Disponible en ${parts.join(' y ')} · Nv. 5.
                    </div>
                    <button
                        type="button"
                        onclick="event.stopPropagation(); openWhiteForestModal();"
                        class="px-2.5 py-1 rounded-lg text-[11px] font-black uppercase tracking-wider border-2 border-slate-950 bg-emerald-300 hover:bg-emerald-200 text-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] transition-all cursor-pointer inline-flex items-center gap-1 shrink-0 self-start sm:self-auto"
                    >
                        <img src="/media/items/nest-ball.png" alt="" class="w-4 h-4 object-contain pixel-art">
                        <span class="leading-none">Editar Bosque</span>
                    </button>
                </div>
            `;
        } else if (whiteForestStatus && whiteForestStatus.isConfigured && !whiteForestStatus.isActive) {
            const genericSummary = (obt.summary && obt.summary.trim()) ? obt.summary.trim() : 'Salvaje en el Bosque Blanco (Nv. 5 según los residentes presentes).';
            const missingHtml = formatWfMissingResidentMessage(whiteForestStatus);
            const gRes = whiteForestStatus.requiredGrassResident;
            const spriteHtml = gRes ? `<img src="${gRes.sprite}" alt="${gRes.name}" class="w-6 h-6 object-contain pixel-art shrink-0">` : `<img src="/media/items/nest-ball.png" alt="" class="w-5 h-5 object-contain pixel-art shrink-0">`;
            summaryEl.innerHTML = `
                <div class="space-y-2">
                    <p>${genericSummary}</p>
                    <div class="p-2 rounded-lg bg-amber-50 border border-amber-300 text-amber-950 text-xs font-bold flex flex-col sm:flex-row sm:items-center justify-between gap-2">
                        <div class="flex items-center gap-2 min-w-0">
                            ${spriteHtml}
                            <span class="leading-snug">${missingHtml}</span>
                        </div>
                        <button
                            type="button"
                            onclick="event.stopPropagation(); openWhiteForestModal();"
                            class="text-[10px] font-black uppercase text-amber-900 underline hover:text-amber-700 cursor-pointer shrink-0 self-start sm:self-auto"
                        >
                            Editar Bosque
                        </button>
                    </div>
                </div>
            `;
        } else if (obt.summary && obt.summary.trim()) {
            // Respetar siempre el resumen compilado oficial del catálogo para evitar mezclas falsas
            // (ej. "Salvaje en Ruta X y Guardería" o sobrescribir métodos especiales/evolutivos).
            summaryEl.textContent = obt.summary.trim();
        } else if (displayLocations && displayLocations.length > 0) {
            const primaryLocs = displayLocations.filter(loc => {
                const area = (loc.area || '').toLowerCase();
                const method = (loc.method || '').toLowerCase();
                return !area.includes('guarder') && !method.includes('crianza');
            });
            const fallbackLocs = primaryLocs.length > 0 ? primaryLocs : displayLocations;
            const typeLabel = (obt.type === 'wild') ? 'Salvaje' : ((obt.type === 'fishing') ? 'Pesca' : ((obt.type === 'transfer') ? 'Transferencia' : 'Disponible'));

            if (fallbackLocs.length > 2) {
                const loc1 = fallbackLocs[0].area;
                const loc2 = fallbackLocs[1].area;
                const remCount = fallbackLocs.length - 2;
                summaryEl.innerHTML = `${typeLabel} en <span class="text-slate-950 font-black">${loc1}</span>, <span class="text-slate-950 font-black">${loc2}</span> y <span class="text-emerald-700 font-black underline decoration-emerald-400 underline-offset-2">${remCount} ${remCount === 1 ? 'zona más' : 'zonas más'}</span>.`;
            } else if (fallbackLocs.length === 2) {
                const loc1 = fallbackLocs[0].area;
                const loc2 = fallbackLocs[1].area;
                summaryEl.innerHTML = `${typeLabel} en <span class="text-slate-950 font-black">${loc1}</span> y <span class="text-slate-950 font-black">${loc2}</span>.`;
            } else {
                const loc1 = fallbackLocs[0].area;
                summaryEl.innerHTML = `${typeLabel} en <span class="text-slate-950 font-black">${loc1}</span>.`;
            }
        } else if (obt.evolution_info) {
            const evoFrom = obt.evolution_info.from;
            summaryEl.innerHTML = `Evoluciona de <span class="text-slate-950 font-black">${evoFrom}</span>.`;
        } else {
            summaryEl.textContent = 'Sin información de obtención registrada.';
        }

        if (ctaContainer) {
            ctaContainer.innerHTML = hasDetails ? getObtainingCtaHtml(isDetailsOpen) : '';
        }
    }

    // Lista detallada de ubicaciones y/o evolución
    if (detailsContainer) {
        detailsContainer.innerHTML = '';

        if (obt.evolution_info) {
            const evoBox = document.createElement('div');
            const stone = data.evolution_stone;
            const evoText = obt.evolution_info.text || `Evoluciona de ${obt.evolution_info.from} (${obt.evolution_info.condition || ''})`;

            if (stone) {
                evoBox.className = 'text-xs bg-indigo-50/90 border-2 border-indigo-300 text-indigo-950 rounded-lg p-2.5 font-bold flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 mb-2 shadow-sm';
                evoBox.innerHTML = `
                    <div class="flex items-center gap-2">
                        <img src="${stone.icon_url}" alt="${stone.name}" class="w-5 h-5 object-contain inline-block shrink-0 drop-shadow-sm">
                        <span><strong>Evolución:</strong> ${evoText}</span>
                    </div>
                    <button 
                        type="button" 
                        data-stone-slug="${stone.slug}"
                        data-stone-name="${stone.name}"
                        class="btn-open-stone inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-white hover:bg-amber-50 border-2 border-slate-950 text-slate-900 text-[10px] font-black uppercase shadow-[1.5px_1.5px_0px_0px_#0f172a] transition-transform shrink-0 self-start sm:self-auto cursor-pointer"
                        title="Ver dónde conseguir ${stone.name}"
                    >
                        <img src="${stone.icon_url}" alt="" class="w-3.5 h-3.5 object-contain">
                        <span>Dónde conseguirlo</span>
                    </button>
                `;
                const btnStone = evoBox.querySelector('.btn-open-stone');
                if (btnStone) {
                    prefetchStonesCatalog();
                    btnStone.addEventListener('click', (e) => {
                        e.stopPropagation();
                        openStoneModal(stone.slug, stone.name);
                    });
                }
            } else {
                evoBox.className = 'text-xs bg-indigo-50 border-2 border-indigo-200 text-indigo-950 rounded-lg p-2.5 font-bold flex items-center gap-2 mb-2 shadow-sm';
                const evoIcon = (obt.evolution_info.trigger === 'trade') ? '/media/items/linking-cord.png' : '/media/items/rare-candy.png';
                evoBox.innerHTML = `<img src="${evoIcon}" alt="Evolución" class="w-4 h-4 object-contain pixel-art inline-block shrink-0"> <span><strong>Evolución:</strong> ${evoText}</span>`;
            }
            detailsContainer.appendChild(evoBox);
        } else if (data.evolution_stone && !isUnownWithForm) {
            const stone = data.evolution_stone;
            const itemBox = document.createElement('div');
            const isIncense = stone.slug.includes('incense');
            const isFossil = stone.category === 'fossil' || stone.slug.includes('fossil') || stone.slug === 'old-amber';
            const labelText = isIncense ? 'Incienso Requerido:' : (isFossil ? 'Fósil Requerido:' : 'Objeto Requerido:');
            itemBox.className = 'text-xs bg-amber-50/90 border-2 border-amber-300 text-amber-950 rounded-lg p-2.5 font-bold flex flex-col sm:flex-row sm:items-center justify-between gap-2.5 mb-2 shadow-sm';
            itemBox.innerHTML = `
                <div class="flex items-center gap-2">
                    <img src="${stone.icon_url}" alt="${stone.name}" class="w-5 h-5 object-contain inline-block shrink-0 drop-shadow-sm pixel-art">
                    <span><strong>${labelText}</strong> ${stone.name}</span>
                </div>
                <button 
                    type="button" 
                    data-stone-slug="${stone.slug}"
                    data-stone-name="${stone.name}"
                    class="btn-open-stone inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-white hover:bg-amber-100 border-2 border-slate-950 text-slate-900 text-[10px] font-black uppercase shadow-[1.5px_1.5px_0px_0px_#0f172a] transition-transform shrink-0 self-start sm:self-auto cursor-pointer"
                    title="Ver dónde conseguir ${stone.name}"
                >
                    <img src="${stone.icon_url}" alt="" class="w-3.5 h-3.5 object-contain pixel-art">
                    <span>Dónde conseguirlo</span>
                </button>
            `;
            const btnStone = itemBox.querySelector('.btn-open-stone');
            if (btnStone) {
                prefetchStonesCatalog();
                btnStone.addEventListener('click', (e) => {
                    e.stopPropagation();
                    openStoneModal(stone.slug, stone.name);
                });
            }
            detailsContainer.appendChild(itemBox);
        }

        if (displayLocations && displayLocations.length > 0) {
            if (obt.evolution_info || data.evolution_stone) {
                const wildTitle = document.createElement('div');
                wildTitle.className = 'text-[11px] font-bold text-slate-700 uppercase tracking-wide mb-1';
                wildTitle.textContent = (obt.type === 'fossil') ? 'Lugares de restauración / obtención:' : ((obt.type === 'breeding' || obt.type === 'gift') ? 'Lugares de obtención:' : ((obt.type === 'transfer') ? 'Método de transferencia:' : 'Lugares de captura / encuentro:'));
                detailsContainer.appendChild(wildTitle);
            }

            if (isMunchlaxConfigured) {
                const cfgHeader = document.createElement('div');
                cfgHeader.className = 'mb-2 p-2 rounded-lg bg-amber-50 border border-amber-300 text-amber-950 text-xs font-bold flex items-center justify-between gap-2';
                cfgHeader.innerHTML = `
                    <div class="flex items-center gap-1.5">
                        <img src="/media/items/honey.png" alt="" class="w-4 h-4 object-contain pixel-art">
                        <span>Árboles calculados por tu ID de Entrenador (${munchlaxTreeCount} activos)</span>
                    </div>
                    <button type="button" onclick="event.stopPropagation(); openGameConfigModal();" class="text-[10px] font-black uppercase text-amber-900 underline hover:text-amber-700 cursor-pointer">
                        Editar ID
                    </button>
                `;
                detailsContainer.appendChild(cfgHeader);
            }

            if (isFeebasConfigured) {
                const feebasHeader = document.createElement('div');
                feebasHeader.className = 'mb-2 p-2.5 rounded-xl bg-sky-50 border-2 border-sky-400 text-sky-950 text-xs font-bold flex flex-col sm:flex-row sm:items-center justify-between gap-2 shadow-[2px_2px_0px_0px_#0284c7]';
                feebasHeader.innerHTML = `
                    <div class="flex items-center gap-2">
                        <span class="text-lg">🗺️</span>
                        <div>
                            <span class="font-black uppercase text-sky-950 block">Mapa de Casillas de Feebas (${feebasSpotCount} calculadas)</span>
                            <span class="text-[10px] text-sky-800 font-bold block">50% de probabilidad en ${feebasLocationName}</span>
                        </div>
                    </div>
                    <div class="flex items-center gap-2 shrink-0">
                        <button type="button" onclick="event.stopPropagation(); openFeebasMapModal();" class="px-2.5 py-1 rounded-lg text-xs font-black uppercase tracking-wider border-2 border-slate-950 bg-amber-400 hover:bg-amber-300 text-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a] transition-all cursor-pointer flex items-center gap-1">
                            <span>🗺️ Abrir Mapa</span>
                        </button>
                        <button type="button" onclick="event.stopPropagation(); openGameConfigModal();" class="text-[10px] font-black uppercase text-sky-900 underline hover:text-sky-700 cursor-pointer">
                            ${feebasEditActionName}
                        </button>
                    </div>
                `;
                detailsContainer.appendChild(feebasHeader);
            }



            if (whiteForestStatus && whiteForestStatus.isConfigured && whiteForestStatus.isActive) {
                const wfHeader = document.createElement('div');
                wfHeader.className = 'mb-2 p-2.5 rounded-xl bg-emerald-50 border-2 border-emerald-500 text-emerald-950 text-xs font-bold flex flex-col sm:flex-row sm:items-center justify-between gap-2 shadow-[2px_2px_0px_0px_#059669]';
                const detailParts = [];
                if (whiteForestStatus.grassMatch) {
                    const gm = whiteForestStatus.grassMatch;
                    detailParts.push(`Hierba alta: <strong>${gm.percentLabel}</strong> (${gm.resident.trainerClass} ${gm.resident.name})`);
                }
                if (whiteForestStatus.surfMatch) {
                    const sm = whiteForestStatus.surfMatch;
                    detailParts.push(`Surfeando: <strong>${sm.percentLabel}</strong> (${sm.contributors.map(r => r.name).join(', ')})`);
                }
                const leadSprite = whiteForestStatus.grassMatch
                    ? whiteForestStatus.grassMatch.resident.sprite
                    : whiteForestStatus.surfMatch.contributors[0].sprite;
                wfHeader.innerHTML = `
                    <div class="flex items-center gap-2 min-w-0">
                        <img src="${leadSprite}" alt="" class="w-7 h-7 object-contain pixel-art shrink-0">
                        <div class="min-w-0">
                            <span class="font-black uppercase text-emerald-950 block">Activo en tu Bosque Blanco (${whiteForestStatus.selectedCount}/10 residentes)</span>
                            <span class="text-[11px] text-emerald-900 font-bold block leading-snug">${detailParts.join(' · ')}</span>
                        </div>
                    </div>
                    <button type="button" onclick="event.stopPropagation(); openWhiteForestModal();" class="text-[10px] font-black uppercase text-emerald-900 underline hover:text-emerald-700 cursor-pointer shrink-0 self-start sm:self-auto">
                        Editar Bosque
                    </button>
                `;
                detailsContainer.appendChild(wfHeader);
            } else if (whiteForestStatus && !whiteForestStatus.isConfigured) {
                const wfPrompt = document.createElement('div');
                wfPrompt.className = 'mb-2 p-2 rounded-lg bg-slate-50 border border-slate-300 text-slate-700 text-xs font-bold flex items-center justify-between gap-2';
                wfPrompt.innerHTML = `
                    <div class="flex items-center gap-1.5">
                        <img src="/media/items/nest-ball.png" alt="" class="w-4 h-4 object-contain pixel-art shrink-0">
                        <span>Configura tus residentes del Bosque Blanco para ver su porcentaje exacto.</span>
                    </div>
                    <button type="button" onclick="event.stopPropagation(); openWhiteForestModal();" class="text-[10px] font-black uppercase text-emerald-800 underline hover:text-emerald-600 cursor-pointer shrink-0">
                        Configurar
                    </button>
                `;
                detailsContainer.appendChild(wfPrompt);
            }

            const locList = document.createElement('div');
            locList.className = (displayLocations.length === 1) ? 'grid grid-cols-1 gap-2' : 'grid grid-cols-1 sm:grid-cols-2 gap-2';
            displayLocations.forEach(loc => {
                const item = document.createElement('div');
                const isBreedingOrEgg = loc.method && (loc.method.includes('Crianza') || loc.method.includes('Huevo'));
                const isPokewalker = (loc.area && loc.area.toLowerCase().includes('pokéwalker')) ||
                                     (loc.method && loc.method.toLowerCase().includes('pokéwalker')) ||
                                     (loc.area && loc.area.toLowerCase().includes('pokewalker')) ||
                                     (loc.method && loc.method.toLowerCase().includes('pokewalker'));
                const isTransfer = !isPokewalker && ((obt.type === 'transfer') || (loc.area && loc.area.includes('Transferencia')));
                const isDualSlot = loc.method && (loc.method.includes('Inserción Dual') || loc.method.includes('slot2-'));
                const isSwarm = loc.method && (loc.method.toLowerCase().includes('manada') || loc.method.toLowerCase().includes('swarm'));
                const isAlteringCave = loc.area && (loc.area.includes('Cueva Cambiante') || loc.area.toLowerCase().includes('altering-cave'));
                const isAlteringCaveInactive = isAlteringCave && (parseInt(data.number, 10) !== 41);
                const isConfiguredHoneyTree = isMunchlaxConfigured && loc.method && loc.method.includes('Árboles de Miel');

                const locIcon = isConfiguredHoneyTree
                    ? '/media/items/honey.png'
                    : (isBreedingOrEgg 
                        ? '/media/items/mystery-egg.png' 
                        : (isPokewalker
                            ? '/media/items/poke-radar.png'
                            : (isDualSlot ? '/media/items/up-grade.png' : (isTransfer ? '/media/items/linking-cord.png' : '/media/items/town-map.png'))));

                const cardBg = isConfiguredHoneyTree
                    ? 'bg-gradient-to-r from-amber-100 to-amber-50 border-amber-400 text-amber-950 shadow-[1.5px_1.5px_0px_0px_#d97706]'
                    : (isAlteringCaveInactive 
                        ? 'bg-amber-50/90 border-amber-300 text-amber-950' 
                        : (isBreedingOrEgg 
                            ? 'bg-pink-50/70 border-pink-200 text-pink-950' 
                            : (isPokewalker
                                ? 'bg-rose-50/90 border-rose-300 text-rose-950'
                                : (isDualSlot 
                                    ? 'bg-violet-50/90 border-violet-300 text-violet-950' 
                                    : (isSwarm
                                        ? 'bg-emerald-50/80 border-emerald-300 text-emerald-950'
                                        : (isTransfer ? 'bg-indigo-50/80 border-indigo-200 text-indigo-950' : 'bg-slate-50 border-slate-300 text-slate-800'))))));
                
                let methodLabel = isConfiguredHoneyTree ? 'Árbol de Miel de tu partida' : (isAlteringCaveInactive ? 'e-Reader inactivo' : loc.method);
                if (isDualSlot && !isAlteringCaveInactive) {
                    if (loc.method.includes('Cualquier GBA') || (loc.method.match(/Inserción Dual/g) || []).length >= 4) {
                        methodLabel = 'Cualquier GBA';
                    } else if (loc.method.includes('GBA:')) {
                        const carts = [];
                        loc.method.split(',').forEach(part => {
                            if (part.includes('GBA:')) {
                                const c = part.split('GBA:')[1].replace('Pokémon', '').replace(')', '').trim();
                                if (c && !carts.includes(c)) carts.push(c);
                            }
                        });
                        if (carts.length >= 4) {
                            methodLabel = 'Cualquier GBA';
                        } else if (carts.length > 0) {
                            methodLabel = `GBA: ${carts.join(' / ')}`;
                        } else {
                            methodLabel = 'Inserción Dual';
                        }
                    }
                }
                const methodClass = isAlteringCaveInactive 
                    ? 'text-[10px] text-amber-800 font-bold' 
                    : (isDualSlot 
                        ? 'text-[10px] text-violet-700 font-bold' 
                        : (isSwarm
                            ? 'text-[10px] text-emerald-700 font-bold'
                            : (isPokewalker
                                ? 'text-[10px] text-rose-700 font-semibold'
                                : (isBreedingOrEgg
                                    ? 'text-[10px] text-pink-800/90 font-semibold'
                                    : (isTransfer
                                        ? 'text-[10px] text-indigo-800/90 font-semibold'
                                        : 'text-[10px] text-slate-500 font-semibold')))));

                item.className = `flex items-center gap-3 px-3 py-2.5 border rounded-xl overflow-hidden min-h-[52px] shadow-[1px_1px_0px_0px_#0f172a] ${cardBg}`;
                item.title = isAlteringCaveInactive 
                    ? `${loc.area} (Evento e-Reader inactivo: imposible de encontrar in-game, solo Zubat aparece)` 
                    : `${loc.area} (${loc.method})`;
                item.innerHTML = `
                    <div class="w-7 h-7 flex items-center justify-center shrink-0">
                        <img src="${locIcon}" alt="" class="w-7 h-7 object-contain pixel-art drop-shadow-sm">
                    </div>
                    <div class="min-w-0 flex-1 space-y-0.5 text-left">
                        <div class="location-marquee-wrapper overflow-hidden whitespace-nowrap min-w-0 w-full relative">
                            <span class="location-marquee-text inline-block whitespace-nowrap font-black text-xs uppercase tracking-tight text-slate-900">${loc.area}</span>
                        </div>
                        <div class="location-marquee-wrapper overflow-hidden whitespace-nowrap min-w-0 w-full relative">
                            <span class="location-marquee-text inline-block whitespace-nowrap ${methodClass} leading-tight" title="${methodLabel}">${methodLabel}</span>
                        </div>
                    </div>
                `;
                locList.appendChild(item);
            });
            detailsContainer.appendChild(locList);

            // Nota explicativa histórica sobre Cueva Cambiante (evento e-Reader inactivo salvo para Zubat #41)
            const natNum = parseInt(data.number, 10);
            const hasAlteringCaveInactive = obt.locations.some(loc => 
                loc.area && (loc.area.includes('Cueva Cambiante') || loc.area.toLowerCase().includes('altering-cave'))
            ) && natNum !== 41;

            if (hasAlteringCaveInactive) {
                const caveNote = document.createElement('div');
                caveNote.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-amber-50';
                caveNote.innerHTML = `
                    <button 
                        type="button" 
                        class="w-full px-3 py-2 bg-amber-100/90 hover:bg-amber-100 text-amber-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                        onclick="toggleComicCaveAccordion(this)"
                        aria-expanded="false"
                    >
                        <div class="flex items-center gap-2 min-w-0">
                            <img src="/media/items/card-key.png" alt="Cueva Cambiante" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                            <span class="font-black uppercase text-[10px] sm:text-xs text-amber-900 tracking-wide">
                                Nota Histórica • Cueva Cambiante
                            </span>
                        </div>
                        <div class="flex items-center gap-1.5 shrink-0">
                            <span class="text-[10px] font-black uppercase text-amber-900/80 label-text">Ver nota</span>
                            <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </button>
                    <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-amber-50/70">
                        Aunque esta especie figura en los datos internos de la Cueva Cambiante, su aparición salvaje dependía de un evento especial con tarjetas del periférico <strong>Nintendo e-Reader (Mystery Event)</strong> que jamás llegó a distribuirse comercialmente en ningún lugar del mundo. Por ello, en el cartucho original únicamente aparece <strong>Zubat</strong> (con un ratio del 100%), siendo imposible encontrar a este Pokémon aquí en estado salvaje sin dicho periférico.
                    </div>
                `;
                detailsContainer.appendChild(caveNote);
            }

            // Nota explicativa de mecánica: Inserción Dual (Ranura 2 de GBA en Nintendo DS)
            const dualSlotLocs = obt.locations.filter(loc => loc.method && (loc.method.includes('Inserción Dual') || loc.method.includes('slot2-')));
            if (dualSlotLocs.length > 0) {
                // Extraer cartuchos únicos requeridos
                const cartridgesSet = new Set();
                let hasAnyGba = false;
                dualSlotLocs.forEach(loc => {
                    const m = loc.method || '';
                    if (m.includes('Cualquier GBA') || (m.match(/Inserción Dual/g) || []).length >= 4) {
                        hasAnyGba = true;
                    } else {
                        m.split(',').forEach(part => {
                            part = part.trim();
                            if (part.includes('GBA:')) {
                                const cName = part.split('GBA:')[1].replace(')', '').trim();
                                cartridgesSet.add(cName);
                            } else if (part.includes('Inserción Dual')) {
                                cartridgesSet.add('Cartucho de GBA compatible');
                            }
                        });
                    }
                });
                const cartridgesList = Array.from(cartridgesSet);
                if (cartridgesList.length >= 4) hasAnyGba = true;
                const isSingleCart = !hasAnyGba && cartridgesList.length === 1 && !cartridgesList[0].includes('compatible');
                const cartSummary = hasAnyGba
                    ? `Cartuchos de GBA compatibles: <strong>Cualquier cartucho de Game Boy Advance</strong> (Rubí, Zafiro, Esmeralda, Rojo Fuego o Verde Hoja).`
                    : (isSingleCart 
                        ? `Cartucho de Game Boy Advance requerido: <strong>${cartridgesList[0]}</strong>.` 
                        : (cartridgesList.length > 1 
                            ? `Cartuchos de GBA compatibles (cualquiera de ellos): <strong>${cartridgesList.join(', ')}</strong>.`
                            : `Requiere insertar un <strong>cartucho de GBA compatible</strong> (Rubí, Zafiro, Esmeralda, Rojo Fuego o Verde Hoja).`));

                const dualAccordion = document.createElement('div');
                dualAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-violet-50';
                dualAccordion.innerHTML = `
                    <button 
                        type="button" 
                        class="w-full px-3 py-2 bg-violet-100/90 hover:bg-violet-100 text-violet-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                        onclick="toggleComicCaveAccordion(this)"
                        aria-expanded="false"
                    >
                        <div class="flex items-center gap-2 min-w-0">
                            <img src="/media/items/up-grade.png" alt="Inserción Dual" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                            <span class="font-black uppercase text-[10px] sm:text-xs text-violet-900 tracking-wide truncate">
                                Mecánica • Inserción Dual (Ranura 2 de NDS)
                            </span>
                        </div>
                        <div class="flex items-center gap-1.5 shrink-0">
                            <span class="text-[10px] font-black uppercase text-violet-900/80 label-text">Ver nota</span>
                            <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </button>
                    <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-violet-50/70">
                        <p class="mb-1.5">
                            Esta especie aparece en estado salvaje en Sinnoh mediante la función de <strong>Inserción Dual</strong>. Para activar estos encuentros, debes insertar el cartucho físico de Game Boy Advance en la <strong>Ranura 2 (Slot 2)</strong> de una consola Nintendo DS / Nintendo DS Lite antes de encender tu partida.
                        </p>
                        <p class="text-violet-950 font-bold">
                            🎮 ${cartSummary}
                        </p>
                        <p class="mt-1.5 text-[10px] text-slate-600 font-medium italic">
                            * Si no dispones del cartucho físico o juegas en hardware sin Ranura 2 (DSi, 3DS o emulación), este Pokémon puede conseguirse transfiriéndolo desde el Parque Compi o mediante intercambio directo con Pokémon Platino o HeartGold / SoulSilver.
                        </p>
                    </div>
                `;
                detailsContainer.appendChild(dualAccordion);
            }

            // Nota explicativa de mecánica: Manadas Pokémon Diarias (Brotes)
            const swarmLocs = obt.locations.filter(loc => loc.method && (loc.method.toLowerCase().includes('manada') || loc.method.toLowerCase().includes('swarm')));
            if (swarmLocs.length > 0) {
                // Comprobar si es exclusivamente salvaje por manada (sin contar guardería / crianza)
                const otherWildLocs = obt.locations.filter(loc => {
                    const m = (loc.method || '').toLowerCase();
                    const a = (loc.area || '').toLowerCase();
                    return !m.includes('manada') && !m.includes('swarm') && !m.includes('crianza') && !a.includes('guardería') && !a.includes('guarderia');
                });
                const isExclusiveWild = otherWildLocs.length === 0;

                const introText = isExclusiveWild
                    ? `Esta especie aparece en estado salvaje exclusivamente durante eventos de <strong>Manada Pokémon diaria</strong>${(isGen4Sinnoh || isGen5Unova) ? ' tras obtener la Pokédex Nacional' : ''}.`
                    : `Esta especie aparece con una alta frecuencia especial durante eventos de <strong>Manada Pokémon diaria</strong>${(isGen4Sinnoh || isGen5Unova) ? ' tras obtener la Pokédex Nacional' : ''}.`;

                const howItWorksTitle = isGen5Unova
                    ? '📟 ¿Cómo funciona la mecánica en Teselia?'
                    : (isGen4HGSS 
                        ? '📻 ¿Cómo funciona la mecánica en Johto y Kanto?' 
                        : '📺 ¿Cómo funciona la mecánica?');

                const howItWorksText = isGen5Unova
                    ? `Tras obtener la Pokédex Nacional, consulta los <strong>paneles electrónicos informativos</strong> dentro de las <strong>casetas de paso fronterizo</strong> (entre rutas y ciudades). En su marquesina luminosa se anunciará qué ruta de Teselia tiene activa hoy una manada. El brote dura todo el día (de 00:00 a 23:59) y eleva la probabilidad de aparición de este Pokémon al <strong>40%</strong> en la hierba de esa ruta.`
                    : (isGen4HGSS
                        ? `Sintoniza en la radio del <strong>Pokégear</strong> el programa <em>"La Hora Pokémon del Profesor Oak"</em> (conducido por el Prof. Oak y Rosa en la frecuencia superior izquierda). Cada día a medianoche se anunciará una ruta concreta de Johto o Kanto donde se ha producido un brote masivo de esta especie, elevando su probabilidad de encuentro al <strong>40% – 50%</strong>.<br><br>Adicionalmente, varios entrenadores registrados en la agenda del Pokégear te llamarán por teléfono para avisarte en tiempo real si se desata una manada en su ruta.`
                        : `Visita diariamente Pueblo Arena y habla con la hermana pequeña de Maya / León en su casa, o sintoniza los boletines informativos de la televisión. Te anunciará qué ruta concreta está siendo visitada hoy por una manada, donde este Pokémon aparecerá con una alta tasa de encuentro (~40%). La especie de la manada cambia cada día a medianoche.`);

                const swarmAccordion = document.createElement('div');
                swarmAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-emerald-50';
                swarmAccordion.innerHTML = `
                    <button 
                        type="button" 
                        class="w-full px-3 py-2 bg-emerald-100/90 hover:bg-emerald-100 text-emerald-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                        onclick="toggleComicCaveAccordion(this)"
                        aria-expanded="false"
                    >
                        <div class="flex items-center gap-2 min-w-0">
                            <img src="/media/items/town-map.png" alt="Manada Pokémon" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                            <span class="font-black uppercase text-[10px] sm:text-xs text-emerald-900 tracking-wide truncate">
                                Mecánica • Manada Pokémon Diaria${isGen5Unova ? ' (Paneles de Teselia)' : (isGen4HGSS ? ' (Pokégear)' : '')}
                            </span>
                        </div>
                        <div class="flex items-center gap-1.5 shrink-0">
                            <span class="text-[10px] font-black uppercase text-emerald-900/80 label-text">Ver nota</span>
                            <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </button>
                    <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-emerald-50/70">
                        <p class="mb-1.5">
                            ${introText}
                        </p>
                        <p class="text-emerald-950 font-bold">
                            ${howItWorksTitle}
                        </p>
                        <p class="mt-1 text-[10px] text-slate-700 leading-normal">
                            ${howItWorksText}
                        </p>
                    </div>
                `;
                detailsContainer.appendChild(swarmAccordion);
            }

            // Nota explicativa de mecánica: Radio Pokégear (Sonidos de Hoenn / Sonidos de Sinnoh)
            const radioSoundLocs = obt.locations.filter(loc => {
                const m = (loc.method || '').toLowerCase();
                return m.includes('sintonía de hoenn') || m.includes('sintonía de sinnoh') || m.includes('sonidos de hoenn') || m.includes('sonidos de sinnoh') || (m.includes('radio pokégear') && (m.includes('hoenn') || m.includes('sinnoh')));
            });

            if (radioSoundLocs.length > 0) {
                const hasHoenn = radioSoundLocs.some(loc => (loc.method || '').toLowerCase().includes('hoenn'));
                const hasSinnoh = radioSoundLocs.some(loc => (loc.method || '').toLowerCase().includes('sinnoh'));
                
                let radioTitle = 'Mecánica • Radio Pokégear (Sonidos de Hoenn y Sinnoh)';
                if (hasHoenn && !hasSinnoh) radioTitle = 'Mecánica • Radio Pokégear (Sonidos de Hoenn)';
                if (!hasHoenn && hasSinnoh) radioTitle = 'Mecánica • Radio Pokégear (Sonidos de Sinnoh)';

                const radioAccordion = document.createElement('div');
                radioAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-sky-50';
                radioAccordion.innerHTML = `
                    <button 
                        type="button" 
                        class="w-full px-3 py-2 bg-sky-100/90 hover:bg-sky-100 text-sky-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                        onclick="toggleComicCaveAccordion(this)"
                        aria-expanded="false"
                    >
                        <div class="flex items-center gap-2 min-w-0">
                            <img src="/media/items/blue-card.png" alt="Radio Pokégear" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                            <span class="font-black uppercase text-[10px] sm:text-xs text-sky-900 tracking-wide truncate">
                                ${radioTitle}
                            </span>
                        </div>
                        <div class="flex items-center gap-1.5 shrink-0">
                            <span class="text-[10px] font-black uppercase text-sky-900/80 label-text">Ver nota</span>
                            <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </button>
                    <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-sky-50/70">
                        <p class="mb-1.5">
                            Esta especie aparece en estado salvaje mediante sintonías especiales de la <strong>Radio del Pokégear</strong> tras haber obtenido la <strong>Pokédex Nacional</strong>.
                        </p>
                        <p class="text-sky-950 font-bold mb-1">
                            📻 Canal de emisión y días correspondientes:
                        </p>
                        <div class="space-y-1.5 text-[10px] text-slate-700 leading-normal">
                            ${hasHoenn ? `
                            <p>
                                • <strong>Sonidos de Hoenn (Miércoles):</strong> Sintoniza el programa <em>"Música Pokémon"</em> de DJ Ben (cuadrante superior derecho) los <strong>miércoles</strong>. Mientras la melodía permanezca sonando en el Pokégear, camina por las zonas indicadas para que aparezca esta especie (~20% de probabilidad).
                            </p>` : ''}
                            ${hasSinnoh ? `
                            <p>
                                • <strong>Sonidos de Sinnoh (Jueves):</strong> Sintoniza el programa <em>"Música Pokémon"</em> de DJ Ben (cuadrante superior derecho) los <strong>jueves</strong>. Mientras la melodía permanezca sonando en el Pokégear, camina por las zonas indicadas para que aparezca esta especie (~20% de probabilidad).
                            </p>` : ''}
                            <p class="mt-1 text-[10px] text-slate-500 italic">
                                * La música debe mantenerse sonando activamente en la radio del Pokégear mientras buscas encuentros en la hierba, agua o cuevas.
                            </p>
                        </div>
                    </div>
                `;
                detailsContainer.appendChild(radioAccordion);
            }

            // Nota explicativa de mecánica: Concurso de Captura de Bichos (Parque Nacional)
            const bugContestLocs = obt.locations.filter(loc => {
                const a = (loc.area || '').toLowerCase();
                const m = (loc.method || '').toLowerCase();
                return a.includes('parque nacional') || a.includes('concurso') || m.includes('concurso');
            });

            if (bugContestLocs.length > 0) {
                const natNum = parseInt(data.number, 10);
                const isPostNationalBug = [265, 266, 267, 268, 269, 290, 291, 313, 314, 401, 402, 415].includes(natNum);

                const bugAccordion = document.createElement('div');
                bugAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-lime-50';
                bugAccordion.innerHTML = `
                    <button 
                        type="button" 
                        class="w-full px-3 py-2 bg-lime-100/90 hover:bg-lime-100 text-lime-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                        onclick="toggleComicCaveAccordion(this)"
                        aria-expanded="false"
                    >
                        <div class="flex items-center gap-2 min-w-0">
                            <img src="/media/items/park-ball.png" alt="Concurso de Bichos" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                            <span class="font-black uppercase text-[10px] sm:text-xs text-lime-900 tracking-wide truncate">
                                Mecánica • Concurso de Captura de Bichos
                            </span>
                        </div>
                        <div class="flex items-center gap-1.5 shrink-0">
                            <span class="text-[10px] font-black uppercase text-lime-900/80 label-text">Ver nota</span>
                            <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </button>
                    <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-lime-50/70">
                        <p class="mb-1.5">
                            El <strong>Concurso de Captura de Bichos</strong> se celebra en el <strong>Parque Nacional</strong> de Johto exclusivamente los <strong>martes, jueves y sábados</strong>. Se te entrega una Parque Ball y 20 minutos para atrapar al mejor Pokémon sin debilitarlo.
                        </p>
                        <p class="text-lime-950 font-bold mb-1">
                            🏆 Días de aparición y Pokédex Nacional:
                        </p>
                        <p class="text-[10px] text-slate-700 leading-normal">
                            ${isPostNationalBug 
                                ? `Esta especie es exclusiva de los concursos celebrados los <strong>jueves y sábados tras haber obtenido la Pokédex Nacional</strong> (los martes se mantiene el concurso clásico de Johto).`
                                : `Esta especie aparece en el concurso clásico desde el inicio del juego y está disponible los <strong>martes, jueves y sábados</strong> (los jueves y sábados post-Dex Nacional comparte ratio con bichos de Hoenn y Sinnoh).`
                            }
                        </p>
                    </div>
                `;
                detailsContainer.appendChild(bugAccordion);
            }

            // Nota explicativa de mecánica: Golpe Cabeza en Árboles
            const headbuttLocs = obt.locations.filter(loc => {
                const m = (loc.method || '').toLowerCase();
                return m.includes('golpe cabeza') || m.includes('headbutt');
            });

            if (headbuttLocs.length > 0) {
                const natNum = parseInt(data.number, 10);
                const isSpecialTreeExclusive = [204, 214].includes(natNum); // Pineco, Heracross
                const isPostNationalHeadbutt = [287, 412, 415, 420].includes(natNum); // Slakoth, Burmy, Combee, Cherubi

                const headbuttAccordion = document.createElement('div');
                headbuttAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-amber-50';
                headbuttAccordion.innerHTML = `
                    <button 
                        type="button" 
                        class="w-full px-3 py-2 bg-amber-100/90 hover:bg-amber-100 text-amber-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                        onclick="toggleComicCaveAccordion(this)"
                        aria-expanded="false"
                    >
                        <div class="flex items-center gap-2 min-w-0">
                            <img src="/media/items/wood-mail.png" alt="Golpe Cabeza" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                            <span class="font-black uppercase text-[10px] sm:text-xs text-amber-900 tracking-wide truncate">
                                Mecánica • Golpe Cabeza en Árboles
                            </span>
                        </div>
                        <div class="flex items-center gap-1.5 shrink-0">
                            <span class="text-[10px] font-black uppercase text-amber-900/80 label-text">Ver nota</span>
                            <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                            </svg>
                        </div>
                    </button>
                    <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-amber-50/70">
                        <p class="mb-1.5">
                            Al sacudir árboles con el movimiento de campo <strong>Golpe Cabeza</strong> (MT02) en Johto y Kanto, caen Pokémon salvajes que anidan en las copas.
                        </p>
                        <p class="text-amber-950 font-bold mb-1">
                            🌲 Árboles Comunes vs. Árboles Especiales:
                        </p>
                        <p class="text-[10px] text-slate-700 leading-normal">
                            ${isSpecialTreeExclusive
                                ? `En cada ruta existen árboles normales y <strong>árboles especiales fijos</strong> (determinados por las coordenadas ocultas del mapa). Esta especie <strong>únicamente cae de los árboles especiales</strong> (ratio del 50% al 80%), teniendo un 0% de aparición en árboles comunes. Si un árbol no te da resultados, prueba sacudiendo otros árboles distintos de la misma ruta hasta localizar el especial.`
                                : (isPostNationalHeadbutt
                                    ? `Esta especie solo puede conseguirse sacudiendo árboles mediante Golpe Cabeza <strong>tras haber desbloqueado la Pokédex Nacional</strong> en las rutas y zonas específicas indicadas en la lista superior.`
                                    : `En cada ruta existen árboles normales (donde caen especies comunes o no cae nada) y árboles especiales donde los Pokémon aparecen con mayor probabilidad y a niveles más elevados.`
                                )
                            }
                        </p>
                    </div>
                `;
                detailsContainer.appendChild(headbuttAccordion);
            }

            // Nota explicativa de mecánica: Zona Safari de Baoba (Requisitos específicos por Pokémon)
            if (isGen4HGSS) {
                const natNum = parseInt(data.number, 10);
                const safariReqs = getSafariHgssRequirements(natNum, obt.locations);
                if (safariReqs) {
                    // Agrupar bloques por área para presentar claramente zonas y alternativas
                    const blocksByArea = new Map();
                    (safariReqs.blockZones || []).forEach(z => {
                        if (!blocksByArea.has(z.area)) {
                            blocksByArea.set(z.area, []);
                        }
                        blocksByArea.get(z.area).push(z);
                    });

                    const renderBlocksHtml = () => Array.from(blocksByArea.entries()).map(([areaName, opts]) => `
                        <div class="border-l-2 border-teal-600/50 pl-2.5 py-1 space-y-1">
                            <div class="font-bold text-teal-950 text-[10.5px]">📍 ${areaName}</div>
                            ${opts.length === 1 ? `
                                <div class="text-slate-800 text-[10px]">📦 <strong>Bloques necesarios:</strong> ${opts[0].blocks}</div>
                                <div class="text-slate-800 text-[10px]">⏳ <strong>Disponibilidad:</strong> ${opts[0].availabilityText}</div>
                            ` : `
                                <div class="space-y-1.5 pt-0.5">
                                    ${opts.map((opt, idx) => `
                                        <div class="pl-2 border-l border-teal-500/40 space-y-0.5 bg-teal-50/50 rounded-r py-1 pr-1.5">
                                            <div class="text-teal-900 font-bold text-[10px]">
                                                🔹 <strong>Alternativa ${idx + 1}:</strong> ${opt.blocks}
                                            </div>
                                            <div class="text-slate-700 text-[9.5px]">
                                                ⏳ <strong>Disponibilidad:</strong> ${opt.availabilityText}
                                            </div>
                                        </div>
                                    `).join('')}
                                </div>
                            `}
                        </div>
                    `).join('');

                    const safariAccordion = document.createElement('div');
                    safariAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-teal-50';
                    safariAccordion.innerHTML = `
                        <button 
                            type="button" 
                            class="w-full px-3 py-2 bg-teal-100/90 hover:bg-teal-100 text-teal-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                            onclick="toggleComicCaveAccordion(this)"
                            aria-expanded="false"
                        >
                            <div class="flex items-center gap-2 min-w-0">
                                <img src="/media/items/safari-ball.png" alt="Zona Safari Baoba" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                                <span class="font-black uppercase text-[10px] sm:text-xs text-teal-900 tracking-wide truncate">
                                    Mecánica • Zona Safari de Baoba
                                </span>
                            </div>
                            <div class="flex items-center gap-1.5 shrink-0">
                                <span class="text-[10px] font-black uppercase text-teal-900/80 label-text">Ver nota</span>
                                <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                                </svg>
                            </div>
                        </button>
                        <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-teal-50/70">
                            ${safariReqs.isMixed ? `
                            <p class="mb-2">
                                Esta especie dispone de <strong>dos posibilidades de obtención</strong> en la Zona Safari:
                            </p>
                            <div class="space-y-2 text-[10px] text-teal-950">
                                <div class="p-2 border border-teal-900/20 rounded-lg bg-teal-100/50 space-y-1">
                                    <div class="font-bold flex items-center gap-1 text-emerald-950">
                                        <span>🌿</span> <strong>Opción 1 (Aparición natural sin bloques):</strong>
                                    </div>
                                    <div class="space-y-0.5 pl-3">
                                        ${(safariReqs.naturalZones || []).map(z => `
                                            <div>• <strong>${z.area}:</strong> ${z.method}</div>
                                        `).join('')}
                                    </div>
                                    <div class="text-[9px] text-slate-600 pl-3 italic">
                                        * Disponible según el horario indicado sin necesidad de colocar bloques.
                                    </div>
                                </div>

                                <div class="p-2 border border-teal-900/30 rounded-lg bg-teal-100/80 space-y-1.5">
                                    <div class="font-bold flex items-center gap-1 text-teal-950">
                                        <span>🧱</span> <strong>Opción 2 (Mediante bloques de Baoba):</strong>
                                    </div>
                                    <div class="space-y-1.5 pl-1">
                                        ${renderBlocksHtml()}
                                    </div>
                                </div>
                            </div>
                            <p class="mt-1.5 text-[9.5px] text-slate-600 italic">
                                * En la Zona Safari, las apariciones en hierba alta dependen del momento del día. La mayoría de opciones con bloques permiten capturas a cualquier hora, salvo en aquellas alternativas donde el bloque activa un encuentro asignado a una franja horaria concreta (como Noche o Mañana y Día).
                            </p>
                            ` : (safariReqs.requiresBlocks ? `
                            <p class="mb-1.5">
                                Para que este Pokémon aparezca en la Zona Safari, debes personalizar el área mediante la mecánica de <strong>Bloques y Objetos de Baoba</strong> (desbloqueada tras superar sus dos pruebas).
                            </p>
                            <div class="p-2 border border-teal-900/30 rounded-lg bg-teal-100/60 text-[10px] text-teal-950 space-y-2">
                                ${renderBlocksHtml()}
                            </div>
                            <p class="mt-1.5 text-[9.5px] text-slate-600 italic">
                                * La mayoría de opciones con bloques permiten capturas a cualquier hora del día una vez cumplidos los requisitos. Los casos con horario restringido lo indican explícitamente.
                            </p>
                            ` : `
                            <p class="mb-1.5">
                                Este Pokémon cuenta con <strong>aparición natural estándar</strong> en la Zona Safari (no requiere colocar bloques ni esperar días de Baoba).
                            </p>
                            <div class="p-2 border border-teal-900/20 rounded-lg bg-teal-100/50 text-[10px] text-teal-950 space-y-1">
                                ${(safariReqs.naturalZones || []).map(z => `
                                    <div>📍 <strong>${z.area}:</strong> ${z.method}</div>
                                `).join('')}
                            </div>
                            `)}
                        </div>
                    `;
                    detailsContainer.appendChild(safariAccordion);
                }

                // Nota explicativa de mecánica: Podómetro Pokéwalker (HeartGold / SoulSilver)
                const hasPokewalker = (obt.locations || []).some(loc => {
                    const a = (loc.area || '').toLowerCase();
                    const m = (loc.method || '').toLowerCase();
                    return a.includes('pokéwalker') || a.includes('pokewalker') || m.includes('pokéwalker') || m.includes('pokewalker');
                }) || (obt.summary || '').toLowerCase().includes('pokéwalker') || (obt.summary || '').toLowerCase().includes('pokewalker');

                if (hasPokewalker) {
                    const pwAccordion = document.createElement('div');
                    pwAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-rose-50';
                    pwAccordion.innerHTML = `
                        <button 
                            type="button" 
                            class="w-full px-3 py-2 bg-rose-100/90 hover:bg-rose-100 text-rose-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                            onclick="toggleComicCaveAccordion(this)"
                            aria-expanded="false"
                        >
                            <div class="flex items-center gap-2 min-w-0">
                                <img src="/media/items/poke-radar.png" alt="Pokéwalker" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                                <span class="font-black uppercase text-[10px] sm:text-xs text-rose-900 tracking-wide truncate">
                                    Mecánica • Podómetro Pokéwalker
                                </span>
                            </div>
                            <div class="flex items-center gap-1.5 shrink-0">
                                <span class="text-[10px] font-black uppercase text-rose-900/80 label-text">Ver nota</span>
                                <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                                </svg>
                            </div>
                        </button>
                        <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-rose-50/70">
                            <p class="mb-1.5">
                                El <strong>Pokéwalker</strong> es un accesorio podómetro que venía originalmente incluido con Pokémon Oro HeartGold y Plata SoulSilver. Permite enviar un Pokémon desde el PC de HeartGold/SoulSilver al periférico mediante la conexión infrarroja (IR) integrada en el cartucho de Nintendo DS.
                            </p>
                            <p class="text-rose-950 font-bold mb-1">
                                Pasos, Vatios y Pokéradar:
                            </p>
                            <ul class="text-[10.5px] text-slate-700 list-disc list-inside space-y-1 mb-2">
                                <li><strong>Pasos a Vatios:</strong> Cada 20 pasos en el mundo real otorgan 1 Vatio (W). Acumular vatios totales desbloquea nuevas rutas y áreas de paseo.</li>
                                <li><strong>Minijuego del Pokéradar:</strong> Al gastar 10 W, puedes usar el Pokéradar para buscar Pokémon salvajes entre los arbustos (con 1, 2 o 3 signos de admiración '!') y atrapar hasta 3 Pokémon por paseo para transferirlos a tu partida principal.</li>
                            </ul>
                            <div class="p-2 border border-rose-900/20 rounded-lg bg-rose-100/60 text-[10px] text-rose-950 leading-relaxed">
                                <strong>Disponibilidad externa:</strong> Al tratarse de un periférico externo, en caso de no disponer del dispositivo físico original, también es posible recurrir a herramientas externas para emular su funcionamiento.
                            </div>
                        </div>
                    `;
                    detailsContainer.appendChild(pwAccordion);
                }

                // Nota interactiva de mecánica: Contraseña de Cástor (HeartGold / SoulSilver)
                // Solo se muestra si el usuario ha configurado un TID válido en su partida
                if (isPrimoEggSpecies && isPrimoConfigured && primoCalc) {
                    const primoAccordion = document.createElement('div');
                    primoAccordion.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-pink-50';
                    primoAccordion.innerHTML = `
                        <button 
                            type="button" 
                            class="w-full px-3 py-2 bg-pink-100/90 hover:bg-pink-100 text-pink-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                            onclick="toggleComicCaveAccordion(this)"
                            aria-expanded="false"
                        >
                            <div class="flex items-center gap-2 min-w-0">
                                <img src="/media/items/mystery-egg.png" alt="Huevo de Cástor" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                                <span class="font-black uppercase text-[10px] sm:text-xs text-pink-950 tracking-wide truncate">
                                    Mecánica • Contraseña de Cástor (Huevo de ${data.name})
                                </span>
                            </div>
                            <div class="flex items-center gap-1.5 shrink-0">
                                <span class="text-[10px] font-black uppercase text-pink-900/80 label-text">Ver nota</span>
                                <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                    <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                                </svg>
                            </div>
                        </button>
                        <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-pink-50/70 space-y-2.5">
                            <div class="flex flex-col sm:flex-row sm:items-center justify-between gap-1 text-[10px] text-pink-950">
                                <span>Contraseña calculada para tu <strong>ID de Entrenador (${hgssCfg.tid})</strong>:</span>
                                <button type="button" onclick="event.stopPropagation(); openGameConfigModal();" class="text-[9.5px] font-black uppercase text-pink-800 underline hover:text-pink-600 cursor-pointer self-start sm:self-auto">
                                    Editar ID en ajustes
                                </button>
                            </div>

                            <!-- Desglose de las 2 Frases del Chat -->
                            <div class="grid grid-cols-1 sm:grid-cols-2 gap-2">
                                <div class="p-2 rounded-lg border border-pink-300 bg-white shadow-xs text-center space-y-0.5">
                                    <span class="text-[9px] font-black uppercase text-slate-400 block tracking-wider">Frase 1 (Respuesta 1)</span>
                                    <span class="font-black text-xs text-pink-950 block">${primoCalc.line1[0]} • ${primoCalc.line1[1]}</span>
                                </div>
                                <div class="p-2 rounded-lg border border-pink-300 bg-white shadow-xs text-center space-y-0.5">
                                    <span class="text-[9px] font-black uppercase text-slate-400 block tracking-wider">Frase 2 (Respuesta 2)</span>
                                    <span class="font-black text-xs text-pink-950 block">${primoCalc.line2[0]} • ${primoCalc.line2[1]}</span>
                                </div>
                            </div>

                            <div class="p-2 border border-pink-900/20 rounded-lg bg-pink-100/60 text-[10px] text-pink-950 leading-relaxed space-y-1">
                                <p>
                                    <strong>Cómo reclamarlo:</strong> Habla con Cástor junto al PC en el Centro Pokémon de Ciudad Malva y dile estas 4 palabras (2 por frase).
                                </p>
                                <p class="text-slate-700">
                                    💡 <em>Consejo:</em> Pulsa <strong>MODO ABC</strong> en la pantalla táctil para ordenar y encontrar las palabras alfabéticamente. Asegúrate de llevar un hueco libre en tu equipo de 6.
                                </p>
                            </div>
                        </div>
                    `;
                    detailsContainer.appendChild(primoAccordion);
                }
            }
        }


        // Nota histórica personalizada (ej: Flauta Azur y Sala del Origen para Arceus)
        if (obt.historical_note) {
            const noteData = obt.historical_note;
            const histNote = document.createElement('div');
            histNote.className = 'mt-2 border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-amber-50';
            histNote.innerHTML = `
                <button 
                    type="button" 
                    class="w-full px-3 py-2 bg-amber-100/90 hover:bg-amber-100 text-amber-950 flex items-center justify-between gap-2 text-left cursor-pointer select-none transition-colors"
                    onclick="toggleComicCaveAccordion(this)"
                    aria-expanded="false"
                >
                    <div class="flex items-center gap-2 min-w-0">
                        <img src="${noteData.icon_url || '/media/items/card-key.png'}" alt="" class="w-4.5 h-4.5 object-contain pixel-art shrink-0 drop-shadow-sm">
                        <span class="font-black uppercase text-[10px] sm:text-xs text-amber-900 tracking-wide">
                            ${noteData.title || 'Nota Histórica'}
                        </span>
                    </div>
                    <div class="flex items-center gap-1.5 shrink-0">
                        <span class="text-[10px] font-black uppercase text-amber-900/80 label-text">Ver nota</span>
                        <svg class="w-4 h-4 text-slate-950 transform transition-transform duration-200" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2.5" d="M19 9l-7 7-7-7"></path>
                        </svg>
                    </div>
                </button>
                <div class="hidden p-3 border-t-2 border-slate-950 text-[11px] leading-relaxed font-semibold text-slate-800 bg-amber-50/70">
                    ${noteData.text}
                </div>
            `;
            detailsContainer.appendChild(histNote);
        }
    }
}

export function initObtainingMarquees() {
    requestAnimationFrame(() => {
        document.querySelectorAll('#modal-obtaining-details .location-marquee-wrapper').forEach(wrapper => {
            const textSpan = wrapper.querySelector('.location-marquee-text');
            if (textSpan) {
                const overflowDiff = textSpan.scrollWidth - wrapper.clientWidth;
                if (overflowDiff > 3) {
                    textSpan.style.setProperty('--marquee-dist', `-${overflowDiff + 6}px`);
                    const duration = Math.max(3.5, (overflowDiff / 28) + 2.0);
                    textSpan.style.setProperty('--marquee-dur', `${duration.toFixed(1)}s`);
                    textSpan.classList.add('marquee-pingpong');
                }
            }
        });
    });
}

export function updateModalObtainingCta(isOpen) {
    const cta = document.getElementById('modal-obtaining-cta');
    if (!cta) return;
    const label = cta.querySelector('.cta-label');
    const icon = cta.querySelector('.cta-icon');
    if (label) label.textContent = isOpen ? 'Ocultar detalles' : 'Ver detalles';
    if (icon) {
        if (isOpen) {
            icon.classList.add('rotate-180');
        } else {
            icon.classList.remove('rotate-180');
        }
    }
}

export function animateAccordionToggle(element, isOpen) {
    if (!element) return;
    if (element._animCleanup) {
        element._animCleanup();
    }

    if (isOpen) {
        element.classList.remove('hidden');
        element.style.overflow = 'hidden';
        element.style.transition = 'max-height 0.3s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.25s ease-out';
        element.style.maxHeight = '0px';
        element.style.opacity = '0';

        requestAnimationFrame(() => {
            const targetHeight = element.scrollHeight;
            element.style.maxHeight = targetHeight + 'px';
            element.style.opacity = '1';
        });

        const onEnd = (e) => {
            if (e && e.target !== element) return;
            element.style.maxHeight = 'none';
            element.style.overflow = '';
            element.style.opacity = '';
            element.style.transition = '';
            element.removeEventListener('transitionend', onEnd);
            element._animCleanup = null;
        };
        element.addEventListener('transitionend', onEnd);
        element._animCleanup = () => {
            element.removeEventListener('transitionend', onEnd);
            element._animCleanup = null;
        };
    } else {
        element.style.overflow = 'hidden';
        element.style.transition = 'max-height 0.25s cubic-bezier(0.4, 0, 0.2, 1), opacity 0.2s ease-in';
        element.style.maxHeight = element.scrollHeight + 'px';
        element.style.opacity = '1';

        requestAnimationFrame(() => {
            element.style.maxHeight = '0px';
            element.style.opacity = '0';
        });

        const onEnd = (e) => {
            if (e && e.target !== element) return;
            element.classList.add('hidden');
            element.style.maxHeight = '';
            element.style.overflow = '';
            element.style.opacity = '';
            element.style.transition = '';
            element.removeEventListener('transitionend', onEnd);
            element._animCleanup = null;
        };
        element.addEventListener('transitionend', onEnd);
        element._animCleanup = () => {
            element.removeEventListener('transitionend', onEnd);
            element._animCleanup = null;
        };
    }
}

export function toggleModalObtainingAccordion() {
    const details = document.getElementById('modal-obtaining-details');
    const chevron = document.getElementById('modal-obtaining-chevron');
    const btn = document.getElementById('modal-obtaining-accordion-btn');
    if (!details) return;
    const isCollapsed = details.classList.contains('hidden') || details.style.maxHeight === '0px';
    if (isCollapsed) {
        animateAccordionToggle(details, true);
        if (chevron) chevron.classList.add('rotate-180');
        if (btn) btn.setAttribute('aria-expanded', 'true');
        updateModalObtainingCta(true);
        initObtainingMarquees();
    } else {
        animateAccordionToggle(details, false);
        if (chevron) chevron.classList.remove('rotate-180');
        if (btn) btn.setAttribute('aria-expanded', 'false');
        updateModalObtainingCta(false);
    }
}
window.toggleModalObtainingAccordion = toggleModalObtainingAccordion;

export function resetModalObtainingAccordion() {
    const details = document.getElementById('modal-obtaining-details');
    const chevron = document.getElementById('modal-obtaining-chevron');
    const btn = document.getElementById('modal-obtaining-accordion-btn');
    if (details) {
        if (details._animCleanup) details._animCleanup();
        details.classList.add('hidden');
        details.style.maxHeight = '';
        details.style.overflow = '';
        details.style.opacity = '';
        details.style.transition = '';
    }
    if (chevron) chevron.classList.remove('rotate-180');
    if (btn) btn.setAttribute('aria-expanded', 'false');
    updateModalObtainingCta(false);
}
window.resetModalObtainingAccordion = resetModalObtainingAccordion;

export function toggleModalNotesAccordion() {
    const content = document.getElementById('modal-notes-content');
    const chevron = document.getElementById('modal-notes-chevron');
    const btn = document.getElementById('modal-notes-accordion-btn');
    if (!content || !chevron) return;
    const isCollapsed = content.classList.contains('hidden') || content.style.maxHeight === '0px';
    if (isCollapsed) {
        animateAccordionToggle(content, true);
        chevron.classList.add('rotate-180');
        if (btn) btn.setAttribute('aria-expanded', 'true');
    } else {
        animateAccordionToggle(content, false);
        chevron.classList.remove('rotate-180');
        if (btn) btn.setAttribute('aria-expanded', 'false');
    }
}
window.toggleModalNotesAccordion = toggleModalNotesAccordion;

export function resetModalNotesAccordion() {
    const content = document.getElementById('modal-notes-content');
    const chevron = document.getElementById('modal-notes-chevron');
    const btn = document.getElementById('modal-notes-accordion-btn');
    if (content) {
        if (content._animCleanup) content._animCleanup();
        content.classList.add('hidden');
        content.style.maxHeight = '';
        content.style.overflow = '';
        content.style.opacity = '';
        content.style.transition = '';
    }
    if (chevron) chevron.classList.remove('rotate-180');
    if (btn) btn.setAttribute('aria-expanded', 'false');
}
window.resetModalNotesAccordion = resetModalNotesAccordion;

export function renderModalNotes(data, activeForm = null) {
    const section = document.getElementById('modal-notes-section');
    const content = document.getElementById('modal-notes-content');
    const counter = document.getElementById('modal-notes-counter');
    const title = document.getElementById('modal-notes-title');
    const icon = document.getElementById('modal-notes-icon');
    if (!section || !content) return;

    const formNotes = (activeForm && Array.isArray(activeForm.notes)) ? activeForm.notes : [];
    const baseNotes = (data && Array.isArray(data.notes)) ? data.notes : [];
    const singleFormNote = (activeForm && activeForm.form_note) ? [{
        title: activeForm.name ? `Nota de ${activeForm.name}` : "Mecánica de Forma",
        text: activeForm.form_note,
        tag: "Mecánica",
        icon: "/media/items/rule-book.png"
    }] : [];

    const allNotes = [...formNotes, ...singleFormNote, ...baseNotes];

    if (allNotes.length === 0) {
        section.classList.add('hidden');
        content.innerHTML = '';
        return;
    }

    section.classList.remove('hidden');
    if (counter) counter.textContent = allNotes.length;

    const isMegaStoneIcon = (src) => /\/media\/items\/(?!eviolite\.png$|meteorite\.png$)[a-z-]+ite(-[xy])?\.png$/i.test(src || '');

    if (allNotes.length > 1) {
        if (title) title.textContent = "Notas y Detalles";
        if (icon) {
            icon.src = "/media/items/journal.png";
            icon.classList.remove('hidden', 'scale-[1.75]');
        }
    } else {
        const firstNote = typeof allNotes[0] === 'string' ? { title: "Notas y Detalles", text: allNotes[0] } : (allNotes[0] || {});
        if (title) title.textContent = firstNote.title || "Notas y Detalles";
        if (icon) {
            if (firstNote.icon === '') {
                icon.src = '';
                icon.classList.add('hidden');
                icon.classList.remove('scale-[1.75]');
            } else {
                const hdrSrc = firstNote.icon || "/media/items/journal.png";
                icon.src = hdrSrc;
                icon.classList.remove('hidden');
                icon.classList.toggle('scale-[1.75]', isMegaStoneIcon(hdrSrc));
            }
        }
    }

    content.innerHTML = '';
    allNotes.forEach(rawNote => {
        const note = typeof rawNote === 'string' ? { title: "Nota", text: rawNote } : (rawNote || {});
        const card = document.createElement('div');
        card.className = 'flex items-start gap-2.5 p-2.5 rounded-lg border-2 border-slate-950 bg-amber-50/80 shadow-[1px_1px_0px_0px_#0f172a]';
        const hasIcon = note.icon !== '';
        const iconSrc = hasIcon ? (note.icon || '/media/items/rule-book.png') : '';
        const megaZoom = isMegaStoneIcon(iconSrc) ? ' w-7 h-7 max-w-none scale-[1.8]' : ' w-6 h-6';
        const iconHtml = hasIcon
            ? `<div class="w-7 h-7 flex items-center justify-center shrink-0 pt-0.5 overflow-hidden"><img src="${iconSrc}" alt="" class="object-contain pixel-art drop-shadow-sm${megaZoom}"></div>`
            : '';
        const tagHtml = note.tag ? `<span class="text-[9px] font-black uppercase px-1.5 py-0.2 rounded border border-slate-900 bg-amber-300 text-slate-950 shadow-sm">${note.tag}</span>` : '';

        card.innerHTML = `
            ${iconHtml}
            <div class="min-w-0 flex-1 space-y-0.5 text-left">
                <div class="flex items-center gap-1.5 flex-wrap">
                    <span class="text-xs font-black uppercase text-slate-900 tracking-tight">${note.title || 'Nota'}</span>
                    ${tagHtml}
                </div>
                <p class="text-xs font-semibold text-slate-700 leading-snug whitespace-pre-line">${note.text || ''}</p>
            </div>
        `;
        content.appendChild(card);
    });
}

export function applyModalForm(formIdx) {
    if (!state.activeModalEntryId) return;
    const data = getEntryData(state.activeModalEntryId);
    if (!data || !data.forms || !data.forms.length) return;
    const form = data.forms[formIdx];
    if (!form) return;

    activeModalFormIndex = formIdx;
    _cardFormIndex.set(state.activeModalEntryId, formIdx);

    // 1. Sprite en modal
    updateModalSpriteDisplay();

    // 2. Tipos en modal
    const typesContainer = document.getElementById('modal-types-container');
    if (typesContainer) {
        typesContainer.innerHTML = '';
        const badge1 = document.createElement('span');
        const pType = String(form.primary_type || '').toLowerCase();
        badge1.className = `type-${pType} border-2 border-slate-950 font-black text-xs sm:text-[13px] uppercase px-3.5 py-1 rounded-md shadow-[2px_2px_0px_0px_#0f172a] select-none pointer-events-none`;
        badge1.textContent = form.primary_type_es;
        typesContainer.appendChild(badge1);

        if (form.secondary_type && form.secondary_type_es) {
            const badge2 = document.createElement('span');
            const sType = String(form.secondary_type || '').toLowerCase();
            badge2.className = `type-${sType} border-2 border-slate-950 font-black text-xs sm:text-[13px] uppercase px-3.5 py-1 rounded-md shadow-[2px_2px_0px_0px_#0f172a] select-none pointer-events-none`;
            badge2.textContent = form.secondary_type_es;
            typesContainer.appendChild(badge2);
        }
    }

    // 3. Form badge en modal
    const formBadge = document.getElementById('modal-form-badge');
    if (formBadge) {
        formBadge.textContent = form.name;
        formBadge.classList.remove('hidden');
    }

    // 4. Ubicación específica si la forma define ubicaciones propias (Unown, Shellos, etc.)
    renderModalObtaining(data, form);

    // 5. Notas y mecánicas de la forma
    renderModalNotes(data, form);
}

export function cycleModalPokemonForm(direction) {
    if (!state.activeModalEntryId) return;
    const data = getEntryData(state.activeModalEntryId);
    if (!data || !data.forms || data.forms.length <= 1) return;
    const newIdx = (activeModalFormIndex + direction + data.forms.length) % data.forms.length;
    applyModalForm(newIdx);
    applyCardForm(state.activeModalEntryId, newIdx);
}

export async function openPokemonModalDirect(entryId, options = {}) {
    let data = (options && options.forceNational) ? null : getEntryData(entryId);
    if (!data) {
        data = await getEntryDataAsync(entryId, options);
    }
    if (!data) return;

    state.activeModalEntryId = entryId;
    window.__activeModalEntryId = entryId;
    setActiveModalCryUrl(data.cry_url || '');
    isModalBackView = false;
    activeModalGender = 'male';
    resetModalNotesAccordion();
    resetModalObtainingAccordion();
    renderModalGender(data);
    const modalCryBtn = document.getElementById('modal-cry-btn');
    if (modalCryBtn) {
        modalCryBtn.dataset.cryUrl = data.cry_url || '';
        if (data.cry_url) {
            modalCryBtn.classList.remove('hidden');
        } else {
            modalCryBtn.classList.add('hidden');
        }
    }

    // 1. Textos principales
    const numEl = document.getElementById('modal-pokemon-number');
    const nameEl = document.getElementById('modal-pokemon-name');
    const catEl = document.getElementById('modal-pokemon-category');
    const flavorEl = document.getElementById('modal-flavor-text');
    if (numEl) numEl.textContent = `#${data.number}`;
    if (nameEl) nameEl.textContent = data.name;
    if (catEl) catEl.textContent = data.category || 'Pokémon';
    if (flavorEl) {
        flavorEl.textContent = data.flavor_text 
            ? `"${data.flavor_text}"` 
            : '"No hay descripción de Pokédex registrada para esta versión."';
    }

    // 2 & 3. Sprite y Tipos (Soporte de Formas Alternas vs Carga Estándar)
    const hasForms = data.forms && data.forms.length > 1;
    const prevFormBtn = document.getElementById('modal-prev-form-btn');
    const nextFormBtn = document.getElementById('modal-next-form-btn');
    const formBadge = document.getElementById('modal-form-badge');

    if (hasForms) {
        if (prevFormBtn) prevFormBtn.classList.remove('hidden');
        if (nextFormBtn) nextFormBtn.classList.remove('hidden');
        const activeSeasonKey = getActiveSeasonFormKey();
        const isSeasonalSpecies = data.forms.some(f => f.form_key === 'spring') && data.forms.some(f => f.form_key === 'winter');
        const seasonRev = state.seasonFilterRevision || 0;

        let initialFormIdx = _cardFormIndex.get(entryId);
        if (isSeasonalSpecies && (_cardSeasonRevision.get(entryId) || 0) !== seasonRev) {
            initialFormIdx = activeSeasonKey
                ? data.forms.findIndex(f => f.form_key === activeSeasonKey)
                : 0;
            if (initialFormIdx < 0) initialFormIdx = 0;
            _cardSeasonRevision.set(entryId, seasonRev);
        } else if (initialFormIdx === undefined || initialFormIdx === null) {
            const isUnown = Boolean(data.name && data.name.toLowerCase() === 'unown');
            if (isUnown) {
                const fIdx = data.forms.findIndex(f => f.form_key === 'f');
                initialFormIdx = (fIdx !== -1) ? fIdx : 0;
            } else if (isSeasonalSpecies && activeSeasonKey) {
                const sIdx = data.forms.findIndex(f => f.form_key === activeSeasonKey);
                initialFormIdx = (sIdx !== -1) ? sIdx : 0;
                _cardSeasonRevision.set(entryId, seasonRev);
            } else {
                initialFormIdx = 0;
            }
        }
        const requestedFormKey = options && (options.selectedFormKey || options.selectedLetter);
        if (requestedFormKey) {
            const idx = data.forms.findIndex(f => f.form_key === requestedFormKey);
            if (idx !== -1) {
                initialFormIdx = idx;
            }
        }
        applyModalForm(initialFormIdx);
        applyCardForm(entryId, initialFormIdx);
    } else {
        if (prevFormBtn) prevFormBtn.classList.add('hidden');
        if (nextFormBtn) nextFormBtn.classList.add('hidden');
        if (formBadge) formBadge.classList.add('hidden');

        updateModalSpriteDisplay();

        const typesContainer = document.getElementById('modal-types-container');
        if (typesContainer) {
            typesContainer.innerHTML = '';
            
            const badge1 = document.createElement('span');
            const pType = String(data.primary_type || '').toLowerCase();
            badge1.className = `type-${pType} border-2 border-slate-950 font-black text-xs sm:text-[13px] uppercase px-3.5 py-1 rounded-md shadow-[2px_2px_0px_0px_#0f172a] select-none pointer-events-none`;
            badge1.textContent = data.primary_type_es;
            typesContainer.appendChild(badge1);

            if (data.secondary_type && data.secondary_type_es) {
                const badge2 = document.createElement('span');
                const sType = String(data.secondary_type || '').toLowerCase();
                badge2.className = `type-${sType} border-2 border-slate-950 font-black text-xs sm:text-[13px] uppercase px-3.5 py-1 rounded-md shadow-[2px_2px_0px_0px_#0f172a] select-none pointer-events-none`;
                badge2.textContent = data.secondary_type_es;
                typesContainer.appendChild(badge2);
            }
        }

        // 5. Método de Obtención y Localización para especies sin formas
        renderModalObtaining(data, null);
        renderModalNotes(data, null);
    }

    // 4. Biometría (Altura y Peso)
    const heightEl = document.getElementById('modal-pokemon-height');
    const weightEl = document.getElementById('modal-pokemon-weight');
    if (heightEl) heightEl.textContent = data.height ? `${(data.height / 10).toFixed(1)} m` : '--';
    if (weightEl) weightEl.textContent = data.weight ? `${(data.weight / 10).toFixed(1)} kg` : '--';

    // 6. Estado de captura actual
    const card = document.getElementById(`card-${entryId}`);
    let isCaught = false;
    if (card) {
        isCaught = state.isShinydexMode ? (card.dataset.shinyCaught === 'true') : (card.dataset.caught === 'true');
    } else {
        const modalRelatedCard = document.querySelector(`[data-entry-id="${entryId}"]`);
        if (modalRelatedCard) {
            isCaught = state.isShinydexMode
                ? (modalRelatedCard.dataset.shinyCaught === 'true')
                : (modalRelatedCard.dataset.caught === 'true');
        } else {
            isCaught = state.isShinydexMode ? Boolean(data.is_shiny_caught) : Boolean(data.is_caught);
        }
    }
    updateModalCatchStatus(isCaught);

    // 7. Botones de retorno al Bloc Unown
    const isUnown = (data.name && data.name.toLowerCase() === 'unown') || (card && card.dataset.name === 'unown');
    const unownBtn = document.getElementById('modal-unowndex-btn');
    const unownHeaderBtn = document.getElementById('modal-unowndex-header-btn');
    const hasUnownModal = Boolean(config.hasUnownModal || document.getElementById('unown-modal'));

    if (unownBtn) {
        if (isUnown && hasUnownModal) {
            unownBtn.classList.remove('hidden');
            unownBtn.classList.add('flex');
        } else {
            unownBtn.classList.add('hidden');
            unownBtn.classList.remove('flex');
        }
    }
    if (unownHeaderBtn) {
        if (isUnown && hasUnownModal) {
            unownHeaderBtn.classList.remove('hidden');
            unownHeaderBtn.classList.add('flex');
        } else {
            unownHeaderBtn.classList.add('hidden');
            unownHeaderBtn.classList.remove('flex');
        }
    }

    // 7b. Botones de acceso a la Colección Vivillon (20 motivos)
    const isVivillon = (data.name && data.name.toLowerCase() === 'vivillon') || (card && card.dataset.name === 'vivillon');
    const vivillonBtn = document.getElementById('modal-vivillondex-btn');
    const vivillonHeaderBtn = document.getElementById('modal-vivillondex-header-btn');
    const hasVivillonModal = Boolean(config.hasVivillonModal || document.getElementById('vivillon-modal'));
    [vivillonBtn, vivillonHeaderBtn].forEach(el => {
        if (!el) return;
        if (isVivillon && hasVivillonModal) {
            el.classList.remove('hidden');
            el.classList.add('flex');
        } else {
            el.classList.add('hidden');
            el.classList.remove('flex');
        }
    });

    // 8. Mostrar modal
    const modal = document.getElementById('comic-modal');
    const modalCard = document.getElementById('comic-modal-card');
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

    // 9. Activar marquesina suave en ubicaciones
    requestAnimationFrame(() => {
        document.querySelectorAll('#modal-obtaining-details .location-marquee-wrapper').forEach(wrapper => {
            const textSpan = wrapper.querySelector('.location-marquee-text');
            if (textSpan) {
                const overflowDiff = textSpan.scrollWidth - wrapper.clientWidth;
                if (overflowDiff > 3) {
                    textSpan.style.setProperty('--marquee-dist', `-${overflowDiff + 6}px`);
                    const duration = Math.max(3.5, (overflowDiff / 28) + 2.0);
                    textSpan.style.setProperty('--marquee-dur', `${duration.toFixed(1)}s`);
                    textSpan.classList.add('marquee-pingpong');
                }
            }
        });
    });

    // 10. Actualizar botones de navegación anterior / siguiente
    updateModalNavButtons();

    // Precarga en segundo plano de tarjetas adyacentes para navegación a 0 ms
    const navigableCards = getModalNavigableCards();
    if (navigableCards && navigableCards.length) {
        const currentIdx = navigableCards.findIndex(c => parseInt(c.dataset.entryId, 10) === entryId);
        if (currentIdx !== -1) {
            if (navigableCards[currentIdx - 1]) {
                const prevId = parseInt(navigableCards[currentIdx - 1].dataset.entryId, 10);
                if (prevId) getEntryDataAsync(prevId);
            }
            if (navigableCards[currentIdx + 1]) {
                const nextId = parseInt(navigableCards[currentIdx + 1].dataset.entryId, 10);
                if (nextId) getEntryDataAsync(nextId);
            }
        }
    }
}

export function getModalNavigableCards() {
    const allCards = Array.from(document.querySelectorAll('.pokemon-card'));
    const visibleCards = allCards.filter(card => card.style.display !== 'none');
    return visibleCards.length > 0 ? visibleCards : allCards;
}

export function updateModalNavButtons() {
    if (!state.activeModalEntryId) return;
    const cards = getModalNavigableCards();
    if (!cards.length) return;

    const currentIndex = cards.findIndex(card => parseInt(card.dataset.entryId, 10) === state.activeModalEntryId);

    const hasPrev = currentIndex > 0;
    const hasNext = currentIndex >= 0 && currentIndex < cards.length - 1;

    const prevBtn = document.getElementById('modal-prev-pokemon-btn');
    const nextBtn = document.getElementById('modal-next-pokemon-btn');
    const prevMobileBtn = document.getElementById('modal-prev-pokemon-btn-mobile');
    const nextMobileBtn = document.getElementById('modal-next-pokemon-btn-mobile');

    const applyDesktopNavState = (btn, enabled) => {
        if (!btn) return;
        btn.disabled = !enabled;
        btn.style.opacity = enabled ? '1' : '0.25';
        btn.style.pointerEvents = enabled ? 'auto' : 'none';
    };

    const applyMobileNavState = (btn, enabled) => {
        if (!btn) return;
        btn.disabled = !enabled;
        btn.style.opacity = '1';
        btn.style.pointerEvents = enabled ? 'auto' : 'none';
        const enabledClasses = ['bg-amber-400', 'hover:bg-amber-300', 'active:translate-y-0.5', 'text-slate-950', 'shadow-[3px_3px_0px_#0f172a]'];
        const disabledClasses = ['bg-slate-800', 'text-slate-400', 'shadow-[2px_2px_0px_#020617]'];
        enabledClasses.forEach(cls => btn.classList.toggle(cls, enabled));
        disabledClasses.forEach(cls => btn.classList.toggle(cls, !enabled));
    };

    applyDesktopNavState(prevBtn, hasPrev);
    applyDesktopNavState(nextBtn, hasNext);
    applyMobileNavState(prevMobileBtn, hasPrev);
    applyMobileNavState(nextMobileBtn, hasNext);
}

export function navigatePokemonModal(direction) {
    if (!state.activeModalEntryId) return;
    const cards = getModalNavigableCards();
    if (!cards.length) return;

    const currentIndex = cards.findIndex(card => parseInt(card.dataset.entryId, 10) === state.activeModalEntryId);
    if (currentIndex === -1) return;

    const targetIndex = currentIndex + direction;
    if (targetIndex >= 0 && targetIndex < cards.length) {
        const targetCard = cards[targetIndex];
        const nextEntryId = parseInt(targetCard.dataset.entryId, 10);
        openPokemonModalDirect(nextEntryId);
        const slug = targetCard.dataset.name || String(targetCard.dataset.number);
        setModalUrlHash(slug, true);
    }
}

export function closePokemonModal(syncUrl = true) {
    const modal = document.getElementById('comic-modal');
    const modalCard = document.getElementById('comic-modal-card');
    if (modal) {
        modal.classList.remove('backdrop-blur-sm', 'opacity-100', 'pointer-events-auto');
        modal.classList.add('hidden', 'opacity-0', 'pointer-events-none');
        modal.style.display = 'none';
        registerModalClose(modal);
    }
    ++_modalSpriteRequestToken;
    const modalImg = document.getElementById('modal-pokemon-img');
    if (modalImg) {
        modalImg.onload = null;
        modalImg.onerror = null;
        modalImg.src = '';
        modalImg.style.width = '';
        modalImg.style.height = '';
        modalImg.style.opacity = '';
        setElementHomeOffset(modalImg, '');
    }
    const detailsContainer = document.getElementById('modal-obtaining-details');
    if (detailsContainer) detailsContainer.innerHTML = '';
    if (modalCard) {
        modalCard.classList.remove('scale-100');
        modalCard.classList.add('scale-95');
    }
    const unownBtn = document.getElementById('modal-unowndex-btn');
    const unownHeaderBtn = document.getElementById('modal-unowndex-header-btn');
    if (unownBtn) {
        unownBtn.classList.add('hidden');
        unownBtn.classList.remove('flex');
    }
    if (unownHeaderBtn) {
        unownHeaderBtn.classList.add('hidden');
        unownHeaderBtn.classList.remove('flex');
    }
    const vivillonBtn = document.getElementById('modal-vivillondex-btn');
    const vivillonHeaderBtn = document.getElementById('modal-vivillondex-header-btn');
    [vivillonBtn, vivillonHeaderBtn].forEach(el => {
        if (!el) return;
        el.classList.add('hidden');
        el.classList.remove('flex');
    });
    state.activeModalEntryId = null;
    window.__activeModalEntryId = null;
    if (syncUrl) syncUrlToCurrentOpenModal();
}

export function handleModalBackdropClick(e) {
    if (e.target.id === 'comic-modal' || e.target.id === 'comic-modal-wrapper') {
        closePokemonModal();
    }
}

export function updateModalCatchStatus(isCaught) {
    const badge = document.getElementById('modal-status-badge');
    const btn = document.getElementById('modal-toggle-catch-btn');
    const text = document.getElementById('modal-toggle-text');

    if (badge && btn && text) {
        const baseBadgeCls = 'px-2 sm:px-2.5 py-1 rounded-md text-[10px] sm:text-xs font-black uppercase tracking-wide sm:tracking-wider border-2 border-slate-950 whitespace-nowrap shrink-0';
        const baseBtnCls = 'py-1.5 px-3 sm:px-4 rounded-lg text-[11px] sm:text-xs font-black uppercase tracking-wider border-2 border-slate-950 shadow-[2px_2px_0px_0px_#0f172a] transition-all flex items-center gap-1.5 whitespace-nowrap shrink-0';
        const setResponsiveBadgeLabel = (mobileLabel, desktopLabel) => {
            badge.replaceChildren();
            const mobileSpan = document.createElement('span');
            mobileSpan.className = 'sm:hidden';
            mobileSpan.textContent = mobileLabel;
            const desktopSpan = document.createElement('span');
            desktopSpan.className = 'hidden sm:inline';
            desktopSpan.textContent = desktopLabel;
            badge.append(mobileSpan, desktopSpan);
        };

        if (isCaught) {
            badge.className = state.isShinydexMode
                ? `${baseBadgeCls} bg-amber-400 text-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a]`
                : `${baseBadgeCls} bg-emerald-400 text-slate-950 shadow-[1.5px_1.5px_0px_0px_#0f172a]`;
            setResponsiveBadgeLabel(
                state.isShinydexMode ? '★ Shiny atrapado' : '✓ Atrapado',
                state.isShinydexMode ? '★ Variocolor atrapado' : '✓ Atrapado en tu partida'
            );
            btn.className = `${baseBtnCls} bg-rose-500 hover:bg-rose-600 text-white`;
            text.textContent = 'Liberar';
        } else {
            badge.className = `${baseBadgeCls} bg-slate-200 text-slate-700 shadow-[1.5px_1.5px_0px_0px_#0f172a]`;
            setResponsiveBadgeLabel(
                state.isShinydexMode ? 'Shiny pendiente' : 'Pendiente',
                state.isShinydexMode ? 'Variocolor pendiente' : 'Pendiente de capturar'
            );
            btn.className = `${baseBtnCls} bg-emerald-500 hover:bg-emerald-600 text-white`;
            text.textContent = 'Capturar';
        }
    }
}

export async function modalToggleCatch() {
    if (state.activeModalEntryId) {
        await toggleCatch(state.activeModalEntryId);
    }
}

export function toggleComicCaveAccordion(btn) {
    if (!btn) return;
    const content = btn.nextElementSibling;
    const icon = btn.querySelector('svg');
    const label = btn.querySelector('.label-text');
    if (!content) return;
    const isExpanded = btn.getAttribute('aria-expanded') === 'true';
    if (isExpanded) {
        animateAccordionToggle(content, false);
        btn.setAttribute('aria-expanded', 'false');
        if (icon) icon.classList.remove('rotate-180');
        if (label) label.textContent = 'Ver nota';
    } else {
        animateAccordionToggle(content, true);
        btn.setAttribute('aria-expanded', 'true');
        if (icon) icon.classList.add('rotate-180');
        if (label) label.textContent = 'Ocultar';
    }
}
