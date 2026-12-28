"""
Comando de sincronización de sprites animados 3DS (.gif) para Pokémon X.
Fuente primaria: PokeAPI/sprites/other/showdown/ (8 vistas: frente/espalda, normal/shiny, hembras).
Fuente complementaria: play.pokemonshowdown.com/sprites/{ani,ani-shiny,ani-back,ani-back-shiny}/
exclusivamente para los 7 huecos confirmados de PokeAPI/other/showdown.
"""
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from tracker.management.commands.sync_x_sprites import (
    XY_FEMALE_SPECIES,
    XY_FORM_SPECS,
    USER_AGENT,
)

POKEAPI_SHOWDOWN_BASE = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
    "sprites/pokemon/other/showdown"
)
SHOWDOWN_LIVE_BASE = "https://play.pokemonshowdown.com/sprites"

# Los 7 huecos exactos ausentes en PokeAPI/other/showdown/ -> nombre exacto en play.pokemonshowdown.com
SHOWDOWN_LIVE_FALLBACKS = {
    "201-a": "unown",
    "412-sandy": "burmy-sandy",
    "412-trash": "burmy-trash",
    "666-high-plains": "vivillon-highplains",
    "666-icy-snow": "vivillon-icysnow",
    "666-poke-ball": "vivillon-pokeball",
    "676-la-reine": "furfrou-lareine",
}


def _download_with_fallback(primary_url: str, fallback_url: str | None, dest: Path, force: bool = False) -> str:
    if not force and dest.exists() and dest.stat().st_size > 0:
        return "skipped"
    dest.parent.mkdir(parents=True, exist_ok=True)
    urls = [primary_url] + ([fallback_url] if fallback_url else [])
    for url in urls:
        req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(req, timeout=25) as resp:
                    data = resp.read()
                if data:
                    dest.write_bytes(data)
                    return "downloaded"
            except Exception:
                if attempt < 2:
                    time.sleep(0.8 * (attempt + 1))
    return "failed"


def build_animated_tasks(media_root: Path) -> list[tuple[str, str | None, Path]]:
    base_dir = media_root / "pokemon" / "sprites" / "x_animated"
    shiny_dir = media_root / "pokemon" / "sprites" / "x_animated_shiny"
    tasks: list[tuple[str, str | None, Path]] = []

    # 1. Especies base (#1..#721)
    for nid in range(1, 722):
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/{nid}.gif", None, base_dir / f"{nid}.gif"))
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/back/{nid}.gif", None, base_dir / "back" / f"{nid}.gif"))
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/shiny/{nid}.gif", None, shiny_dir / f"{nid}.gif"))
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/back/shiny/{nid}.gif", None, shiny_dir / "back" / f"{nid}.gif"))

    # 2. Diferencias de género (98 especies)
    for nid in XY_FEMALE_SPECIES:
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/female/{nid}.gif", None, base_dir / "female" / f"{nid}.gif"))
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/back/female/{nid}.gif", None, base_dir / "back" / "female" / f"{nid}.gif"))
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/shiny/female/{nid}.gif", None, shiny_dir / "female" / f"{nid}.gif"))
        tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/back/shiny/female/{nid}.gif", None, shiny_dir / "back" / "female" / f"{nid}.gif"))

    # 3. Formas alternativas + 28 Megaevoluciones XY
    for api_stem, local_rel in XY_FORM_SPECS:
        live_name = SHOWDOWN_LIVE_FALLBACKS.get(api_stem)
        if live_name:
            # Descarga directa desde play.pokemonshowdown.com para los 7 huecos confirmados
            tasks.append((f"{SHOWDOWN_LIVE_BASE}/ani/{live_name}.gif", None, base_dir / f"{local_rel}.gif"))
            tasks.append((f"{SHOWDOWN_LIVE_BASE}/ani-back/{live_name}.gif", None, base_dir / "back" / f"{local_rel}.gif"))
            tasks.append((f"{SHOWDOWN_LIVE_BASE}/ani-shiny/{live_name}.gif", None, shiny_dir / f"{local_rel}.gif"))
            tasks.append((f"{SHOWDOWN_LIVE_BASE}/ani-back-shiny/{live_name}.gif", None, shiny_dir / "back" / f"{local_rel}.gif"))
        else:
            tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/{api_stem}.gif", None, base_dir / f"{local_rel}.gif"))
            tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/back/{api_stem}.gif", None, base_dir / "back" / f"{local_rel}.gif"))
            tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/shiny/{api_stem}.gif", None, shiny_dir / f"{local_rel}.gif"))
            tasks.append((f"{POKEAPI_SHOWDOWN_BASE}/back/shiny/{api_stem}.gif", None, shiny_dir / "back" / f"{local_rel}.gif"))

    return tasks


class Command(BaseCommand):
    help = "Sincroniza sprites animados 3DS (.gif) de Pokémon X (PokeAPI showdown + huecos play.pokemonshowdown.com)."

    def add_arguments(self, parser):
        parser.add_argument("--workers", type=int, default=16)
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        workers = options["workers"]
        force = options["force"]
        media_root = Path(settings.MEDIA_ROOT)
        tasks = build_animated_tasks(media_root)

        self.stdout.write(f"Sincronizando {len(tasks)} sprites animados (.gif) para Pokémon X (workers={workers})...")
        counts = {"downloaded": 0, "skipped": 0, "failed": 0}
        failed_items = []

        with ThreadPoolExecutor(max_workers=workers) as ex:
            future_map = {
                ex.submit(_download_with_fallback, u1, u2, dest, force): (u1, dest)
                for u1, u2, dest in tasks
            }
            for fut in as_completed(future_map):
                status = fut.result()
                counts[status] += 1
                if status == "failed":
                    failed_items.append(future_map[fut])

        self.stdout.write(
            self.style.SUCCESS(
                f"[OK] Pokémon X animados: descargados={counts['downloaded']}, "
                f"omitidos={counts['skipped']}, fallidos={counts['failed']}"
            )
        )
        if failed_items:
            for url, dest in failed_items[:20]:
                self.stderr.write(f"  [FAIL] {url} -> {dest}")
            raise RuntimeError(f"Fallaron {len(failed_items)} descargas animadas de Pokémon X.")
