"""
Comando de sincronización de sprites estáticos 3DS (.png) y gritos Gen 6 (.ogg) para Pokémon X.
Fuente estáticos: PokeAPI/sprites/versions/generation-vi/x-y/ (8 vistas: frente/espalda, normal/shiny, hembras).
Fuente gritos: PokeAPI/cries/main/cries/pokemon/latest/ (solo #650..#721; sin redescargar #1..#649).
Excluye estrictamente 10061 (Floette Flor Eterna), 10062 (Mega-Latias) y 10063 (Mega-Latios).
"""
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand

POKEAPI_XY_BASE = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
    "sprites/pokemon/versions/generation-vi/x-y"
)
POKEAPI_CRIES_LATEST_BASE = (
    "https://raw.githubusercontent.com/PokeAPI/cries/main/cries/pokemon/latest"
)
USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PokedexGlobal/1.0"

# Las 98 especies exactas con sprites female/ en 3DS (PokeAPI versions/generation-vi/x-y/female)
XY_FEMALE_SPECIES = [
    3, 12, 19, 20, 25, 26, 41, 42, 44, 45, 64, 65, 84, 85, 97, 111, 112, 118, 119,
    123, 129, 130, 154, 165, 166, 178, 185, 186, 190, 194, 195, 198, 202, 203, 207,
    208, 212, 214, 215, 217, 221, 224, 229, 232, 255, 256, 257, 267, 269, 272, 274,
    275, 307, 308, 315, 316, 317, 322, 323, 332, 350, 369, 396, 397, 398, 399, 400,
    401, 402, 403, 404, 405, 407, 415, 417, 418, 419, 424, 443, 444, 445, 449, 450,
    453, 454, 456, 457, 459, 460, 461, 464, 465, 473, 521, 592, 593, 668, 678,
]

UNOWN_LETTERS = [chr(c) for c in range(ord("a"), ord("z") + 1)] + ["exclamation", "question"]

ARCEUS_TYPES = [
    "bug", "dark", "dragon", "electric", "fairy", "fighting", "fire", "flying",
    "ghost", "grass", "ground", "ice", "poison", "psychic", "rock", "steel", "water",
]

VIVILLON_PATTERNS = [
    "archipelago", "continental", "elegant", "fancy", "garden", "high-plains",
    "icy-snow", "jungle", "marine", "modern", "monsoon", "ocean", "poke-ball",
    "polar", "river", "sandstorm", "savanna", "sun", "tundra",
]

FLABEBE_COLORS = ["blue", "orange", "white", "yellow"]

FURFROU_TRIMS = [
    "dandy", "debutante", "diamond", "heart", "kabuki",
    "la-reine", "matron", "pharaoh", "star",
]

# Mapeo canónico: (nombre_en_pokeapi_sin_ext, ruta_local_relativa_sin_ext)
XY_FORM_SPECS = [
    # Unown (28)
    *[(f"201-{l}", f"unown/{l}") for l in UNOWN_LETTERS],
    # Castform (3)
    ("10013", "castform/sunny"),
    ("10014", "castform/rainy"),
    ("10015", "castform/snowy"),
    # Deoxys (3)
    ("10001", "deoxys/attack"),
    ("10002", "deoxys/defense"),
    ("10003", "deoxys/speed"),
    # Burmy (2) y Wormadam (2)
    ("412-sandy", "burmy/sandy"),
    ("412-trash", "burmy/trash"),
    ("10004", "wormadam/sandy"),
    ("10005", "wormadam/trash"),
    # Cherrim (1)
    ("421-sunshine", "cherrim/sunshine"),
    # Shellos y Gastrodon (2)
    ("422-east", "shellos/east"),
    ("423-east", "gastrodon/east"),
    # Rotom (5)
    ("10008", "rotom/heat"),
    ("10009", "rotom/wash"),
    ("10010", "rotom/frost"),
    ("10011", "rotom/fan"),
    ("10012", "rotom/mow"),
    # Giratina (1) y Shaymin (1)
    ("10007", "giratina/origin"),
    ("10006", "shaymin/sky"),
    # Arceus (17 tablas incl. Hada)
    *[(f"493-{t}", f"arceus/{t}") for t in ARCEUS_TYPES],
    # Gen 5 heredadas
    ("10016", "basculin/blue-striped"),
    ("10017", "darmanitan/zen"),
    ("585-summer", "deerling/summer"),
    ("585-autumn", "deerling/autumn"),
    ("585-winter", "deerling/winter"),
    ("586-summer", "sawsbuck/summer"),
    ("586-autumn", "sawsbuck/autumn"),
    ("586-winter", "sawsbuck/winter"),
    ("10018", "meloetta/pirouette"),
    ("10019", "tornadus/therian"),
    ("10020", "thundurus/therian"),
    ("10021", "landorus/therian"),
    ("10022", "kyurem/black"),
    ("10023", "kyurem/white"),
    ("10024", "keldeo/resolute"),
    ("649-burn", "genesect/burn"),
    ("649-chill", "genesect/chill"),
    ("649-douse", "genesect/douse"),
    ("649-shock", "genesect/shock"),
    # Gen 6 nuevas (XY)
    *[(f"666-{p}", f"vivillon/{p}") for p in VIVILLON_PATTERNS],
    *[(f"669-{c}", f"flabebe/{c}") for c in FLABEBE_COLORS],
    *[(f"670-{c}", f"floette/{c}") for c in FLABEBE_COLORS],
    *[(f"671-{c}", f"florges/{c}") for c in FLABEBE_COLORS],
    *[(f"676-{t}", f"furfrou/{t}") for t in FURFROU_TRIMS],
    ("10026", "aegislash/blade"),
    ("10027", "pumpkaboo/small"),
    ("10028", "pumpkaboo/large"),
    ("10029", "pumpkaboo/super"),
    ("10030", "gourgeist/small"),
    ("10031", "gourgeist/large"),
    ("10032", "gourgeist/super"),
    ("716-neutral", "xerneas/neutral"),
    # Las 28 Megaevoluciones oficiales de Pokémon X/Y (10033..10060)
    ("10033", "mega/venusaur"),
    ("10034", "mega/charizard-x"),
    ("10035", "mega/charizard-y"),
    ("10036", "mega/blastoise"),
    ("10037", "mega/alakazam"),
    ("10038", "mega/gengar"),
    ("10039", "mega/kangaskhan"),
    ("10040", "mega/pinsir"),
    ("10041", "mega/gyarados"),
    ("10042", "mega/aerodactyl"),
    ("10043", "mega/mewtwo-x"),
    ("10044", "mega/mewtwo-y"),
    ("10045", "mega/ampharos"),
    ("10046", "mega/scizor"),
    ("10047", "mega/heracross"),
    ("10048", "mega/houndoom"),
    ("10049", "mega/tyranitar"),
    ("10050", "mega/blaziken"),
    ("10051", "mega/gardevoir"),
    ("10052", "mega/mawile"),
    ("10053", "mega/aggron"),
    ("10054", "mega/medicham"),
    ("10055", "mega/manectric"),
    ("10056", "mega/banette"),
    ("10057", "mega/absol"),
    ("10058", "mega/garchomp"),
    ("10059", "mega/lucario"),
    ("10060", "mega/abomasnow"),
]


