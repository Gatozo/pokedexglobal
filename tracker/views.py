import copy
import functools
import json
import re
from django.conf import settings
from django.shortcuts import render, get_object_or_404, redirect
from django.http import JsonResponse, HttpResponse, Http404
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.db import IntegrityError, transaction
from django.db.models import Q
from django.core.cache import cache
from django.contrib.auth import login, logout, update_session_auth_hash, get_user_model
from django.contrib.auth.decorators import login_required
from django.contrib import messages
from django.urls import reverse
from .models import (
    Game,
    Pokedex,
    UserPokemonCatch,
    UserGameItem,
    UserProfile,
    DEFAULT_POKEDEX_PREFERENCES,
    get_user_profile,
    normalize_pokedex_preferences,
    normalize_sound_preferences,
    normalize_theme_preference,
)
from .forms import (
    HybridLoginForm,
    UserRegisterForm,
    UpdateUsernameForm,
    UpdateEmailForm,
    TrainerPasswordChangeForm,
    TwoFactorActivationForm,
    TwoFactorManageForm,
    TwoFactorLoginVerifyForm,
    SoundPreferencesForm,
    ThemePreferencesForm,
    PokedexGamesVisibilityForm,
    PokedexFilterPreferencesForm,
    PokedexCapturePreferencesForm,
    DeleteAccountForm,
)
from .catalog_service import (
    get_compiled_catalog,
    get_catalog_entry_by_id,
    get_existing_icons,
    get_game_entry_id_to_national_map,
    get_game_generation,
    get_equivalent_entry_ids_for_species,
)
from .exclusives import get_version_exclusives_context, get_version_transfers_context
from .game_hub_data import MAIN_SERIES_GAMES, MAIN_SERIES_ORDER_MAP, GENERATIONS_METADATA, AVAILABLE_CONSOLES
from .security import (
    check_username_rate_limit,
    is_2fa_locked_out,
    record_failed_2fa,
    reset_2fa_attempts,
    is_delete_account_locked_out,
    record_failed_delete_account,
    reset_delete_account_attempts,
    generate_totp_secret,
    get_totp_provisioning_uri,
    generate_totp_qr_svg_data_uri,
    verify_totp_code,
    encrypt_totp_secret,
    decrypt_totp_secret,
    generate_backup_codes,
    consume_backup_code,
)



def _get_user_raw_preferences(request):
    """Obtiene el diccionario de preferencias crudas del usuario autenticado (o None si es invitado)."""
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return None
    return (
        UserProfile.objects.filter(user=request.user)
        .values_list("preferences", flat=True)
        .first()
    )


def _get_user_theme_preference(request):
    """Obtiene el modo de color guardado del usuario autenticado (o None si es invitado)."""
    raw_prefs = _get_user_raw_preferences(request)
    if raw_prefs is None and (not getattr(request, "user", None) or not request.user.is_authenticated):
        return None
    return normalize_theme_preference(raw_prefs)


def _get_user_pokedex_preferences(request, valid_slugs=None):
    """Obtiene las preferencias normalizadas de Pokédex del usuario (o valores por defecto para invitados)."""
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return {
            "hidden_games": [],
            "hide_upcoming_games": DEFAULT_POKEDEX_PREFERENCES["hide_upcoming_games"],
            "persist_filters": DEFAULT_POKEDEX_PREFERENCES["persist_filters"],
            "always_start_regional": DEFAULT_POKEDEX_PREFERENCES["always_start_regional"],
            "confirm_release": DEFAULT_POKEDEX_PREFERENCES["confirm_release"],
        }
    raw_prefs = _get_user_raw_preferences(request)
    return normalize_pokedex_preferences(raw_prefs, valid_slugs=valid_slugs)


def _get_ordered_available_games():
    """Devuelve los juegos instalados en orden canónico de saga principal."""
    available_by_slug = {g.slug: g for g in _get_cached_all_games()}
    ordered = []
    seen = set()
    for item in MAIN_SERIES_GAMES:
        slug = item["slug"]
        if slug in available_by_slug:
            ordered.append((available_by_slug[slug], item))
            seen.add(slug)
    for slug, game_obj in available_by_slug.items():
        if slug not in seen:
            ordered.append((game_obj, {
                "slug": slug,
                "name": game_obj.display_name,
                "generation": game_obj.generation,
                "platform": "",
                "mascot_num": 25,
            }))
    return ordered


def _build_pokedex_games_groups(hidden_games_set):
    """Agrupa los juegos instalados por generación para la matriz de visibilidad del perfil."""
    available_by_slug = {g.slug: g for g in _get_cached_all_games()}
    meta_by_slug = {item["slug"]: item for item in MAIN_SERIES_GAMES}
    groups = []

    for gen_meta in GENERATIONS_METADATA:
        gen_games = []
        for sub in gen_meta["subgroups"]:
            for slug in sub["slugs"]:
                if slug not in available_by_slug:
                    continue
                game_obj = available_by_slug[slug]
                hub_item = meta_by_slug.get(slug, {})
                mascot_icon_id = hub_item.get("mascot_home_id") or hub_item.get("mascot_num", 25)
                existing_icons = get_existing_icons()
                icon_filename = f"{mascot_icon_id}.png"
                if ("gen8", icon_filename) in existing_icons:
                    mascot_icon_url = f"/media/pokemon/icons/gen8/{icon_filename}"
                elif ("gen9", icon_filename) in existing_icons:
                    mascot_icon_url = f"/media/pokemon/icons/gen9/{icon_filename}"
                else:
                    mascot_icon_url = hub_item.get("mascot_home_sprite", f"/media/pokemon/home/{mascot_icon_id}.png")
                gen_games.append({
                    "slug": slug,
                    "name": hub_item.get("name", game_obj.display_name),
                    "generation": game_obj.generation,
                    "platform": hub_item.get("platform", ""),
                    "swatch_class": game_obj.swatch_class,
                    "mascot_num": mascot_icon_id,
                    "mascot_icon": mascot_icon_url,
                    "is_visible": slug not in hidden_games_set,
                })
        if gen_games:
            groups.append({
                "generation": gen_meta["generation"],
                "region_name": gen_meta["region_name"],
                "platform": gen_meta["platform"],
                "games": gen_games,
                "visible_count": sum(1 for item in gen_games if item["is_visible"]),
                "total_count": len(gen_games),
            })

    return groups


def _normalize_legacy_entry_id(game_slug: str, entry_id: int) -> int:
    """Mapea IDs históricos previos a la deduplicación de crystal y soulsilver."""
    if not entry_id:
        return entry_id
    if game_slug == "crystal" and 2232 <= entry_id <= 2482:
        return entry_id - 1527
    if game_slug == "soulsilver" and 6001 <= entry_id <= 6793:
        return entry_id + 1000
    return entry_id


def _expand_legacy_query_ids(game_slug: str, entry_ids: set) -> set:
    """Incluye posibles entry_id legados antes de la deduplicación de crystal y soulsilver."""
    expanded = set(entry_ids)
    if game_slug == "crystal":
        for eid in entry_ids:
            if 705 <= eid <= 955:
                expanded.add(eid + 1527)
    elif game_slug == "soulsilver":
        for eid in entry_ids:
            if 7001 <= eid <= 7793:
                expanded.add(eid - 1000)
    return expanded


def _resolve_catch_national_number(game_slug: str, raw_entry_id: int, entry_number: int, id_to_nat: dict) -> int:
    """Resuelve el número nacional canónico de un registro UserPokemonCatch."""
    norm_id = _normalize_legacy_entry_id(game_slug, raw_entry_id or 0)
    if norm_id and norm_id in id_to_nat:
        return id_to_nat[norm_id]
    return entry_number or 0


def _merge_unown_forms_dicts(base_forms: dict, extra_forms: dict) -> dict:
    """Combina diccionarios de formas de Unown preservando normal y shiny sin duplicados."""
    merged = dict(base_forms or {})
    extra = dict(extra_forms or {})
    changed = False
    for key in ("normal", "shiny"):
        combined = set(merged.get(key, [])) | set(extra.get(key, []))
        if combined and sorted(combined) != merged.get(key, []):
            merged[key] = sorted(combined)
            changed = True
    return merged if (changed or merged) else {}


def _merge_catch_records_state(target: UserPokemonCatch, source: UserPokemonCatch) -> bool:
    """Combina estado normal, shiny y formas de Unown desde `source` hacia `target`."""
    changed = False
    if source.is_caught and not target.is_caught:
        target.is_caught = True
        target.caught_at = target.caught_at or source.caught_at or timezone.now()
        changed = True
    if source.is_shiny and not target.is_shiny:
        target.is_shiny = True
        changed = True
    if source.unown_forms_caught:
        merged_unown = _merge_unown_forms_dicts(target.unown_forms_caught, source.unown_forms_caught)
        if merged_unown != (target.unown_forms_caught or {}):
            target.unown_forms_caught = merged_unown
            changed = True
    if source.forms_caught:
        merged_forms = _merge_unown_forms_dicts(target.forms_caught, source.forms_caught)
        if merged_forms != (target.forms_caught or {}):
            target.forms_caught = merged_forms
            changed = True
    return changed


def _relocate_foreign_catch_row(owner_filter: dict, foreign_row: UserPokemonCatch, foreign_nat: int):
    """Mueve una fila legada ajena que ocupaba un entry_number regional distinto a su número nacional."""
    if not foreign_nat or foreign_row.entry_number == foreign_nat:
        return
    existing_target = UserPokemonCatch.objects.filter(**owner_filter, entry_number=foreign_nat).first()
    if existing_target and existing_target.id != foreign_row.id:
        if _merge_catch_records_state(existing_target, foreign_row):
            existing_target.save()
        foreign_row.delete()
    else:
        foreign_row.entry_number = foreign_nat
        foreign_row.save(update_fields=["entry_number"])


def _get_or_migrate_canonical_catch(owner_filter: dict, entry, create: bool = False):
    """
    Obtiene (y opcionalmente normaliza en BD) el registro UserPokemonCatch canónico para la especie
    del `entry`, unificando Regional y Nacional por `national_number` sin colisiones ni duplicados.
    """
    game_slug = entry.game_slug
    nat_num = entry.pokemon.national_number if entry.pokemon else entry.entry_number
    id_to_nat = get_game_entry_id_to_national_map(game_slug)
    equiv_ids = get_equivalent_entry_ids_for_species(game_slug, nat_num)
    if entry.id:
        equiv_ids.add(entry.id)
    query_ids = _expand_legacy_query_ids(game_slug, equiv_ids)

    candidates = list(
        UserPokemonCatch.objects.filter(**owner_filter).filter(
            Q(entry_number=nat_num) | Q(entry_id__in=query_ids)
        )
    )

    species_rows = []
    foreign_row_at_nat = None
    for row in candidates:
        norm_id = _normalize_legacy_entry_id(game_slug, row.entry_id or 0)
        if (norm_id and norm_id in equiv_ids) or (not row.entry_id and row.entry_number == nat_num):
            species_rows.append(row)
        elif row.entry_number == nat_num:
            foreign_row_at_nat = row

    if not create:
        return species_rows

    if foreign_row_at_nat:
        foreign_norm_id = _normalize_legacy_entry_id(game_slug, foreign_row_at_nat.entry_id or 0)
        foreign_nat = id_to_nat.get(foreign_norm_id)
        if foreign_nat and foreign_nat != nat_num:
            _relocate_foreign_catch_row(owner_filter, foreign_row_at_nat, foreign_nat)
        else:
            foreign_row_at_nat.delete()

    canonical = next((r for r in species_rows if r.entry_number == nat_num), None)
    if canonical is None and species_rows:
        canonical = species_rows[0]
        canonical.entry_number = nat_num

    if canonical is None:
        try:
            with transaction.atomic():
                canonical = UserPokemonCatch(
                    entry_number=nat_num,
                    entry_id=entry.id,
                    is_caught=False,
                    is_shiny=False,
                    unown_forms_caught={},
                    forms_caught={},
                    **owner_filter,
                )
                canonical.save()
                return canonical
        except IntegrityError:
            canonical = UserPokemonCatch.objects.filter(**owner_filter, entry_number=nat_num).first()
            if canonical is not None:
                return canonical
            raise

    needs_save = False
    for extra in species_rows:
        if extra.id == canonical.id:
            continue
        if _merge_catch_records_state(canonical, extra):
            needs_save = True
        extra.delete()

    if canonical.entry_number != nat_num:
        canonical.entry_number = nat_num
        needs_save = True
    if canonical.entry_id != entry.id:
        canonical.entry_id = entry.id
        needs_save = True
    if needs_save:
        canonical.save()

    return canonical


def _compute_active_catalog_catch_stats(owner_filter: dict, game_slug: str, is_national: bool, is_shiny: bool = False):
    """Calcula (caught_count, total_count, percent) sobre el catálogo del modo activo (Regional/Nacional)."""
    id_to_nat = get_game_entry_id_to_national_map(game_slug)
    active_catalog = get_compiled_catalog(game_slug, is_national=is_national) or []
    total_count = len(active_catalog)

    status_key = "is_shiny" if is_shiny else "is_caught"
    rows = UserPokemonCatch.objects.filter(**owner_filter, **{status_key: True}).values("entry_id", "entry_number")
    caught_nats = {
        _resolve_catch_national_number(game_slug, r["entry_id"], r["entry_number"], id_to_nat)
        for r in rows
    }
    caught_nats.discard(0)

    caught_count = sum(
        1 for e in active_catalog if e.pokemon and e.pokemon.national_number in caught_nats
    )
    percent = round((caught_count / total_count * 100), 1) if total_count else 0
    return caught_count, total_count, percent


def _parse_optional_bool(val):
    if isinstance(val, bool):
        return val
    if val in ("1", "true", "True"):
        return True
    if val in ("0", "false", "False"):
        return False
    return None


@functools.lru_cache(maxsize=64)
def _get_game_catalog_metadata(g_slug: str):
    """Retorna identificadores compilados y totales del juego cacheados en memoria para acelerar el selector."""
    reg_cat = get_compiled_catalog(g_slug, is_national=False) or []
    nat_cat = get_compiled_catalog(g_slug, is_national=True) or []
    return {
        "reg_ids": set(e.id for e in reg_cat),
        "nat_ids": set(e.id for e in nat_cat),
        "reg_total": len(reg_cat),
        "nat_total": len(nat_cat),
    }


