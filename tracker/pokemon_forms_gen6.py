"""
Gestión de formas alternativas canónicas introducidas en Generación 6 (Pokémon X y Pokémon Y).
Incluye estrictamente contenido oficial de X/Y:
- Vivillon (#666): 20 motivos (18 regionales + Fantasía + Poké Ball).
- Flabébé (#669), Floette (#670) y Florges (#671): 5 colores (sin Floette Flor Eterna).
- Furfrou (#676): Forma Salvaje + 9 cortes de Peluquería Poké.
- Aegislash (#681): Forma Escudo y Forma Filo.
- Pumpkaboo (#710) y Gourgeist (#711): 4 tamaños (Pequeño, Normal, Grande, Extragrande).
- Xerneas (#716): Forma Activa (colorida, por defecto) y Forma Relajada (apagada).
- Las 28 Megaevoluciones oficiales de Pokémon X/Y (10033..10060; excluyendo 10061..10063 y posteriores).
"""
from typing import Any, Dict, List


def _build_sprites(slug: str, rel_stem: str) -> Dict[str, Any]:
    from .pokemon_forms import _build_retro_form_sprites
    return _build_retro_form_sprites(slug, rel_stem)


def get_vivillon_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    clean_slug = (game_slug or "x").replace("_national", "")
    motifs = [
        ("meadow", "Motivo Floral", "666", "666", "Motivo base (Francia / partes de Europa occidental)."),
        ("polar", "Motivo Polar", "vivillon/polar", "666-polar", "Motivo de regiones septentrionales y frías."),
        ("tundra", "Motivo Tundra", "vivillon/tundra", "666-tundra", "Motivo de regiones árticas como Islandia y norte de Japón."),
        ("continental", "Motivo Continental", "vivillon/continental", "666-continental", "Motivo de Europa central, Corea y partes de Sudamérica."),
        ("garden", "Motivo Vergel", "vivillon/garden", "666-garden", "Motivo de Reino Unido, Irlanda y Nueva Zelanda."),
        ("elegant", "Motivo Oriental", "vivillon/elegant", "666-elegant", "Motivo mayoritario en Japón."),
        ("icy-snow", "Motivo Glacial", "vivillon/icy-snow", "666-icy-snow", "Motivo de Finlandia, Groenlandia y norte de Canadá."),
        ("modern", "Motivo Moderno", "vivillon/modern", "666-modern", "Motivo del centro y sureste de Estados Unidos."),
        ("marine", "Motivo Marino", "vivillon/marine", "666-marine", "Motivo de España, Portugal, Italia, Grecia y Chile."),
        ("archipelago", "Motivo Archipiélago", "vivillon/archipelago", "666-archipelago", "Motivo del Caribe, Florida y Sudáfrica."),
        ("high-plains", "Motivo Altiplano", "vivillon/high-plains", "666-high-plains", "Motivo del oeste de Estados Unidos y norte de México."),
        ("sandstorm", "Motivo Desierto", "vivillon/sandstorm", "666-sandstorm", "Motivo de Oriente Medio y el Cuerno de África."),
        ("river", "Motivo Oasis", "vivillon/river", "666-river", "Motivo de Australia, Egipto y sur de España/África."),
        ("monsoon", "Motivo Monzón", "vivillon/monsoon", "666-monsoon", "Motivo de India, Hong Kong y Taiwán."),
        ("savanna", "Motivo Pantano", "vivillon/savanna", "666-savanna", "Motivo de Brasil, Argentina, Uruguay y Perú."),
        ("sun", "Motivo Solar", "vivillon/sun", "666-sun", "Motivo de México, Centroamérica y norte de Australia."),
        ("ocean", "Motivo Océano", "vivillon/ocean", "666-ocean", "Motivo de Hawái e islas del Pacífico."),
        ("jungle", "Motivo Jungla", "vivillon/jungle", "666-jungle", "Motivo de regiones ecuatoriales (Colombia, Panamá, Sudeste Asiático)."),
        ("fancy", "Motivo Fantasía", "vivillon/fancy", "666-fancy", "Motivo especial repartido por evento conmemorativo de los 100 millones de intercambios en GTS."),
        ("poke-ball", "Motivo Poké Ball", "vivillon/poke-ball", "666-poke-ball", "Motivo especial repartido por evento oficial (Centro Pokémon de París y distribución global)."),
    ]
    forms = []
    for key, label, stem, home_stem, desc in motifs:
        is_event = key in ("fancy", "poke-ball")
        note_title = f"Evento especial • {label}" if is_event else f"Patrón regional • {label}"
        note_text = (
            desc
            if is_event
            else f"{desc} El motivo de Vivillon queda determinado por la región configurada en la consola Nintendo 3DS al iniciar la partida."
        )
        forms.append({
            "form_key": key,
            "name": label,
            "display_name": f"Vivillon ({label})",
            "category": "Pokémon Escamaposa",
            "primary_type": "bug",
            "primary_type_es": "Bicho",
            "secondary_type": "flying",
            "secondary_type_es": "Volador",
            **_build_sprites(clean_slug, stem),
            "sprite_modern": f"/media/pokemon/home/{home_stem}.png",
            "sprite_modern_shiny": f"/media/pokemon/home/shiny/{home_stem}.png",
            "notes": [
                {
                    "title": note_title,
                    "text": note_text,
                    "tag": "",
                    "icon": "/media/items/poke-ball.png" if key == "poke-ball" else "/media/items/rule-book.png",
                }
            ],
        })
    return forms


