"""
Script para compilar el catálogo de especies de 6.ª Generación (1 a 721).
Copia las 649 especies preexistentes desde pokemon_649_species.json (actualizando
las especies que ganaron o cambiaron al Tipo Hada en Gen 6) y descarga desde PokeAPI
las 72 nuevas especies de Kalos (650 Chespin a 721 Volcanion) con sus datos y nombres
oficiales en español.
Genera: tracker/data/cache/pokemon_721_species.json
"""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CACHE_DIR = BASE_DIR / "tracker" / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)

SOURCE_649_FILE = CACHE_DIR / "pokemon_649_species.json"
TARGET_721_FILE = CACHE_DIR / "pokemon_721_species.json"

# Especies de Gen 1–5 que recibieron el Tipo Hada en Gen 6 (respetando los tipos de Gen 6)
GEN6_FAIRY_TYPE_UPDATES = {
    35: ("fairy", None),       # Clefairy
    36: ("fairy", None),       # Clefable
    39: ("normal", "fairy"),   # Jigglypuff
    40: ("normal", "fairy"),   # Wigglytuff
    122: ("psychic", "fairy"), # Mr. Mime
    173: ("fairy", None),      # Cleffa
    174: ("normal", "fairy"),  # Igglybuff
    175: ("fairy", None),      # Togepi
    176: ("fairy", "flying"),  # Togetic
    183: ("water", "fairy"),   # Marill
    184: ("water", "fairy"),   # Azumarill
    209: ("fairy", None),      # Snubbull
    210: ("fairy", None),      # Granbull
    280: ("psychic", "fairy"), # Ralts
    281: ("psychic", "fairy"), # Kirlia
    282: ("psychic", "fairy"), # Gardevoir
    298: ("normal", "fairy"),  # Azurill
    303: ("steel", "fairy"),   # Mawile
    439: ("psychic", "fairy"), # Mime Jr.
    468: ("fairy", "flying"),  # Togekiss
    546: ("grass", "fairy"),   # Cottonee
    547: ("grass", "fairy"),   # Whimsicott
}


def fetch_species_data(nat_id: int):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PokedexGlobal/1.0"}

    pk_url = f"https://pokeapi.co/api/v2/pokemon/{nat_id}"
    req_pk = urllib.request.Request(pk_url, headers=headers)
    pk_data = {}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req_pk, timeout=15) as resp:
                pk_data = json.loads(resp.read().decode("utf-8"))
            break
        except Exception as e:
            if attempt == 2:
                print(f"Error descargando pokemon #{nat_id}: {e}")
                return nat_id, None
            time.sleep(1)

    sp_url = f"https://pokeapi.co/api/v2/pokemon-species/{nat_id}"
    req_sp = urllib.request.Request(sp_url, headers=headers)
    sp_data = {}
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req_sp, timeout=15) as resp:
                sp_data = json.loads(resp.read().decode("utf-8"))
            break
        except Exception as e:
            if attempt == 2:
                print(f"Error descargando species #{nat_id}: {e}")
                return nat_id, None
            time.sleep(1)

    display_name = pk_data.get("name", "").capitalize()
    for n in sp_data.get("names", []):
        if n.get("language", {}).get("name") == "es":
            display_name = n.get("name")
            break

    category = "Pokémon"
    for g in sp_data.get("genera", []):
        if g.get("language", {}).get("name") == "es":
            category = g.get("genus", "Pokémon")
            break

    types = [
        t.get("type", {}).get("name")
        for t in sorted(pk_data.get("types", []), key=lambda x: x.get("slot", 1))
    ]
    primary_type = types[0] if len(types) > 0 else "normal"
    secondary_type = types[1] if len(types) > 1 else None

    stats = {}
    stat_total = 0
    stat_mapping = {
        "hp": "hp",
        "attack": "attack",
        "defense": "defense",
        "special-attack": "special_attack",
        "special-defense": "special_defense",
        "speed": "speed",
    }
    for s in pk_data.get("stats", []):
        raw_name = s.get("stat", {}).get("name")
        if raw_name in stat_mapping:
            val = s.get("base_stat", 0)
            stats[stat_mapping[raw_name]] = val
            stat_total += val
    stats["total"] = stat_total

    egg_groups = [eg.get("name") for eg in sp_data.get("egg_groups", [])]
    canonical_name = sp_data.get("name", pk_data.get("name", "")).lower()

    entry = {
        "national_number": nat_id,
        "name": canonical_name,
        "display_name": display_name,
        "category": category,
        "height": pk_data.get("height", 0),
        "weight": pk_data.get("weight", 0),
        "primary_type": primary_type,
        "secondary_type": secondary_type,
        "stats": stats,
        "habitat": sp_data.get("habitat", {}).get("name") if sp_data.get("habitat") else "unknown",
        "egg_groups": egg_groups,
        "gender_rate": sp_data.get("gender_rate", -1),
        "growth_rate": sp_data.get("growth_rate", {}).get("name", "medium-fast"),
        "capture_rate": sp_data.get("capture_rate", 45),
        "base_happiness": sp_data.get("base_happiness", 70),
        "is_legendary": sp_data.get("is_legendary", False),
        "is_mythical": sp_data.get("is_mythical", False),
    }
    return nat_id, entry


def main():
    print("Iniciando compilación de datos de especies 1 a 721...")
    all_species = {}

    if SOURCE_649_FILE.exists():
        with open(SOURCE_649_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
        for k, v in existing.items():
            nid = int(k)
            item = dict(v)
            if nid in GEN6_FAIRY_TYPE_UPDATES:
                p_type, s_type = GEN6_FAIRY_TYPE_UPDATES[nid]
                item["primary_type"] = p_type
                item["secondary_type"] = s_type
            all_species[str(nid)] = item
        print(f"Cargadas {len(all_species)} especies base desde {SOURCE_649_FILE.name} (con tipos Hada Gen 6 aplicados).")

    to_fetch = [i for i in range(650, 722) if str(i) not in all_species]
    print(f"Descargando {len(to_fetch)} especies de Kalos (#650-#721) desde PokeAPI...")

    with ThreadPoolExecutor(max_workers=12) as executor:
        futures = {executor.submit(fetch_species_data, nid): nid for nid in to_fetch}
        for future in as_completed(futures):
            nid, entry = future.result()
            if entry:
                all_species[str(nid)] = entry

    sorted_species = {str(i): all_species[str(i)] for i in range(1, 722) if str(i) in all_species}
    with open(TARGET_721_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted_species, f, indent=2, ensure_ascii=False)

    print(f"[OK] Guardadas {len(sorted_species)}/721 especies en {TARGET_721_FILE.name}")


if __name__ == "__main__":
    main()