def _download_file(url: str, dest: Path, force: bool = False) -> str:
    if not force and dest.exists() and dest.stat().st_size > 0:
        return "skipped"
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                data = resp.read()
            if data:
                dest.write_bytes(data)
                return "downloaded"
        except Exception:
            if attempt < 2:
                time.sleep(0.8 * (attempt + 1))
    return "failed"


def build_static_tasks(media_root: Path) -> list[tuple[str, Path]]:
    base_dir = media_root / "pokemon" / "sprites" / "x"
    shiny_dir = media_root / "pokemon" / "sprites" / "x_shiny"
    tasks: list[tuple[str, Path]] = []

    # 1. Especies base (#1..#721)
    for nid in range(1, 722):
        tasks.append((f"{POKEAPI_XY_BASE}/{nid}.png", base_dir / f"{nid}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/back/{nid}.png", base_dir / "back" / f"{nid}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/shiny/{nid}.png", shiny_dir / f"{nid}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/back/shiny/{nid}.png", shiny_dir / "back" / f"{nid}.png"))

    # 2. Diferencias de género (98 especies)
    for nid in XY_FEMALE_SPECIES:
        tasks.append((f"{POKEAPI_XY_BASE}/female/{nid}.png", base_dir / "female" / f"{nid}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/back/female/{nid}.png", base_dir / "back" / "female" / f"{nid}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/shiny/female/{nid}.png", shiny_dir / "female" / f"{nid}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/back/shiny/female/{nid}.png", shiny_dir / "back" / "female" / f"{nid}.png"))

    # 3. Formas alternativas + 28 Megaevoluciones XY
    for api_stem, local_rel in XY_FORM_SPECS:
        tasks.append((f"{POKEAPI_XY_BASE}/{api_stem}.png", base_dir / f"{local_rel}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/back/{api_stem}.png", base_dir / "back" / f"{local_rel}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/shiny/{api_stem}.png", shiny_dir / f"{local_rel}.png"))
        tasks.append((f"{POKEAPI_XY_BASE}/back/shiny/{api_stem}.png", shiny_dir / "back" / f"{local_rel}.png"))

    # 4. Gritos faltantes Gen 6 (#650..#721) en cries/latest/
    cries_dir = media_root / "pokemon" / "cries" / "latest"
    for nid in range(650, 722):
        tasks.append((f"{POKEAPI_CRIES_LATEST_BASE}/{nid}.ogg", cries_dir / f"{nid}.ogg"))

    return tasks


class Command(BaseCommand):
    help = "Sincroniza sprites estáticos 3DS (.png) de Pokémon X y gritos Gen 6 (#650-#721)."

    def add_arguments(self, parser):
        parser.add_argument("--workers", type=int, default=16)
        parser.add_argument("--force", action="store_true")

    def handle(self, *args, **options):
        workers = options["workers"]
        force = options["force"]
        media_root = Path(settings.MEDIA_ROOT)
        tasks = build_static_tasks(media_root)

        self.stdout.write(f"Sincronizando {len(tasks)} archivos estáticos/gritos para Pokémon X (workers={workers})...")
        counts = {"downloaded": 0, "skipped": 0, "failed": 0}
        failed_items = []

        with ThreadPoolExecutor(max_workers=workers) as ex:
            future_map = {ex.submit(_download_file, url, dest, force): (url, dest) for url, dest in tasks}
            for fut in as_completed(future_map):
                status = fut.result()
                counts[status] += 1
                if status == "failed":
                    failed_items.append(future_map[fut])

        self.stdout.write(
            self.style.SUCCESS(
                f"[OK] Pokémon X estáticos + gritos: descargados={counts['downloaded']}, "
                f"omitidos={counts['skipped']}, fallidos={counts['failed']}"
            )
        )
        if failed_items:
            for url, dest in failed_items[:20]:
                self.stderr.write(f"  [FAIL] {url} -> {dest}")
            raise RuntimeError(f"Fallaron {len(failed_items)} descargas estáticas de Pokémon X.")