def _get_flabebe_line_forms(
    game_slug: str,
    nat_id: int,
    base_name: str,
    folder: str,
    category: str,
    desc_suffix: str,
) -> List[Dict[str, Any]]:
    clean_slug = (game_slug or "x").replace("_national", "")
    colors = [
        ("red", "Flor Roja", str(nat_id), str(nat_id), "Flores rojas en la Ruta 4 y Ruta 7."),
        ("yellow", "Flor Amarilla", f"{folder}/yellow", f"{nat_id}-yellow", "Flores amarillas en la Ruta 4, Ruta 7 y Safari Amistad."),
        ("orange", "Flor Naranja", f"{folder}/orange", f"{nat_id}-orange", "Flores amarillas/naranjas en la Ruta 4 y Ruta 7 (poco común)."),
        ("blue", "Flor Azul", f"{folder}/blue", f"{nat_id}-blue", "Flores moradas en la Ruta 7 y Safari Amistad."),
        ("white", "Flor Blanca", f"{folder}/white", f"{nat_id}-white", "Flores de la Ruta 4 y Ruta 7 (muy rara, 1 % de aparición)."),
    ]
    forms = []
    for key, label, stem, home_stem, loc_desc in colors:
        forms.append({
            "form_key": key,
            "name": label,
            "display_name": f"{base_name} ({label})",
            "category": category,
            "primary_type": "fairy",
            "primary_type_es": "Hada",
            "secondary_type": "",
            "secondary_type_es": "",
            **_build_sprites(clean_slug, stem),
            "sprite_modern": f"/media/pokemon/home/{home_stem}.png",
            "sprite_modern_shiny": f"/media/pokemon/home/shiny/{home_stem}.png",
            "notes": [
                {
                    "title": f"Color de flor • {label}",
                    "text": f"{loc_desc} {desc_suffix}",
                    "tag": label,
                    "icon": "/media/items/shiny-stone.png" if nat_id == 671 else "/media/items/rule-book.png",
                }
            ],
        })
    return forms


def get_flabebe_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    return _get_flabebe_line_forms(
        game_slug, 669, "Flabébé", "flabebe", "Pokémon Monoflor",
        "El color de la flor se hereda de la madre al criar y se mantiene al evolucionar.",
    )


def get_floette_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    return _get_flabebe_line_forms(
        game_slug, 670, "Floette", "floette", "Pokémon Monoflor",
        "Evoluciona de Flabébé al Nv. 19 conservando su color de flor (y en Safari Amistad de tipo Hada: Roja, Amarilla o Azul).",
    )


def get_florges_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    return _get_flabebe_line_forms(
        game_slug, 671, "Florges", "florges", "Pokémon Jardín",
        "Evoluciona de Floette usando una Piedra Día conservando el color de su flor.",
    )


def get_furfrou_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    clean_slug = (game_slug or "x").replace("_national", "")
    trims = [
        ("natural", "Forma Salvaje", "676", "676", "Aspecto natural de Furfrou al capturarlo o tras pasar 5 días sin recortar / guardarlo en el PC."),
        ("heart", "Corte Corazón", "furfrou/heart", "676-heart", "Disponible desde el inicio en la Peluquería Poké (Avenida Primavera, Ciudad Luminalia) por 500 ₽."),
        ("star", "Corte Estrella", "furfrou/star", "676-star", "Disponible desde el inicio en la Peluquería Poké de Ciudad Luminalia por 500 ₽."),
        ("diamond", "Corte Rombo", "furfrou/diamond", "676-diamond", "Disponible desde el inicio en la Peluquería Poké de Ciudad Luminalia por 500 ₽."),
        ("debutante", "Corte Señorita", "furfrou/debutante", "676-debutante", "Se desbloquea en la Peluquería Poké aumentando tu estilo en Ciudad Luminalia."),
        ("matron", "Corte Dama", "furfrou/matron", "676-matron", "Se desbloquea en la Peluquería Poké aumentando tu estilo en Ciudad Luminalia."),
        ("dandy", "Corte Caballero", "furfrou/dandy", "676-dandy", "Se desbloquea en la Peluquería Poké aumentando tu estilo en Ciudad Luminalia."),
        ("la-reine", "Corte Aristocrático", "furfrou/la-reine", "676-la-reine", "Se desbloquea en la Peluquería Poké con alto nivel de estilo en Ciudad Luminalia."),
        ("kabuki", "Corte Kabuki", "furfrou/kabuki", "676-kabuki", "Se desbloquea en la Peluquería Poké con alto nivel de estilo en Ciudad Luminalia."),
        ("pharaoh", "Corte Faraón", "furfrou/pharaoh", "676-pharaoh", "Se desbloquea en la Peluquería Poké al alcanzar el máximo nivel de estilo en Ciudad Luminalia."),
    ]
    forms = []
    for key, label, stem, home_stem, desc in trims:
        forms.append({
            "form_key": key,
            "name": label,
            "display_name": f"Furfrou ({label})",
            "category": "Pokémon Caniche",
            "primary_type": "normal",
            "primary_type_es": "Normal",
            "secondary_type": "",
            "secondary_type_es": "",
            **_build_sprites(clean_slug, stem),
            "sprite_modern": f"/media/pokemon/home/{home_stem}.png",
            "sprite_modern_shiny": f"/media/pokemon/home/shiny/{home_stem}.png",
            "notes": [
                {
                    "title": f"Peluquería Poké • {label}",
                    "text": desc,
                    "tag": label,
                    "icon": "/media/items/rule-book.png",
                }
            ],
        })
    return forms


