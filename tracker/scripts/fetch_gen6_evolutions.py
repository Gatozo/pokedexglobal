"""
Descarga y estructura las cadenas de evolución de la 6.ª Generación (Kalos) desde PokeAPI
y las almacena en caché en tracker/data/cache/gen6_evolutions.json.
Copia las cadenas previas de gen5_evolutions.json y actualiza:
- Cadenas de evolución de Kalos (650 a 721) y Sylveon (700).
- Leafeon / Glaceon: Ruta 20 (Bosque Errante — Roca Musgo) / Gruta Helada (Roca Hielo).
- Magnezone / Probopass: Ruta 13 (Páramo de Luminalia — campo magnético).
- Nuevas condiciones Gen 6: Saquito Fragante, Dulce de Nata, lluvia (Goodra),
  Pokémon Siniestro en el equipo (Pangoro), girar consola Nintendo 3DS (Malamar),
  afecto + movimiento tipo Hada (Sylveon), nivel de día/noche (Tyrantrum/Aurorus).
"""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CACHE_DIR = BASE_DIR / "tracker" / "data" / "cache"
SOURCE_FILE = CACHE_DIR / "gen5_evolutions.json"
CACHE_FILE = CACHE_DIR / "gen6_evolutions.json"

ITEM_NAME_ES = {
    "shiny-stone": "Piedra Día",
    "dusk-stone": "Piedra Noche",
    "dawn-stone": "Piedra Alba",
    "oval-stone": "Piedra Oval",
    "protector": "Protector",
    "electirizer": "Electrizador",
    "magmarizer": "Magmatizador",
    "dubious-disc": "Disco Extraño",
    "reaper-cloth": "Tela Terrible",
    "razor-claw": "Garra Afilada",
    "razor-fang": "Colmillo Agudo",
    "deep-sea-tooth": "Diente Marino",
    "deep-sea-scale": "Escama Marina",
    "dragon-scale": "Escama Dragón",
    "kings-rock": "Roca del Rey",
    "metal-coat": "Revestimiento Metálico",
    "up-grade": "Mejora",
    "fire-stone": "Piedra Fuego",
    "water-stone": "Piedra Agua",
    "thunder-stone": "Piedra Trueno",
    "leaf-stone": "Piedra Hoja",
    "moon-stone": "Piedra Lunar",
    "sun-stone": "Piedra Solar",
    "prism-scale": "Escama Bella",
    "sachet": "Saquito Fragante",
    "whipped-dream": "Dulce de Nata",
}

MOVE_NAME_ES = {
    "ancient-power": "Poder Pasado",
    "double-hit": "Doble Golpe",
    "rollout": "Desenrollar",
    "mimic": "Mimético",
}


def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 PokedexGlobal/1.0"})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except Exception:
            if attempt == 2:
                raise
            time.sleep(1)


