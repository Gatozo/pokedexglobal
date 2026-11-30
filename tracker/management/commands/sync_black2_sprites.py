import io
import json
import re
import time
import urllib.parse
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageSequence
from tracker.management.commands.sync_white_sprites import _mirror_sprite_tree

POKEAPI_GEN5_BASE = (
    "https://raw.githubusercontent.com/PokeAPI/sprites/master/"
    "sprites/pokemon/versions/generation-v/black-white"
)

BULBAGARDEN_API = "https://archives.bulbagarden.net/w/api.php"

B2W2_NEW_FORMS = [
    (10019, "tornadus/therian"),
    (10020, "thundurus/therian"),
    (10021, "landorus/therian"),
    (10022, "kyurem/black"),
    (10023, "kyurem/white"),
    (10024, "keldeo/resolute"),
]

_B2W2_SKIP_NEW_FORM_KEYS = {
    (641, "T"),
    (642, "T"),
    (645, "T"),
    (646, "B"),
    (646, "W"),
    (647, "R"),
}

_B2W2_FORM_SUFFIX_MAP = {
    (422, "E"): ["shellos/east"],
    (585, "S"): ["deerling/summer"],
    (585, "A"): ["deerling/autumn"],
    (585, "W"): ["deerling/winter"],
    (586, "W"): ["sawsbuck/winter"],
}

_B2W2_DEFAULT_FORM_MIRRORS = {
    422: ["422", "shellos/west"],
    585: ["585", "deerling/spring"],
    586: ["586", "sawsbuck/spring"],
}

_B2W2_CATEGORIES = (
    ("Category:Black_2_and_White_2_sprites", False, False),
    ("Category:Black_2_and_White_2_back_sprites", True, False),
    ("Category:Black_2_and_White_2_Shiny_sprites", False, True),
    ("Category:Black_2_and_White_2_Shiny_back_sprites", True, True),
)

USER_AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) PokedexGlobal/1.0"


def _http_get_bytes(url: str) -> bytes:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=25) as resp:
                data = resp.read()
            if data:
                return data
        except Exception:
            if attempt < 2:
                time.sleep(1)
    return b""


def _http_get_json(url: str) -> dict:
    data = _http_get_bytes(url)
    return json.loads(data.decode("utf-8")) if data else {}


def _download_file(url: str, dest: Path, force: bool = False) -> str:
    if not force and dest.exists() and dest.stat().st_size > 0:
        return "skipped"
    dest.parent.mkdir(parents=True, exist_ok=True)
    data = _http_get_bytes(url)
    if data:
        dest.write_bytes(data)
        return "downloaded"
    return "failed"