EXTERNAL_KEYWORDS = [
    "cable link", "transferencia", "parque compi", "trasladador",
    "bestia variocolor",
    "cápsula del tiempo", "capsula del tiempo", "exclusivo de versión",
    "exclusivo de version", "intercambio con pokémon", "intercambio con pokemon",
    "edición pokémon", "edicion pokemon", "edición rojo", "edición azul",
    "edición oro", "edición plata", "edición rubí", "edición zafiro",
    "edición diamante", "edición perla", "distribución oficial", "evento presencial",
    "distribución especial", "distribucion especial", "evento nintendo", "conexión con pokémon ranger", "disco bonus",
    "intercambio externo", "intercambio desde", "transferencia externa",
    "regalo misterioso", "distribución directa", "distribucion directa",
    "conseguir mediante intercambio",
    "poké transfer", "poke transfer", "laboratorio transfer",
    "pokétransfer", "poketransfer", "laboratorio de pokétransfer",
    "banco de pokémon", "banco de pokemon", "poké trasladador", "poke trasladador",
    "orbe reluciente"
]


def _extract_local_locations(locs, g_slug: str):
    """Filtra ubicaciones locales descartando crianza, evoluciones, huevo extraño y métodos externos."""
    game_external_keywords = list(EXTERNAL_KEYWORDS)
    if g_slug == "black":
        game_external_keywords.extend(["edición blanco", "edicion blanco", "bosque blanco"])
    elif g_slug == "white":
        game_external_keywords.extend(["edición negro", "edicion negro", "ciudad negra"])
    elif g_slug == "black-2":
        game_external_keywords.extend(["edición blanco 2", "edicion blanco 2", "cavernogal blanco", "bosque blanco", "clave iceberg"])
    elif g_slug == "white-2":
        game_external_keywords.extend(["edición negro 2", "edicion negro 2", "rascacielos negro", "ciudad negra", "clave hierro"])
    elif g_slug == "x":
        game_external_keywords.extend(["edición y", "edicion y", "pokémon y", "pokemon y"])
    elif g_slug == "y":
        game_external_keywords.extend(["edición x", "edicion x", "pokémon x", "pokemon x"])

    local_locs = []
    for l in locs:
        m = l.get("method", "").lower().strip()
        a = l.get("area", "").lower().strip()
        if "crianza" in m:
            continue
        if a in ("evolución", "evolucion") or m.startswith("evolución de ") or m.startswith("evoluciona de "):
            continue
        if g_slug in ["gold", "silver"] and "huevo extrañ" in m:
            continue
        if any(kw in m or kw in a for kw in game_external_keywords):
            continue
        local_locs.append(l)
    return local_locs


BABY_PARENTS = {
    172: ["pikachu", "raichu"],
    173: ["clefairy", "clefable"],
    174: ["jigglypuff", "wigglytuff"],
    175: ["togetic", "togekiss"],
    236: ["hitmonlee", "hitmonchan", "hitmontop"],
    238: ["jynx"],
    239: ["electabuzz", "electivire"],
    240: ["magmar", "magmortar"],
    298: ["marill", "azumarill"],
    360: ["wobbuffet"],
    406: ["roselia", "roserade"],
    433: ["chimecho"],
    438: ["sudowoodo"],
    439: ["mr-mime"],
    440: ["chansey", "blissey"],
    446: ["snorlax"],
    447: ["lucario"],
    458: ["mantine"],
    489: ["manaphy"],
}


def _classify_catalog_for_game(nat_cat, game_slug=None):
    """
    Clasifica las entradas del catálogo nacional de un juego determinando con precisión quirúrgica
    si cada Pokémon es capturable/obtenible de forma nativa en dicha edición.
    Resuelve los linajes evolutivos en memoria (si la especie base no es nativa, sus evoluciones no lo son).
    Retorna un diccionario {entry.pokemon.national_number: (is_native: bool, method_badge: str | None)}.
    """
    if not nat_cat:
        return {}

    g_slug = str(game_slug or (nat_cat[0].game_slug if nat_cat else "")).lower().strip()
    by_name = {entry.pokemon.name.lower(): entry for entry in nat_cat}
    by_clean_name = {entry.pokemon.name.lower().split('-')[0]: entry for entry in nat_cat}

    native_status = {}
    method_badges = {}

    for entry in nat_cat:
        p_name = entry.pokemon.name.lower()
        p_num = entry.pokemon.national_number
        obt = getattr(entry, "obtaining_info", {}) or {}
        obt_type = str(obt.get("type", "")).lower().strip()
        locs = obt.get("locations", []) or []
        summary = str(obt.get("summary", "")).lower()
        badge_label_lower = str(obt.get("badge_label", "")).lower()

        # 1. Reglas específicas por especie y juego
        # Jirachi: Sólo compatible con métodos externos (hardware GameCube) en Rubí, Zafiro y Esmeralda
        if p_num == 385:
            if g_slug in ["ruby", "sapphire", "emerald"]:
                native_status[p_name] = True
                method_badges[p_name] = "Método Externo"
            else:
                native_status[p_name] = False
                method_badges[p_name] = None
            continue

        # Celebi: En Cristal es obtenible gracias al evento GS Ball nativo en Consola Virtual 3DS
        if p_num == 251:
            if g_slug == "crystal":
                native_status[p_name] = True
                method_badges[p_name] = "Único"
            else:
                native_status[p_name] = False
                method_badges[p_name] = None
            continue

        # Deoxys, Lugia y Ho-Oh: Inaccesibles salvajes en Rubí y Zafiro (no existen Isla Origen ni Roca Ombligo)
        if g_slug in ["ruby", "sapphire"] and p_num in [249, 250, 386]:
            native_status[p_name] = False
            method_badges[p_name] = None
            continue

        # Manaphy (#490): Obtenible en Gen 4 mediante conexión/transferencia de Huevo desde Pokémon Ranger
        if p_num == 490:
            if g_slug in ["diamond", "pearl", "platinum"]:
                native_status[p_name] = True
                method_badges[p_name] = "Método Externo"
            else:
                native_status[p_name] = False
                method_badges[p_name] = None
            continue

        # Arceus (#493): En Gen 4 sólo fue obtenible mediante eventos de distribución oficial de Nintendo
        if p_num == 493:
            if g_slug in ["diamond", "pearl", "platinum"]:
                native_status[p_name] = True
                method_badges[p_name] = "Evento"
            else:
                native_status[p_name] = False
                method_badges[p_name] = None
            continue

        # Filtrar ubicaciones locales descartando crianza, evoluciones, transferencias y huevo extraño en oro/plata
        local_locs = _extract_local_locations(locs, g_slug)

        methods_str = " ".join([l.get("method", "").lower() for l in local_locs])
        areas_str = " ".join([l.get("area", "").lower() for l in local_locs])
        full_str = methods_str + " " + areas_str + " " + summary

        # Exclusivos de versión contraparte: Si está marcado como exclusivo de otra edición
        # y no cuenta con captura salvaje local directa, debe descartarse inequívocamente.
        wild_kw = ["hierba", "pesca", "caña", "surf", "cueva", "buceo", "roca", "pantano", "charco", "arena", "safari", "puente", "polvo", "sombra", "remolino", "claro oculto", "horda", "emboscada", "árbol de bayas", "flores", "basura", "techo", "golpe roca"]
        has_wild = (
            obt_type == "wild"
            or any(kw in methods_str for kw in wild_kw)
            or any(kw in full_str for kw in wild_kw if kw not in ["interior"])
        )
        from .exclusives import GAME_SHORT_NAMES
        own_short = GAME_SHORT_NAMES.get(g_slug, "").lower()
        is_own_exclusive_label = bool(own_short and f"exclusivo {own_short}" in badge_label_lower)
        is_version_exclusive = (
            any("exclusivo de versi" in l.get("method", "").lower() for l in locs)
            or any("intercambio con pokémon" in l.get("area", "").lower() for l in locs)
            or any("intercambio con pokemon" in l.get("area", "").lower() for l in locs)
            or (
                "exclusivo " in badge_label_lower
                and not is_own_exclusive_label
                and "fósil" not in badge_label_lower
                and "fosil" not in badge_label_lower
            )
        )
        if is_version_exclusive and not has_wild:
            native_status[p_name] = False
            method_badges[p_name] = None
            continue

        # Descartar si el tipo de obtención es puramente externo y no tiene ubicaciones locales válidas
        if obt_type in ["transfer", "trade", "exclusive", "event"] and not local_locs and not has_wild:
            native_status[p_name] = False
            method_badges[p_name] = None
            continue

        # Detección de Casino / Game Corner (ej. Porygon, Dratini)
        if obt_type in ["casino", "game_corner", "prize"] or "casino" in full_str or "game corner" in full_str or "premio casino" in badge_label_lower or "fichas" in full_str:
            if not has_wild:
                native_status[p_name] = True
                method_badges[p_name] = "Casino"
                continue

        # Detección de Concurso de Captura (Parque Nacional en Gen 2)
        if obt_type == "contest" or "concurso de captura" in full_str:
            native_status[p_name] = True
            method_badges[p_name] = "Concurso de Captura"
            continue

        # Detección de Legendarios / Estáticos / Encuentros Únicos en el mapa
        is_static_or_legendary = (
            obt_type in ["legendary", "mythical"]
            or (obt_type == "static" and not has_wild)
            or p_num in [143, 185, 442, 479]
            or "torre sagrada" in full_str or "vieja mansión" in full_str
            or "despertar con poké flauta" in full_str or "usar regadera" in full_str
        )
        if is_static_or_legendary and (local_locs or obt_type in ["legendary", "static", "mythical"]):
            native_status[p_name] = True
            method_badges[p_name] = "Único"
            continue

        # Detección de Iniciales
        if obt_type == "starter" or "inicial" in badge_label_lower or "elección de inicial" in full_str or "eleccion de inicial" in full_str:
            native_status[p_name] = True
            method_badges[p_name] = "Inicial"
            continue

        # Detección de Regalos de NPC dentro del juego (incluyendo Huevo Extraño en Cristal)
        is_gift_egg = (g_slug == "crystal" and "huevo extrañ" in full_str)
        if obt_type == "gift" or is_gift_egg or "regalo" in badge_label_lower or "huevo entregado" in full_str or "regalo de" in full_str or "poké ball en el ático" in full_str or "dojo kárate" in full_str:
            native_status[p_name] = True
            method_badges[p_name] = "Regalo"
            continue

        # Detección de Intercambio NPC dentro del juego (sin encuentros salvajes directos)
        is_npc_trade = (
            obt_type == "trade_npc"
            or "intercambio por " in full_str
            or "intercambio con npc" in full_str
            or "intercambio npc" in full_str
        )
        if is_npc_trade and not any(kw in methods_str for kw in ["hierba", "pesca", "caña", "surf", "cueva", "buceo", "pantano", "safari"]):
            native_status[p_name] = True
            method_badges[p_name] = "Intercambio NPC"
            continue

        # Mecánicas locales comprobables
        if local_locs:
            if all("inserci" in l.get("method", "").lower() for l in local_locs):
                native_status[p_name] = True
                method_badges[p_name] = "Inserción Dual (GBA)"
                continue
            if "radar" in full_str and not any("hierba" in l.get("method", "").lower() and "radar" not in l.get("method", "").lower() for l in local_locs):
                native_status[p_name] = True
                method_badges[p_name] = "Poké Radar"
                continue
            if "baldosas especiales" in full_str:
                native_status[p_name] = True
                method_badges[p_name] = "Pesca Especial"
                continue
            if "manada" in full_str:
                native_status[p_name] = True
                method_badges[p_name] = "Manada Diaria"
                continue
            if "miel" in full_str:
                native_status[p_name] = True
                method_badges[p_name] = "Árbol de Miel"
                continue
            if "trofeo" in full_str or "fortuny" in full_str:
                native_status[p_name] = True
                method_badges[p_name] = "Jardín Trofeo"
                continue
            if "viernes" in full_str:
                native_status[p_name] = True
                method_badges[p_name] = "Solo los Viernes"
                continue
            if "fósil" in full_str or "fosil" in full_str or obt_type == "fossil":
                native_status[p_name] = True
                method_badges[p_name] = "Fósil Restaurado"
                continue

            if obt_type == "evolution" and all(
                "pokéwalker" in l.get("area", "").lower() or "pokewalker" in l.get("area", "").lower()
                for l in local_locs
            ):
                native_status[p_name] = True
                method_badges[p_name] = "Pokéwalker"
                continue

            # Salvaje prioritario (hierba, pesca, surf, cueva, buceo, pantano, safari, etc.)
            if obt_type == "wild" or has_wild:
                native_status[p_name] = True
                method_badges[p_name] = "Salvaje"
                continue

            # Fallback a intercambio NPC si llegó hasta aquí
            if is_npc_trade:
                native_status[p_name] = True
                method_badges[p_name] = "Intercambio NPC"
                continue

            native_status[p_name] = True
            method_badges[p_name] = "Salvaje"
            continue

        # Si no tiene local_locs ni se clasificó antes:
        if obt_type in ["transfer", "trade", "exclusive", "mythical", "event"]:
            native_status[p_name] = False
            method_badges[p_name] = None
            continue

        # Si es evolución o cría, se resolverá en la segunda pasada
        native_status[p_name] = None

    # Segunda pasada: Resolver linaje evolutivo recursivamente (Evolución y Crianza separadas)
    def resolve_line(p_name, visited=None):
        if visited is None:
            visited = set()
        if p_name in visited:
            return False
        visited.add(p_name)

        if native_status.get(p_name) is not None:
            return native_status[p_name]

        entry = by_name.get(p_name) or by_clean_name.get(p_name)
        if not entry:
            return False

        p_num = entry.pokemon.national_number
        obt = getattr(entry, "obtaining_info", {}) or {}
        summary = str(obt.get("summary", "")).lower()

        # Si es un bebé reconocido, verificar si alguno de sus progenitores es nativo en este juego
        if p_num in BABY_PARENTS:
            for parent_name in BABY_PARENTS[p_num]:
                parent_entry = by_name.get(parent_name) or by_clean_name.get(parent_name)
                if parent_entry:
                    parent_res = resolve_line(parent_name, visited)
                    if parent_res:
                        native_status[p_name] = True
                        method_badges[p_name] = "Crianza"
                        return True
            native_status[p_name] = False
            return False

        # Si es crianza de un Pokémon no bebé (ej. Weezing -> Koffing, Swellow -> Taillow)
        if "crianza de " in summary or "criar a " in summary or "eclosiona al criar a " in summary:
            match = re.search(r"(?:crianza de|criar a|eclosiona al criar a) ([a-záéíóúñ\-]+)", summary)
            if match:
                parent = match.group(1).strip()
                res = resolve_line(parent, visited)
                native_status[p_name] = res
                if res:
                    method_badges[p_name] = "Crianza"
                return res

        # Si evoluciona de otro Pokémon nativo
        evo_from = (obt.get("evolution_info") or {}).get("from", "")
        if evo_from:
            res = resolve_line(evo_from.lower(), visited)
            native_status[p_name] = res
            if res:
                method_badges[p_name] = "Evolución"
            return res

        if "evoluciona de " in summary:
            match = re.search(r"evoluciona de ([a-záéíóúñ\-]+)", summary)
            if match:
                parent = match.group(1).strip()
                res = resolve_line(parent, visited)
                native_status[p_name] = res
                if res:
                    method_badges[p_name] = "Evolución"
                return res

        native_status[p_name] = False
        return False

    for entry in nat_cat:
        p_name = entry.pokemon.name.lower()
        if native_status.get(p_name) is None:
            resolve_line(p_name)

    result = {}
    for entry in nat_cat:
        p_name = entry.pokemon.name.lower()
        p_num = entry.pokemon.national_number
        is_native = bool(native_status.get(p_name, False))
        badge = method_badges.get(p_name) if is_native else None
        result[p_num] = (is_native, badge)

    return result


