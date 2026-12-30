"""
Servicio centralizado de catálogos precompilados en memoria (0 ms SQL).
Permite servir las entradas de la Pokédex desde archivos JSON compilados en memoria
en 0 ms de consultas SQL, manteniendo la interfaz compatible con PokedexEntry.
"""
import copy
import json
import os
import re
from pathlib import Path
from typing import Dict, List, Optional, Any
from django.conf import settings
from .utils import get_home_vertical_offset_for_url, get_x_sprite_scale_for_url

CATALOGS_DIR = Path(__file__).resolve().parent / "data" / "catalogs"

_CATALOG_CACHE: Dict[str, List["CatalogEntry"]] = {}
_CATALOG_MTIMES: Dict[str, float] = {}
_ENTRY_BY_ID_CACHE: Dict[int, "CatalogEntry"] = {}
_ENTRY_BY_GAME_ID_CACHE: Dict[tuple, "CatalogEntry"] = {}
_ENTRY_BY_GAME_MODE_ID_CACHE: Dict[tuple, "CatalogEntry"] = {}
_POKEMON_BY_NATIONAL_CACHE: Dict[int, "CatalogPokemon"] = {}
_ENTRY_ID_TO_NATIONAL_CACHE: Dict[str, Dict[int, int]] = {}
_NATIONAL_TO_ENTRY_IDS_CACHE: Dict[str, Dict[int, set]] = {}
_EXISTING_ICONS_SET = None
_EXISTING_CRIES_SET = None

# Familias evolutivas completas de iniciales (Gen 1 a Gen 9)
STARTER_NATIONAL_NUMBERS = {
    # Gen 1: Bulbasaur, Charmander, Squirtle
    1, 2, 3, 4, 5, 6, 7, 8, 9,
    # Gen 2: Chikorita, Cyndaquil, Totodile
    152, 153, 154, 155, 156, 157, 158, 159, 160,
    # Gen 3: Treecko, Torchic, Mudkip
    252, 253, 254, 255, 256, 257, 258, 259, 260,
    # Gen 4: Turtwig, Chimchar, Piplup
    387, 388, 389, 390, 391, 392, 393, 394, 395,
    # Gen 5: Snivy, Tepig, Oshawott
    495, 496, 497, 498, 499, 500, 501, 502, 503,
    # Gen 6: Chespin, Fennekin, Froakie
    650, 651, 652, 653, 654, 655, 656, 657, 658,
    # Gen 7: Rowlet, Litten, Popplio
    722, 723, 724, 725, 726, 727, 728, 729, 730,
    # Gen 8: Grookey, Scorbunny, Sobble
    810, 811, 812, 813, 814, 815, 816, 817, 818,
    # Gen 9: Sprigatito, Fuecoco, Quaxly
    906, 907, 908, 909, 910, 911, 912, 913, 914
}

# Familias evolutivas completas de fósiles (Gen 1 a Gen 8)
FOSSIL_NATIONAL_NUMBERS = {
    138, 139, 140, 141, 142,  # Gen 1: Omanyte, Omastar, Kabuto, Kabutops, Aerodactyl
    345, 346, 347, 348,        # Gen 3: Lileep, Cradily, Anorith, Armaldo
    408, 409, 410, 411,        # Gen 4: Cranidos, Rampardos, Shieldon, Bastiodon
    564, 565, 566, 567,        # Gen 5: Tirtouga, Carracosta, Archen, Archeops
    696, 697, 698, 699,        # Gen 6: Tyrunt, Tyrantrum, Amaura, Aurorus
    880, 881, 882, 883         # Gen 8: Dracozolt, Arctozolt, Dracovish, Arctovish
}

# Pokémon bebés canónicos introducidos a partir de 2ª Generación
BABY_NATIONAL_NUMBERS = {
    172, 173, 174, 175, 236, 238, 239, 240,  # Gen 2: Pichu, Cleffa, Igglybuff, Togepi, Tyrogue, Smoochum, Elekid, Magby
    298, 360,                                # Gen 3: Azurill, Wynaut
    406, 433, 438, 439, 440, 446, 447, 458,  # Gen 4: Budew, Chingling, Bonsly, Mime Jr., Happiny, Munchlax, Riolu, Mantyke
    848                                       # Gen 8: Toxel
}

# Pokémon legendarios y singulares canónicos (Gen 1 a 5)
LEGENDARY_NATIONAL_NUMBERS = {
    # Gen 1: Articuno, Zapdos, Moltres, Mewtwo, Mew
    144, 145, 146, 150, 151,
    # Gen 2: Raikou, Entei, Suicune, Lugia, Ho-Oh, Celebi
    243, 244, 245, 249, 250, 251,
    # Gen 3: Regirock, Regice, Registeel, Latias, Latios, Kyogre, Groudon, Rayquaza, Jirachi, Deoxys
    377, 378, 379, 380, 381, 382, 383, 384, 385, 386,
    # Gen 4: Uxie, Mesprit, Azelf, Dialga, Palkia, Heatran, Regigigas, Giratina, Cresselia, Phione, Manaphy, Darkrai, Shaymin, Arceus
    480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493,
    # Gen 5: Victini, Cobalion, Terrakion, Virizion, Tornadus, Thundurus, Reshiram, Zekrom, Landorus, Kyurem, Keldeo, Meloetta, Genesect
    494, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649,
    # Gen 6: Xerneas, Yveltal, Zygarde, Diancie, Hoopa, Volcanion
    716, 717, 718, 719, 720, 721,
}

GAME_GENERATION_MAP: Dict[str, int] = {
    # Gen 1
    "red": 1, "blue": 1, "yellow": 1,
    # Gen 2
    "gold": 2, "silver": 2, "crystal": 2,
    # Gen 3
    "ruby": 3, "sapphire": 3, "emerald": 3, "firered": 3, "leafgreen": 3,
    # Gen 4
    "diamond": 4, "pearl": 4, "platinum": 4, "heartgold": 4, "soulsilver": 4,
    # Gen 5
    "black": 5, "white": 5, "black-2": 5, "white-2": 5,
    # Gen 6
    "x": 6, "y": 6, "omega-ruby": 6, "alpha-sapphire": 6,
    # Gen 7
    "sun": 7, "moon": 7, "ultra-sun": 7, "ultra-moon": 7, "lets-go-pikachu": 7, "lets-go-eevee": 7,
    # Gen 8
    "sword": 8, "shield": 8, "brilliant-diamond": 8, "shining-pearl": 8, "legends-arceus": 8,
    # Gen 9
    "scarlet": 9, "violet": 9, "legends-za": 9,
}


def get_game_generation(game_slug: str) -> int:
    """Retorna la generación canónica a partir del slug de la edición."""
    if not game_slug:
        return 1
    clean_slug = game_slug.removesuffix("_national")
    if clean_slug in GAME_GENERATION_MAP:
        return GAME_GENERATION_MAP[clean_slug]
    try:
        from .models import Game
        g = Game.objects.filter(slug=clean_slug).first()
        if g and g.generation:
            GAME_GENERATION_MAP[clean_slug] = g.generation
            return g.generation
    except Exception:
        pass
    return 1