def get_aegislash_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    clean_slug = (game_slug or "x").replace("_national", "")
    return [
        {
            "form_key": "shield",
            "name": "Forma Escudo",
            "display_name": "Aegislash (Forma Escudo)",
            "category": "Pokémon Espada Real",
            "primary_type": "steel",
            "primary_type_es": "Acero",
            "secondary_type": "ghost",
            "secondary_type_es": "Fantasma",
            **_build_sprites(clean_slug, "681"),
            "sprite_modern": "/media/pokemon/home/681.png",
            "sprite_modern_shiny": "/media/pokemon/home/shiny/681.png",
            "notes": [
                {
                    "title": "Cambio Táctico • Forma Escudo",
                    "text": "Forma defensiva por defecto (Defensa y Defensa Especial de 150). Vuelve a esta forma al utilizar Escudo Real en combate.",
                    "tag": "Forma Escudo",
                    "icon": "/media/items/dusk-stone.png",
                }
            ],
        },
        {
            "form_key": "blade",
            "name": "Forma Filo",
            "display_name": "Aegislash (Forma Filo)",
            "category": "Pokémon Espada Real",
            "primary_type": "steel",
            "primary_type_es": "Acero",
            "secondary_type": "ghost",
            "secondary_type_es": "Fantasma",
            **_build_sprites(clean_slug, "aegislash/blade"),
            "sprite_modern": "/media/pokemon/home/10026.png",
            "sprite_modern_shiny": "/media/pokemon/home/shiny/10026.png",
            "notes": [
                {
                    "title": "Cambio Táctico • Forma Filo",
                    "text": "Forma ofensiva en combate (Ataque y Ataque Especial de 150). Se activa automáticamente al ejecutar cualquier movimiento ofensivo.",
                    "tag": "Forma Filo",
                    "icon": "/media/items/dusk-stone.png",
                }
            ],
        },
    ]


def _get_pumpkaboo_line_forms(game_slug: str, nat_id: int, base_name: str, folder: str) -> List[Dict[str, Any]]:
    clean_slug = (game_slug or "x").replace("_national", "")
    ids_offset = 10027 if nat_id == 710 else 10030
    sizes = [
        ("average", "Tamaño Normal", str(nat_id), str(nat_id), "Tamaño equilibrado (más común en la Ruta 16 y Safari Amistad)."),
        ("small", "Tamaño Pequeño", f"{folder}/small", str(ids_offset), "Mayor Velocidad y menores PS base; aparece en la Ruta 16."),
        ("large", "Tamaño Grande", f"{folder}/large", str(ids_offset + 1), "Mayores PS y Ataque a cambio de menor Velocidad; aparece en la Ruta 16."),
        ("super", "Tamaño Extragrande", f"{folder}/super", str(ids_offset + 2), "Máximos PS y Ataque (el más raro en Ruta 16, 1 %); su grito es más grave."),
    ]
    forms = []
    for key, label, stem, home_stem, desc in sizes:
        forms.append({
            "form_key": key,
            "name": label,
            "display_name": f"{base_name} ({label})",
            "category": "Pokémon Calabaza",
            "primary_type": "ghost",
            "primary_type_es": "Fantasma",
            "secondary_type": "grass",
            "secondary_type_es": "Planta",
            **_build_sprites(clean_slug, stem),
            "sprite_modern": f"/media/pokemon/home/{home_stem}.png",
            "sprite_modern_shiny": f"/media/pokemon/home/shiny/{home_stem}.png",
            "notes": [
                {
                    "title": f"Variante de tamaño • {label}",
                    "text": f"{desc} El tamaño se hereda de la madre al criar y se conserva al evolucionar por intercambio.",
                    "tag": label,
                    "icon": "/media/items/rule-book.png",
                }
            ],
        })
    return forms


def get_pumpkaboo_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    return _get_pumpkaboo_line_forms(game_slug, 710, "Pumpkaboo", "pumpkaboo")


def get_gourgeist_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    return _get_pumpkaboo_line_forms(game_slug, 711, "Gourgeist", "gourgeist")


def get_xerneas_forms(game_slug: str = "x") -> List[Dict[str, Any]]:
    """
    Retorna las 2 formas oficiales de Xerneas (#716):
    1. Forma Activa (colorida, por defecto en cuadrícula, Game Hub y modal).
    2. Forma Relajada (astas azul celeste apagado, fuera de combate).
    """
    clean_slug = (game_slug or "x").replace("_national", "")
    return [
        {
            "form_key": "active",
            "name": "Forma Activa",
            "display_name": "Xerneas (Forma Activa)",
            "category": "Pokémon Creación",
            "primary_type": "fairy",
            "primary_type_es": "Hada",
            "secondary_type": "",
            "secondary_type_es": "",
            **_build_sprites(clean_slug, "716"),
            "sprite_modern": "/media/pokemon/home/716-active.png",
            "sprite_modern_shiny": "/media/pokemon/home/shiny/716-active.png",
            "notes": [
                {
                    "title": "Modo Activo (Combate)",
                    "text": "Forma que adopta Xerneas automáticamente al entrar en combate: sus astas y marcas brillan con los colores del arcoíris.",
                    "tag": "Forma Activa",
                    "icon": "/media/items/rule-book.png",
                }
            ],
        },
        {
            "form_key": "neutral",
            "name": "Forma Relajada",
            "display_name": "Xerneas (Forma Relajada)",
            "category": "Pokémon Creación",
            "primary_type": "fairy",
            "primary_type_es": "Hada",
            "secondary_type": "",
            "secondary_type_es": "",
            **_build_sprites(clean_slug, "xerneas/neutral"),
            "sprite_modern": "/media/pokemon/home/716-neutral.png",
            "sprite_modern_shiny": "/media/pokemon/home/shiny/716-neutral.png",
            "notes": [
                {
                    "title": "Modo Relajado (Fuera de combate)",
                    "text": "Forma oficial que muestra Xerneas fuera de combate (en el equipo, Poké Recreo y pantalla de resumen), con sus astas en tono azul celeste.",
                    "tag": "Forma Relajada",
                    "icon": "/media/items/rule-book.png",
                }
            ],
        },
    ]