def _rgba_frame_to_gif_palette(rgba: Image.Image) -> Image.Image:
    """Convierte un fotograma RGBA a modo 'P' para GIF preservando colores exactos de pixel-art y transparencia."""
    raw_pixels = list(getattr(rgba, "get_flattened_data", rgba.getdata)())
    opaque_colors = []
    seen = {}
    for r, g, b, a in raw_pixels:
        if a >= 128:
            rgb = (r, g, b)
            if rgb not in seen:
                seen[rgb] = len(opaque_colors)
                opaque_colors.append(rgb)
                if len(opaque_colors) > 255:
                    break

    if len(opaque_colors) <= 255:
        p_data = bytearray(len(raw_pixels))
        for idx, (r, g, b, a) in enumerate(raw_pixels):
            p_data[idx] = 255 if a < 128 else seen[(r, g, b)]
        pal = []
        for r, g, b in opaque_colors:
            pal.extend((r, g, b))
        pal.extend([0] * (256 * 3 - len(pal)))
        p_img = Image.new("P", rgba.size)
        p_img.putpalette(pal)
        p_img.putdata(p_data)
        p_img.info["transparency"] = 255
        return p_img

    rgb_q = rgba.convert("RGB").quantize(colors=255, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    p_data = bytearray(getattr(rgb_q, "get_flattened_data", rgb_q.getdata)())
    for idx, (_, _, _, a) in enumerate(raw_pixels):
        if a < 128:
            p_data[idx] = 255
    pal = rgb_q.getpalette() or []
    pal = (pal + [0] * (256 * 3))[: 256 * 3]
    pal[255 * 3 : 255 * 3 + 3] = [0, 0, 0]
    p_img = Image.new("P", rgba.size)
    p_img.putpalette(pal)
    p_img.putdata(p_data)
    p_img.info["transparency"] = 255
    return p_img


def _convert_b2w2_apng(apng_bytes: bytes, *, need_static: bool, need_animated: bool) -> tuple[bytes | None, bytes | None]:
    """Convierte un APNG de Bulbagarden 5b2 a PNG estático 96x96 (frame 0) y/o GIF animado recortado."""
    im = Image.open(io.BytesIO(apng_bytes))
    frames = []
    durations = []
    union_bbox = None

    for frame in ImageSequence.Iterator(im):
        rgba = frame.convert("RGBA")
        dur = frame.info.get("duration", im.info.get("duration", 100)) or 100
        dur_ms = max(20, int(round(dur / 10.0) * 10))
        b = rgba.getbbox()
        if b:
            if union_bbox is None:
                union_bbox = b
            else:
                union_bbox = (
                    min(union_bbox[0], b[0]),
                    min(union_bbox[1], b[1]),
                    max(union_bbox[2], b[2]),
                    max(union_bbox[3], b[3]),
                )
        frames.append(rgba)
        durations.append(dur_ms)

    if not frames:
        return None, None
    if union_bbox is None:
        union_bbox = (0, 0, im.width, im.height)

    static_bytes = None
    if need_static:
        f0 = frames[0]
        b0 = f0.getbbox() or union_bbox
        cropped0 = f0.crop(b0)
        w0, h0 = cropped0.size
        if w0 > 96 or h0 > 96:
            scale = min(96 / w0, 96 / h0)
            cropped0 = cropped0.resize((max(1, int(w0 * scale)), max(1, int(h0 * scale))), Image.NEAREST)
            w0, h0 = cropped0.size
        static_canvas = Image.new("RGBA", (96, 96), (0, 0, 0, 0))
        static_canvas.paste(cropped0, ((96 - w0) // 2, (96 - h0) // 2), cropped0)
        out_png = io.BytesIO()
        static_canvas.save(out_png, format="PNG", optimize=True)
        static_bytes = out_png.getvalue()

    anim_bytes = None
    if need_animated:
        gif_frames = [_rgba_frame_to_gif_palette(rgba.crop(union_bbox)) for rgba in frames]
        out_gif = io.BytesIO()
        gif_frames[0].save(
            out_gif,
            format="GIF",
            save_all=True,
            append_images=gif_frames[1:],
            duration=durations,
            loop=0,
            disposal=2,
            transparency=255,
        )
        anim_bytes = out_gif.getvalue()

    return static_bytes, anim_bytes


def _fetch_b2w2_override_entries() -> list[dict]:
    """Consulta la API de Bulbagarden Archives para listar los sprites 5b2 excluyendo Pokéstar/Pokéwood y las 6 formas ya bajadas."""
    entries = []
    for cat, is_back, is_shiny in _B2W2_CATEGORIES:
        members = []
        cmcontinue = None
        while True:
            params = {
                "action": "query",
                "list": "categorymembers",
                "cmtitle": cat,
                "cmlimit": "500",
                "format": "json",
            }
            if cmcontinue:
                params["cmcontinue"] = cmcontinue
            res = _http_get_json(f"{BULBAGARDEN_API}?{urllib.parse.urlencode(params)}")
            members.extend(m["title"] for m in res.get("query", {}).get("categorymembers", []))
            cmcontinue = res.get("continue", {}).get("cmcontinue")
            if not cmcontinue:
                break

        for title in members:
            if "5b2" not in title:
                continue
            if "Pokéstar" in title or "Pokestar" in title:
                continue
            m = re.match(r"^File:Spr (?:b )?5b2 (\d{3})([A-Z])?(?: ([mf]))?(?: s)?\.png$", title)
            if not m:
                continue
            nid = int(m.group(1))
            form_code = m.group(2)
            gender_code = m.group(3)
            if form_code and (nid, form_code) in _B2W2_SKIP_NEW_FORM_KEYS:
                continue
            if form_code:
                stems = _B2W2_FORM_SUFFIX_MAP.get((nid, form_code), [])
            elif gender_code == "f":
                stems = [f"female/{nid}"]
            else:
                stems = _B2W2_DEFAULT_FORM_MIRRORS.get(nid, [str(nid)])
            if not stems:
                continue
            entries.append({
                "title": title,
                "is_back": is_back,
                "is_shiny": is_shiny,
                "stems": stems,
            })

    # Resolver URLs en lotes de 50 títulos
    title_to_url = {}
    titles = [e["title"] for e in entries]
    for i in range(0, len(titles), 50):
        batch = titles[i : i + 50]
        params = {
            "action": "query",
            "titles": "|".join(batch),
            "prop": "imageinfo",
            "iiprop": "url",
            "format": "json",
        }
        res = _http_get_json(f"{BULBAGARDEN_API}?{urllib.parse.urlencode(params)}")
        for page in res.get("query", {}).get("pages", {}).values():
            t = page.get("title")
            ii = (page.get("imageinfo") or [{}])[0]
            if t and ii.get("url"):
                title_to_url[t] = ii["url"]

    for entry in entries:
        entry["url"] = title_to_url.get(entry["title"], "")
    return [e for e in entries if e["url"]]


def sync_b2w2_bulbagarden_overrides(
    sprites_root: Path,
    *,
    write_static: bool = True,
    write_animated: bool = True,
    workers: int = 6,
) -> dict:
    """Descarga los APNGs 5b2 reales desde Bulbagarden Archives y sobrescribe los archivos correspondientes en black-2*."""
    entries = _fetch_b2w2_override_entries()
    stats = {"entries": len(entries), "static_written": 0, "animated_written": 0, "failed": 0}

    def _process(entry: dict):
        apng_bytes = _http_get_bytes(entry["url"])
        if not apng_bytes:
            return False, 0, 0
        static_bytes, anim_bytes = _convert_b2w2_apng(
            apng_bytes,
            need_static=write_static,
            need_animated=write_animated,
        )
        s_count = 0
        a_count = 0
        static_base = sprites_root / ("black-2_shiny" if entry["is_shiny"] else "black-2")
        anim_base = sprites_root / ("black-2_animated_shiny" if entry["is_shiny"] else "black-2_animated")
        if entry["is_back"]:
            static_base = static_base / "back"
            anim_base = anim_base / "back"

        for stem in entry["stems"]:
            if write_static and static_bytes:
                dest_s = static_base / f"{stem}.png"
                dest_s.parent.mkdir(parents=True, exist_ok=True)
                dest_s.write_bytes(static_bytes)
                s_count += 1
            if write_animated and anim_bytes:
                dest_a = anim_base / f"{stem}.gif"
                dest_a.parent.mkdir(parents=True, exist_ok=True)
                dest_a.write_bytes(anim_bytes)
                a_count += 1
        return True, s_count, a_count

    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = {ex.submit(_process, e): e for e in entries}
        for fut in as_completed(futs):
            try:
                ok, s_cnt, a_cnt = fut.result()
                if ok:
                    stats["static_written"] += s_cnt
                    stats["animated_written"] += a_cnt
                else:
                    stats["failed"] += 1
            except Exception:
                stats["failed"] += 1
    return stats


class Command(BaseCommand):
    help = (
        "Espeja localmente de forma idempotente los sprites estáticos (.png) de Pokémon Negro a Pokémon Negro 2, "
        "descarga las 6 formas introducidas en B2W2 y aplica los sprites propios 5b2 desde Bulbagarden Archives."
    )

    def add_arguments(self, parser):
        parser.add_argument("--force", action="store_true", help="Sobrescribe archivos existentes y reaplica overrides 5b2.")
        parser.add_argument("--only-b2w2-overrides", action="store_true", help="Aplica únicamente los overrides 5b2 de Bulbagarden Archives.")
        parser.add_argument("--workers", type=int, default=8, help="Número de hilos para descargas HTTP.")

    def handle(self, *args, **options):
        force = options["force"]
        only_overrides = options["only_b2w2_overrides"]
        workers = max(1, int(options["workers"]))
        sprites_root = Path(settings.MEDIA_ROOT) / "pokemon" / "sprites"

        if not only_overrides:
            # Paso 1: Espejado local idempotente desde black y black_shiny (0 peticiones HTTP)
            pairs = [
                (sprites_root / "black", sprites_root / "black-2"),
                (sprites_root / "black_shiny", sprites_root / "black-2_shiny"),
            ]
            for src_dir, dest_dir in pairs:
                if not src_dir.exists():
                    self.stderr.write(self.style.ERROR(f"Directorio origen no encontrado: {src_dir}"))
                    return
                copied, skipped = _mirror_sprite_tree(src_dir, dest_dir, force=force)
                self.stdout.write(
                    self.style.SUCCESS(f"[OK] {dest_dir.name} (espejo): {copied} copiados, {skipped} omitidos.")
                )

            # Paso 2: Descarga selectiva de los 24 PNGs nuevos de las 6 formas de B2W2
            tasks = []
            for form_id, rel_stem in B2W2_NEW_FORMS:
                tasks.append((
                    f"{POKEAPI_GEN5_BASE}/{form_id}.png",
                    sprites_root / "black-2" / f"{rel_stem}.png",
                ))
                tasks.append((
                    f"{POKEAPI_GEN5_BASE}/back/{form_id}.png",
                    sprites_root / "black-2" / "back" / f"{rel_stem}.png",
                ))
                tasks.append((
                    f"{POKEAPI_GEN5_BASE}/shiny/{form_id}.png",
                    sprites_root / "black-2_shiny" / f"{rel_stem}.png",
                ))
                tasks.append((
                    f"{POKEAPI_GEN5_BASE}/back/shiny/{form_id}.png",
                    sprites_root / "black-2_shiny" / "back" / f"{rel_stem}.png",
                ))

            stats = {"downloaded": 0, "skipped": 0, "failed": 0}
            with ThreadPoolExecutor(max_workers=workers) as ex:
                futs = {ex.submit(_download_file, url, dest, force): (url, dest) for url, dest in tasks}
                for fut in as_completed(futs):
                    res = fut.result()
                    stats[res] += 1
                    if res == "failed":
                        url, dest = futs[fut]
                        self.stderr.write(self.style.ERROR(f"[FAIL] {url} -> {dest}"))

            self.stdout.write(
                self.style.SUCCESS(
                    f"[OK] Formas nuevas B2W2 (.png): {stats['downloaded']} descargados, "
                    f"{stats['skipped']} omitidos, {stats['failed']} fallidos."
                )
            )

        # Paso 3: Descargar y aplicar los sprites propios de B2W2 (5b2) desde Bulbagarden Archives
        if force or only_overrides:
            ov = sync_b2w2_bulbagarden_overrides(
                sprites_root,
                write_static=True,
                write_animated=False,
                workers=min(workers, 6),
            )
            self.stdout.write(
                self.style.SUCCESS(
                    f"[OK] Overrides B2W2 5b2 (.png): {ov['static_written']} escritos "
                    f"({ov['entries']} entradas, {ov['failed']} fallidas)."
                )
            )