_GAME_EVO_SETS: Dict[str, Dict[str, set]] = {}


def get_game_evo_sets(game_slug: str) -> Dict[str, set]:
    """Extrae dinámicamente los Pokémon involucrados en intercambio, piedra y amistad para una edición."""
    clean_slug = (game_slug or "").removesuffix("_national")
    if clean_slug in _GAME_EVO_SETS:
        return _GAME_EVO_SETS[clean_slug]

    files_to_check = []
    base_file = CATALOGS_DIR / f"{clean_slug}.json"
    if base_file.exists():
        files_to_check.append(base_file)
    nat_file = CATALOGS_DIR / f"{clean_slug}_national.json"
    if nat_file.exists():
        files_to_check.append(nat_file)

    if not files_to_check:
        return {"trade": set(), "stone": set(), "friendship": set()}

    trades = set()
    stones = set()
    friendships = set()

    for catalog_file in files_to_check:
        try:
            with open(catalog_file, "r", encoding="utf-8") as f:
                raw_entries = json.load(f)

            for p in raw_entries:
                p_name = p.get("pokemon", {}).get("name", "").lower().strip()
                obt = p.get("obtaining_info") or {}
                evo = obt.get("evolution_info") or {}
                evo_from = (evo.get("from") or "").lower().strip()
                cond = (evo.get("condition") or "").lower()
                text = (evo.get("text") or "").lower()
                trigger = evo.get("trigger")
                stone_data = p.get("evolution_stone")

                # Trade evolution
                if trigger == "trade" or "intercambio" in cond or "intercambio" in text:
                    if p_name:
                        trades.add(p_name)
                    if evo_from:
                        trades.add(evo_from)

                # Stone evolution
                slug = stone_data.get("slug") if stone_data else ""
                if (slug and slug.endswith("-stone")) or "piedra" in cond or "piedra" in text:
                    if p_name:
                        stones.add(p_name)
                    if evo_from:
                        stones.add(evo_from)

                # Friendship evolution
                if any(w in cond or w in text for w in ["felicidad", "amistad", "happiness"]):
                    if p_name:
                        friendships.add(p_name)
                    if evo_from:
                        friendships.add(evo_from)
        except Exception as e:
            print(f"Error computing evo sets for {catalog_file}: {e}")

    # Roselia y Chimecho no tenían preevoluciones por amistad en Gen 3 (Budew y Chingling se introdujeron en Gen 4)
    if get_game_generation(clean_slug) == 3:
        friendships.discard("roselia")
        friendships.discard("chimecho")

    _GAME_EVO_SETS[clean_slug] = {
        "trade": trades,
        "stone": stones,
        "friendship": friendships
    }
    return _GAME_EVO_SETS[clean_slug]


def get_existing_icons():
    global _EXISTING_ICONS_SET
    if _EXISTING_ICONS_SET is None:
        icons_dir = Path(settings.MEDIA_ROOT) / "pokemon" / "icons"
        _EXISTING_ICONS_SET = set()
        if icons_dir.exists():
            for p in icons_dir.glob("*/*.png"):
                _EXISTING_ICONS_SET.add((p.parent.name, p.name))
    return _EXISTING_ICONS_SET


def get_existing_cries():
    global _EXISTING_CRIES_SET
    if _EXISTING_CRIES_SET is None:
        cries_dir = Path(settings.MEDIA_ROOT) / "pokemon" / "cries"
        _EXISTING_CRIES_SET = set()
        if cries_dir.exists():
            for p in cries_dir.glob("*/*.*"):
                _EXISTING_CRIES_SET.add((p.parent.name, p.name))
    return _EXISTING_CRIES_SET


class CatalogPokemon:
    """Representación ligera de un Pokémon para una entrada de catálogo."""

    def __init__(self, data: Dict[str, Any]):
        self.national_number = data.get("national_number", 0)
        self.name = data.get("name", "")
        self.display_name = data.get("display_name", "")
        self.category = data.get("category", "Pokémon")
        self.height = data.get("height", 0)
        self.weight = data.get("weight", 0)
        raw_sprite_url = data.get("sprite_url", "")
        # En modo moderno, usar preferentemente los renders oficiales de Pokémon HOME
        if self.national_number:
            home_suffix = "-f" if self.national_number == 201 else ("-active" if self.national_number == 716 else "")
            self.sprite_url = f"/media/pokemon/home/{self.national_number}{home_suffix}.png"
        else:
            self.sprite_url = raw_sprite_url
        self._sprite_shiny_url = data.get("sprite_shiny_url", "")
        self._artwork_shiny_url = data.get("artwork_shiny_url", "")
        self.primary_type = data.get("primary_type", "")
        self.secondary_type = data.get("secondary_type")

    @property
    def sprite_shiny_url(self) -> str:
        if self._sprite_shiny_url:
            return self._sprite_shiny_url
        if self.national_number == 201:
            return "/media/pokemon/home/shiny/201-f.png"
        if self.national_number == 716:
            return "/media/pokemon/home/shiny/716-active.png"
        return f"/media/pokemon/home/shiny/{self.national_number}.png"

    @property
    def artwork_shiny_url(self) -> str:
        if self._artwork_shiny_url:
            return self._artwork_shiny_url
        if self.national_number:
            home_suffix = "-f" if self.national_number == 201 else ("-active" if self.national_number == 716 else "")
            return f"/media/pokemon/home/shiny/{self.national_number}{home_suffix}.png"
        return ""

    @property
    def cry_legacy_url(self) -> str:
        return f"/media/pokemon/cries/legacy/{self.national_number}.ogg"

    def get_cry_url(self, kind: str = "legacy", variation_id: int = None) -> str:
        target_id = variation_id or self.national_number
        folder = "latest" if kind == "latest" else "legacy"
        return f"/media/pokemon/cries/{folder}/{target_id}.ogg"

    @property
    def primary_type_es(self) -> str:
        from tracker.models import TYPE_NAMES_ES
        return TYPE_NAMES_ES.get(self.primary_type.lower(), self.primary_type.capitalize()) if self.primary_type else ""

    @property
    def secondary_type_es(self) -> Optional[str]:
        if self.secondary_type:
            from tracker.models import TYPE_NAMES_ES
            return TYPE_NAMES_ES.get(self.secondary_type.lower(), self.secondary_type.capitalize())
        return None

    def get_pc_icon_url(self, generation: int = 1) -> str:
        gen_candidates = [f"gen{generation}"] if generation else []
        gen_candidates += ["gen3", "gen4", "gen5", "gen6", "gen7", "gen8"]

        filename = f"{self.national_number}.png"
        existing = get_existing_icons()
        for g in gen_candidates:
            if (g, filename) in existing:
                return f"{settings.MEDIA_URL}pokemon/icons/{g}/{filename}"

        return f"https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/versions/generation-viii/icons/{self.national_number}.png"

    def get_classic_icon_url(self, generation: int = 1) -> str:
        folder = "classic_gen1" if generation == 1 else "classic_gen2"
        target = Path(settings.MEDIA_ROOT) / "pokemon" / "icons" / folder / "by_pokemon" / f"{self.national_number}.png"
        if target.exists():
            return f"{settings.MEDIA_URL}pokemon/icons/{folder}/by_pokemon/{self.national_number}.png"
        return self.get_pc_icon_url(generation=generation)

    @property
    def pc_icon_url(self):
        return self.get_pc_icon_url(generation=1)

    def __str__(self):
        return self.display_name