def _classify_obtaining_method(entry):
    """
    Función de compatibilidad para clasificar una sola entrada sin contexto del catálogo completo.
    """
    if not entry:
        return False, None

    g_slug = str(getattr(entry, "game_slug", "")).lower().strip()
    p_num = entry.pokemon.national_number
    obt = getattr(entry, "obtaining_info", {}) or {}
    obt_type = str(obt.get("type", "")).lower().strip()
    locs = obt.get("locations", []) or []
    summary = str(obt.get("summary", "")).lower()
    badge_label_lower = str(obt.get("badge_label", "")).lower()

    # 1. Reglas específicas por especie y juego
    if p_num == 385:
        if g_slug in ["ruby", "sapphire", "emerald"]:
            return True, "Método Externo"
        return False, None

    if p_num == 251:
        if g_slug == "crystal":
            return True, "Único"
        return False, None

    if g_slug in ["ruby", "sapphire"] and p_num in [249, 250, 386]:
        return False, None

    if p_num == 490:
        if g_slug in ["diamond", "pearl", "platinum"]:
            return True, "Método Externo"
        return False, None

    if p_num == 493:
        if g_slug in ["diamond", "pearl", "platinum"]:
            return True, "Evento"
        return False, None

    local_locs = _extract_local_locations(locs, g_slug)

    methods_str = " ".join([l.get("method", "").lower() for l in local_locs])
    areas_str = " ".join([l.get("area", "").lower() for l in local_locs])
    full_str = methods_str + " " + areas_str + " " + summary

    wild_kw = ["hierba", "pesca", "caña", "surf", "cueva", "buceo", "roca", "pantano", "charco", "arena", "safari", "puente", "polvo", "sombra", "remolino", "claro oculto", "horda", "emboscada", "árbol de bayas", "flores", "basura", "techo", "golpe roca"]
    has_wild = (
        obt_type == "wild"
        or any(kw in methods_str for kw in wild_kw)
        or any(kw in full_str for kw in wild_kw if kw not in ["interior"])
    )

    is_version_exclusive = (
        any("exclusivo de versi" in l.get("method", "").lower() for l in locs)
        or any("intercambio con pokémon" in l.get("area", "").lower() for l in locs)
        or any("intercambio con pokemon" in l.get("area", "").lower() for l in locs)
        or ("exclusivo " in badge_label_lower and "fósil" not in badge_label_lower and "fosil" not in badge_label_lower)
    )
    if is_version_exclusive and not has_wild:
        return False, None

    if obt_type in ["transfer", "trade", "exclusive", "event"] and not local_locs and not has_wild:
        return False, None

    if obt_type in ["casino", "game_corner", "prize"] or "casino" in full_str or "game corner" in full_str or "premio casino" in badge_label_lower or "fichas" in full_str:
        if not has_wild:
            return True, "Casino"

    if obt_type == "contest" or "concurso de captura" in full_str:
        return True, "Concurso de Captura"

    is_static_or_legendary = (
        obt_type in ["legendary", "static", "mythical"]
        or "estático" in full_str or "estatico" in full_str
        or "encuentro legendario" in full_str or "legendario" in full_str
        or "torre sagrada" in full_str or "vieja mansión" in full_str
        or "despertar con poké flauta" in full_str or "usar regadera" in full_str
    )
    if is_static_or_legendary and (local_locs or obt_type in ["legendary", "static", "mythical"]):
        return True, "Único"

    if obt_type == "starter" or "inicial" in badge_label_lower or "elección de inicial" in full_str or "eleccion de inicial" in full_str:
        return True, "Inicial"

    if obt_type == "gift" or "regalo" in badge_label_lower or "huevo entregado" in full_str or "regalo de" in full_str or "poké ball en el ático" in full_str or "dojo kárate" in full_str:
        return True, "Regalo"

    is_npc_trade = (
        obt_type == "trade_npc"
        or "intercambio por " in full_str
        or "intercambio con npc" in full_str
        or "intercambio npc" in full_str
    )
    if is_npc_trade and not any(kw in methods_str for kw in ["hierba", "pesca", "caña", "surf", "cueva", "buceo", "pantano", "safari"]):
        return True, "Intercambio NPC"

    if local_locs:
        if all("inserci" in l.get("method", "").lower() for l in local_locs):
            return True, "Inserción Dual (GBA)"
        if "radar" in full_str and not any("hierba" in l.get("method", "").lower() and "radar" not in l.get("method", "").lower() for l in local_locs):
            return True, "Poké Radar"
        if "baldosas especiales" in full_str:
            return True, "Pesca Especial"
        if "manada" in full_str:
            return True, "Manada Diaria"
        if "miel" in full_str:
            return True, "Árbol de Miel"
        if "trofeo" in full_str or "fortuny" in full_str:
            return True, "Jardín Trofeo"
        if "viernes" in full_str:
            return True, "Solo los Viernes"
        if "fósil" in full_str or "fosil" in full_str or obt_type == "fossil":
            return True, "Fósil Restaurado"
        if obt_type == "wild" or has_wild:
            return True, "Salvaje"
        if obt_type == "trade_npc" or "intercambio con npc" in full_str or "intercambio npc" in full_str:
            return True, "Intercambio NPC"
        return True, "Salvaje"

    if obt_type == "breeding" or "crianza" in summary or "eclosiona" in summary:
        return True, "Crianza"
    if obt_type == "evolution" or "evoluciona" in summary:
        return True, "Evolución"
    return False, None


@functools.lru_cache(maxsize=1)
def _get_base_pokemon_search_index():
    """Construye en memoria una sola vez la estructura base estática de búsqueda nacional de los 38 juegos."""
    index = {}
    for item in MAIN_SERIES_GAMES:
        g_slug = item["slug"]
        nat_cat = get_compiled_catalog(g_slug, is_national=True) or []
        game_classification = _classify_catalog_for_game(nat_cat, game_slug=g_slug)

        for entry in nat_cat:
            p_num = entry.pokemon.national_number
            p_name = entry.pokemon.name
            is_native, method_badge = game_classification.get(p_num, (False, None))
            if not is_native:
                continue

            if p_num not in index:
                index[p_num] = {
                    "id": p_num,
                    "name": p_name,
                    "games": {},
                }
            index[p_num]["games"][g_slug] = {
                "entry_id": entry.id,
                "method_badge": method_badge or "Salvaje",
            }
    return index



def _get_user_or_session(request):
    """Devuelve una tupla (user, session_key) según el estado de autenticación."""
    if request.user.is_authenticated:
        return request.user, None
    if not request.session.session_key:
        request.session.save()
    return None, request.session.session_key


def _get_cached_all_games():
    """Retorna el catálogo de juegos ordenado por generación y orden cronológico lógico desde caché."""
    games = cache.get("all_games_catalog")
    if games is None:
        games = sorted(
            Game.objects.all(),
            key=lambda g: (g.generation, MAIN_SERIES_ORDER_MAP.get(g.slug, 9999), g.name),
        )
        timeout = 60 if getattr(settings, "DEBUG", False) else 86400
        cache.set("all_games_catalog", games, timeout=timeout)
    return games


def get_cached_pokedex_entries(game_slug="", is_national=False, force_refresh=False):
    """
    Retorna la lista base de entradas de la Pokédex desde los catálogos compilados inmutables (0 ms SQL).
    Soporta modo regional (Johto, Kanto, etc.) y modo nacional según is_national.
    """
    if game_slug:
        catalog = get_compiled_catalog(game_slug, force_reload=force_refresh, is_national=is_national)
        if catalog is not None and len(catalog) > 0:
            return catalog
    return []


def _get_cached_evolution_stones_for_game(game_slug: str):
    from .utils import EVOLUTION_STONES_PATH, get_evolution_stones_for_game
    clean_slug = (game_slug or "").replace("_national", "").strip()
    mtime = EVOLUTION_STONES_PATH.stat().st_mtime if EVOLUTION_STONES_PATH.exists() else 0.0
    cache_key = f"stones_catalog:{clean_slug}:{mtime}"
    cached = cache.get(cache_key)
    if cached is None:
        cached = get_evolution_stones_for_game(clean_slug)
        cache.set(cache_key, cached, timeout=86400)
    return cached


def merge_session_catches_to_user(session_key, user):
    """
    Si el usuario estuvo interactuando con la Pokédex como invitado (usando session_key),
    transfiere de forma inteligente y segura todas sus capturas registradas a su cuenta de usuario.
    Si ya existía un registro para ese Pokémon en su cuenta, fusiona los estados (is_caught, is_shiny, unown forms).
    """
    if not session_key or not user:
        return 0

    anon_catches = list(UserPokemonCatch.objects.filter(session_key=session_key, user__isnull=True))
    if not anon_catches:
        return 0

    transferred_count = 0
    with transaction.atomic():
        for anon in anon_catches:
            # Descartar registros huérfanos o con datos inválidos
            if not anon.game_slug or anon.entry_number <= 0:
                anon.delete()
                continue

            entry = None
            if anon.entry_id:
                norm_anon_id = _normalize_legacy_entry_id(anon.game_slug, anon.entry_id)
                entry = get_catalog_entry_by_id(norm_anon_id, game_slug=anon.game_slug)

            if entry:
                user_catch = _get_or_migrate_canonical_catch(
                    {"user": user, "game_slug": anon.game_slug},
                    entry,
                    create=True,
                )
                if _merge_catch_records_state(user_catch, anon):
                    user_catch.save()
            else:
                user_catch = UserPokemonCatch.objects.filter(
                    user=user,
                    game_slug=anon.game_slug,
                    entry_number=anon.entry_number,
                ).first()

                if not user_catch:
                    UserPokemonCatch.objects.create(
                        user=user,
                        game_slug=anon.game_slug,
                        entry_number=anon.entry_number,
                        entry_id=anon.entry_id,
                        is_caught=anon.is_caught,
                        is_shiny=anon.is_shiny,
                        unown_forms_caught=anon.unown_forms_caught,
                        forms_caught=anon.forms_caught,
                        caught_at=anon.caught_at,
                    )
                elif _merge_catch_records_state(user_catch, anon):
                    user_catch.save()

            anon.delete()
            transferred_count += 1

    # Migrar también objetos coleccionables (Megapiedras, etc.) de la sesión anónima al usuario
    anon_items = UserGameItem.objects.filter(session_key=session_key, user__isnull=True)
    for item in anon_items:
        exists = UserGameItem.objects.filter(
            user=user,
            game_slug=item.game_slug,
            item_type=item.item_type,
            item_key=item.item_key,
        ).exists()
        if not exists:
            UserGameItem.objects.create(
                user=user,
                game_slug=item.game_slug,
                item_type=item.item_type,
                item_key=item.item_key,
                obtained_at=item.obtained_at,
            )
        item.delete()

    return transferred_count


def _sanitize_next_url(request, raw_url):
    """Valida que una URL de redirección interna sea segura contra open redirect."""
    if not raw_url:
        return None
    next_url = str(raw_url).strip()
    if "\\" not in next_url and not next_url.startswith("//"):
        allowed_hosts = {request.get_host()}
        if url_has_allowed_host_and_scheme(url=next_url, allowed_hosts=allowed_hosts, require_https=request.is_secure()):
            if not next_url.startswith("/login") and next_url != "/":
                return next_url
    return None


def get_target_pokedex_url(request):
    """
    Determina la URL de destino adecuada tras autenticación o acceso de invitado:
    1. Si hay un parámetro 'next' seguro (que no sea login o portal), lo usa.
    2. Por defecto, redirige al selector de juegos central (/games/).
    """
    next_url = _sanitize_next_url(request, request.GET.get("next") or request.POST.get("next"))
    if next_url:
        return next_url

    return reverse("tracker:game_selector")


PENDING_2FA_SESSION_KEYS = (
    "pending_2fa_user_id",
    "pending_2fa_backend",
    "pending_2fa_expires_at",
    "pending_2fa_prev_session_key",
    "pending_2fa_next",
)


def _clear_pending_2fa_session(session):
    for key in PENDING_2FA_SESSION_KEYS:
        session.pop(key, None)


def _complete_user_login(request, user, prev_session_key, backend=None):
    """Ejecuta el inicio de sesión definitivo, fusiona capturas de invitado y emite aviso de bienvenida."""
    if backend:
        login(request, user, backend=backend)
    else:
        login(request, user)
    migrated = merge_session_catches_to_user(prev_session_key, user)
    if migrated > 0:
        messages.success(
            request,
            f"¡Bienvenido de vuelta, {user.username}! Se transfirieron {migrated} capturas realizadas en esta sesión a tu cuenta.",
            extra_tags="notification catch_transfer",
        )
    else:
        messages.success(
            request,
            f"¡Bienvenido, Entrenador {user.username}!",
            extra_tags="notification welcome",
        )


