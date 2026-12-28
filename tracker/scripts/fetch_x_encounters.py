"""
Descarga y almacena en caché:
1. El orden canónico de las 3 secciones de la Pokédex Regional de Kalos (457 especies:
   Kalos Centro 153 + Kalos Costa 153 + Kalos Montaña 151)
   -> tracker/data/cache/kalos_pokedex_457.json
2. Los encuentros oficiales de Pokémon X (version == 'x') para las 721 especies
   -> tracker/data/cache/encounters_x.json
"""
import json
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
CACHE_DIR = BASE_DIR / "tracker" / "data" / "cache"
CACHE_DIR.mkdir(parents=True, exist_ok=True)
DEX_CACHE_FILE = CACHE_DIR / "kalos_pokedex_457.json"
ENCOUNTERS_CACHE_FILE = CACHE_DIR / "encounters_x.json"
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PokedexGlobal/1.0"

KALOS_SECTIONS = [
    ("central", "kalos-central", "Kalos Centro"),
    ("coastal", "kalos-coastal", "Kalos Costa"),
    ("mountain", "kalos-mountain", "Kalos Montaña"),
]


def fetch_kalos_dex():
    if DEX_CACHE_FILE.exists() and DEX_CACHE_FILE.stat().st_size > 0:
        with open(DEX_CACHE_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if len(existing) == 457:
            print(f"[SKIP] {DEX_CACHE_FILE.name} ya existe con {len(existing)} entradas.")
            return

    print("Descargando las 3 secciones de la Pokédex Regional de Kalos (457 especies) desde PokeAPI...")
    combined = []
    global_idx = 0

    for sec_key, pokeapi_slug, sec_name in KALOS_SECTIONS:
        url = f"https://pokeapi.co/api/v2/pokedex/{pokeapi_slug}/"
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read().decode("utf-8"))

        for entry in data.get("pokemon_entries", []):
            global_idx += 1
            sec_num = int(entry["entry_number"])
            species_url = entry["pokemon_species"]["url"]
            nat_id = int(species_url.strip("/").split("/")[-1])
            combined.append({
                "entry_number": global_idx,
                "section": sec_key,
                "section_name": sec_name,
                "section_number": sec_num,
                "display_number": f"{sec_num:03d}",
                "national_number": nat_id,
            })

    with open(DEX_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(combined, f, indent=2, ensure_ascii=False)
    print(f"[OK] {len(combined)} entradas de Kalos guardadas en {DEX_CACHE_FILE.name}")


def fetch_pokemon_encounters(nat_id: int):
    url = f"https://pokeapi.co/api/v2/pokemon/{nat_id}/encounters"
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})

    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode("utf-8"))

            encounters = []
            for item in data:
                area_name = item.get("location_area", {}).get("name", "")
                for vd in item.get("version_details", []):
                    if vd.get("version", {}).get("name") == "x":
                        for enc in vd.get("encounter_details", []):
                            method = enc.get("method", {}).get("name", "walk")
                            conds = [c.get("name") for c in enc.get("condition_values", [])]
                            encounters.append({
                                "area_raw": area_name,
                                "method_raw": method,
                                "conditions": conds,
                            })
            return nat_id, encounters
        except Exception as e:
            if attempt == 2:
                print(f"Error descargando encuentros para #{nat_id}: {e}")
                return nat_id, []
            time.sleep(1)


def main():
    fetch_kalos_dex()

    if ENCOUNTERS_CACHE_FILE.exists() and ENCOUNTERS_CACHE_FILE.stat().st_size > 0:
        with open(ENCOUNTERS_CACHE_FILE, "r", encoding="utf-8") as f:
            existing = json.load(f)
        if len(existing) == 721:
            print(f"[SKIP] {ENCOUNTERS_CACHE_FILE.name} ya existe con 721 especies.")
            return

    print("Descargando encuentros oficiales de Pokémon X desde PokeAPI (721 especies)...")
    results = {}
    with ThreadPoolExecutor(max_workers=16) as executor:
        futures = {executor.submit(fetch_pokemon_encounters, nat_id): nat_id for nat_id in range(1, 722)}
        for future in as_completed(futures):
            nat_id, encs = future.result()
            results[str(nat_id)] = encs

    sorted_results = {str(i): results.get(str(i), []) for i in range(1, 722)}

    with open(ENCOUNTERS_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(sorted_results, f, ensure_ascii=False, indent=2)
    with_encs = sum(1 for v in sorted_results.values() if v)
    print(f"[OK] Encuentros de Pokémon X guardados en {ENCOUNTERS_CACHE_FILE.name} ({with_encs}/721 especies con encuentros)")


if __name__ == "__main__":
    main()