def _clean_daycare_route_text(text: str) -> str:
    """
    Normaliza referencias de ruta asociadas a la guardería en textos explicativos,
    para que al buscar una ruta por nombre (ej. 'Ruta 117' o 'Ruta 34')
    solo coincidan los Pokémon con encuentros genuinamente salvajes en esa zona.
    """
    if not text:
        return ""
    # Ej: 'Ruta 117 (Guardería Pokémon)' -> 'Guardería Pokémon'
    res = re.sub(r'(?:Ruta\s+\d+|Isla\s+Cuatro|Isla\s+Quarta|Pueblo\s+Sosiego)\s*\(\s*Guarder[íi]a[^)]*\)', 'Guardería Pokémon', text, flags=re.IGNORECASE)
    # Ej: 'Guardería Pokémon (Ruta 117)' -> 'Guardería Pokémon'
    res = re.sub(r'Guarder[íi]a(?:\s+Pok[ée]mon)?\s*\((?:Ruta\s+\d+|Isla\s+Cuatro|Isla\s+Quarta|Pueblo\s+Sosiego)\)', 'Guardería Pokémon', res, flags=re.IGNORECASE)
    # Ej: 'Guardería de la Ruta 34' o 'Guardería en Ruta 117' -> 'Guardería Pokémon'
    res = re.sub(r'Guarder[íi]a(?:\s+Pok[ée]mon)?\s+(?:de|en)\s+(?:la\s+)?(?:Ruta\s+\d+|Isla\s+Cuatro|Isla\s+Quarta|Pueblo\s+Sosiego)', 'Guardería Pokémon', res, flags=re.IGNORECASE)
    # Ej: 'en la Ruta 34 (Guardería Pokémon)' -> 'en la Guardería Pokémon'
    res = re.sub(r'(?:en|de)\s+(?:la\s+)?(?:Ruta\s+\d+|Isla\s+Cuatro|Isla\s+Quarta|Pueblo\s+Sosiego)\s*\(\s*Guarder[íi]a[^)]*\)', 'en la Guardería Pokémon', res, flags=re.IGNORECASE)
    return res


def _clean_wikitext_flavor(text: str) -> str:
    if not text:
        return ""
    if "{{" in text or "[[" in text or "<" in text:
        text = re.sub(r'\{\{(?:NombreHaEs|n)\|([^|]+)(?:\|([^}]+))?\}*', lambda m: m.group(2) or m.group(1), text)
        text = re.sub(r'\{\{[^}]+\}\}', '', text)
        text = re.sub(r'\[\[(?:[^|\]]*\|)?([^\]]+)\]\]', r'\1', text)
        text = re.sub(r'<ref[^>]*>.*?</ref>', '', text, flags=re.DOTALL)
        text = re.sub(r'<[^>]+>', '', text)
        return ' '.join(text.split()).strip()
    return text


_JOHTO_SAFARI_BIOME_TAGS = {
    "albufera": "safari_albufera",
    "arboleda": "safari_arboleda",
    "desierto": "safari_desierto",
    "lagos": "safari_lagos",
    "laguna": "safari_laguna",
    "montaña": "safari_montana",
    "montana": "safari_montana",
    "pantano": "safari_pantano",
    "parterre": "safari_parterre",
    "peña": "safari_pena",
    "pena": "safari_pena",
    "prado": "safari_prado",
    "páramo": "safari_paramo",
    "paramo": "safari_paramo",
    "sabana": "safari_sabana",
}