def auth_portal_view(request):
    """
    Portal de bienvenida, login y registro inicial en '/'.
    Permite iniciar sesión con usuario o correo (con soporte 2FA TOTP), registrarse o continuar como invitado.
    """
    target_url = get_target_pokedex_url(request)
    active_tab = request.GET.get("tab", "login")
    User = get_user_model()

    login_form = HybridLoginForm(request=request)
    register_form = UserRegisterForm()
    tfa_form = TwoFactorLoginVerifyForm()
    pending_2fa = False
    pending_2fa_username = None

    if request.method == "POST":
        action = request.POST.get("action", "login")
        prev_session_key = request.session.session_key
        if action == "cancel_2fa":
            _clear_pending_2fa_session(request.session)
            return redirect("tracker:login")
        elif action == "verify_2fa":
            pending_user_id = request.session.get("pending_2fa_user_id")
            expires_at = request.session.get("pending_2fa_expires_at")
            if not pending_user_id or timezone.now().timestamp() > float(expires_at or 0):
                _clear_pending_2fa_session(request.session)
                messages.error(
                    request,
                    "La sesión temporal de verificación 2FA expiró (límite de 5 minutos desde que ingresaste tu contraseña). Por seguridad, vuelve a iniciar sesión.",
                    extra_tags="portal",
                )
                return redirect("tracker:login")

            pending_user = User.objects.filter(pk=pending_user_id, is_active=True).first()
            if not pending_user:
                _clear_pending_2fa_session(request.session)
                return redirect("tracker:login")

            pending_2fa = True
            pending_2fa_username = pending_user.username
            pending_profile = get_user_profile(pending_user)
            tfa_form = TwoFactorLoginVerifyForm(request.POST)

            if is_2fa_locked_out(request, pending_user.pk):
                tfa_form.add_error(
                    None,
                    "Demasiados intentos fallidos de verificación 2FA. Por seguridad, espera 10 minutos antes de volver a intentarlo.",
                )
            elif tfa_form.is_valid():
                code = tfa_form.cleaned_data["code"]
                secret = ""
                try:
                    secret = decrypt_totp_secret(pending_profile.totp_secret)
                except ValueError:
                    secret = ""

                if verify_totp_code(secret, code) or consume_backup_code(pending_profile, code):
                    reset_2fa_attempts(request, pending_user.pk)
                    backend = request.session.get("pending_2fa_backend", "tracker.backends.EmailOrUsernameModelBackend")
                    saved_prev_key = request.session.get("pending_2fa_prev_session_key")
                    saved_next = _sanitize_next_url(request, request.session.get("pending_2fa_next")) or reverse("tracker:game_selector")
                    _clear_pending_2fa_session(request.session)
                    _complete_user_login(request, pending_user, saved_prev_key, backend=backend)
                    return redirect(saved_next)
                else:
                    record_failed_2fa(request, pending_user.pk)
                    tfa_form.add_error(
                        "code",
                        "Código inválido o expirado (en tu app cambia cada 30 s). Verifica tu código actual o usa un código de respaldo.",
                    )
        elif action == "login":
            active_tab = "login"
            login_form = HybridLoginForm(request.POST, request=request)
            if login_form.is_valid():
                user = login_form.get_user()
                profile = get_user_profile(user)
                if profile.two_factor_enabled and profile.totp_secret:
                    request.session["pending_2fa_user_id"] = user.pk
                    request.session["pending_2fa_backend"] = getattr(
                        user, "backend", "tracker.backends.EmailOrUsernameModelBackend"
                    )
                    request.session["pending_2fa_expires_at"] = timezone.now().timestamp() + 300
                    request.session["pending_2fa_prev_session_key"] = prev_session_key
                    request.session["pending_2fa_next"] = target_url
                    return redirect(f"{reverse('tracker:login')}?step=2fa")

                _complete_user_login(request, user, prev_session_key)
                return redirect(target_url)
        elif action == "register":
            active_tab = "register"
            register_form = UserRegisterForm(request.POST)
            if register_form.is_valid():
                user = register_form.save()
                login(request, user, backend="tracker.backends.EmailOrUsernameModelBackend")
                migrated = merge_session_catches_to_user(prev_session_key, user)
                if migrated > 0:
                    messages.success(request, f"¡Cuenta de Entrenador creada con éxito! Se guardaron {migrated} capturas previas en tu nueva cuenta.", extra_tags="notification catch_transfer")
                else:
                    messages.success(request, f"¡Bienvenido a Pokédex Global, Entrenador {user.username}! Tu progreso se guardará de forma personal e independiente.", extra_tags="notification welcome")
                return redirect(target_url)
    elif request.GET.get("step") == "2fa":
        pending_user_id = request.session.get("pending_2fa_user_id")
        expires_at = request.session.get("pending_2fa_expires_at")
        if pending_user_id and timezone.now().timestamp() <= float(expires_at or 0):
            pending_user = User.objects.filter(pk=pending_user_id, is_active=True).first()
            if pending_user:
                pending_2fa = True
                pending_2fa_username = pending_user.username
            else:
                _clear_pending_2fa_session(request.session)
        else:
            _clear_pending_2fa_session(request.session)
            messages.error(
                request,
                "La sesión temporal de verificación 2FA expiró (límite de 5 minutos). Inicia sesión nuevamente.",
                extra_tags="portal",
            )
            return redirect("tracker:login")

    last_game_slug = request.session.get("last_game_slug", "red")
    context = {
        "login_form": login_form,
        "register_form": register_form,
        "tfa_form": tfa_form,
        "pending_2fa": pending_2fa,
        "pending_2fa_username": pending_2fa_username,
        "active_tab": active_tab,
        "target_url": target_url,
        "last_game_slug": last_game_slug,
        "all_games": _get_cached_all_games(),
        "user_theme_pref": _get_user_theme_preference(request),
    }
    return render(request, "tracker/auth.html", context)


def register_view(request):
    """Acceso directo o alias a la pestaña de registro del portal."""
    if request.method == "POST":
        return auth_portal_view(request)
    next_param = request.GET.get("next")
    url = "/?tab=register"
    if next_param:
        url += f"&next={next_param}"
    return redirect(url)


def guest_continue_view(request):
    """Permite al usuario continuar a la Pokédex sin iniciar sesión (Modo Invitado)."""
    target_url = get_target_pokedex_url(request)
    return redirect(target_url)


@require_POST
def logout_view(request):
    """Cierra la sesión del usuario mediante método POST y lo redirige al portal de entrada."""
    username = request.user.username if request.user.is_authenticated else None
    logout(request)
    if username:
        messages.info(request, f"Sesión de {username} cerrada correctamente. ¡Hasta la próxima aventura!", extra_tags="portal")
    return redirect("tracker:home")


def game_selector_view(request):
    """
    Selector principal de juegos (Game Hub) en '/games/'.
    Presenta un banner central neutro con buscador en vivo de Pokémon y filtro por generación,
    así como una cuadrícula continua de 3 columnas de juegos de la saga principal con sus
    respectivas barras de progreso y mascotas oficiales.
    Optimizado con índices y totales en memoria LRU (0 ms I/O repetido).
    """
    user, session_key = _get_user_or_session(request)
    if user:
        user_filter = {"user": user}
    else:
        user_filter = {"session_key": session_key}

    # Obtener todas las capturas del usuario en una sola consulta
    user_catches = UserPokemonCatch.objects.filter(**user_filter, is_caught=True).values("game_slug", "entry_id")
    catches_by_game = {}
    for c in user_catches:
        g_slug = c["game_slug"]
        if g_slug not in catches_by_game:
            catches_by_game[g_slug] = set()
        catches_by_game[g_slug].add(_normalize_legacy_entry_id(g_slug, c["entry_id"]))

    # Juegos instalados y disponibles en la base de datos
    available_games = {g.slug: g for g in _get_cached_all_games()}
    pokedex_prefs = _get_user_pokedex_preferences(request, valid_slugs=available_games.keys())
    hidden_games = set(pokedex_prefs["hidden_games"])
    hide_upcoming_games = bool(pokedex_prefs["hide_upcoming_games"])

    games_cards = []

    for item in MAIN_SERIES_GAMES:
        g_slug = item["slug"]
        is_available = g_slug in available_games
        if is_available and g_slug in hidden_games:
            continue
        if not is_available and hide_upcoming_games:
            continue
        game_catches = catches_by_game.get(g_slug, set())
        has_started = len(game_catches) > 0

        card_data = dict(item)
        card_data["is_available"] = is_available
        card_data["has_started"] = has_started
        card_data["mascot_icon"] = f"/media/pokemon/icons/gen8/{item['mascot_num']}.png"
        card_data["mascot_artwork"] = f"/media/pokemon/artwork/{item['mascot_num']}.png"
        card_data["mascot_home_sprite"] = item.get("mascot_home_sprite", f"/media/pokemon/home/{item['mascot_num']}.png")
        card_data["platforms_str"] = ",".join(item.get("platforms", [item["platform"]]))

        if is_available:
            meta = _get_game_catalog_metadata(g_slug)
            reg_ids = meta["reg_ids"]
            nat_ids = meta["nat_ids"]
            reg_total = meta["reg_total"]
            nat_total = meta["nat_total"]

            reg_caught = len(game_catches.intersection(reg_ids))
            reg_percent = round((reg_caught / reg_total * 100), 1) if reg_total else 0.0

            has_national_dex = (
                item["generation"] in (3, 4, 5, 6)
                or g_slug in ("sun", "moon", "ultra-sun", "ultra-moon", "brilliant-diamond", "shining-pearl")
            )
            nat_total_dex = nat_total if has_national_dex else 0
            nat_caught = len(game_catches.intersection(nat_ids)) if has_national_dex else 0
            nat_percent = round((nat_caught / nat_total_dex * 100), 1) if nat_total_dex else 0.0

            card_data["has_national_dex"] = has_national_dex
            card_data["reg_total"] = reg_total
            card_data["reg_caught"] = reg_caught
            card_data["reg_percent"] = reg_percent
            card_data["nat_total"] = nat_total_dex
            card_data["nat_caught"] = nat_caught
            card_data["nat_percent"] = nat_percent
            card_data["button_label"] = "Continuar" if has_started else "Empezar"
            card_data["url"] = f"/{g_slug}/"
        else:
            card_data["header_bg"] = "bg-slate-500"
            card_data["header_text"] = "text-white font-black"
            card_data["card_bg"] = "#f8fafc"
            card_data["badge_bg"] = "bg-slate-600 text-white"
            card_data["border_color"] = "border-slate-500"
            card_data["progress_color"] = "bg-slate-500"
            card_data["has_national_dex"] = (
                item["generation"] in (3, 4, 5, 6)
                or g_slug in ("sun", "moon", "ultra-sun", "ultra-moon", "brilliant-diamond", "shining-pearl")
            )
            card_data["reg_total"] = 0
            card_data["reg_caught"] = 0
            card_data["reg_percent"] = 0.0
            card_data["nat_total"] = 0
            card_data["nat_caught"] = 0
            card_data["nat_percent"] = 0.0
            card_data["button_label"] = "No disponible"
            card_data["url"] = "#"

        games_cards.append(card_data)

    # Construir lista para buscador a partir de la estructura estática precalculada
    base_search_index = _get_base_pokemon_search_index()
    pokemon_search_list = []
    for p_num, base_item in base_search_index.items():
        entry_games = {}
        for g_slug, g_info in base_item["games"].items():
            if g_slug in available_games and g_slug not in hidden_games:
                eid = g_info["entry_id"]
                entry_games[g_slug] = {
                    "is_caught": eid in catches_by_game.get(g_slug, set()),
                    "method_badge": g_info.get("method_badge", "Salvaje"),
                }
        pokemon_search_list.append({
            "id": p_num,
            "name": base_item["name"],
            "games": entry_games,
        })
    pokemon_search_list.sort(key=lambda x: x["id"])

    # Agrupar tarjetas por generación y subgrupos cronológicos (Tríos, Dúos y Solitarios)
    cards_by_slug = {c["slug"]: c for c in games_cards}
    generation_groups = []
    for gen_meta in GENERATIONS_METADATA:
        gen_data = {
            "generation": gen_meta["generation"],
            "region_name": gen_meta["region_name"],
            "platform": gen_meta["platform"],
            "subgroups": [],
        }
        for sub in gen_meta["subgroups"]:
            subgroup_games = [cards_by_slug[s] for s in sub["slugs"] if s in cards_by_slug]
            if subgroup_games:
                gen_data["subgroups"].append({
                    "title": sub["title"],
                    "games": subgroup_games,
                    "count": len(subgroup_games),
                })
        if gen_data["subgroups"]:
            generation_groups.append(gen_data)

    context = {
        "games_cards": games_cards,
        "generation_groups": generation_groups,
        "generations_list": [g["generation"] for g in generation_groups],
        "available_consoles": AVAILABLE_CONSOLES,
        "pokemon_search_json": json.dumps(pokemon_search_list),
        "total_active_games": sum(1 for c in games_cards if c["is_available"]),
        "total_main_games": len(MAIN_SERIES_GAMES),
        "user_theme_pref": _get_user_theme_preference(request),
    }
    return render(request, "tracker/game_selector.html", context)


def check_username(request):
    """
    Endpoint AJAX liviano para comprobar en tiempo real si un nombre de usuario
    está disponible o ya existe en la base de datos.
    Protegido contra enumeración mediante limitador de tasa (20 req/min por IP).
    """
    if not check_username_rate_limit(request):
        return JsonResponse({
            "available": False,
            "valid_format": False,
            "message": "Demasiadas consultas de disponibilidad. Por favor espera un momento."
        }, status=429)

    import re
    from django.contrib.auth import get_user_model
    User = get_user_model()

    raw_username = request.GET.get("username", "").strip()
    if not raw_username:
        return JsonResponse({"available": False, "valid_format": False, "message": "El nombre no puede estar vacío."})

    if len(raw_username) < 3:
        return JsonResponse({
            "available": False,
            "valid_format": False,
            "message": "El nombre debe tener al menos 3 caracteres."
        })

    if len(raw_username) > 25:
        return JsonResponse({
            "available": False,
            "valid_format": False,
            "message": "Máximo 25 caracteres permitidos."
        })

    if not re.match(r'^[a-zA-Z0-9_]+$', raw_username):
        return JsonResponse({
            "available": False,
            "valid_format": False,
            "message": "Solo se permiten letras, números y guiones bajos (_)."
        })

    qs = User.objects.filter(username__iexact=raw_username)
    if request.user.is_authenticated:
        if raw_username == request.user.username:
            return JsonResponse({
                "available": False,
                "valid_format": True,
                "is_current": True,
                "message": "Este es tu nombre de entrenador actual."
            })
        if raw_username.lower() == request.user.username.lower():
            return JsonResponse({
                "available": True,
                "valid_format": True,
                "is_current": True,
                "message": "Disponible (actualización de mayúsculas/minúsculas de tu nombre)."
            })
        qs = qs.exclude(pk=request.user.pk)

    exists = qs.exists()
    if exists:
        return JsonResponse({
            "available": False,
            "valid_format": True,
            "message": "Este nombre de entrenador ya no está disponible."
        })

    return JsonResponse({
        "available": True,
        "valid_format": True,
        "message": "¡Nombre de entrenador disponible!"
    })


def _verify_active_2fa_code(profile, raw_code: str) -> bool:
    """Verifica un código TOTP de 6 dígitos o consume un código de respaldo del usuario."""
    secret = ""
    try:
        secret = decrypt_totp_secret(profile.totp_secret)
    except ValueError:
        secret = ""
    return verify_totp_code(secret, raw_code) or consume_backup_code(profile, raw_code)