# Las 28 Megaevoluciones oficiales obtenibles en Pokémon X y Pokémon Y (10033..10060)
# Formato: nat_id -> (base_meta, lista de formas Mega)
XY_MEGA_SPECIES_DATA: Dict[int, Dict[str, Any]] = {
    3: {
        "name": "Venusaur", "category": "Pokémon Semilla", "p": ("grass", "Planta"), "s": ("poison", "Veneno"),
        "megas": [("mega", "Mega-Venusaur", "mega/venusaur", 10033, ("grass", "Planta"), ("poison", "Veneno"), "Venusaurita", "venusaurite", "Entregada por el Profesor Ciprés si eliges a Bulbasaur, o a la venta en la Boutique de la Piedra (Ciudad Luminalia).")],
    },
    6: {
        "name": "Charizard", "category": "Pokémon Llama", "p": ("fire", "Fuego"), "s": ("flying", "Volador"),
        "megas": [
            ("mega-x", "Mega-Charizard X", "mega/charizard-x", 10034, ("fire", "Fuego"), ("dragon", "Dragón"), "Charizardita X", "charizardite-x", "Exclusiva de Pokémon X: entregada por el Profesor Ciprés con Charmander o en la Boutique de la Piedra (Ciudad Luminalia). Cambia a tipo Fuego / Dragón."),
            ("mega-y", "Mega-Charizard Y", "mega/charizard-y", 10035, ("fire", "Fuego"), ("flying", "Volador"), "Charizardita Y", "charizardite-y", "Exclusiva de Pokémon Y (requiere intercambio con Pokémon Y para usarla en Pokémon X)."),
        ],
    },
    9: {
        "name": "Blastoise", "category": "Pokémon Armazón", "p": ("water", "Agua"), "s": ("", ""),
        "megas": [("mega", "Mega-Blastoise", "mega/blastoise", 10036, ("water", "Agua"), ("", ""), "Blastoisita", "blastoisinite", "Entregada por el Profesor Ciprés si eliges a Squirtle, o a la venta en la Boutique de la Piedra (Ciudad Luminalia).")],
    },
    65: {
        "name": "Alakazam", "category": "Pokémon Psi", "p": ("psychic", "Psíquico"), "s": ("", ""),
        "megas": [("mega", "Mega-Alakazam", "mega/alakazam", 10037, ("psychic", "Psíquico"), ("", ""), "Alakazamita", "alakazite", "Cueva Reflejos (post-Liga, entre las 20:00 y las 21:00 tras mejorar el Mega-Aro en Ciudad Fluxus).")],
    },
    94: {
        "name": "Gengar", "category": "Pokémon Sombra", "p": ("ghost", "Fantasma"), "s": ("poison", "Veneno"),
        "megas": [("mega", "Mega-Gengar", "mega/gengar", 10038, ("ghost", "Fantasma"), ("poison", "Veneno"), "Gengarita", "gengarite", "Entregada por una bruja al noroeste de Ciudad Romantis.")],
    },
    115: {
        "name": "Kangaskhan", "category": "Pokémon Maternal", "p": ("normal", "Normal"), "s": ("", ""),
        "megas": [("mega", "Mega-Kangaskhan", "mega/kangaskhan", 10039, ("normal", "Normal"), ("", ""), "Kangaskhanita", "kangaskhanite", "Cueva Brillante (post-Liga, de 20:00 a 21:00 tras mejorar el Mega-Aro).")],
    },
    127: {
        "name": "Pinsir", "category": "Pokémon Escarabajo", "p": ("bug", "Bicho"), "s": ("", ""),
        "megas": [("mega", "Mega-Pinsir", "mega/pinsir", 10040, ("bug", "Bicho"), ("flying", "Volador"), "Pinsirita", "pinsirite", "Exclusiva de Pokémon X: Bosque de Novarte (post-Liga, de 20:00 a 21:00 tras mejorar el Mega-Aro). Gana tipo Volador.")],
    },
    130: {
        "name": "Gyarados", "category": "Pokémon Atrocidad", "p": ("water", "Agua"), "s": ("flying", "Volador"),
        "megas": [("mega", "Mega-Gyarados", "mega/gyarados", 10041, ("water", "Agua"), ("dark", "Siniestro"), "Gyaradosita", "gyaradosite", "Pueblo Mosaico (cascadas del sur, post-Liga, de 20:00 a 21:00). Cambia a tipo Agua / Siniestro.")],
    },
    142: {
        "name": "Aerodactyl", "category": "Pokémon Fósil", "p": ("rock", "Roca"), "s": ("flying", "Volador"),
        "megas": [("mega", "Mega-Aerodactyl", "mega/aerodactyl", 10042, ("rock", "Roca"), ("flying", "Volador"), "Aerodactylita", "aerodactylite", "Entregada por un científico en el Instituto Paleontológico de Pueblo Petroglifo.")],
    },
    150: {
        "name": "Mewtwo", "category": "Pokémon Genético", "p": ("psychic", "Psíquico"), "s": ("", ""),
        "megas": [
            ("mega-x", "Mega-Mewtwo X", "mega/mewtwo-x", 10043, ("psychic", "Psíquico"), ("fighting", "Lucha"), "Mewtwoita X", "mewtwonite-x", "Exclusiva de Pokémon X: obtenida en la Mazmorra Rara (Villa Pokémon) tras capturar a Mewtwo. Gana tipo Lucha."),
            ("mega-y", "Mega-Mewtwo Y", "mega/mewtwo-y", 10044, ("psychic", "Psíquico"), ("", ""), "Mewtwoita Y", "mewtwonite-y", "Exclusiva de Pokémon Y (requiere intercambio con Pokémon Y para usarla en Pokémon X)."),
        ],
    },
    181: {
        "name": "Ampharos", "category": "Pokémon Luz", "p": ("electric", "Eléctrico"), "s": ("", ""),
        "megas": [("mega", "Mega-Ampharos", "mega/ampharos", 10045, ("electric", "Eléctrico"), ("dragon", "Dragón"), "Ampharosita", "ampharosite", "Entregada por un anciano en una isla de la Bahía Azul. Gana tipo Dragón.")],
    },
    212: {
        "name": "Scizor", "category": "Pokémon Tenaza", "p": ("bug", "Bicho"), "s": ("steel", "Acero"),
        "megas": [("mega", "Mega-Scizor", "mega/scizor", 10046, ("bug", "Bicho"), ("steel", "Acero"), "Scizorita", "scizorite", "Gruta Helada (detrás de Abomasnow, post-Liga, de 20:00 a 21:00).")],
    },
    214: {
        "name": "Heracross", "category": "Pokémon Unicornio", "p": ("bug", "Bicho"), "s": ("fighting", "Lucha"),
        "megas": [("mega", "Mega-Heracross", "mega/heracross", 10047, ("bug", "Bicho"), ("fighting", "Lucha"), "Heracrossita", "heracronite", "Exclusiva de Pokémon Y (Bosque de Novarte, 20:00–21:00; requiere intercambio con Pokémon Y).")],
    },
    229: {
        "name": "Houndoom", "category": "Pokémon Siniestro", "p": ("dark", "Siniestro"), "s": ("fire", "Fuego"),
        "megas": [("mega", "Mega-Houndoom", "mega/houndoom", 10048, ("dark", "Siniestro"), ("fire", "Fuego"), "Houndoomita", "houndoominite", "Exclusiva de Pokémon Y (Ruta 16, 20:00–21:00; requiere intercambio con Pokémon Y aunque Houndour sea exclusivo de X).")],
    },
    248: {
        "name": "Tyranitar", "category": "Pokémon Coraza", "p": ("rock", "Roca"), "s": ("dark", "Siniestro"),
        "megas": [("mega", "Mega-Tyranitar", "mega/tyranitar", 10049, ("rock", "Roca"), ("dark", "Siniestro"), "Tyranitarita", "tyranitarite", "Exclusiva de Pokémon X: Gimnasio de Ciudad Relieve (post-Liga, de 20:00 a 21:00; Tyranitar es exclusivo de Y pero su megapiedra es de X).")],
    },
    257: {
        "name": "Blaziken", "category": "Pokémon Llameante", "p": ("fire", "Fuego"), "s": ("fighting", "Lucha"),
        "megas": [("mega", "Mega-Blaziken", "mega/blaziken", 10050, ("fire", "Fuego"), ("fighting", "Lucha"), "Blazikenita", "blazikenite", "Distribuida originalmente mediante evento Regalo Misterioso junto a Torchic en el lanzamiento de Pokémon X/Y.")],
    },
    282: {
        "name": "Gardevoir", "category": "Pokémon Envolvente", "p": ("psychic", "Psíquico"), "s": ("fairy", "Hada"),
        "megas": [("mega", "Mega-Gardevoir", "mega/gardevoir", 10051, ("psychic", "Psíquico"), ("fairy", "Hada"), "Gardevoirita", "gardevoirite", "Equipada en el Ralts que intercambia la Campeona Dianta en el Café Soleil (Ciudad Luminalia, post-Liga).")],
    },
    303: {
        "name": "Mawile", "category": "Pokémon Tramposo", "p": ("steel", "Acero"), "s": ("fairy", "Hada"),
        "megas": [("mega", "Mega-Mawile", "mega/mawile", 10052, ("steel", "Acero"), ("fairy", "Hada"), "Mawilita", "mawilite", "Palacio Cénit (P1, post-Liga, de 20:00 a 21:00).")],
    },
    306: {
        "name": "Aggron", "category": "Pokémon Coraza Férrea", "p": ("steel", "Acero"), "s": ("rock", "Roca"),
        "megas": [("mega", "Mega-Aggron", "mega/aggron", 10053, ("steel", "Acero"), ("", ""), "Aggronita", "aggronite", "Exclusiva de Pokémon Y (Gimnasio de Ciudad Relieve, 20:00–21:00; requiere intercambio con Pokémon Y aunque Aron sea exclusivo de X). Pasa a Acero puro.")],
    },
    308: {
        "name": "Medicham", "category": "Pokémon Meditador", "p": ("fighting", "Lucha"), "s": ("psychic", "Psíquico"),
        "megas": [("mega", "Mega-Medicham", "mega/medicham", 10054, ("fighting", "Lucha"), ("psychic", "Psíquico"), "Medichamita", "medichamite", "Ciudad Romantis (junto al pozo, post-Liga, de 20:00 a 21:00).")],
    },
    310: {
        "name": "Manectric", "category": "Pokémon Descarga", "p": ("electric", "Eléctrico"), "s": ("", ""),
        "megas": [("mega", "Mega-Manectric", "mega/manectric", 10055, ("electric", "Eléctrico"), ("", ""), "Manectricita", "manectite", "Exclusiva de Pokémon X: Ruta 16 (post-Liga, de 20:00 a 21:00; Electrike es exclusivo de Y pero su megapiedra es de X).")],
    },
    354: {
        "name": "Banette", "category": "Pokémon Marioneta", "p": ("ghost", "Fantasma"), "s": ("", ""),
        "megas": [("mega", "Mega-Banette", "mega/banette", 10056, ("ghost", "Fantasma"), ("", ""), "Banettita", "banettite", "Estancia Vacua en la Ruta 22 (post-Liga, de 20:00 a 21:00).")],
    },
    359: {
        "name": "Absol", "category": "Pokémon Catástrofe", "p": ("dark", "Siniestro"), "s": ("", ""),
        "megas": [("mega", "Mega-Absol", "mega/absol", 10057, ("dark", "Siniestro"), ("", ""), "Absolita", "absolite", "Entregada por Serena/Kalm tras combatir en Ciudad Batik (post-Liga).")],
    },
    445: {
        "name": "Garchomp", "category": "Pokémon Mach", "p": ("dragon", "Dragón"), "s": ("ground", "Tierra"),
        "megas": [("mega", "Mega-Garchomp", "mega/garchomp", 10058, ("dragon", "Dragón"), ("ground", "Tierra"), "Garchompita", "garchompite", "Calle Victoria (junto a la torre destruida, post-Liga, de 20:00 a 21:00).")],
    },
    448: {
        "name": "Lucario", "category": "Pokémon Aura", "p": ("fighting", "Lucha"), "s": ("steel", "Acero"),
        "megas": [("mega", "Mega-Lucario", "mega/lucario", 10059, ("fighting", "Lucha"), ("steel", "Acero"), "Lucarita", "lucarionite", "Equipada en el Lucario que regala Corelia en la Torre Maestra (Ciudad Yantra).")],
    },
    460: {
        "name": "Abomasnow", "category": "Pokémon Árbol Nieve", "p": ("grass", "Planta"), "s": ("ice", "Hielo"),
        "megas": [("mega", "Mega-Abomasnow", "mega/abomasnow", 10060, ("grass", "Planta"), ("ice", "Hielo"), "Abomasnowita", "abomasite", "Entregada por el Abomasnow de la Gruta Helada tras derrotar al Team Flare.")],
    },
}