def parse_evolution_node(node, parent_id=None, parent_name=None, evo_dict=None):
    if evo_dict is None:
        evo_dict = {}

    species_url = node["species"]["url"]
    current_id = int(species_url.strip("/").split("/")[-1])
    current_name = node["species"]["name"].capitalize()

    if current_id > 721:
        return evo_dict

    details = node.get("evolution_details", [])
    if details and parent_id is not None and parent_id <= 721:
        detail = details[0]
        trigger = detail.get("trigger", {}).get("name", "level-up")
        min_level = detail.get("min_level")
        item = detail.get("item")
        held_item = detail.get("held_item")
        time_of_day = detail.get("time_of_day")
        location = detail.get("location")
        known_move = detail.get("known_move")
        known_move_type = detail.get("known_move_type")
        min_happiness = detail.get("min_happiness")
        min_affection = detail.get("min_affection")
        gender = detail.get("gender")
        trade_species = detail.get("trade_species")
        party_type = detail.get("party_type")
        needs_overworld_rain = detail.get("needs_overworld_rain")
        turn_upside_down = detail.get("turn_upside_down")

        condition_parts = []
        item_slug = None

        if trigger == "level-up":
            if min_level:
                condition_parts.append(f"Nivel {min_level}")
            elif item:
                item_name = ITEM_NAME_ES.get(item["name"], item["name"].replace("-", " ").capitalize())
                item_slug = item["name"]
                condition_parts.append(f"usando {item_name}")
            elif held_item:
                item_name = ITEM_NAME_ES.get(held_item["name"], held_item["name"].replace("-", " ").capitalize())
                item_slug = held_item["name"]
                tod = " durante el día" if time_of_day == "day" else (" durante la noche" if time_of_day == "night" else "")
                condition_parts.append(f"equipado con {item_name} al subir de nivel{tod}")
            elif location:
                loc_name = location["name"]
                if "route-20" in loc_name or "pinwheel" in loc_name or "eterna" in loc_name:
                    condition_parts.append("al subir de nivel cerca de la Roca Musgo (Ruta 20 — Bosque Errante)")
                elif "frost-cavern" in loc_name or "twist-mountain" in loc_name or "route-217" in loc_name:
                    condition_parts.append("al subir de nivel cerca de la Roca Hielo (Gruta Helada)")
                elif "route-13" in loc_name or "chargestone" in loc_name or "coronet" in loc_name:
                    condition_parts.append("al subir de nivel en la Ruta 13 (campo magnético)")
                else:
                    condition_parts.append(f"al subir de nivel en {loc_name}")
            elif known_move:
                move_es = MOVE_NAME_ES.get(known_move["name"], known_move["name"].replace("-", " ").capitalize())
                condition_parts.append(f"al subir de nivel conociendo {move_es}")
            elif min_affection and known_move_type:
                condition_parts.append("al subir de nivel con 2 corazones de afecto en el Poké Recreo y un movimiento de tipo Hada")
            elif min_happiness:
                tod = " durante el día" if time_of_day == "day" else (" durante la noche" if time_of_day == "night" else "")
                condition_parts.append(f"por amistad{tod}")

            if time_of_day and min_level:
                tod = "durante el día" if time_of_day == "day" else ("durante la noche" if time_of_day == "night" else time_of_day)
                condition_parts.append(tod)
            if party_type and party_type.get("name") == "dark":
                condition_parts.append("con un Pokémon de tipo Siniestro en el equipo")
            if needs_overworld_rain:
                condition_parts.append("mientras llueve en el mapa")
            if turn_upside_down:
                condition_parts.append("con la consola Nintendo 3DS boca abajo")
            if gender == 1:
                condition_parts.append("(hembra)")
            elif gender == 2:
                condition_parts.append("(macho)")

        elif trigger == "use-item" and item:
            item_slug = item["name"]
            item_name = ITEM_NAME_ES.get(item_slug, item_slug.replace("-", " ").capitalize())
            condition_parts.append(f"usando {item_name}")
            if gender == 1:
                condition_parts.append("(hembra)")
            elif gender == 2:
                condition_parts.append("(macho)")

        elif trigger == "trade":
            if held_item:
                item_slug = held_item["name"]
                item_name = ITEM_NAME_ES.get(item_slug, item_slug.replace("-", " ").capitalize())
                condition_parts.append(f"por intercambio equipado con {item_name}")
            elif trade_species:
                ts_name = trade_species["name"].capitalize()
                condition_parts.append(f"por intercambio con {ts_name}")
            else:
                condition_parts.append("por intercambio")

        cond_text = " ".join(condition_parts).strip() or "al subir de nivel"
        evo_text = f"Evoluciona de {parent_name} ({cond_text})"

        evo_dict[str(current_id)] = {
            "from": parent_name,
            "from_id": parent_id,
            "text": evo_text,
            "trigger": trigger,
            "condition": cond_text,
            "item_slug": item_slug,
        }

    for child in node.get("evolves_to", []):
        parse_evolution_node(child, current_id, current_name, evo_dict)

    return evo_dict