class CatalogEntry:
    """
    Adaptador inmutable de entrada de Pokédex.
    Expone la misma interfaz que el modelo PokedexEntry para plantillas y vistas.
    """

    def __init__(self, data: Dict[str, Any], game_slug: str = ""):
        self.id = data.get("id")
        self.entry_number = data.get("entry_number", 0)
        self.regional_number = self.entry_number
        self.display_number = data.get("display_number") or f"{self.entry_number:03d}"
        self.game_slug = game_slug or data.get("game_slug", "")
        self.is_hatchable = data.get("is_hatchable")
        if self.is_hatchable is None:
            obt_raw = data.get("obtaining_info") or {}
            self.is_hatchable = any("guarder" in loc.get("area", "").lower() for loc in obt_raw.get("locations", []))
        self.pokemon = CatalogPokemon(data.get("pokemon", {}))

        self.primary_type = data.get("primary_type")
        self.primary_type_display = data.get("primary_type_display") or self.pokemon.primary_type
        self.primary_type_es = data.get("primary_type_es", "")

        self.secondary_type = data.get("secondary_type")
        self.secondary_type_display = data.get("secondary_type_display")
        self.secondary_type_es = data.get("secondary_type_es")

        self.game_sprite_url = data.get("game_sprite_url") or self.pokemon.sprite_url
        self.game_sprite_shiny_url = data.get("game_sprite_shiny_url") or self.pokemon.sprite_shiny_url
        if self.pokemon and self.pokemon.national_number:
            home_suffix = "-f" if self.pokemon.national_number == 201 else ("-active" if self.pokemon.national_number == 716 else "")
            self.modern_sprite_shiny_url = f"/media/pokemon/home/shiny/{self.pokemon.national_number}{home_suffix}.png"
        else:
            self.modern_sprite_shiny_url = data.get("modern_sprite_shiny_url") or ""

        self.modal_retro_sprite_url = data.get("modal_retro_sprite_url") or self.game_sprite_url
        self.modal_retro_sprite_shiny_url = data.get("modal_retro_sprite_shiny_url") or self.game_sprite_shiny_url

        nat_id = getattr(self.pokemon, "national_number", 0)
        self.game_sprite_back_url = data.get("game_sprite_back_url") or (
            f"/media/pokemon/sprites/{self.game_slug}/back/{nat_id}.png" if nat_id else ""
        )
        self.game_sprite_shiny_back_url = data.get("game_sprite_shiny_back_url") or (
            f"/media/pokemon/sprites/{self.game_slug}_shiny/back/{nat_id}.png" if nat_id and self.game_slug not in ["red", "blue", "yellow"] else ""
        )
        self.modal_retro_sprite_back_url = data.get("modal_retro_sprite_back_url") or self.game_sprite_back_url
        self.modal_retro_sprite_shiny_back_url = data.get("modal_retro_sprite_shiny_back_url") or self.game_sprite_shiny_back_url

        self._pc_icon_url = data.get("pc_icon_url", "")
        self._cry_url = data.get("cry_url", "")
        self.flavor_text = _clean_wikitext_flavor(data.get("flavor_text", ""))
        self.obtaining_info = data.get("obtaining_info") or {}
        self.notes = data.get("notes") or self.obtaining_info.get("notes") or []
        self._evolution_stone = data.get("evolution_stone")
        self.game_data = data.get("game_data") or {}

        # Estado mutable específico del usuario anotado en memoria en tiempo de petición
        self.is_caught = False
        self.is_shiny_caught = False

        self._cached_modal_json = data.get("modal_data_json")

    @property
    def cry_url(self) -> str:
        if self._cry_url:
            if "/media/pokemon/cries/" in self._cry_url and not any(sub in self._cry_url for sub in ["/legacy/", "/latest/", "/yellow/"]):
                return self._cry_url.replace("/media/pokemon/cries/", "/media/pokemon/cries/legacy/")
            return self._cry_url
        if self.pokemon:
            return getattr(self.pokemon, "cry_legacy_url", "")
        return ""

    @property
    def pc_icon_url(self) -> str:
        if self._pc_icon_url:
            return self._pc_icon_url
        gen = get_game_generation(self.game_slug)
        return self.pokemon.get_pc_icon_url(generation=gen)

    @property
    def evolution_stone(self):
        if self._evolution_stone is not None:
            if isinstance(self._evolution_stone, dict):
                st = dict(self._evolution_stone)
                slug = st.get("slug")
                if slug:
                    from .utils import resolve_evolution_stone
                    live = resolve_evolution_stone(item_slug=slug, game_slug=self.game_slug)
                    if live:
                        st.update(live)
                if not st.get("icon_url") and st.get("sprite_url"):
                    st["icon_url"] = st["sprite_url"]
                if not st.get("sprite_url") and st.get("icon_url"):
                    st["sprite_url"] = st["icon_url"]
                if not st.get("name") and st.get("name_es"):
                    st["name"] = st["name_es"]
                if not st.get("name_es") and st.get("name"):
                    st["name_es"] = st["name"]
                return st
            return self._evolution_stone
        obt = self.obtaining_info or {}
        evo = obt.get("evolution_info") or {}
        nat_num = getattr(self.pokemon, "national_number", 0)
        from .utils import FOSSIL_POKEMON_MAP, resolve_evolution_stone

        if not evo and nat_num in FOSSIL_POKEMON_MAP:
            fossil_res = resolve_evolution_stone(
                item_slug=FOSSIL_POKEMON_MAP[nat_num],
                game_slug=self.game_slug,
            )
            if fossil_res and fossil_res.get("locations"):
                return fossil_res
            return None

        item_slug = evo.get("item_slug") or obt.get("item_slug")
        text_hint = evo.get("condition") or evo.get("text") or obt.get("summary") or ""
        res = resolve_evolution_stone(item_slug=item_slug, text_hint=text_hint, game_slug=self.game_slug)
        if res and res.get("category") == "fossil" and not res.get("locations"):
            return None
        return res

    @staticmethod
    def _is_daycare_location(area: str, method: str, nat_num: int) -> bool:
        """Determina si una ubicación corresponde a crianza en guardería (excluyendo a Manaphy)."""
        area_l = area.lower()
        method_l = method.lower()
        return ("guarder" in area_l or "guarder" in method_l or "crianza" in method_l) and (nat_num != 490)

    def _is_event_or_mythical_obtaining(self, obt: dict, nat_num: int, full_obt_text: str) -> bool:
        """Determina si la obtención corresponde a evento, distribución externa o mítico/legendario."""
        return (
            obt.get("type") in ["event", "mythical"]
            or nat_num in LEGENDARY_NATIONAL_NUMBERS
            or "regalo misterioso" in full_obt_text
            or "mystery gift" in full_obt_text
            or "distribución" in full_obt_text
            or "distribucion" in full_obt_text
            or "ranger net" in full_obt_text
        )

    def _extract_location_tags(
        self,
        area: str,
        method: str,
        *,
        gen: int,
        obt_type: str,
        is_transfer: bool,
        is_event_or_mythical: bool,
        nat_num: int,
        clean_slug: str,
        is_daycare: bool,
    ) -> set:
        """Extrae las etiquetas de encuentro asociadas estrictamente a una ubicación (área + método)."""
        tags = set()
        area_lower = (area or "").lower()
        method_lower = (method or "").lower()
        loc_entry_text = f"{method_lower} {area_lower}"

        # Regalo / NPC ligado a esta ubicación
        if not is_event_or_mythical and not is_transfer:
            if "regalo" in loc_entry_text or (obt_type == "gift" and not is_daycare):
                tags.add("gift")

        # Zona Safari y Biomas de Johto (HG/SS) — excluyendo Safari Amistad de Kalos
        if not is_transfer and clean_slug not in ("x", "y"):
            has_safari_area = "zona safari" in area_lower or ("safari" in area_lower and "acceso al safari" not in area_lower)
            if has_safari_area:
                m = re.search(r"Zona Safari \((.*?)\)", area, re.IGNORECASE)
                if m:
                    biome_name = m.group(1).strip().lower()
                    if biome_name in _JOHTO_SAFARI_BIOME_TAGS:
                        tags.add(_JOHTO_SAFARI_BIOME_TAGS[biome_name])
            if has_safari_area or ("safari" in loc_entry_text and "acceso al safari" not in loc_entry_text):
                tags.add("safari")

        # Gran Pantano, Árboles de Miel, Poké Radar, Inserción Dual y Manadas
        if ("gran pantano" in loc_entry_text or "great-marsh" in loc_entry_text) and not is_transfer:
            tags.add("great_marsh")
        if ("miel" in loc_entry_text or "honey" in loc_entry_text) and not is_transfer:
            tags.add("honey_tree")
        if (gen == 4 or clean_slug in ("x", "y")) and "radar" in loc_entry_text and not is_transfer:
            tags.add("radar")
        if ("inserción dual" in loc_entry_text or "insercion dual" in loc_entry_text or "dual-slot" in loc_entry_text or "gba:" in loc_entry_text) and not is_transfer:
            tags.add("dual_slot")
        if ("manada" in loc_entry_text or "swarm" in loc_entry_text) and not is_transfer:
            tags.add("swarm")

        # Mecánicas de 6.ª Generación (Kalos: Hordas y Safari Amistad)
        if gen >= 6 and not is_transfer:
            if "horda" in method_lower:
                tags.add("horde")
            if clean_slug in ("x", "y") and ("safari amistad" in area_lower or "safari amistad" in method_lower):
                tags.add("friend_safari")

        # Surf (solo si este método real usa Surf)
        if "surf" in method_lower and not is_transfer and obt_type not in ("trade", "fossil"):
            tags.add("surf")

        # Golpe Cabeza (2ª Gen y HG/SS)
        if (gen == 2 or self.game_slug in ["heartgold", "soulsilver"]) and "golpe cabeza" in loc_entry_text:
            tags.add("headbutt")

        # Concurso de Captura de Bichos
        if ("concurso" in loc_entry_text or (obt_type == "contest" and not is_daycare)) and not is_transfer:
            tags.add("bug_contest")

        # Golpe Roca
        if ("golpe roca" in loc_entry_text or "rock smash" in loc_entry_text or "rock-smash" in loc_entry_text) and not is_transfer:
            tags.add("rock_smash")

        # Pokéwalker
        if "pokéwalker" in loc_entry_text or "pokewalker" in loc_entry_text:
            tags.add("pokewalker")

        # Sintonías Radio Pokégear (Hoenn y Sinnoh)
        is_wild_inaccessible = is_transfer or obt_type == "trade"
        if ("sintonía de hoenn" in loc_entry_text or ("hoenn" in loc_entry_text and "radio" in loc_entry_text)) and not is_wild_inaccessible:
            tags.add("hoenn_sound")
        if ("sintonía de sinnoh" in loc_entry_text or ("sinnoh" in loc_entry_text and "radio" in loc_entry_text)) and not is_wild_inaccessible:
            tags.add("sinnoh_sound")

        # Franjas horarias (Mañana, Día, Noche) excluyendo piedras evolutivas
        if not is_transfer:
            method_for_time = re.sub(r"\bpiedra\s+(?:d[ií]a|noche)\b", "", method_lower)
            if re.search(r"\b(mañana|morning)\b", method_for_time):
                tags.add("time_morning")
            if re.search(r"\b(d[ií]a|day)\b", method_for_time):
                tags.add("time_day")
            if re.search(r"\b(noche|night)\b", method_for_time):
                tags.add("time_night")

        # Estaciones y encuentros especiales (5.ª Generación - Teselia)
        if gen == 5 and not is_transfer:
            if nat_num in (585, 586) and not is_daycare:
                for s in ("spring", "summer", "autumn", "winter"):
                    tags.add(f"season_{s}")
            if re.search(r"\bprimavera\b", method_lower):
                tags.add("season_spring")
            if re.search(r"\bverano\b", method_lower):
                tags.add("season_summer")
            if re.search(r"\boto[ñn]o\b", method_lower):
                tags.add("season_autumn")
            if re.search(r"\binvierno\b", method_lower):
                tags.add("season_winter")

            if "hierba movediza" in method_lower:
                tags.add("spot_grass")
            if "hierba oscura" in method_lower:
                tags.add("dark_grass")
            if "nube de polvo" in method_lower:
                tags.add("spot_dust")
            if "sombra en el puente" in method_lower:
                tags.add("spot_bridge")
            if "surf en sombra del agua" in method_lower:
                tags.add("spot_surf")
            if "supercaña en sombra del agua" in method_lower or "supercana en sombra del agua" in method_lower:
                tags.add("spot_fishing")
            if "claro oculto" in method_lower or "claros ocultos" in method_lower:
                tags.add("hidden_grotto")
            if clean_slug == "white" and "bosque blanco" in loc_entry_text:
                tags.add("white_forest")

        # RAdar Pokémon (Nintendo 3DS - Negro 2 / Blanco 2)
        if clean_slug in ("black-2", "white-2") and ("rádar pokémon" in loc_entry_text or "radar pokémon" in loc_entry_text):
            tags.add("dream_radar")

        # Cañas de pescar
        if not is_transfer and obt_type != "trade":
            has_old = bool(re.search(r"\b(caña\s*vieja|cañavieja|old\s*rod)\b", method_lower))
            has_good = bool(re.search(r"\b(caña\s*buena|cañabuena|good\s*rod)\b", method_lower))
            has_super = bool(re.search(r"\b(s[uú]per\s*caña|supercaña|súpercaña|super\s*rod)\b", method_lower))
            if has_old:
                tags.add("rod_old")
            if has_good:
                tags.add("rod_good")
            if has_super:
                tags.add("rod_super")
            if has_old or has_good or has_super or (obt_type == "fishing" and not is_daycare) or "pesca con caña" in method_lower:
                tags.add("rod_any")

        return tags

    def _build_location_tags_map(self) -> Dict[str, set]:
        """Agrupa las etiquetas de encuentro por área normalizada de obtención."""
        obt = self.obtaining_info or {}
        locations = obt.get("locations", [])
        if not locations:
            return {}

        nat_num = getattr(self.pokemon, "national_number", 0)
        gen = get_game_generation(self.game_slug)
        obt_type = obt.get("type") or ""
        is_transfer = (obt_type == "transfer")
        clean_slug = (self.game_slug or "").removesuffix("_national")
        methods_lower = " ".join((loc.get("method") or "").lower() for loc in locations)
        areas_lower = " ".join((loc.get("area") or "").lower() for loc in locations)
        summary_lower = (obt.get("summary") or "").lower()
        full_obt_text = f"{methods_lower} {areas_lower} {summary_lower}"
        is_event_or_mythical = self._is_event_or_mythical_obtaining(obt, nat_num, full_obt_text)

        loc_tags_map: Dict[str, set] = {}
        for loc in locations:
            area = loc.get("area", "")
            method = loc.get("method", "")
            if not area:
                continue
            is_daycare = self._is_daycare_location(area, method, nat_num)
            resolved_area = "Guardería Pokémon" if is_daycare else area
            entry_tags = self._extract_location_tags(
                area,
                method,
                gen=gen,
                obt_type=obt_type,
                is_transfer=is_transfer,
                is_event_or_mythical=is_event_or_mythical,
                nat_num=nat_num,
                clean_slug=clean_slug,
                is_daycare=is_daycare,
            )
            bucket = loc_tags_map.setdefault(resolved_area, set())
            bucket.update(entry_tags)
        return loc_tags_map

    @property
    def filter_locations(self) -> str:
        """
        Cadena concatenada de áreas reales de obtención para búsqueda por zona/ruta.
        Excluye el texto narrativo de `summary` para evitar falsos positivos (p. ej.
        crías cuya descripción menciona rutas de la evolución o exclusivos de otra versión),
        y normaliza las guarderías a 'Guardería Pokémon'.
        """
        obt = self.obtaining_info or {}
        nat_num = getattr(self.pokemon, "national_number", 0)
        clean_areas = []
        seen_areas = set()
        for loc in obt.get("locations", []):
            area = loc.get("area", "")
            method = loc.get("method", "")
            if not area:
                continue
            is_daycare = self._is_daycare_location(area, method, nat_num)
            resolved_area = "Guardería Pokémon" if is_daycare else area
            if resolved_area not in seen_areas:
                seen_areas.add(resolved_area)
                clean_areas.append(resolved_area)

        return " | ".join(clean_areas)

    @property
    def filter_location_tags_json(self) -> str:
        """Mapa JSON compacto `{área: "tag1 tag2"}` para cruzar búsqueda de ruta con filtros de encuentro."""
        loc_map = self._build_location_tags_map()
        compact = {area: " ".join(sorted(tags)) for area, tags in loc_map.items() if tags}
        return json.dumps(compact, ensure_ascii=False, separators=(",", ":")) if compact else ""

    @property
    def filter_tags(self) -> str:
        """Conjunto de etiquetas para filtros avanzados (cañas, surf, golpe cabeza, inicial, legendario, regalo)."""
        tags = set()
        obt = self.obtaining_info or {}
        nat_num = getattr(self.pokemon, "national_number", 0)
        gen = get_game_generation(self.game_slug)

        # Etiquetas derivadas de cada ubicación real
        for loc_tags in self._build_location_tags_map().values():
            tags.update(loc_tags)

        # Iniciales y evoluciones (Pikachu y Raichu no cuentan como iniciales)
        if nat_num not in [25, 26] and (obt.get("type") == "starter" or nat_num in STARTER_NATIONAL_NUMBERS):
            tags.add("starter")

        # Legendarios y míticos
        if obt.get("type") in ["legendary", "mythical"] or nat_num in LEGENDARY_NATIONAL_NUMBERS:
            tags.add("legendary")

        methods_lower = " ".join([loc.get("method", "").lower() for loc in obt.get("locations", [])])
        areas_lower = " ".join([loc.get("area", "").lower() for loc in obt.get("locations", [])])
        summary_lower = (obt.get("summary") or "").lower()
        full_obt_text = f"{methods_lower} {areas_lower} {summary_lower}"
        is_transfer = (obt.get("type") == "transfer")
        is_event_or_mythical = self._is_event_or_mythical_obtaining(obt, nat_num, full_obt_text)

        # Respaldos globales por summary/type para entradas sin método explícito en locations
        if not is_event_or_mythical and not is_transfer:
            if obt.get("type") == "gift" or ("regalo" in full_obt_text and "huevo" in full_obt_text):
                tags.add("gift")

        if (gen == 2 or self.game_slug in ["heartgold", "soulsilver"]) and "golpe cabeza" in full_obt_text:
            tags.add("headbutt")

        if ("concurso" in full_obt_text or obt.get("type") == "contest") and not is_transfer:
            tags.add("bug_contest")

        fossil_stone_text = " ".join(
            f"{l.get('area', '')} {l.get('detail', '')}".lower()
            for l in (self.evolution_stone or {}).get("locations", [])
        ) if obt.get("type") == "fossil" else ""
        if "golpe roca" in fossil_stone_text and not is_transfer:
            tags.add("rock_smash")

        if "pokéwalker" in full_obt_text or "pokewalker" in full_obt_text:
            tags.add("pokewalker")

        is_wild_inaccessible = is_transfer or obt.get("type") == "trade"
        if ("sintonía de hoenn" in full_obt_text or ("hoenn" in full_obt_text and "radio" in full_obt_text)) and not is_wild_inaccessible:
            tags.add("hoenn_sound")
        if ("sintonía de sinnoh" in full_obt_text or ("sinnoh" in full_obt_text and "radio" in full_obt_text)) and not is_wild_inaccessible:
            tags.add("sinnoh_sound")

        if gen == 5 and not is_transfer:
            valid_seasons = {"spring", "summer", "autumn", "winter"}
            for s in (obt.get("seasons") or []):
                if s in valid_seasons:
                    tags.add(f"season_{s}")
            if nat_num in (585, 586):
                for s in valid_seasons:
                    tags.add(f"season_{s}")

        if not is_transfer and obt.get("type") == "fishing":
            tags.add("rod_any")

        # Fósiles y sus evoluciones
        if (
            obt.get("type") == "fossil"
            or nat_num in FOSSIL_NATIONAL_NUMBERS
            or "fósil" in full_obt_text
            or "fosil" in full_obt_text
            or "ámbar" in full_obt_text
        ):
            tags.add("fossil")

        # Bebés (Solo en 2ª Gen en adelante)
        if gen >= 2 and nat_num in BABY_NATIONAL_NUMBERS:
            tags.add("baby")

        # Evoluciones dinámicas por juego (Intercambio, Piedra, Amistad)
        evo_sets = get_game_evo_sets(self.game_slug)
        p_name = self.pokemon.name.lower().strip() if self.pokemon else ""

        if p_name in evo_sets.get("trade", set()):
            tags.add("trade")

        if p_name in evo_sets.get("stone", set()):
            tags.add("stone")

        if gen >= 2 and p_name in evo_sets.get("friendship", set()):
            if not (gen == 3 and p_name in ["roselia", "chimecho"]):
                tags.add("friendship")

        return " ".join(sorted(tags))


    @property
    def home_vertical_offset(self) -> str:
        """Desplazamiento vertical CSS porcentual para centrar el render de Pokémon HOME en Modo Moderno."""
        return get_home_vertical_offset_for_url(getattr(self.pokemon, "sprite_url", ""))

    @property
    def x_sprite_scale(self) -> str:
        """Factor de escala óptica CSS para sprites estáticos de 3DS en Pokémon X."""
        if self.game_slug != "x":
            return ""
        return get_x_sprite_scale_for_url(self.game_sprite_url)

    @property
    def forms(self) -> List[dict]:
        """Retorna las formas alternativas disponibles para este Pokémon en este juego (ej: Castform, Unown)."""
        nat_num = getattr(self.pokemon, "national_number", 0)
        from .pokemon_forms import get_pokemon_forms
        return get_pokemon_forms(nat_num, self.game_slug)

    @property
    def season_sprites_json(self) -> str:
        """Mapa JSON de sprites por estación (primavera, verano, otoño, invierno) para Deerling y Sawsbuck."""
        nat_num = getattr(self.pokemon, "national_number", 0)
        if get_game_generation(self.game_slug) < 5 or nat_num not in (585, 586):
            return ""
        season_map = {}
        for idx, form in enumerate(self.forms):
            fk = form.get("form_key")
            if fk in ("spring", "summer", "autumn", "winter"):
                modern_url = form.get("sprite_modern", "")
                season_map[fk] = {
                    "index": idx,
                    "retro": form.get("sprite_retro", ""),
                    "modern": modern_url,
                    "retro_shiny": form.get("sprite_retro_shiny", ""),
                    "modern_shiny": form.get("sprite_modern_shiny", ""),
                    "home_y": get_home_vertical_offset_for_url(modern_url),
                }
        return json.dumps(season_map, ensure_ascii=False) if season_map else ""

    @property
    def modal_data_json(self) -> str:
        gen = get_game_generation(self.game_slug)
        nat_num = getattr(self.pokemon, "national_number", 0)
        gender_info = None
        if gen >= 4:
            from .gender_differences import get_pokemon_gender_info
            raw_gender = get_pokemon_gender_info(nat_num, self.game_slug)
            if isinstance(raw_gender, dict):
                gender_info = dict(raw_gender)
                f_sprites = gender_info.get("female_sprites")
                if isinstance(f_sprites, dict):
                    f_copy = dict(f_sprites)
                    f_copy["home_y"] = get_home_vertical_offset_for_url(f_copy.get("modern", ""))
                    f_copy["home_y_back"] = get_home_vertical_offset_for_url(f_copy.get("modern_back", ""))
                    gender_info["female_sprites"] = f_copy

        enriched_forms = []
        for form in (self.forms or []):
            if isinstance(form, dict):
                f_copy = dict(form)
                f_copy["home_y"] = get_home_vertical_offset_for_url(f_copy.get("sprite_modern", ""))
                f_copy["home_y_back"] = get_home_vertical_offset_for_url(f_copy.get("sprite_modern_back", ""))
                enriched_forms.append(f_copy)
            else:
                enriched_forms.append(form)

        sprite_modern_back = f"/media/pokemon/home/back/{nat_num}.png" if nat_num in {255, 399, 418, 419} else ""

        raw_json = json.dumps({
            "id": self.id,
            "number": self.display_number,
            "name": self.pokemon.display_name,
            "category": self.pokemon.category or "Pokémon",
            "primary_type": (self.primary_type or self.primary_type_display or "").lower(),
            "primary_type_es": self.primary_type_es,
            "secondary_type": (self.secondary_type or self.secondary_type_display or "").lower(),
            "secondary_type_es": self.secondary_type_es or "",
            "sprite_retro": self.modal_retro_sprite_url,
            "sprite_modern": self.pokemon.sprite_url,
            "sprite_retro_shiny": self.modal_retro_sprite_shiny_url,
            "sprite_modern_shiny": self.modern_sprite_shiny_url,
            "sprite_retro_back": self.modal_retro_sprite_back_url,
            "sprite_retro_shiny_back": self.modal_retro_sprite_shiny_back_url,
            "sprite_modern_back": sprite_modern_back,
            "sprite_modern_shiny_back": f"/media/pokemon/home/shiny/back/{nat_num}.png" if nat_num in {255, 399, 418, 419} else "",
            "home_y": self.home_vertical_offset,
            "home_y_back": get_home_vertical_offset_for_url(sprite_modern_back),
            "pc_icon_url": self.pc_icon_url,
            "height": self.pokemon.height or 0,
            "weight": self.pokemon.weight or 0,
            "flavor_text": self.flavor_text or "",
            "obtaining": self.obtaining_info or {},
            "notes": self.notes,
            "evolution_stone": self.evolution_stone,
            "is_caught": getattr(self, "is_caught", False),
            "is_shiny_caught": getattr(self, "is_shiny_caught", False),
            "cry_url": self.cry_url,
            "forms": enriched_forms,
            "gender_info": gender_info,
        }, ensure_ascii=False)
        return raw_json.replace("<", "\\u003c").replace(">", "\\u003e").replace("&", "\\u0026")

    def __str__(self):
        return f"#{self.entry_number:03d}: {self.pokemon.display_name} ({self.game_slug})"