_PROFILE_SECTION_TEMPLATES = {
    "cuenta-nombre": "tracker/components/_profile_section_username.html",
    "cuenta-correo": "tracker/components/_profile_section_email.html",
    "seguridad-password": "tracker/components/_profile_section_password.html",
    "seguridad-2fa": "tracker/components/_profile_section_2fa.html",
    "preferencias-sonido": "tracker/components/_profile_section_sound.html",
    "preferencias-tema": "tracker/components/_profile_section_theme.html",
    "pokedex-juegos": "tracker/components/_profile_section_pokedex_games.html",
    "pokedex-filtros": "tracker/components/_profile_section_pokedex_filters.html",
    "pokedex-capturas": "tracker/components/_profile_section_pokedex_captures.html",
    "cuenta-eliminar": "tracker/components/_profile_section_delete_account.html",
}


@login_required
def profile_view(request):
    """
    Página de Perfil de Entrenador (/profile/) enfocada en la gestión de cuenta, seguridad y preferencias:
    - Cambio de nombre de entrenador (con validación de disponibilidad).
    - Cambio de correo electrónico (modo directo validando contraseña; apartado de verificación por dominio bloqueado).
    - Cambio de contraseña manteniendo la sesión activa.
    - Seguridad de doble factor (2FA) mediante app autenticadora TOTP y códigos de respaldo.
    - Preferencias globales (gestor de sonido).
    Soporta POST tradicional y peticiones AJAX (XMLHttpRequest) sin recarga de página.
    """
    user = request.user
    profile = get_user_profile(user)
    is_ajax = request.headers.get("x-requested-with") == "XMLHttpRequest"

    username_form = UpdateUsernameForm(user=user)
    email_form = UpdateEmailForm(user=user)
    password_form = TrainerPasswordChangeForm(user=user)
    tfa_activation_form = TwoFactorActivationForm(user=user)
    tfa_manage_form = TwoFactorManageForm(user=user)
    sound_prefs = profile.get_sound_preferences()
    sound_form = SoundPreferencesForm(initial={
        "muted": sound_prefs["muted"],
        "master_volume": sound_prefs["master_volume"],
        "cries_volume": sound_prefs["cries_volume"],
    })
    theme_pref = profile.get_theme_preference()
    theme_form = ThemePreferencesForm(initial={"theme": theme_pref})

    ordered_available_games = _get_ordered_available_games()
    available_slugs = [g.slug for g, _ in ordered_available_games]
    pokedex_prefs = profile.get_pokedex_preferences(valid_slugs=available_slugs)
    hidden_games_set = set(pokedex_prefs["hidden_games"])
    visible_available_slugs = [s for s in available_slugs if s not in hidden_games_set]
    pokedex_games_form = PokedexGamesVisibilityForm(
        available_slugs=available_slugs,
        initial={
            "visible_games": visible_available_slugs,
            "hide_upcoming_games": pokedex_prefs["hide_upcoming_games"],
        },
    )
    pokedex_filters_form = PokedexFilterPreferencesForm(
        initial={
            "persist_filters": pokedex_prefs["persist_filters"],
            "always_start_regional": pokedex_prefs["always_start_regional"],
        },
    )
    pokedex_captures_form = PokedexCapturePreferencesForm(
        initial={
            "confirm_release": pokedex_prefs["confirm_release"],
        },
    )
    delete_account_form = DeleteAccountForm(
        user=user,
        require_2fa=profile.two_factor_enabled,
    )

    error_section = None
    ajax_section = None
    ajax_ok = False
    ajax_message = ""
    ajax_level = "success"
    delete_account_error = ""

    if request.method == "POST":
        action = request.POST.get("action", "")

        if action == "update_username":
            ajax_section = "cuenta-nombre"
            username_form = UpdateUsernameForm(request.POST, user=user)
            if username_form.is_valid():
                new_username = username_form.cleaned_data["username"]
                user.username = new_username
                user.save(update_fields=["username"])
                msg = f"Tu nombre de entrenador se actualizó a '{new_username}'."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#cuenta-nombre")
                ajax_ok = True
                ajax_message = msg
                username_form = UpdateUsernameForm(user=user)
            else:
                error_section = "cuenta-nombre"

        elif action == "update_email":
            ajax_section = "cuenta-correo"
            email_form = UpdateEmailForm(request.POST, user=user)
            if email_form.is_valid():
                new_email = email_form.cleaned_data["email"]
                user.email = new_email
                user.save(update_fields=["email"])
                profile.email_verified = False
                profile.pending_email = ""
                profile.save(update_fields=["email_verified", "pending_email", "updated_at"])
                msg = f"Correo electrónico actualizado a {new_email}."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#cuenta-correo")
                ajax_ok = True
                ajax_message = msg
                email_form = UpdateEmailForm(user=user)
            else:
                error_section = "cuenta-correo"

        elif action == "update_password":
            ajax_section = "seguridad-password"
            password_form = TrainerPasswordChangeForm(request.POST, user=user)
            if password_form.is_valid():
                user.set_password(password_form.cleaned_data["new_password"])
                user.save(update_fields=["password"])
                update_session_auth_hash(request, user)
                msg = "Tu contraseña se actualizó correctamente y tu sesión permanece activa."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#seguridad-password")
                ajax_ok = True
                ajax_message = msg
                password_form = TrainerPasswordChangeForm(user=user)
            else:
                error_section = "seguridad-password"

        elif action == "start_2fa":
            ajax_section = "seguridad-2fa"
            if not profile.two_factor_enabled:
                request.session["setup_2fa_secret"] = generate_totp_secret()
                msg = "Escanea el código QR con tu aplicación autenticadora e ingresa el código de 6 dígitos para activar 2FA."
                if not is_ajax:
                    messages.info(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
                ajax_ok = True
                ajax_level = "info"
                ajax_message = msg
            elif not is_ajax:
                return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
            else:
                ajax_ok = True

        elif action == "cancel_2fa_setup":
            ajax_section = "seguridad-2fa"
            request.session.pop("setup_2fa_secret", None)
            if not is_ajax:
                return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
            ajax_ok = True
            ajax_level = "info"
            ajax_message = "Configuración de doble factor cancelada."

        elif action == "confirm_2fa":
            ajax_section = "seguridad-2fa"
            setup_secret = request.session.get("setup_2fa_secret")
            if not setup_secret:
                msg = "No hay una configuración de 2FA activa. Inicia el asistente nuevamente."
                if not is_ajax:
                    messages.error(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
                ajax_level = "error"
                ajax_message = msg
            else:
                tfa_activation_form = TwoFactorActivationForm(request.POST, user=user)
                if is_2fa_locked_out(request, user.pk):
                    tfa_activation_form.add_error(
                        None,
                        "Demasiados intentos fallidos. Espera 10 minutos antes de volver a intentarlo.",
                    )
                elif tfa_activation_form.is_valid():
                    code = tfa_activation_form.cleaned_data["code"]
                    if verify_totp_code(setup_secret, code):
                        reset_2fa_attempts(request, user.pk)
                        plain_codes, hashed_codes = generate_backup_codes(8)
                        profile.totp_secret = encrypt_totp_secret(setup_secret)
                        profile.two_factor_enabled = True
                        profile.backup_codes = hashed_codes
                        profile.save(update_fields=["totp_secret", "two_factor_enabled", "backup_codes", "updated_at"])
                        request.session.pop("setup_2fa_secret", None)
                        request.session["just_generated_backup_codes"] = plain_codes
                        msg = "¡Doble factor (2FA) activado! Guarda tus códigos de respaldo en un lugar seguro."
                        if not is_ajax:
                            messages.success(request, msg, extra_tags="portal")
                            return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
                        ajax_ok = True
                        ajax_message = msg
                    else:
                        record_failed_2fa(request, user.pk)
                        tfa_activation_form.add_error(
                            "code",
                            "El código de 6 dígitos no coincide. Verifica la hora de tu dispositivo e inténtalo nuevamente.",
                        )

        elif action == "regenerate_backup_codes":
            ajax_section = "seguridad-2fa"
            if profile.two_factor_enabled:
                tfa_manage_form = TwoFactorManageForm(request.POST, user=user)
                if is_2fa_locked_out(request, user.pk):
                    tfa_manage_form.add_error(
                        None,
                        "Demasiados intentos fallidos de 2FA. Espera 10 minutos antes de volver a intentarlo.",
                    )
                elif tfa_manage_form.is_valid():
                    code = tfa_manage_form.cleaned_data["code"]
                    if _verify_active_2fa_code(profile, code):
                        reset_2fa_attempts(request, user.pk)
                        plain_codes, hashed_codes = generate_backup_codes(8)
                        profile.backup_codes = hashed_codes
                        profile.save(update_fields=["backup_codes", "updated_at"])
                        request.session["just_generated_backup_codes"] = plain_codes
                        msg = "Se generaron 8 nuevos códigos de respaldo. Los códigos anteriores quedaron invalidados."
                        if not is_ajax:
                            messages.success(request, msg, extra_tags="portal")
                            return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
                        ajax_ok = True
                        ajax_message = msg
                        tfa_manage_form = TwoFactorManageForm(user=user)
                    else:
                        record_failed_2fa(request, user.pk)
                        tfa_manage_form.add_error("code", "Código 2FA o de respaldo inválido.")

        elif action == "disable_2fa":
            ajax_section = "seguridad-2fa"
            if profile.two_factor_enabled:
                tfa_manage_form = TwoFactorManageForm(request.POST, user=user)
                if is_2fa_locked_out(request, user.pk):
                    tfa_manage_form.add_error(
                        None,
                        "Demasiados intentos fallidos de 2FA. Espera 10 minutos antes de volver a intentarlo.",
                    )
                elif tfa_manage_form.is_valid():
                    code = tfa_manage_form.cleaned_data["code"]
                    if _verify_active_2fa_code(profile, code):
                        reset_2fa_attempts(request, user.pk)
                        profile.two_factor_enabled = False
                        profile.totp_secret = ""
                        profile.backup_codes = []
                        profile.save(update_fields=["two_factor_enabled", "totp_secret", "backup_codes", "updated_at"])
                        request.session.pop("setup_2fa_secret", None)
                        request.session.pop("just_generated_backup_codes", None)
                        msg = "La seguridad de doble factor (2FA) fue desactivada."
                        if not is_ajax:
                            messages.info(request, msg, extra_tags="portal")
                            return redirect(f"{reverse('tracker:profile')}#seguridad-2fa")
                        ajax_ok = True
                        ajax_level = "info"
                        ajax_message = msg
                        tfa_manage_form = TwoFactorManageForm(user=user)
                    else:
                        record_failed_2fa(request, user.pk)
                        tfa_manage_form.add_error("code", "Código 2FA o de respaldo inválido.")

        elif action == "update_sound_preferences":
            ajax_section = "preferencias-sonido"
            sound_form = SoundPreferencesForm(request.POST)
            if sound_form.is_valid():
                prefs = dict(profile.preferences) if isinstance(profile.preferences, dict) else {}
                updated_sound = dict(sound_prefs)
                updated_sound.update({
                    "muted": bool(sound_form.cleaned_data["muted"]),
                    "master_volume": sound_form.cleaned_data["master_volume"],
                    "cries_volume": sound_form.cleaned_data["cries_volume"],
                })
                prefs["sound"] = updated_sound
                profile.preferences = prefs
                profile.save(update_fields=["preferences", "updated_at"])
                sound_prefs = profile.get_sound_preferences()
                sound_form = SoundPreferencesForm(initial={
                    "muted": sound_prefs["muted"],
                    "master_volume": sound_prefs["master_volume"],
                    "cries_volume": sound_prefs["cries_volume"],
                })
                msg = "Preferencias de sonido guardadas correctamente."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#preferencias-sonido")
                ajax_ok = True
                ajax_message = msg
            else:
                error_section = "preferencias-sonido"

        elif action == "update_theme_preferences":
            ajax_section = "preferencias-tema"
            theme_form = ThemePreferencesForm(request.POST)
            if theme_form.is_valid():
                prefs = dict(profile.preferences) if isinstance(profile.preferences, dict) else {}
                prefs["theme"] = theme_form.cleaned_data["theme"]
                profile.preferences = prefs
                profile.save(update_fields=["preferences", "updated_at"])
                theme_pref = profile.get_theme_preference()
                theme_form = ThemePreferencesForm(initial={"theme": theme_pref})
                msg = "Modo de color actualizado correctamente."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#preferencias-tema")
                ajax_ok = True
                ajax_message = msg
            else:
                error_section = "preferencias-tema"

        elif action == "update_pokedex_games":
            ajax_section = "pokedex-juegos"
            pokedex_games_form = PokedexGamesVisibilityForm(
                request.POST, available_slugs=available_slugs
            )
            if pokedex_games_form.is_valid():
                selected_visible = set(pokedex_games_form.cleaned_data["visible_games"])
                new_hidden_games = [s for s in available_slugs if s not in selected_visible]
                new_hide_upcoming = bool(pokedex_games_form.cleaned_data["hide_upcoming_games"])

                prefs = dict(profile.preferences) if isinstance(profile.preferences, dict) else {}
                updated_pokedex = dict(pokedex_prefs)
                updated_pokedex.update({
                    "hidden_games": new_hidden_games,
                    "hide_upcoming_games": new_hide_upcoming,
                })
                prefs["pokedex"] = updated_pokedex
                profile.preferences = prefs
                profile.save(update_fields=["preferences", "updated_at"])

                pokedex_prefs = profile.get_pokedex_preferences(valid_slugs=available_slugs)
                hidden_games_set = set(pokedex_prefs["hidden_games"])
                visible_available_slugs = [s for s in available_slugs if s not in hidden_games_set]

                if request.session.get("last_game_slug") in hidden_games_set:
                    if visible_available_slugs:
                        request.session["last_game_slug"] = visible_available_slugs[0]
                    else:
                        request.session.pop("last_game_slug", None)

                pokedex_games_form = PokedexGamesVisibilityForm(
                    available_slugs=available_slugs,
                    initial={
                        "visible_games": visible_available_slugs,
                        "hide_upcoming_games": pokedex_prefs["hide_upcoming_games"],
                    },
                )
                msg = "Visibilidad de juegos y Pokédex actualizada correctamente."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#pokedex-juegos")
                ajax_ok = True
                ajax_message = msg
            else:
                error_section = "pokedex-juegos"
                ajax_message = (
                    pokedex_games_form.errors.get("visible_games", [None])[0]
                    or "No se pudo guardar la visibilidad de juegos."
                )

        elif action == "update_pokedex_filters":
            ajax_section = "pokedex-filtros"
            pokedex_filters_form = PokedexFilterPreferencesForm(request.POST)
            if pokedex_filters_form.is_valid():
                prefs = dict(profile.preferences) if isinstance(profile.preferences, dict) else {}
                updated_pokedex = dict(pokedex_prefs)
                updated_pokedex.update({
                    "persist_filters": bool(pokedex_filters_form.cleaned_data["persist_filters"]),
                    "always_start_regional": bool(pokedex_filters_form.cleaned_data["always_start_regional"]),
                })
                prefs["pokedex"] = updated_pokedex
                profile.preferences = prefs
                profile.save(update_fields=["preferences", "updated_at"])

                pokedex_prefs = profile.get_pokedex_preferences(valid_slugs=available_slugs)
                pokedex_filters_form = PokedexFilterPreferencesForm(
                    initial={
                        "persist_filters": pokedex_prefs["persist_filters"],
                        "always_start_regional": pokedex_prefs["always_start_regional"],
                    },
                )
                msg = "Preferencias de filtros y recarga guardadas correctamente."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#pokedex-filtros")
                ajax_ok = True
                ajax_message = msg
            else:
                error_section = "pokedex-filtros"

        elif action == "update_pokedex_captures":
            ajax_section = "pokedex-capturas"
            pokedex_captures_form = PokedexCapturePreferencesForm(request.POST)
            if pokedex_captures_form.is_valid():
                prefs = dict(profile.preferences) if isinstance(profile.preferences, dict) else {}
                updated_pokedex = dict(pokedex_prefs)
                updated_pokedex.update({
                    "confirm_release": bool(pokedex_captures_form.cleaned_data["confirm_release"]),
                })
                prefs["pokedex"] = updated_pokedex
                profile.preferences = prefs
                profile.save(update_fields=["preferences", "updated_at"])

                pokedex_prefs = profile.get_pokedex_preferences(valid_slugs=available_slugs)
                pokedex_captures_form = PokedexCapturePreferencesForm(
                    initial={
                        "confirm_release": pokedex_prefs["confirm_release"],
                    },
                )
                msg = "Preferencia de confirmación al liberar guardada correctamente."
                if not is_ajax:
                    messages.success(request, msg, extra_tags="portal")
                    return redirect(f"{reverse('tracker:profile')}#pokedex-capturas")
                ajax_ok = True
                ajax_message = msg
            else:
                error_section = "pokedex-capturas"

        elif action == "delete_account":
            ajax_section = "cuenta-eliminar"
            if user.is_superuser:
                delete_account_error = (
                    "Las cuentas de superusuario no pueden eliminarse desde el perfil web. "
                    "Usa el panel de administración."
                )
                error_section = "cuenta-eliminar"
            elif is_delete_account_locked_out(request, user.pk) or (
                profile.two_factor_enabled and is_2fa_locked_out(request, user.pk)
            ):
                delete_account_error = (
                    "Demasiados intentos fallidos al intentar eliminar la cuenta. "
                    "Espera 10 minutos antes de volver a intentarlo."
                )
                error_section = "cuenta-eliminar"
            else:
                delete_account_form = DeleteAccountForm(
                    request.POST,
                    user=user,
                    require_2fa=profile.two_factor_enabled,
                )
                if delete_account_form.is_valid():
                    code_ok = True
                    if profile.two_factor_enabled:
                        code = delete_account_form.cleaned_data["code"]
                        if not _verify_active_2fa_code(profile, code):
                            code_ok = False
                            record_failed_2fa(request, user.pk)
                            record_failed_delete_account(request, user.pk)
                            delete_account_form.add_error("code", "Código 2FA o de respaldo inválido.")
                            error_section = "cuenta-eliminar"

                    if code_ok:
                        reset_delete_account_attempts(request, user.pk)
                        reset_2fa_attempts(request, user.pk)
                        deleted_username = user.username
                        with transaction.atomic():
                            user.delete()
                        logout(request)
                        msg = f"La cuenta del entrenador '{deleted_username}' y todos sus datos fueron eliminados permanentemente."
                        messages.info(request, msg, extra_tags="portal")
                        home_url = reverse("tracker:home")
                        if is_ajax:
                            return JsonResponse({
                                "ok": True,
                                "redirectUrl": home_url,
                                "message": msg,
                            })
                        return redirect(home_url)
                else:
                    if delete_account_form.errors.get("current_password") and request.POST.get("current_password"):
                        record_failed_delete_account(request, user.pk)
                    error_section = "cuenta-eliminar"

        if not ajax_ok and action in ("confirm_2fa", "regenerate_backup_codes", "disable_2fa"):
            error_section = "seguridad-2fa"

    setup_secret = request.session.get("setup_2fa_secret") if not profile.two_factor_enabled else None
    totp_qr_data_uri = ""
    totp_uri = ""
    if setup_secret:
        totp_uri = get_totp_provisioning_uri(setup_secret, user.username)
        totp_qr_data_uri = generate_totp_qr_svg_data_uri(totp_uri)

    generated_backup_codes = request.session.pop("just_generated_backup_codes", None)
    last_game_slug = request.session.get("last_game_slug")
    if last_game_slug and last_game_slug not in visible_available_slugs:
        last_game_slug = visible_available_slugs[0] if visible_available_slugs else None

    if error_section == "cuenta-eliminar":
        initial_profile_tab = "delete_account"
    elif error_section and error_section.startswith("preferencias"):
        initial_profile_tab = "preferences"
    elif error_section and error_section.startswith("pokedex"):
        initial_profile_tab = "pokedex"
    else:
        initial_profile_tab = "account"

    if pokedex_games_form.is_bound:
        form_visible_set = set(pokedex_games_form["visible_games"].value() or [])
    else:
        form_visible_set = set(visible_available_slugs)
    pokedex_games_groups = _build_pokedex_games_groups(
        {s for s in available_slugs if s not in form_visible_set}
    )

    context = {
        "profile": profile,
        "username_form": username_form,
        "email_form": email_form,
        "password_form": password_form,
        "tfa_activation_form": tfa_activation_form,
        "tfa_manage_form": tfa_manage_form,
        "sound_form": sound_form,
        "sound_prefs": sound_prefs,
        "theme_form": theme_form,
        "theme_pref": theme_pref,
        "user_theme_pref": theme_pref,
        "pokedex_prefs": pokedex_prefs,
        "pokedex_games_form": pokedex_games_form,
        "pokedex_filters_form": pokedex_filters_form,
        "pokedex_captures_form": pokedex_captures_form,
        "delete_account_form": delete_account_form,
        "delete_account_error": delete_account_error,
        "pokedex_games_groups": pokedex_games_groups,
        "pokedex_visible_count": len(form_visible_set),
        "pokedex_total_available_count": len(available_slugs),
        "initial_profile_tab": initial_profile_tab,
        "setup_secret": setup_secret,
        "totp_uri": totp_uri,
        "totp_qr_data_uri": totp_qr_data_uri,
        "generated_backup_codes": generated_backup_codes,
        "remaining_backup_codes_count": len(profile.backup_codes or []),
        "last_game_slug": last_game_slug,
        "error_section": error_section,
    }

    if is_ajax and ajax_section in _PROFILE_SECTION_TEMPLATES:
        return JsonResponse({
            "ok": ajax_ok,
            "sectionId": ajax_section,
            "sectionHtml": render_to_string(
                _PROFILE_SECTION_TEMPLATES[ajax_section],
                context,
                request=request,
            ),
            "message": ajax_message,
            "messageLevel": ajax_level,
            "header": {
                "username": user.username,
                "initial": user.username[:1].upper() if user.username else "E",
                "email": user.email or "Sin correo electrónico registrado",
                "twoFactorEnabled": bool(profile.two_factor_enabled),
                "backToPokedexUrl": reverse("tracker:pokedex_default", kwargs={"game_slug": last_game_slug}) if last_game_slug else "",
            },
            "soundPrefs": sound_prefs,
            "themePref": theme_pref,
            "pokedexPrefs": pokedex_prefs,
        }, status=200 if ajax_ok else 400)

    return render(request, "tracker/profile.html", context)



def pokedex_view(request, game_slug="red", pokedex_slug=None):
    """Vista principal que lista los Pokémon de la Pokédex de un juego."""
    game = get_object_or_404(Game, slug=game_slug)

    raw_user_prefs = _get_user_raw_preferences(request)
    user_pokedex_prefs = (
        normalize_pokedex_preferences(raw_user_prefs)
        if request.user.is_authenticated
        else dict(DEFAULT_POKEDEX_PREFERENCES)
    )
    hidden_games = set(user_pokedex_prefs["hidden_games"])
    if game.slug in hidden_games:
        raise Http404("Esta Pokédex está desactivada en tu Perfil de Entrenador.")

    partial_mode = request.GET.get("partial")
    request.session["last_game_slug"] = game.slug

    if pokedex_slug:
        pokedex = get_object_or_404(Pokedex, game=game, slug=pokedex_slug)
    else:
        pokedex = game.pokedexes.filter(is_national=False).first() or game.pokedexes.first()
        if not pokedex:
            pokedex = get_object_or_404(Pokedex, game=game)

    is_national = bool(pokedex.is_national or pokedex.slug == "national")

    if (
        user_pokedex_prefs["always_start_regional"]
        and is_national
        and not partial_mode
        and request.headers.get("x-requested-with") != "XMLHttpRequest"
    ):
        regional_pokedex = game.pokedexes.filter(is_national=False).first()
        if regional_pokedex and regional_pokedex.pk != pokedex.pk:
            return redirect("tracker:pokedex_default", game_slug=game.slug)

    # Entradas de la Pokédex obtenidas del catálogo compilado o caché en memoria (0 ms DB)
    force_refresh = request.GET.get("refresh") == "1" or request.GET.get("nocache") == "1"
    cached_entries = get_cached_pokedex_entries(
        game_slug=game.slug,
        is_national=is_national,
        force_refresh=force_refresh,
    )

    user, session_key = _get_user_or_session(request)

    # Base filter for current user/session
    user_filter = {"game_slug": game.slug}
    if user:
        user_filter["user"] = user
    else:
        user_filter["session_key"] = session_key

    # Consolidar capturas normales, shiny y formas de Unown en una sola consulta optimizada
    user_catches = list(
        UserPokemonCatch.objects.filter(**user_filter).values(
            "entry_id", "entry_number", "is_caught", "is_shiny", "unown_forms_caught", "forms_caught"
        )
    )
    id_to_nat = get_game_entry_id_to_national_map(game.slug)
    caught_national_numbers = set()
    shiny_caught_national_numbers = set()
    catches_by_national = {}
    for c in user_catches:
        nat_num = _resolve_catch_national_number(game.slug, c["entry_id"], c["entry_number"], id_to_nat)
        if not nat_num:
            continue
        if c["is_caught"]:
            caught_national_numbers.add(nat_num)
        if c["is_shiny"]:
            shiny_caught_national_numbers.add(nat_num)
        prev = catches_by_national.get(nat_num)
        if not prev:
            catches_by_national[nat_num] = dict(c)
        else:
            prev["is_caught"] = bool(prev.get("is_caught") or c.get("is_caught"))
            prev["is_shiny"] = bool(prev.get("is_shiny") or c.get("is_shiny"))
            if c.get("unown_forms_caught"):
                prev["unown_forms_caught"] = _merge_unown_forms_dicts(
                    prev.get("unown_forms_caught"), c.get("unown_forms_caught")
                )
            if c.get("forms_caught"):
                prev["forms_caught"] = _merge_unown_forms_dicts(
                    prev.get("forms_caught"), c.get("forms_caught")
                )

    # Copias superficiales ultra-rápidas (~1 ms) para anotar estado de captura específico del usuario de forma thread-safe
    entries_list = [copy.copy(e) for e in cached_entries]
    entries_by_num = {}
    caught_entry_ids = set()
    shiny_caught_entry_ids = set()
    for entry in entries_list:
        nat_num = entry.pokemon.national_number
        entry.is_caught = nat_num in caught_national_numbers
        entry.is_shiny_caught = nat_num in shiny_caught_national_numbers
        if entry.is_caught:
            caught_entry_ids.add(entry.id)
        if entry.is_shiny_caught:
            shiny_caught_entry_ids.add(entry.id)
        entries_by_num[nat_num] = entry

    all_mode_caught_ids = set(caught_entry_ids)
    for nat_num in caught_national_numbers:
        all_mode_caught_ids.update(get_equivalent_entry_ids_for_species(game.slug, nat_num))

    all_mode_shiny_caught_ids = set(shiny_caught_entry_ids)
    for nat_num in shiny_caught_national_numbers:
        all_mode_shiny_caught_ids.update(get_equivalent_entry_ids_for_species(game.slug, nat_num))

    total_pokemon = len(entries_list)
    caught_count = len(caught_entry_ids)
    caught_percent = round((caught_count / total_pokemon * 100), 1) if total_pokemon else 0

    shiny_caught_count = len(shiny_caught_entry_ids)
    shiny_caught_percent = round((shiny_caught_count / total_pokemon * 100), 1) if total_pokemon else 0

    exclusives_info = get_version_exclusives_context(
        game,
        pokedex,
        all_mode_caught_ids,
        entries_by_num=entries_by_num,
        shiny_caught_entry_ids=all_mode_shiny_caught_ids,
    )
    transfers_info = get_version_transfers_context(
        game, pokedex, all_mode_caught_ids, entries_by_num=entries_by_num
    )

    is_shinydex_active = False
    if game.generation >= 2:
        is_shinydex_active = request.COOKIES.get(f"pokedex_shinydex_{game.slug}") == "1"

    sprite_style = request.COOKIES.get("pokedex_sprite_style", "retro")
    is_modern_active = (sprite_style == "modern")

    # Catálogo de Unown para Gen >= 2
    unown_entry = None
    unown_catalog = []
    unown_chambers = {}
    unown_normal_caught = set()
    unown_shiny_caught = set()
    if game.generation >= 2:
        from .unown_data import get_unown_catalog, UNOWN_CHAMBERS, get_game_unown_chambers
        unown_chambers = get_game_unown_chambers(game.slug)
        unown_entry = entries_by_num.get(201)
        if unown_entry:
            unown_data = catches_by_national.get(201)
            if unown_data and unown_data.get("unown_forms_caught"):
                forms_map = unown_data["unown_forms_caught"]
                unown_normal_caught = set(forms_map.get("normal", []))
                unown_shiny_caught = set(forms_map.get("shiny", []))

            raw_cat = get_unown_catalog(game_slug=game.slug)
            for item in raw_cat:
                l = item["letter"]
                item_copy = dict(item)
                item_copy["is_caught"] = l in unown_normal_caught
                item_copy["is_shiny_caught"] = l in unown_shiny_caught
                unown_catalog.append(item_copy)

    # Catálogo de Vivillon (#666) para Gen >= 6 usando el campo genérico forms_caught
    vivillon_entry = None
    vivillon_catalog = []
    vivillon_regional_forms = []
    vivillon_event_forms = []
    vivillon_normal_caught = set()
    vivillon_shiny_caught = set()
    if game.generation >= 6:
        vivillon_entry = entries_by_num.get(666)
        if vivillon_entry:
            vivillon_data = catches_by_national.get(666)
            if vivillon_data and vivillon_data.get("forms_caught"):
                v_forms_map = vivillon_data["forms_caught"]
                vivillon_normal_caught = set(v_forms_map.get("normal", []))
                vivillon_shiny_caught = set(v_forms_map.get("shiny", []))
            for form in (vivillon_entry.forms or []):
                fk = form.get("form_key", "")
                if not fk:
                    continue
                is_event = fk in ("fancy", "poke-ball")
                f_copy = dict(form)
                f_copy["is_event"] = is_event
                f_copy["short_label"] = f_copy.get("name", "").replace("Motivo ", "")
                f_copy["is_caught"] = fk in vivillon_normal_caught
                f_copy["is_shiny_caught"] = fk in vivillon_shiny_caught
                vivillon_catalog.append(f_copy)
                if is_event:
                    vivillon_event_forms.append(f_copy)
                else:
                    vivillon_regional_forms.append(f_copy)

    # Catálogo de Megaevoluciones / Megapiedras (#X/Y) usando tabla genérica UserGameItem
    megas_catalog = []
    megas_obtained_keys = set()
    if game.slug in ("x", "y"):
        from .pokemon_forms_gen6 import get_xy_mega_stones_catalog
        megas_obtained_keys = set(
            UserGameItem.objects.filter(
                item_type="megastone",
                **user_filter,
            ).values_list("item_key", flat=True)
        )
        nat_entries_by_num = None
        for item in get_xy_mega_stones_catalog(game.slug):
            m_copy = dict(item)
            linked_entry = entries_by_num.get(m_copy["national_number"])
            is_nat_fallback = False
            if not linked_entry and not is_national:
                if nat_entries_by_num is None:
                    nat_entries_by_num = {
                        e.pokemon.national_number: e
                        for e in get_compiled_catalog(game.slug, is_national=True)
                    }
                linked_entry = nat_entries_by_num.get(m_copy["national_number"])
                if linked_entry:
                    is_nat_fallback = True
            m_copy["entry_id"] = linked_entry.id if linked_entry else 0
            m_copy["is_national_fallback"] = is_nat_fallback
            m_copy["is_obtained"] = m_copy["stone_slug"] in megas_obtained_keys
            megas_catalog.append(m_copy)

    # Barra de Generaciones/Regiones (Pokédex Nacional Gen >= 3) o Secciones Regionales (Kalos)
    from .national_dex import get_national_regions_context, get_regional_sections_context
    requested_gen = request.GET.get("gen")
    session_gen_key = f"national_gen_{game.slug}" if is_national else f"regional_sec_{game.slug}"
    if not requested_gen:
        requested_gen = request.session.get(session_gen_key)

    if is_national:
        national_regions_ctx = get_national_regions_context(
            game=game,
            pokedex=pokedex,
            entries_by_num=entries_by_num,
            caught_entry_ids=caught_entry_ids,
            shiny_caught_entry_ids=shiny_caught_entry_ids,
            requested_slug=requested_gen,
            is_shinydex=is_shinydex_active,
        )
    else:
        national_regions_ctx = get_regional_sections_context(
            game=game,
            pokedex=pokedex,
            entries_list=entries_list,
            caught_entry_ids=caught_entry_ids,
            shiny_caught_entry_ids=shiny_caught_entry_ids,
            requested_slug=requested_gen,
            is_shinydex=is_shinydex_active,
        )

    rendered_entries = entries_list
    if national_regions_ctx:
        active_slug = national_regions_ctx["active_slug"]
        if active_slug != "all":
            request.session[session_gen_key] = active_slug
        start_id, end_id = national_regions_ctx["active_range"]
        if national_regions_ctx.get("filter_by") == "entry_number":
            rendered_entries = [
                e for e in entries_list if start_id <= e.entry_number <= end_id
            ]
        else:
            rendered_entries = [
                e for e in entries_list if start_id <= e.pokemon.national_number <= end_id
            ]

    context = {
        "game": game,
        "pokedex": pokedex,
        "game_pokedexes": list(game.pokedexes.all().order_by("id")),
        "entries": rendered_entries,
        "national_regions_ctx": national_regions_ctx,
        "caught_entry_ids": caught_entry_ids,
        "shiny_caught_entry_ids": shiny_caught_entry_ids,
        "total_pokemon": total_pokemon,
        "caught_count": caught_count,
        "caught_percent": caught_percent,
        "shiny_caught_count": shiny_caught_count,
        "shiny_caught_percent": shiny_caught_percent,
        "is_shinydex_active": is_shinydex_active,
        "is_modern_active": is_modern_active,
        "sprite_style": sprite_style,
        "all_games": [g for g in _get_cached_all_games() if g.slug not in hidden_games],
        "user_pokedex_prefs": user_pokedex_prefs,
        "exclusives_info": exclusives_info,
        "transfers_info": transfers_info,
        "is_johto": (game.slug in ["gold", "silver", "crystal", "heartgold", "soulsilver"] or game.generation == 2),
        "is_gen2_johto": (game.slug in ["gold", "silver", "crystal"] or (game.generation == 2 and game.slug not in ["heartgold", "soulsilver"])),
        "is_hgss": (game.slug in ["heartgold", "soulsilver"]),
        "is_tanoby": (game.slug in ["firered", "leafgreen"]),
        "is_sinnoh": (game.slug in ["diamond", "pearl", "platinum"]),
        "is_unova": (game.slug in ["black", "white", "black-2", "white-2"] or game.generation == 5),
        "is_kalos": (game.slug in ["x", "y"] or game.generation == 6),
        "unown_entry": unown_entry,
        "unown_catalog": unown_catalog,
        "unown_chambers": unown_chambers,
        "unown_total_forms": len(unown_catalog) if unown_catalog else (28 if game.generation >= 3 else 26),
        "unown_normal_count": len(unown_normal_caught),
        "unown_normal_percent": round((len(unown_normal_caught) / (len(unown_catalog) if unown_catalog else 26) * 100), 1) if unown_catalog else 0,
        "unown_shiny_count": len(unown_shiny_caught),
        "unown_shiny_percent": round((len(unown_shiny_caught) / (len(unown_catalog) if unown_catalog else 26) * 100), 1) if unown_catalog else 0,
        "vivillon_entry": vivillon_entry,
        "vivillon_catalog": vivillon_catalog,
        "vivillon_regional_forms": vivillon_regional_forms,
        "vivillon_event_forms": vivillon_event_forms,
        "vivillon_total_forms": len(vivillon_catalog) if vivillon_catalog else 20,
        "vivillon_normal_count": len(vivillon_normal_caught),
        "vivillon_normal_percent": round((len(vivillon_normal_caught) / len(vivillon_catalog) * 100), 1) if vivillon_catalog else 0,
        "vivillon_shiny_count": len(vivillon_shiny_caught),
        "vivillon_shiny_percent": round((len(vivillon_shiny_caught) / len(vivillon_catalog) * 100), 1) if vivillon_catalog else 0,
        "megas_catalog": megas_catalog,
        "megas_total": len(megas_catalog),
        "megas_obtained_count": len([m for m in megas_catalog if m.get("is_obtained")]),
        "megas_obtained_percent": round((len([m for m in megas_catalog if m.get("is_obtained")]) / len(megas_catalog) * 100), 1) if megas_catalog else 0,
    }
    if not partial_mode and request.user.is_authenticated:
        context["user_sound_prefs"] = normalize_sound_preferences(raw_user_prefs)
        context["user_theme_pref"] = normalize_theme_preference(raw_user_prefs)
    if partial_mode == "modal_exclusives":
        if exclusives_info and exclusives_info.get("has_exclusives"):
            return render(request, "tracker/components/_modal_exclusives.html", context)
        return HttpResponse("")

    if partial_mode == "modal_transfers":
        if transfers_info and transfers_info.get("has_transfers"):
            return render(request, "tracker/components/_modal_transfers.html", context)
        return HttpResponse("")

    if partial_mode == "modal_unown":
        if unown_catalog:
            return render(request, "tracker/components/_unown_modal.html", context)
        return HttpResponse("")

    if partial_mode == "modal_vivillon":
        if vivillon_catalog:
            return render(request, "tracker/components/_vivillon_modal.html", context)
        return HttpResponse("")

    if partial_mode == "modal_megas":
        if megas_catalog:
            return render(request, "tracker/components/_megas_modal.html", context)
        return HttpResponse("")

    if partial_mode == "pokedex_mode":
        return JsonResponse({
            "title": f"{pokedex.name} - {game.display_name} | Pokédex Global",
            "gameSlug": game.slug,
            "pokedexSlug": pokedex.slug,
            "isNational": bool(is_national),
            "hasUnownModal": bool(unown_catalog),
            "hasVivillonModal": bool(vivillon_catalog),
            "hasMegasModal": bool(megas_catalog),
            "exclusiveCounterpartEntryIds": exclusives_info.get("counterpart_entry_ids", []) if exclusives_info else [],
            "exclusiveCounterpartCaughtIds": exclusives_info.get("counterpart_caught_ids", []) if exclusives_info else [],
            "exclusiveCounterpartShinyCaughtIds": exclusives_info.get("counterpart_shiny_caught_ids", []) if exclusives_info else [],
            "transferEntryIds": transfers_info.get("transfer_entry_ids", []) if transfers_info else [],
            "transferCaughtIds": transfers_info.get("transfer_caught_ids", []) if transfers_info else [],
            "normalStats": {"caught": caught_count, "percent": caught_percent},
            "shinyStats": {"caught": shiny_caught_count, "percent": shiny_caught_percent},
            "unownStats": {
                "normal": {
                    "caught": context["unown_normal_count"],
                    "percent": context["unown_normal_percent"],
                },
                "shiny": {
                    "caught": context["unown_shiny_count"],
                    "percent": context["unown_shiny_percent"],
                },
            },
            "vivillonStats": {
                "normal": {
                    "caught": context["vivillon_normal_count"],
                    "percent": context["vivillon_normal_percent"],
                },
                "shiny": {
                    "caught": context["vivillon_shiny_count"],
                    "percent": context["vivillon_shiny_percent"],
                },
            },
            "heroHtml": render_to_string("tracker/components/_pokedex_hero_shell.html", context, request=request),
            "modalsHtml": render_to_string("tracker/components/_pokedex_mode_modals.html", context, request=request),
            "gridHtml": render_to_string("tracker/components/_pokemon_grid_partial.html", context, request=request),
        })

    if request.headers.get("x-requested-with") == "XMLHttpRequest" or request.GET.get("partial") == "grid":
        response = render(request, "tracker/components/_pokemon_grid_partial.html", context)
        if national_regions_ctx:
            response["X-Active-Slug"] = national_regions_ctx["active_slug"]
        return response

    return render(request, "tracker/pokedex_detail.html", context)


def _is_game_hidden_for_user(request, game_slug: str) -> bool:
    """Indica si el juego especificado está desactivado/oculto en las preferencias del usuario autenticado."""
    if not getattr(request, "user", None) or not request.user.is_authenticated:
        return False
    return game_slug in set(_get_user_pokedex_preferences(request)["hidden_games"])


@require_POST
def toggle_catch(request):
    """Endpoint AJAX para marcar/desmarcar un Pokémon como capturado (normal o shiny)."""
    try:
        data = json.loads(request.body)
        entry_id = data.get("entry_id")
        is_shiny = bool(data.get("is_shiny", False))
        target_status = data.get("target_status")
        game_slug = data.get("game_slug") or None
        is_national = _parse_optional_bool(data.get("is_national"))
    except (ValueError, KeyError):
        return JsonResponse({"error": "Payload JSON inválido"}, status=400)

    entry = get_catalog_entry_by_id(entry_id, game_slug=game_slug, is_national=is_national)
    if not entry:
        return JsonResponse({"error": "Entrada de catálogo no encontrada"}, status=404)
    if _is_game_hidden_for_user(request, entry.game_slug):
        return JsonResponse({"error": "Esta Pokédex está desactivada en tu Perfil de Entrenador"}, status=404)

    user, session_key = _get_user_or_session(request)

    owner_filter = {"game_slug": entry.game_slug}
    if user:
        owner_filter["user"] = user
    else:
        owner_filter["session_key"] = session_key

    with transaction.atomic():
        catch_record = _get_or_migrate_canonical_catch(owner_filter, entry, create=True)

        # Alternar estado según la modalidad (normal vs shiny) o asignar estado explícito idempotente
        if is_shiny:
            new_status = bool(target_status) if target_status is not None else not catch_record.is_shiny
            catch_record.is_shiny = new_status
            catch_record.save(update_fields=["is_shiny", "entry_id"])
        else:
            new_status = bool(target_status) if target_status is not None else not catch_record.is_caught
            catch_record.is_caught = new_status
            catch_record.caught_at = timezone.now() if new_status else None
            catch_record.save(update_fields=["is_caught", "caught_at", "entry_id"])

    if is_national is not None:
        active_is_national = bool(is_national)
    else:
        reg_catalog = get_compiled_catalog(entry.game_slug, is_national=False) or []
        active_is_national = not any(e.id == entry.id for e in reg_catalog)

    caught_count, total_count, percent = _compute_active_catalog_catch_stats(
        owner_filter, entry.game_slug, is_national=active_is_national, is_shiny=is_shiny
    )

    return JsonResponse({
        "success": True,
        "entry_id": entry.id,
        "national_number": entry.pokemon.national_number if entry.pokemon else entry.entry_number,
        "is_caught": new_status,
        "is_shiny": is_shiny,
        "caught_count": caught_count,
        "total_count": total_count,
        "percent": percent,
    })


@require_POST
def toggle_unown_catch(request):
    """Endpoint AJAX para marcar/desmarcar una forma específica de Unown (normal o shiny)."""
    try:
        data = json.loads(request.body)
        entry_id = data.get("entry_id")
        letter = str(data.get("letter", "")).lower().strip()
        is_shiny = bool(data.get("is_shiny", False))
        target_status = data.get("target_status")
        game_slug = data.get("game_slug") or None
        is_national = _parse_optional_bool(data.get("is_national"))
    except (ValueError, KeyError, AttributeError):
        return JsonResponse({"error": "JSON inválido"}, status=400)

    valid_unown_letters = set([chr(c) for c in range(ord('a'), ord('z') + 1)] + ['exclamation', 'question'])
    if not entry_id or not letter or letter not in valid_unown_letters:
        return JsonResponse({"error": "Parámetros incompletos o letra inválida"}, status=400)

    entry = get_catalog_entry_by_id(entry_id, game_slug=game_slug, is_national=is_national)
    if not entry:
        return JsonResponse({"error": "Entrada de catálogo no encontrada"}, status=404)
    if _is_game_hidden_for_user(request, entry.game_slug):
        return JsonResponse({"error": "Esta Pokédex está desactivada en tu Perfil de Entrenador"}, status=404)

    user, session_key = _get_user_or_session(request)

    owner_filter = {"game_slug": entry.game_slug}
    if user:
        owner_filter["user"] = user
    else:
        owner_filter["session_key"] = session_key

    with transaction.atomic():
        catch_record = _get_or_migrate_canonical_catch(owner_filter, entry, create=True)

        forms_data = dict(catch_record.unown_forms_caught or {})
        key = "shiny" if is_shiny else "normal"
        form_set = set(forms_data.get(key, []))

        if target_status is not None:
            if target_status:
                form_set.add(letter)
                is_now_caught = True
            else:
                form_set.discard(letter)
                is_now_caught = False
        else:
            if letter in form_set:
                form_set.remove(letter)
                is_now_caught = False
            else:
                form_set.add(letter)
                is_now_caught = True

        forms_data[key] = sorted(list(form_set))
        catch_record.unown_forms_caught = forms_data

        # Sincronizar captura general del Pokémon:
        catch_record.is_caught = len(forms_data.get("normal", [])) > 0
        catch_record.is_shiny = len(forms_data.get("shiny", [])) > 0
        if not is_shiny and is_now_caught and not catch_record.caught_at:
            catch_record.caught_at = timezone.now()
        catch_record.save()

    # Recalcular métricas generales de la Pokédex para el modo activo
    active_is_national = bool(is_national) if is_national is not None else False
    global_caught_count, _, global_caught_percent = _compute_active_catalog_catch_stats(
        owner_filter, entry.game_slug, is_national=active_is_national, is_shiny=False
    )
    global_shiny_count, _, global_shiny_percent = _compute_active_catalog_catch_stats(
        owner_filter, entry.game_slug, is_national=active_is_national, is_shiny=True
    )

    normal_unown_count = len(forms_data.get("normal", []))
    shiny_unown_count = len(forms_data.get("shiny", []))
    total_unown_forms = 28 if get_game_generation(entry.game_slug) >= 3 else 26

    return JsonResponse({
        "success": True,
        "entry_id": entry.id,
        "letter": letter,
        "is_shiny": is_shiny,
        "is_caught": is_now_caught,
        "unown_normal_count": normal_unown_count,
        "unown_normal_percent": round(normal_unown_count / total_unown_forms * 100, 1),
        "unown_shiny_count": shiny_unown_count,
        "unown_shiny_percent": round(shiny_unown_count / total_unown_forms * 100, 1),
        "unown_total_forms": total_unown_forms,
        "entry_is_caught": catch_record.is_caught,
        "entry_is_shiny": catch_record.is_shiny,
        "global_normal_caught": global_caught_count,
        "global_normal_percent": global_caught_percent,
        "global_shiny_caught": global_shiny_count,
        "global_shiny_percent": global_shiny_percent,
    })


@require_POST
def toggle_form_catch(request):
    """
    Endpoint AJAX genérico para marcar/desmarcar una forma específica de un Pokémon
    con colección de formas (Vivillon, Furfrou, Flabébé, etc.) en `forms_caught`.
    """
    try:
        data = json.loads(request.body)
        entry_id = data.get("entry_id")
        form_key = str(data.get("form_key", "")).strip()
        is_shiny = bool(data.get("is_shiny", False))
        target_status = data.get("target_status")
        game_slug = data.get("game_slug") or None
        is_national = _parse_optional_bool(data.get("is_national"))
    except (ValueError, KeyError, AttributeError):
        return JsonResponse({"error": "JSON inválido"}, status=400)

    if not entry_id or not form_key:
        return JsonResponse({"error": "Parámetros incompletos"}, status=400)

    entry = get_catalog_entry_by_id(entry_id, game_slug=game_slug, is_national=is_national)
    if not entry:
        return JsonResponse({"error": "Entrada de catálogo no encontrada"}, status=404)
    if _is_game_hidden_for_user(request, entry.game_slug):
        return JsonResponse({"error": "Esta Pokédex está desactivada en tu Perfil de Entrenador"}, status=404)

    valid_forms = [f.get("form_key") for f in (entry.forms or []) if isinstance(f, dict) and f.get("form_key")]
    if not valid_forms or form_key not in valid_forms:
        return JsonResponse({"error": "Forma inválida para esta entrada"}, status=400)

    user, session_key = _get_user_or_session(request)
    owner_filter = {"game_slug": entry.game_slug}
    if user:
        owner_filter["user"] = user
    else:
        owner_filter["session_key"] = session_key

    with transaction.atomic():
        catch_record = _get_or_migrate_canonical_catch(owner_filter, entry, create=True)

        forms_data = dict(catch_record.forms_caught or {})
        key = "shiny" if is_shiny else "normal"
        form_set = set(forms_data.get(key, []))

        if target_status is not None:
            if target_status:
                form_set.add(form_key)
                is_now_caught = True
            else:
                form_set.discard(form_key)
                is_now_caught = False
        else:
            if form_key in form_set:
                form_set.remove(form_key)
                is_now_caught = False
            else:
                form_set.add(form_key)
                is_now_caught = True

        forms_data[key] = sorted(list(form_set))
        catch_record.forms_caught = forms_data

        # Sincronizar captura general del Pokémon (al menos 1 forma = atrapado)
        catch_record.is_caught = len(forms_data.get("normal", [])) > 0
        catch_record.is_shiny = len(forms_data.get("shiny", [])) > 0
        if not is_shiny and is_now_caught and not catch_record.caught_at:
            catch_record.caught_at = timezone.now()
        catch_record.save()

    active_is_national = bool(is_national) if is_national is not None else False
    global_caught_count, _, global_caught_percent = _compute_active_catalog_catch_stats(
        owner_filter, entry.game_slug, is_national=active_is_national, is_shiny=False
    )
    global_shiny_count, _, global_shiny_percent = _compute_active_catalog_catch_stats(
        owner_filter, entry.game_slug, is_national=active_is_national, is_shiny=True
    )

    normal_count = len(forms_data.get("normal", []))
    shiny_count = len(forms_data.get("shiny", []))
    total_forms = len(valid_forms)

    return JsonResponse({
        "success": True,
        "entry_id": entry.id,
        "national_number": entry.pokemon.national_number,
        "form_key": form_key,
        "is_shiny": is_shiny,
        "is_caught": is_now_caught,
        "forms_normal_count": normal_count,
        "forms_normal_percent": round(normal_count / total_forms * 100, 1) if total_forms else 0,
        "forms_shiny_count": shiny_count,
        "forms_shiny_percent": round(shiny_count / total_forms * 100, 1) if total_forms else 0,
        "forms_total": total_forms,
        "entry_is_caught": catch_record.is_caught,
        "entry_is_shiny": catch_record.is_shiny,
        "global_normal_caught": global_caught_count,
        "global_normal_percent": global_caught_percent,
        "global_shiny_caught": global_shiny_count,
        "global_shiny_percent": global_shiny_percent,
    })


@require_POST
def toggle_game_item(request):
    """
    Endpoint AJAX genérico para marcar/desmarcar un objeto coleccionable por juego
    (Megapiedras, Cristales Z, etc.) en la tabla `UserGameItem`.
    No modifica `UserPokemonCatch` (`is_caught` / `is_shiny`).
    """
    try:
        data = json.loads(request.body)
        game_slug = str(data.get("game_slug", "")).strip()
        item_type = str(data.get("item_type", "megastone")).strip()
        item_key = str(data.get("item_key", "")).strip()
        target_status = data.get("target_status")
    except (ValueError, KeyError, AttributeError):
        return JsonResponse({"error": "JSON inválido"}, status=400)

    if not game_slug or not item_type or not item_key:
        return JsonResponse({"error": "Parámetros incompletos"}, status=400)
    if _is_game_hidden_for_user(request, game_slug):
        return JsonResponse({"error": "Esta Pokédex está desactivada en tu Perfil de Entrenador"}, status=404)

    valid_keys = []
    if item_type == "megastone" and game_slug in ("x", "y"):
        from .pokemon_forms_gen6 import get_xy_mega_stones_catalog
        valid_keys = [m["stone_slug"] for m in get_xy_mega_stones_catalog(game_slug)]
    else:
        return JsonResponse({"error": "Tipo de objeto o juego no soportado"}, status=400)

    if item_key not in valid_keys:
        return JsonResponse({"error": "Objeto inválido para este juego"}, status=400)

    user, session_key = _get_user_or_session(request)
    owner_filter = {"game_slug": game_slug, "item_type": item_type}
    if user:
        owner_filter["user"] = user
    else:
        owner_filter["session_key"] = session_key

    with transaction.atomic():
        existing = UserGameItem.objects.filter(item_key=item_key, **owner_filter).first()
        if target_status is not None:
            should_have = bool(target_status)
        else:
            should_have = existing is None

        if should_have and existing is None:
            UserGameItem.objects.create(
                item_key=item_key,
                obtained_at=timezone.now(),
                **owner_filter,
            )
            is_obtained = True
        elif not should_have and existing is not None:
            existing.delete()
            is_obtained = False
        else:
            is_obtained = should_have

    obtained_count = UserGameItem.objects.filter(**owner_filter, item_key__in=valid_keys).count()
    total_count = len(valid_keys)

    return JsonResponse({
        "success": True,
        "game_slug": game_slug,
        "item_type": item_type,
        "item_key": item_key,
        "is_obtained": is_obtained,
        "obtained_count": obtained_count,
        "total_count": total_count,
        "obtained_percent": round(obtained_count / total_count * 100, 1) if total_count else 0,
    })


def catalog_entry_modal(request, entry_id):
    """
    Retorna los datos del modal en formato JSON para carga bajo demanda (0 ms SQL).
    Soporta anotación dinámica del estado de captura del usuario o sesión actual.
    """
    game_slug = request.GET.get("game") or None
    is_national = _parse_optional_bool(request.GET.get("national"))
    entry = get_catalog_entry_by_id(entry_id, game_slug=game_slug, is_national=is_national)
    if not entry:
        return JsonResponse({"error": "Entrada de catálogo no encontrada"}, status=404)
    if _is_game_hidden_for_user(request, entry.game_slug):
        return JsonResponse({"error": "Esta Pokédex está desactivada en tu Perfil de Entrenador"}, status=404)

    user, session_key = _get_user_or_session(request)
    owner_filter = {"game_slug": entry.game_slug}
    if user:
        owner_filter["user"] = user
    else:
        owner_filter["session_key"] = session_key

    catch_rows = _get_or_migrate_canonical_catch(owner_filter, entry, create=False)
    data = json.loads(entry.modal_data_json)
    data["is_caught"] = any(r.is_caught for r in catch_rows)
    data["is_shiny_caught"] = any(r.is_shiny for r in catch_rows)

    return JsonResponse(data, safe=False)


def catalog_stones_api(request, game_slug):
    """
    Endpoint JSON cacheable por navegador que devuelve el catálogo de piedras y objetos
    evolutivos filtrado exclusivamente para la edición solicitada.
    """
    clean_slug = (game_slug or "").replace("_national", "").strip()
    get_object_or_404(Game, slug=clean_slug)
    if _is_game_hidden_for_user(request, clean_slug):
        return JsonResponse({"error": "Esta Pokédex está desactivada en tu Perfil de Entrenador"}, status=404)
    stones = _get_cached_evolution_stones_for_game(clean_slug)
    response = JsonResponse(stones)
    response["Cache-Control"] = "public, max-age=86400"
    return response


LEGAL_DOCUMENTS = {
    "terminos": {
        "slug": "terminos",
        "label": "Términos y Condiciones",
        "url_name": "tracker:legal_terms",
        "badge": "Condiciones de Uso",
        "title": "Términos y Condiciones",
        "subtitle": "Reglas básicas de uso, alcance del servicio en fase Beta y responsabilidades aplicables a Pokédex Global.",
        "version": "0.1 (Borrador)",
        "updated_at": "23 de diciembre de 2026",
        "content_template": "tracker/legal/_terminos.html",
    },
    "privacidad": {
        "slug": "privacidad",
        "label": "Privacidad",
        "url_name": "tracker:legal_privacy",
        "badge": "Protección de Datos",
        "title": "Política de Privacidad",
        "subtitle": "Transparencia sobre los datos personales que realmente almacena la aplicación hoy y cómo ejercer tus derechos.",
        "version": "0.1 (Borrador)",
        "updated_at": "23 de diciembre de 2026",
        "content_template": "tracker/legal/_privacidad.html",
    },
    "cookies": {
        "slug": "cookies",
        "label": "Cookies",
        "url_name": "tracker:legal_cookies",
        "badge": "Almacenamiento Local",
        "title": "Política de Cookies y Almacenamiento",
        "subtitle": "Detalle técnico de las cookies propias, localStorage y sessionStorage empleados actualmente (sin rastreadores).",
        "version": "0.1 (Borrador)",
        "updated_at": "23 de diciembre de 2026",
        "content_template": "tracker/legal/_cookies.html",
    },
    "creditos": {
        "slug": "creditos",
        "label": "Créditos",
        "url_name": "tracker:legal_credits",
        "badge": "Atribuciones y Marcas",
        "title": "Créditos y Atribuciones",
        "subtitle": "Descargo de marcas registradas de Pokémon, fuentes de datos comunitarias y tecnologías de código abierto.",
        "version": "0.1 (Borrador)",
        "updated_at": "23 de diciembre de 2026",
        "content_template": "tracker/legal/_creditos.html",
    },
}

LEGAL_NAV_ORDER = ("terminos", "privacidad", "cookies", "creditos")


def legal_page_view(request, slug="terminos"):
    """Renderiza las páginas legales y de transparencia del sitio (Términos, Privacidad, Cookies y Créditos)."""
    doc = LEGAL_DOCUMENTS.get(slug)
    if not doc:
        raise Http404("Documento legal no encontrado.")

    legal_nav = [LEGAL_DOCUMENTS[key] for key in LEGAL_NAV_ORDER]
    context = {
        "doc": doc,
        "active_slug": doc["slug"],
        "legal_nav": legal_nav,
        "user_theme_pref": _get_user_theme_preference(request),
        "site_contact_email": getattr(settings, "SITE_CONTACT_EMAIL", "").strip(),
    }
    return render(request, "tracker/legal_page.html", context)