def get_xy_mega_forms(national_number: int, game_slug: str = "x") -> List[Dict[str, Any]]:
    """Retorna la forma base + Megaevolución(es) oficiales de X/Y para la especie indicada."""
    spec = XY_MEGA_SPECIES_DATA.get(national_number)
    if not spec:
        return []
    clean_slug = (game_slug or "x").replace("_national", "")
    p_en, p_es = spec["p"]
    s_en, s_es = spec["s"]
    forms = [
        {
            "form_key": "normal",
            "name": "Forma Normal",
            "display_name": spec["name"],
            "category": spec["category"],
            "primary_type": p_en,
            "primary_type_es": p_es,
            "secondary_type": s_en,
            "secondary_type_es": s_es,
            **_build_sprites(clean_slug, str(national_number)),
            "sprite_modern": f"/media/pokemon/home/{national_number}.png",
            "sprite_modern_shiny": f"/media/pokemon/home/shiny/{national_number}.png",
            "notes": [
                {
                    "title": "Forma Base",
                    "text": f"Forma estándar de {spec['name']}. Puede megaevolucionar en combate al equipar su megapiedra y contar con el Mega-Aro.",
                    "tag": "",
                    "icon": "",
                }
            ],
        }
    ]
    for f_key, m_name, stem, home_id, mp, ms, stone_es, stone_slug, desc in spec["megas"]:
        forms.append({
            "form_key": f_key,
            "name": m_name,
            "display_name": m_name,
            "category": spec["category"],
            "primary_type": mp[0],
            "primary_type_es": mp[1],
            "secondary_type": ms[0],
            "secondary_type_es": ms[1],
            **_build_sprites(clean_slug, stem),
            "sprite_modern": f"/media/pokemon/home/{home_id}.png",
            "sprite_modern_shiny": f"/media/pokemon/home/shiny/{home_id}.png",
            "type": "item",
            "summary": f"{stone_es}: {desc}",
            "badge_label": "Megapiedra",
            "badge_color": "purple",
            "locations": [
                {
                    "name": stone_es,
                    "location": stone_es,
                    "method": desc,
                    "rate": "",
                }
            ],
            "mega_stone_slug": stone_slug,
            "mega_stone_name": stone_es,
            "notes": [
                {
                    "title": f"Megaevolución • {stone_es}",
                    "text": desc,
                    "tag": "",
                    "icon": f"/media/items/{stone_slug}.png",
                }
            ],
        })
    return forms