def clear_catalog_memory_cache():
    """Limpia la caché en memoria de los catálogos compilados."""
    global _CATALOG_CACHE, _CATALOG_MTIMES, _ENTRY_BY_ID_CACHE, _ENTRY_BY_GAME_ID_CACHE, _ENTRY_BY_GAME_MODE_ID_CACHE, _POKEMON_BY_NATIONAL_CACHE, _GAME_EVO_SETS, _ENTRY_ID_TO_NATIONAL_CACHE, _NATIONAL_TO_ENTRY_IDS_CACHE
    _CATALOG_CACHE.clear()
    _CATALOG_MTIMES.clear()
    _ENTRY_BY_ID_CACHE.clear()
    _ENTRY_BY_GAME_ID_CACHE.clear()
    _ENTRY_BY_GAME_MODE_ID_CACHE.clear()
    _POKEMON_BY_NATIONAL_CACHE.clear()
    _GAME_EVO_SETS.clear()
    _ENTRY_ID_TO_NATIONAL_CACHE.clear()
    _NATIONAL_TO_ENTRY_IDS_CACHE.clear()


def get_compiled_catalog(game_slug: str, force_reload: bool = False, is_national: bool = False) -> Optional[List[CatalogEntry]]:
    """
    Retorna la lista de CatalogEntry compiladas desde el archivo JSON local.
    Carga en memoria y valida mtime del archivo para recarga automática transparente.
    Si is_national=True, devuelve las entradas ordenadas por el número nacional (#001 Bulbasaur...)
    con entry_number actualizado a dicho número nacional.
    """
    global _CATALOG_CACHE, _CATALOG_MTIMES, _ENTRY_BY_ID_CACHE, _POKEMON_BY_NATIONAL_CACHE

    cache_key = f"{game_slug}__national" if is_national else game_slug

    # En producción (DEBUG=False), reutilizar la caché en memoria directamente sin llamadas a disco stat()
    if not getattr(settings, "DEBUG", True) and not force_reload and cache_key in _CATALOG_CACHE:
        return _CATALOG_CACHE[cache_key]

    target_file = None
    if is_national:
        dedicated_nat = CATALOGS_DIR / f"{game_slug}_national.json"
        if dedicated_nat.exists():
            target_file = dedicated_nat
        else:
            target_file = CATALOGS_DIR / f"{game_slug}.json"
    else:
        target_file = CATALOGS_DIR / f"{game_slug}.json"

    file_mtime = target_file.stat().st_mtime if (target_file and target_file.exists()) else 0.0

    if not force_reload and cache_key in _CATALOG_CACHE:
        if _CATALOG_MTIMES.get(cache_key) == file_mtime:
            return _CATALOG_CACHE[cache_key]
        force_reload = True

    if is_national:
        # 1. Comprobar si existe un catálogo nacional dedicado compilado (ej: ruby_national.json)
        nat_file = CATALOGS_DIR / f"{game_slug}_national.json"
        if nat_file.exists():
            try:
                with open(nat_file, "r", encoding="utf-8") as f:
                    raw_entries = json.load(f)
                entries = [CatalogEntry(d, game_slug=game_slug) for d in raw_entries]
                _CATALOG_CACHE[cache_key] = entries
                _CATALOG_MTIMES[cache_key] = file_mtime
                for entry in entries:
                    if entry.id is not None:
                        _ENTRY_BY_ID_CACHE[entry.id] = entry
                        _ENTRY_BY_GAME_MODE_ID_CACHE[(game_slug, True, entry.id)] = entry
                        _ENTRY_BY_GAME_ID_CACHE.setdefault((game_slug, entry.id), entry)
                    if entry.pokemon and entry.pokemon.national_number:
                        _POKEMON_BY_NATIONAL_CACHE[entry.pokemon.national_number] = entry.pokemon
                return entries
            except Exception as e:
                print(f"Error cargando catálogo nacional dedicado para {game_slug}: {e}")

        # 2. Si no hay catálogo nacional dedicado, reordenar el catálogo base (Gen 1 y 2)
        base_entries = get_compiled_catalog(game_slug, force_reload=force_reload, is_national=False)
        if not base_entries:
            return None
        national_entries = []
        for entry in base_entries:
            nat_entry = copy.copy(entry)
            nat_entry.regional_number = entry.entry_number
            nat_entry.entry_number = entry.pokemon.national_number
            national_entries.append(nat_entry)
            if nat_entry.id is not None:
                _ENTRY_BY_GAME_MODE_ID_CACHE[(game_slug, True, nat_entry.id)] = nat_entry

        national_entries.sort(key=lambda e: e.entry_number)
        _CATALOG_CACHE[cache_key] = national_entries
        _CATALOG_MTIMES[cache_key] = file_mtime
        return national_entries

    catalog_file = CATALOGS_DIR / f"{game_slug}.json"
    if not catalog_file.exists():
        return None

    try:
        with open(catalog_file, "r", encoding="utf-8") as f:
            raw_entries = json.load(f)

        entries = [CatalogEntry(d, game_slug=game_slug) for d in raw_entries]
        _CATALOG_CACHE[game_slug] = entries
        _CATALOG_MTIMES[cache_key] = file_mtime
        for entry in entries:
            if entry.id is not None:
                _ENTRY_BY_ID_CACHE[entry.id] = entry
                _ENTRY_BY_GAME_MODE_ID_CACHE[(game_slug, False, entry.id)] = entry
                _ENTRY_BY_GAME_ID_CACHE[(game_slug, entry.id)] = entry
            if entry.pokemon and entry.pokemon.national_number:
                _POKEMON_BY_NATIONAL_CACHE[entry.pokemon.national_number] = entry.pokemon
        return entries
    except Exception as e:
        print(f"Error cargando catálogo compilado para {game_slug}: {e}")
        return None


