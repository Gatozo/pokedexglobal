"""
Genera el mapa precalculado de escalas ópticas para los sprites estáticos de 3DS
(Pokémon X, `media/pokemon/sprites/x/`) sin modificar ni recortar ningún archivo
dentro de `media/`.

El ajuste compensa la diferencia de masa visual entre sprites muy compactos
(ej. Voltorb, Froakie, Quilladin) y sprites muy anchos o delgados (ej. Greninja,
Yveltal, Xerneas) usando el área de píxeles opacos normalizada al tamaño de caja
cuadrada de `object-contain`.

Uso:
    python tracker/scripts/build_x_sprite_scales.py
"""

from __future__ import annotations

import json
import statistics
import sys
from pathlib import Path
from typing import Dict

from PIL import Image

BASE_DIR = Path(__file__).resolve().parents[2]
X_SPRITES_DIR = BASE_DIR / "media" / "pokemon" / "sprites" / "x"
OUTPUT_PATH = BASE_DIR / "tracker" / "data" / "x_sprite_scales.json"

# Umbral de alfa mínimo para considerar un píxel como parte visible de la silueta
ALPHA_THRESHOLD = 128
# Exponente de corrección óptica (< 0.5 suaviza la compensación de área para no exagerar)
SCALE_EXPONENT = 0.35
# Límites seguros para evitar sprites demasiado chicos o demasiado grandes
MIN_SCALE = 0.82
MAX_SCALE = 1.22
# Umbral mínimo de desviación respecto a 1.0 para evitar entradas triviales en el JSON
MIN_SCALE_DELTA = 0.015


def compute_opaque_fill_ratio(image_path: Path) -> float:
    """
    Calcula la fracción del cuadro contenedor (`max(w, h)^2`) ocupada por píxeles
    visibles (alfa > ALPHA_THRESHOLD). Es invariante al tamaño nativo de la imagen
    y refleja fielmente el peso visual cuando se renderiza con `object-contain`.
    """
    with Image.open(image_path) as img:
        rgba = img.convert("RGBA")
        w, h = rgba.size
        box = max(w, h)
        if box <= 0:
            return 0.0
        alpha = rgba.getchannel("A")
        data = alpha.get_flattened_data() if hasattr(alpha, "get_flattened_data") else alpha.getdata()
        opaque = sum(1 for a in data if a > ALPHA_THRESHOLD)
        return opaque / float(box * box)


def build_scales_map() -> Dict[str, float]:
    if not X_SPRITES_DIR.exists():
        raise FileNotFoundError(f"No se encontró el directorio de sprites de Pokémon X: {X_SPRITES_DIR}")

    fills: Dict[str, float] = {}
    for path in sorted(X_SPRITES_DIR.glob("*.png")):
        fill = compute_opaque_fill_ratio(path)
        if fill > 0:
            fills[path.stem] = fill

    if not fills:
        raise RuntimeError(f"No se encontraron PNGs válidos en {X_SPRITES_DIR}")

    median_fill = statistics.median(fills.values())
    scales: Dict[str, float] = {}

    for key, fill in sorted(fills.items()):
        raw_scale = (median_fill / fill) ** SCALE_EXPONENT
        clamped = max(MIN_SCALE, min(MAX_SCALE, raw_scale))
        rounded = round(clamped, 3)
        if abs(rounded - 1.0) >= MIN_SCALE_DELTA:
            scales[key] = rounded

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    with open(OUTPUT_PATH, "w", encoding="utf-8") as f:
        json.dump(scales, f, ensure_ascii=False, separators=(",", ":"))

    print(f"Escaneados: {len(fills)} sprites X (mediana de relleno opaco: {median_fill:.3f})")
    print(f"Guardados: {len(scales)} escalas (|scale - 1| >= {MIN_SCALE_DELTA}) en {OUTPUT_PATH}")
    print(f"Tamaño JSON: {OUTPUT_PATH.stat().st_size:,} bytes")
    return scales


def main() -> int:
    scales = build_scales_map()
    samples = ["100", "263", "650", "651", "652", "653", "654", "655", "656", "657", "658", "659", "660", "716", "717"]
    print("Muestras:")
    for key in samples:
        print(f"  {key:>4} -> {scales.get(key, 1.0):.3f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