def get_xy_mega_stones_catalog(game_slug: str = "x") -> List[Dict[str, Any]]:
    """
    Retorna el catálogo plano de las 28 Megaevoluciones / Megapiedras oficiales de Pokémon X/Y,
    con sprites (retro/moderno y normal/shiny), icono de megapiedra y disponibilidad por versión.
    """
    clean_slug = (game_slug or "x").replace("_national", "")
    catalog: List[Dict[str, Any]] = []
    for nat_num in sorted(XY_MEGA_SPECIES_DATA.keys()):
        spec = XY_MEGA_SPECIES_DATA[nat_num]
        for f_key, m_name, stem, home_id, mp, ms, stone_es, stone_slug, desc in spec["megas"]:
            desc_lower = desc.lower()
            if "evento" in desc_lower or "regalo misterioso" in desc_lower:
                version_group = "event"
                availability_label = "Evento"
            elif "exclusiva de pokémon y" in desc_lower:
                version_group = "y_only"
                availability_label = "Exclusiva Y"
            elif "exclusiva de pokémon x" in desc_lower:
                version_group = "x_only"
                availability_label = "Exclusiva X"
            else:
                version_group = "both"
                availability_label = "X / Y"

            if clean_slug == "y":
                is_obtainable = version_group in ("both", "y_only")
            else:
                is_obtainable = version_group in ("both", "x_only")

            catalog.append({
                "national_number": nat_num,
                "species_name": spec["name"],
                "form_key": f_key,
                "display_name": m_name,
                "stone_slug": stone_slug,
                "stone_name": stone_es,
                "stone_icon": f"/media/items/{stone_slug}.png",
                "description": desc,
                "version_group": version_group,
                "availability_label": availability_label,
                "is_obtainable_in_game": is_obtainable,
                **_build_sprites(clean_slug, stem),
                "sprite_modern": f"/media/pokemon/home/{home_id}.png",
                "sprite_modern_shiny": f"/media/pokemon/home/shiny/{home_id}.png",
            })
    return catalog