def main():
    print("Generando cadenas de evolución de 6.ª Generación (Kalos)...")
    evo_dict = {}
    if SOURCE_FILE.exists():
        with open(SOURCE_FILE, "r", encoding="utf-8") as f:
            evo_dict = json.load(f)
        print(f"Cargadas {len(evo_dict)} evoluciones base desde {SOURCE_FILE.name}.")

    # Actualizar ubicaciones específicas de Kalos para evoluciones por lugar de Gen 4
    kalos_location_overrides = {
        "462": {
            "from": "Magneton",
            "from_id": 82,
            "text": "Evoluciona de Magneton (al subir de nivel en la Ruta 13 — campo magnético)",
            "trigger": "level-up",
            "condition": "al subir de nivel en la Ruta 13 (campo magnético)",
            "item_slug": None,
        },
        "470": {
            "from": "Eevee",
            "from_id": 133,
            "text": "Evoluciona de Eevee (al subir de nivel cerca de la Roca Musgo en la Ruta 20 — Bosque Errante)",
            "trigger": "level-up",
            "condition": "al subir de nivel cerca de la Roca Musgo (Ruta 20 — Bosque Errante)",
            "item_slug": None,
        },
        "471": {
            "from": "Eevee",
            "from_id": 133,
            "text": "Evoluciona de Eevee (al subir de nivel cerca de la Roca Hielo en la Gruta Helada)",
            "trigger": "level-up",
            "condition": "al subir de nivel cerca de la Roca Hielo (Gruta Helada)",
            "item_slug": None,
        },
        "476": {
            "from": "Nosepass",
            "from_id": 299,
            "text": "Evoluciona de Nosepass (al subir de nivel en la Ruta 13 — campo magnético)",
            "trigger": "level-up",
            "condition": "al subir de nivel en la Ruta 13 (campo magnético)",
            "item_slug": None,
        },
        "700": {
            "from": "Eevee",
            "from_id": 133,
            "text": "Evoluciona de Eevee (al subir de nivel con 2 corazones de afecto en el Poké Recreo y un movimiento de tipo Hada)",
            "trigger": "level-up",
            "condition": "al subir de nivel con 2 corazones de afecto en el Poké Recreo y un movimiento de tipo Hada",
            "item_slug": None,
        },
    }
    evo_dict.update(kalos_location_overrides)

    # Descubrir cadenas de evolución de especies Gen 6 (#650..#721)
    chain_urls = set()

    def get_chain_url(nid):
        sp = fetch_json(f"https://pokeapi.co/api/v2/pokemon-species/{nid}/")
        ec = sp.get("evolution_chain")
        return ec["url"] if ec else None

    with ThreadPoolExecutor(max_workers=12) as ex:
        for url in ex.map(get_chain_url, range(650, 722)):
            if url:
                chain_urls.add(url)

    print(f"Descargando {len(chain_urls)} cadenas evolutivas de Kalos...")
    with ThreadPoolExecutor(max_workers=12) as ex:
        for chain_data in ex.map(fetch_json, sorted(chain_urls)):
            if chain_data and "chain" in chain_data:
                parse_evolution_node(chain_data["chain"], evo_dict=evo_dict)

    # Re-aplicar overrides canónicos en español de España (p. ej. Sylveon, Florges, Slurpuff, Aromatisse)
    evo_dict.update(kalos_location_overrides)
    evo_dict["671"] = {
        "from": "Floette",
        "from_id": 670,
        "text": "Evoluciona de Floette (usando Piedra Día)",
        "trigger": "use-item",
        "condition": "usando Piedra Día",
        "item_slug": "shiny-stone",
    }
    evo_dict["681"] = {
        "from": "Doublade",
        "from_id": 680,
        "text": "Evoluciona de Doublade (usando Piedra Noche)",
        "trigger": "use-item",
        "condition": "usando Piedra Noche",
        "item_slug": "dusk-stone",
    }
    evo_dict["683"] = {
        "from": "Spritzee",
        "from_id": 682,
        "text": "Evoluciona de Spritzee (por intercambio equipado con Saquito Fragante)",
        "trigger": "trade",
        "condition": "por intercambio equipado con Saquito Fragante",
        "item_slug": "sachet",
    }
    evo_dict["685"] = {
        "from": "Swirlix",
        "from_id": 684,
        "text": "Evoluciona de Swirlix (por intercambio equipado con Dulce de Nata)",
        "trigger": "trade",
        "condition": "por intercambio equipado con Dulce de Nata",
        "item_slug": "whipped-dream",
    }
    evo_dict["695"] = {
        "from": "Helioptile",
        "from_id": 694,
        "text": "Evoluciona de Helioptile (usando Piedra Solar)",
        "trigger": "use-item",
        "condition": "usando Piedra Solar",
        "item_slug": "sun-stone",
    }
    evo_dict["675"] = {
        "from": "Pancham",
        "from_id": 674,
        "text": "Evoluciona de Pancham (Nivel 32 con un Pokémon de tipo Siniestro en el equipo)",
        "trigger": "level-up",
        "condition": "Nivel 32 con un Pokémon de tipo Siniestro en el equipo",
        "item_slug": None,
    }
    evo_dict["687"] = {
        "from": "Inkay",
        "from_id": 686,
        "text": "Evoluciona de Inkay (Nivel 30 con la consola Nintendo 3DS boca abajo)",
        "trigger": "level-up",
        "condition": "Nivel 30 con la consola Nintendo 3DS boca abajo",
        "item_slug": None,
    }
    evo_dict["697"] = {
        "from": "Tyrunt",
        "from_id": 696,
        "text": "Evoluciona de Tyrunt (Nivel 39 durante el día)",
        "trigger": "level-up",
        "condition": "Nivel 39 durante el día",
        "item_slug": None,
    }
    evo_dict["699"] = {
        "from": "Amaura",
        "from_id": 698,
        "text": "Evoluciona de Amaura (Nivel 39 durante la noche)",
        "trigger": "level-up",
        "condition": "Nivel 39 durante la noche",
        "item_slug": None,
    }
    evo_dict["706"] = {
        "from": "Sliggoo",
        "from_id": 705,
        "text": "Evoluciona de Sliggoo (Nivel 50 mientras llueve en el mapa)",
        "trigger": "level-up",
        "condition": "Nivel 50 mientras llueve en el mapa",
        "item_slug": None,
    }
    evo_dict["709"] = {
        "from": "Phantump",
        "from_id": 708,
        "text": "Evoluciona de Phantump (por intercambio)",
        "trigger": "trade",
        "condition": "por intercambio",
        "item_slug": None,
    }
    evo_dict["711"] = {
        "from": "Pumpkaboo",
        "from_id": 710,
        "text": "Evoluciona de Pumpkaboo (por intercambio)",
        "trigger": "trade",
        "condition": "por intercambio",
        "item_slug": None,
    }

    sorted_evos = {str(k): evo_dict[str(k)] for k in sorted(int(x) for x in evo_dict.keys() if int(x) <= 721)}
    with open(CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted_evos, f, indent=2, ensure_ascii=False)
    print(f"[OK] Guardadas {len(sorted_evos)} evoluciones en {CACHE_FILE.name}")


if __name__ == "__main__":
    main()