def ensure_all_catalogs_loaded():
    """Precarga todos los catálogos disponibles para indexación O(1)."""
    global _CATALOG_CACHE
    all_slugs = [
        "red", "blue", "yellow", "gold", "silver", "crystal",
        "ruby", "sapphire", "emerald", "firered", "leafgreen",
        "diamond", "pearl", "platinum", "heartgold", "soulsilver",
        "black", "white", "black-2", "white-2",
        "x",
    ]
    for slug in all_slugs:
        if slug not in _CATALOG_CACHE:
            get_compiled_catalog(slug)


def get_catalog_entry_by_id(
    entry_id: int,
    game_slug: Optional[str] = None,
    is_national: Optional[bool] = None,
) -> Optional[CatalogEntry]:
    """
    Retorna una CatalogEntry por su ID único en O(1) desde memoria.
    Cuando se provee game_slug (y opcionalmente is_national), resuelve estrictamente dentro del
    catálogo de ese juego para evitar cualquier colisión de IDs entre ediciones o modos.
    """
    global _ENTRY_BY_ID_CACHE, _ENTRY_BY_GAME_ID_CACHE, _ENTRY_BY_GAME_MODE_ID_CACHE
    if game_slug:
        g_slug = str(game_slug).lower().strip()
        if is_national is not None:
            mode_key = (g_slug, bool(is_national), entry_id)
            if mode_key in _ENTRY_BY_GAME_MODE_ID_CACHE:
                return _ENTRY_BY_GAME_MODE_ID_CACHE[mode_key]
            get_compiled_catalog(g_slug, is_national=bool(is_national))
            if mode_key in _ENTRY_BY_GAME_MODE_ID_CACHE:
                return _ENTRY_BY_GAME_MODE_ID_CACHE[mode_key]

        game_key = (g_slug, entry_id)
        if game_key in _ENTRY_BY_GAME_ID_CACHE:
            return _ENTRY_BY_GAME_ID_CACHE[game_key]

        get_compiled_catalog(g_slug, is_national=False)
        if game_key in _ENTRY_BY_GAME_ID_CACHE:
            return _ENTRY_BY_GAME_ID_CACHE[game_key]
        get_compiled_catalog(g_slug, is_national=True)
        return _ENTRY_BY_GAME_ID_CACHE.get(game_key)

    if entry_id in _ENTRY_BY_ID_CACHE:
        return _ENTRY_BY_ID_CACHE[entry_id]

    ensure_all_catalogs_loaded()
    return _ENTRY_BY_ID_CACHE.get(entry_id)