def adapt_inherited_forms_for_kalos(national_number: int, forms: List[Dict[str, Any]], game_slug: str = "x") -> List[Dict[str, Any]]:
    """
    Higiene toponímica (Invariante 1): adapta notas, resúmenes y ubicaciones de formas
    heredadas de Gen 3–5 al contexto canónico de Kalos (Pokémon X/Y) y Banco de Pokémon.
    """
    if not forms:
        return forms

    kalos_bank_loc = [{"area": "Banco de Pokémon / Poké Trasladador", "method": "Transferencia desde 5.ª generación (Banco de Pokémon)"}]
    kalos_bank_meta = {
        "obtaining_type": "transfer",
        "badge_label": "Banco de Pokémon",
        "badge_color": "amber",
        "summary": "No aparece en estado salvaje en Kalos. Se obtiene transfiriéndolo desde 5.ª Generación mediante el Banco de Pokémon y el Poké Trasladador.",
        "locations": kalos_bank_loc,
    }

    if national_number == 386:  # Deoxys
        for f in forms:
            f.update(kalos_bank_meta)
            f["notes"] = [{
                "title": "Instituto Paleontológico (Pueblo Petroglifo)",
                "text": "En Pokémon X/Y puedes alternar libremente entre las 4 formas de Deoxys tocando los meteoritos expuestos en el Instituto Paleontológico de Pueblo Petroglifo.",
                "tag": "Meteoritos",
                "icon": "/media/items/rule-book.png",
            }]
    elif national_number in (412, 413):  # Burmy / Wormadam (salvaje en Ruta 3)
        for f in forms:
            f["obtaining_type"] = "wild"
            f["badge_label"] = "Salvaje"
            f["badge_color"] = "emerald"
            if national_number == 412:
                f["summary"] = "Burmy aparece en la Ruta 3 (emboscadas en árboles) y cambia de tronco según el terreno del último combate (hierba/árboles, cuevas/arena o edificios)."
                f["locations"] = [{"area": "Ruta 3", "method": "Emboscada en árboles / Crianza"}]
            else:
                f["summary"] = "Evoluciona de Burmy hembra al Nv. 20 fijando permanentemente el tronco y tipo secundario del último combate."
                f["locations"] = []
    elif national_number == 421:  # Cherrim
        for f in forms:
            f.update(kalos_bank_meta)
    elif national_number in (422, 423):  # Shellos / Gastrodon (Mar Oeste en Safari Amistad Tierra)
        for f in forms:
            if f.get("form_key") == "west":
                f["obtaining_type"] = "wild" if national_number == 423 else "wild"
                f["badge_label"] = "Safari Amistad"
                f["badge_color"] = "emerald"
                f["summary"] = "Gastrodon Mar Oeste aparece en el Safari Amistad de tipo Tierra (Ciudad Batik); Shellos Mar Oeste se obtiene criándolo en la Guardería de la Ruta 7."
                f["locations"] = (
                    [{"area": "Ciudad Batik (Safari Amistad)", "method": "Safari Amistad (Tipo Tierra)"}]
                    if national_number == 423 else
                    [{"area": "Ruta 7 (Guardería Pokémon)", "method": "Crianza de Gastrodon (Mar Oeste)"}]
                )
            else:
                f.update(kalos_bank_meta)
                f["summary"] = "La variante Mar Este no aparece en el Safari Amistad de Kalos; requiere transferencia mediante Banco de Pokémon desde 5.ª Generación."
    elif national_number == 479:  # Rotom
        rotom_moves = {
            "heat": "Sofoco",
            "wash": "Hidrobomba",
            "frost": "Ventisca",
            "fan": "Tajo Aéreo",
            "mow": "Lluevehojas",
        }
        for f in forms:
            f_key = f.get("form_key", "normal")
            move_name = rotom_moves.get(f_key, "")
            for n in f.get("notes", []):
                n["title"] = "Laboratorio del Profesor Ciprés"
                n["tag"] = "Formas"
                if f_key == "normal":
                    n["text"] = (
                        "Examina las cajas de electrodomésticos en la P2 del Laboratorio del Profesor Ciprés "
                        "(Ciudad Luminalia) llevando a Rotom en el equipo para volver a su forma normal "
                        "(Eléctrico/Fantasma). Al revertirla, olvida el movimiento exclusivo de electrodoméstico."
                    )
                else:
                    move_clause = f" Al adoptar esta forma aprende su movimiento exclusivo: {move_name}." if move_name else ""
                    n["text"] = (
                        f"Examina las cajas de electrodomésticos en la P2 del Laboratorio del Profesor Ciprés "
                        f"(Ciudad Luminalia) llevando a Rotom en el equipo para cambiar a {f.get('name', 'esta forma')} "
                        f"({f.get('primary_type_es', 'Eléctrico')}/{f.get('secondary_type_es', '')}).{move_clause}"
                    )
                n["icon"] = "/media/items/rule-book.png"
    elif national_number == 487:  # Giratina
        for f in forms:
            f.update(kalos_bank_meta)
            for n in f.get("notes", []):
                n["title"] = "Griseosfera • Cueva Desenlace"
                n["text"] = "La Griseosfera se encuentra en la sala de Zygarde en la Cueva Desenlace (post-Liga). Al equiparla a Giratina adopta su Forma Origen."
    elif national_number == 492:  # Shaymin
        for f in forms:
            f.update(kalos_bank_meta)
            for n in f.get("notes", []):
                n["title"] = "Gracídea • Pueblo Fresco"
                n["text"] = "Una chica en el Centro Pokémon de Pueblo Fresco entrega la Gracídea al llevar a Shaymin en el equipo para cambiar a Forma Cielo durante el día."
    elif national_number == 550:  # Basculin
        for f in forms:
            f["obtaining_type"] = "wild"
            f["badge_label"] = "Salvaje"
            f["badge_color"] = "emerald"
            if f.get("form_key") == "red":
                f["summary"] = "Forma Raya Roja: pescable con Caña Buena y Supercaña en la Ruta 15, Ruta 16, Ruta 21 y Pueblo Fresco (común en Pokémon X)."
            else:
                f["summary"] = "Forma Raya Azul: pescable con Caña Buena y Supercaña en la Ruta 15, Ruta 16, Ruta 21 y Pueblo Fresco (más rara en Pokémon X)."
            f["locations"] = [
                {"area": "Ruta 15 / Ruta 16 / Ruta 21 / Pueblo Fresco", "method": "Caña Buena / Supercaña"}
            ]
    elif national_number == 555:  # Darmanitan
        for f in forms:
            f.update(kalos_bank_meta)
    elif national_number in (585, 586):  # Deerling / Sawsbuck
        for f in forms:
            if f.get("form_key") == "spring":
                f["obtaining_type"] = "wild"
                f["badge_label"] = "Safari Amistad"
                f["badge_color"] = "emerald"
                f["summary"] = "En Kalos no existe ciclo de estaciones; Sawsbuck Forma Primavera aparece en el Safari Amistad (Tipo Planta) y Deerling Primavera se obtiene por crianza."
                f["locations"] = (
                    [{"area": "Ciudad Batik (Safari Amistad)", "method": "Safari Amistad (Tipo Planta)"}]
                    if national_number == 586 else
                    [{"area": "Ruta 7 (Guardería Pokémon)", "method": "Crianza de Sawsbuck (Primavera)"}]
                )
            else:
                f.update(kalos_bank_meta)
                f["summary"] = "Sin ciclo estacional en Kalos; esta forma estacional requiere transferirla desde 5.ª Generación mediante Banco de Pokémon (se hereda por crianza)."
    elif national_number in (641, 642, 645):  # Fuerzas de la Naturaleza
        for f in forms:
            f.update(kalos_bank_meta)
            for n in f.get("notes", []):
                n["title"] = "Espejo Veraz • Cueva Reflejos"
                n["text"] = "Una científica en la Cueva Reflejos entrega el Espejo Veraz al llevar a Tornadus, Thundurus o Landorus en el equipo para alternar entre Forma Avatar y Forma Tótem."
    elif national_number == 646:  # Kyurem
        for f in forms:
            f.update(kalos_bank_meta)
            for n in f.get("notes", []):
                n["title"] = "Punta ADN • Ciudad Batik"
                n["text"] = "Una mujer en una casa al noreste de Ciudad Batik entrega la Punta ADN al mostrarle a Kyurem para fusionarlo con Zekrom o Reshiram."
    elif national_number in (647, 648):  # Keldeo / Meloetta
        for f in forms:
            f.update(kalos_bank_meta)
            move_name = "Sable Místico" if national_number == 647 else "Canto Arcaico"
            for n in f.get("notes", []):
                n["title"] = f"Tutor de {move_name} • Pueblo Fresco"
                n["text"] = f"El tutor de movimientos de Pueblo Fresco enseña {move_name} para activar el cambio de forma."
    elif national_number == 649:  # Genesect
        for f in forms:
            f.update(kalos_bank_meta)
            for n in f.get("notes", []):
                n["title"] = "Cartuchos • Instituto Paleontológico"
                n["text"] = "Un Montañero del Instituto Paleontológico (Pueblo Petroglifo) entrega los 4 cartuchos elementales al mostrarle a Genesect."

    return forms
