"""
Genera el mapa precalculado de desplazamientos verticales (en porcentaje de altura)
para centrar al 100% los renders oficiales de Pokémon HOME en Modo Moderno sin
modificar ni recortar ningún archivo dentro de `media/`.

Uso:
    python tracker/scripts/build_home_vertical_offsets.py
"""

from __future__ import annotations

import json
import sys
from pathlib import Path
from typing import Dict

from PIL import Image

BASE_DIR = Path(__file__).resolve().parents[2]
HOME_DIR = BASE_DIR / "media" / "pokemon" / "home"
OUTPUT_PATH = BASE_DIR / "tracker" / "data" / "home_vertical_offsets.json"

# Umbral de alfa mínimo para ignorar píxeles residuales casi invisibles en los bordes
ALPHA_THRESHOLD = 8
# Umbral mínimo de desplazamiento (en %) para evitar entradas triviales (~0%)
MIN_ABS_OFFSET_PCT = 1.0


def compute_vertical_offset_pct(image_path: Path) -> float:
    """
    Calcula el desplazamiento vertical porcentual exacto (respecto a la caja cuadrada
    de `object-contain`) necesario para centrar al 100% el contenido visible del sprite.

    Un valor negativo (ej. -31.3) sube el sprite hacia el centro; un valor positivo lo baja.
    """
    with Image.open(image_path) as img:
        rgba = img.convert("RGBA")
        w, h = rgba.size
        if w <= 0 or h <= 0:
            return 0.0
        alpha = rgba.getchannel("A")
        # Enmascarar píxeles de alfa muy bajo (ruido de antialiasing)
        mask = alpha.point(lambda a: 255 if a > ALPHA_THRESHOLD else 0)
        bbox = mask.getbbox()
        if not bbox:
            return 0.0
        _, y0, _, y1 = bbox
        visual_cy = (y0 + y1) / 2.0
        box_size = max(w, h)
        # dy > 0 significa que el contenido está debajo del centro -> trasladar hacia arriba (negativo)
        offset_pct = -((visual_cy - (h / 2.0)) / box_size) * 100.0
        return round(offset_pct, 1)


def normalize_home_key(rel_path: Path) -> str:
    """
    Convierte una ruta relativa bajo `media/pokemon/home/` en su clave canónica:
    - '264.png' -> '264'
    - 'female/668.png' -> 'female/668'
    - 'back/255.png' -> 'back/255'
    - 'shiny/264.png' -> '264'
    """
    posix = rel_path.as_posix()
    if posix.startswith("shiny/"):
        posix = posix[len("shiny/"):]
    if posix.lower().endswith(".png"):
        posix = posix[:-4]
    return posix


def build_offsets_map() -> Dict[str, float]:
    if not HOME_DIR.exists():
        raise FileNotFoundError(f"No se encontró el directorio HOME: {HOME_DIR}")

    offsets: Dict[str, float] = {}
    scanned = 0
    non_square = 0

    # 1. Escanear todos los PNG no-shiny primero (fuente primaria; shiny comparte silueta)
    all_pngs = sorted(HOME_DIR.rglob("*.png"))
    seen_keys = set()

    for path in all_pngs:
        rel = path.relative_to(HOME_DIR)
        if "shiny" in rel.parts:
            continue
        key = normalize_home_key(rel)
        seen_keys.add(key)
        scanned += 1
        with Image.open(path) as probe:
            if probe.size[0] != probe.size[1]:
                non_square += 1
        offset = compute_vertical_offset_pct(path)
        if abs(offset) >= MIN_ABS_OFFSET_PCT:
            offsets[key] = offset

    # 2. Cubrir cualquier archivo shiny huérfano que no tenga contraparte normal
    for path in all_pngs:
        rel = path.relative_to(HOME_DIR)
        if "shiny" not in rel.parts:
            continue
        key = normalize_home_key(rel)
        if key in seen_keys:
            continue
        seen_keys.add(key)
        scanned += 1
        offset = compute_vertical_offset_pct(path)
        if abs(offset) >= MIN_ABS_OFFSET_PCT:
            offsets[key] = offset

    # Orden estable por clave para diffs limpios
    sorted_offsets = dict(sorted(offsets.items(), key=lambda kv: kv[0]))

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(sorted_offsets, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Escaneados: {scanned} sprites HOME (no cuadrados: {non_square})")
    print(f"Guardados: {len(sorted_offsets)} offsets (|offset| >= {MIN_ABS_OFFSET_PCT}%) en {OUTPUT_PATH}")
    print(f"Tamaño JSON: {OUTPUT_PATH.stat().st_size:,} bytes")
    return sorted_offsets


def main() -> int:
    offsets = build_offsets_map()
    samples = ["25", "201-f", "263", "264", "585", "585-summer", "650", "658", "663", "668", "female/668", "716-active", "back/255"]
    print("Muestras:")
    for key in samples:
        print(f"  {key:14s} -> {offsets.get(key, 0.0):+.1f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main())