def get_pokemon_by_national_number(national_num: int) -> Optional[CatalogPokemon]:
    """Retorna un CatalogPokemon por su número nacional (1..251) en O(1) desde memoria."""
    global _POKEMON_BY_NATIONAL_CACHE
    if national_num in _POKEMON_BY_NATIONAL_CACHE:
        return _POKEMON_BY_NATIONAL_CACHE[national_num]

    ensure_all_catalogs_loaded()
    return _POKEMON_BY_NATIONAL_CACHE.get(national_num)


def _build_game_species_maps(game_slug: str):
    """Construye los índices bidireccionales entry.id <-> national_number combinando Regional y Nacional."""
    clean_slug = str(game_slug or "").lower().strip().removesuffix("_national")
    if not clean_slug:
        return {}, {}

    if clean_slug in _ENTRY_ID_TO_NATIONAL_CACHE and clean_slug in _NATIONAL_TO_ENTRY_IDS_CACHE:
        return _ENTRY_ID_TO_NATIONAL_CACHE[clean_slug], _NATIONAL_TO_ENTRY_IDS_CACHE[clean_slug]

    id_to_nat: Dict[int, int] = {}
    nat_to_ids: Dict[int, set] = {}
    for is_nat in (False, True):
        catalog = get_compiled_catalog(clean_slug, is_national=is_nat) or []
        for entry in catalog:
            if not entry.pokemon or not entry.pokemon.national_number:
                continue
            nat_num = entry.pokemon.national_number
            if entry.id is not None:
                id_to_nat[entry.id] = nat_num
                nat_to_ids.setdefault(nat_num, set()).add(entry.id)

    _ENTRY_ID_TO_NATIONAL_CACHE[clean_slug] = id_to_nat
    _NATIONAL_TO_ENTRY_IDS_CACHE[clean_slug] = nat_to_ids
    return id_to_nat, nat_to_ids


def get_game_entry_id_to_national_map(game_slug: str) -> Dict[int, int]:
    """Retorna un diccionario {entry_id: national_number} cubriendo ambos modos de un juego."""
    id_to_nat, _ = _build_game_species_maps(game_slug)
    return id_to_nat


def get_equivalent_entry_ids_for_species(game_slug: str, national_number: int) -> set:
    """Retorna todos los entry_id (Regional y Nacional) asociados a una especie en un juego."""
    _, nat_to_ids = _build_game_species_maps(game_slug)
    return set(nat_to_ids.get(national_number, set()))
