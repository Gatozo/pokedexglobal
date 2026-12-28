"""
Metadatos oficiales y estructura de las cámaras de Unown para Johto (Ruinas Alfa) y Archi7 (Ruinas Sete).
"""

JOHTO_UNOWN_CHAMBERS = {
    "kabuto": {
        "key": "kabuto",
        "name": "Cámara de Kabuto (Ruinas Alfa)",
        "chamber_title": "Kabuto",
        "access": "Entrada principal",
        "letters": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j", "k"],
        "secret_requirement": "Usar Cuerda Huida (Escape Rope) frente a la inscripción trasera.",
        "secret_rewards": ["Baya Meloc", "Baya Milagro", "Polvoenergía", "Raíz Energía"],
        "badge_class": "bg-amber-100 text-amber-900 border-amber-950",
    },
    "omanyte": {
        "key": "omanyte",
        "name": "Cámara de Omanyte (Ruinas Alfa)",
        "chamber_title": "Omanyte",
        "access": "Noreste (Requiere Surf)",
        "letters": ["l", "m", "n", "o", "p", "q", "r"],
        "secret_requirement": "Usar Piedra Agua (Water Stone) frente a la inscripción trasera.",
        "secret_rewards": ["Polvoestelar", "Fragmento Estrella", "Agua Mística", "Baya Misterio"],
        "badge_class": "bg-sky-100 text-sky-900 border-sky-950",
    },
    "aerodactyl": {
        "key": "aerodactyl",
        "name": "Cámara de Aerodactyl (Ruinas Alfa)",
        "chamber_title": "Aerodactyl",
        "access": "Suroeste (Vía Cueva Unión)",
        "letters": ["s", "t", "u", "v", "w"],
        "secret_requirement": "Usar Destello (Flash) frente a la inscripción trasera.",
        "secret_rewards": ["Polvoenergía", "Raíz Energía", "Polvocoraje", "Hierba Revivir"],
        "badge_class": "bg-violet-100 text-violet-900 border-violet-950",
    },
    "ho_oh": {
        "key": "ho_oh",
        "name": "Cámara de Ho-Oh (Ruinas Alfa)",
        "chamber_title": "Ho-Oh",
        "access": "Noroeste (Cueva Unión con Surf + Fuerza)",
        "letters": ["x", "y", "z"],
        "secret_requirement": "Llevar a Ho-Oh en la 1.ª posición de tu equipo frente a la pared.",
        "secret_rewards": ["Baya Milagro", "Carbón", "Baya Misterio", "Ceniza Sagrada"],
        "badge_class": "bg-rose-100 text-rose-900 border-rose-950",
    }
}

HGSS_UNOWN_CHAMBERS = {
    "kabuto": {
        "key": "kabuto",
        "name": "Cámara de Kabuto (Ruinas Alfa)",
        "chamber_title": "Kabuto",
        "access": "Entrada principal (Noreste / Ruta 36 - Sin MOs)",
        "letters": ["a", "b", "c", "d", "e", "f", "g", "h", "i", "j"],
        "secret_requirement": "Usar Cuerda Huida (Escape Rope) frente a la inscripción trasera.",
        "secret_rewards": ["Baya Meloc", "Baya Zreza", "Polvoenergía", "Baya Aranja"],
        "badge_class": "bg-amber-100 text-amber-900 border-amber-950",
    },
    "aerodactyl": {
        "key": "aerodactyl",
        "name": "Cámara de Aerodactyl (Ruinas Alfa)",
        "chamber_title": "Aerodactyl",
        "access": "Sureste (Ruta 32 / Estanque sur - Requiere Surf)",
        "letters": ["r", "s", "t", "u", "v"],
        "secret_requirement": "Usar Destello (Flash) frente a la inscripción trasera.",
        "secret_rewards": ["Raíz Energía", "Polvocoraje", "Hierba Revivir", "Baya Perasi"],
        "badge_class": "bg-violet-100 text-violet-900 border-violet-950",
    },
    "omanyte": {
        "key": "omanyte",
        "name": "Cámara de Omanyte (Ruinas Alfa)",
        "chamber_title": "Omanyte",
        "access": "Suroeste (Vía Cueva Unión S1/S2 - Requiere Surf + Fuerza)",
        "letters": ["k", "l", "m", "n", "o", "p", "q"],
        "secret_requirement": "Usar Piedra Agua (Water Stone) frente a la inscripción trasera.",
        "secret_rewards": ["Agua Mística", "Fragmento Estrella", "Polvoestelar", "Baya Safre"],
        "badge_class": "bg-sky-100 text-sky-900 border-sky-950",
    },
    "ho_oh": {
        "key": "ho_oh",
        "name": "Cámara de Ho-Oh (Ruinas Alfa)",
        "chamber_title": "Ho-Oh",
        "access": "Noroeste (Vía Cueva Unión S1 - Requiere Surf)",
        "letters": ["w", "x", "y", "z"],
        "secret_requirement": "Llevar a Ho-Oh de acompañante en la 1.ª posición del equipo frente a la pared.",
        "secret_rewards": ["Ceniza Sagrada", "Carbón", "Seguro Debilidad", "Baya Zanama"],
        "badge_class": "bg-rose-100 text-rose-900 border-rose-950",
    },
    "secret_entrance": {
        "key": "secret_entrance",
        "name": "Sala Secreta de Entrada (Ruinas Alfa)",
        "chamber_title": "Sala Secreta (!, ?)",
        "access": "Entrada principal (Descenso secreto en el suelo tras las 26 formas A-Z y 4 salas secretas)",
        "letters": ["exclamation", "question"],
        "secret_requirement": "Requiere haber capturado las 26 formas alfabéticas (A-Z) y haber resuelto las 4 salas secretas tras los rompecabezas para abrir la trampilla en el suelo de la entrada.",
        "badge_class": "bg-teal-100 text-teal-900 border-teal-950",
        "rates": {"exclamation": "50%", "question": "50%"},
    }
}

TANOBY_UNOWN_CHAMBERS = {
    "anemuna": {
        "key": "anemuna",
        "name": "Cámara Anémuna (Ruinas Sete)",
        "chamber_title": "Anémuna",
        "access": "Islote 1 (Sureste de Isla Sétima)",
        "letters": ["a", "question"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-amber-100 text-amber-900 border-amber-950",
        "rates": {"a": "99%", "question": "1%"},
    },
    "tulipdos": {
        "key": "tulipdos",
        "name": "Cámara Tulipdos (Ruinas Sete)",
        "chamber_title": "Tulipdos",
        "access": "Islote 2 (Al sur de Isla Sétima)",
        "letters": ["c", "d", "h", "u", "o"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-emerald-100 text-emerald-900 border-emerald-950",
        "rates": {"c": "50%", "d": "30%", "h": "14%", "u": "5%", "o": "1%"},
    },
    "trisante": {
        "key": "trisante",
        "name": "Cámara Trisante (Ruinas Sete)",
        "chamber_title": "Trisante",
        "access": "Islote 3 (Al sur de Isla Sétima)",
        "letters": ["n", "s", "i", "e"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-sky-100 text-sky-900 border-sky-950",
        "rates": {"n": "60%", "s": "30%", "i": "8%", "e": "2%"},
    },
    "quarciso": {
        "key": "quarciso",
        "name": "Cámara Quarciso (Ruinas Sete)",
        "chamber_title": "Quarciso",
        "access": "Islote 4 (Al sur de Isla Sétima)",
        "letters": ["p", "j", "l", "r", "q"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-purple-100 text-purple-900 border-purple-950",
        "rates": {"p": "40%", "j": "20%", "l": "20%", "r": "14%", "q": "6%"},
    },
    "hibinca": {
        "key": "hibinca",
        "name": "Cámara Hibinca (Ruinas Sete)",
        "chamber_title": "Hibinca",
        "access": "Islote 5 (Al sur de Isla Sétima)",
        "letters": ["y", "g", "t", "f", "k"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-rose-100 text-rose-900 border-rose-950",
        "rates": {"y": "40%", "g": "25%", "t": "20%", "f": "13%", "k": "2%"},
    },
    "seiris": {
        "key": "seiris",
        "name": "Cámara Seiris (Ruinas Sete)",
        "chamber_title": "Seiris",
        "access": "Islote 6 (Al sur de Isla Sétima)",
        "letters": ["v", "w", "x", "m", "b"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-indigo-100 text-indigo-900 border-indigo-950",
        "rates": {"v": "50%", "w": "30%", "x": "10%", "m": "8%", "b": "2%"},
    },
    "pasiete": {
        "key": "pasiete",
        "name": "Cámara Pasiete (Ruinas Sete)",
        "chamber_title": "Pasiete",
        "access": "Islote 7 (Al norte de Seiris)",
        "letters": ["z", "exclamation"],
        "secret_requirement": "Resolver el acertijo de la Llave Sete con Fuerza en Cañón Sétano para desbloquear las cámaras.",
        "badge_class": "bg-teal-100 text-teal-900 border-teal-950",
        "rates": {"z": "99%", "exclamation": "1%"},
    },
}

SINNOH_UNOWN_CHAMBERS = {
    "friend": {
        "key": "friend",
        "name": "Ruinas Sosiego (Ruta Central FRIEND)",
        "chamber_title": "Ruta FRIEND",
        "access": "Entrada principal y descenso central (Plantas P1 a S5)",
        "letters": ["f", "r", "i", "e", "n", "d"],
        "secret_requirement": "Seguir la secuencia de escaleras de la inscripción de la entrada (Arriba-Der, Abajo-Izq, Arriba-Der, Arriba-Izq, Arriba-Izq, Abajo-Izq). Cada nivel alberga exclusivamente una de las 6 letras que deletrean FRIEND.",
        "badge_class": "bg-amber-100 text-amber-900 border-amber-950",
        "rates": {"f": "100%", "r": "100%", "i": "100%", "e": "100%", "n": "100%", "d": "100%"},
    },
    "dead_ends": {
        "key": "dead_ends",
        "name": "Ruinas Sosiego (Salas Sin Salida)",
        "chamber_title": "Secundarias",
        "access": "Bifurcaciones y escaleras secundarias que no siguen la ruta FRIEND",
        "letters": ["a", "b", "c", "g", "h", "j", "k", "l", "m", "o", "p", "q", "s", "t", "u", "v", "w", "x", "y", "z"],
        "secret_requirement": "Desviarse del camino principal hacia salas sin salida. En estos pasadizos cerrados habitan aleatoriamente las 20 letras restantes del abecedario.",
        "badge_class": "bg-sky-100 text-sky-900 border-sky-950",
        "rates": {l: "5%" for l in ["a", "b", "c", "g", "h", "j", "k", "l", "m", "o", "p", "q", "s", "t", "u", "v", "w", "x", "y", "z"]},
    },
    "secret": {
        "key": "secret",
        "name": "Ruinas Sosiego (Cámara Superior Secreta)",
        "chamber_title": "Cám. Superior",
        "access": "Acceso exclusivo conectando a través del Túnel Ruinamaniaco (Ruta 214)",
        "letters": ["exclamation", "question"],
        "secret_requirement": "El Ruinamaniaco en la Ruta 214 va excavando su túnel conforme capturas letras. Al registrar las 26 formas alfabéticas (A-Z), el túnel conecta con el piso superior secreto de las Ruinas Sosiego.",
        "badge_class": "bg-purple-100 text-purple-900 border-purple-950",
        "rates": {"exclamation": "50%", "question": "50%"},
    },
}

# Alias retrocompatible
UNOWN_CHAMBERS = JOHTO_UNOWN_CHAMBERS

GEN2_LEGIT_SHINY_LETTERS = {"i", "v"}


def get_game_unown_chambers(game_slug: str = "gold"):
    """Retorna el diccionario de cámaras correspondiente al juego actual."""
    from .catalog_service import get_game_generation

    clean_slug = (game_slug or "gold").replace("_national", "")
    if clean_slug in ["firered", "leafgreen"]:
        return TANOBY_UNOWN_CHAMBERS
    if clean_slug in ["diamond", "pearl", "platinum", "brilliant-diamond", "shining-pearl"]:
        return SINNOH_UNOWN_CHAMBERS
    if clean_slug in ["heartgold", "soulsilver"]:
        return HGSS_UNOWN_CHAMBERS
    if clean_slug in ["gold", "silver", "crystal"]:
        return JOHTO_UNOWN_CHAMBERS
    if get_game_generation(clean_slug) >= 3:
        return {}
    return JOHTO_UNOWN_CHAMBERS


def get_unown_catalog(game_slug: str = "gold"):
    """
    Retorna la lista de las 26 formas de Unown (Gen 2) o 28 formas (Gen 3+) con información de cámara,
    sprites locales de 56x56 / DS, iconos y particularidad shiny de Gen 2.
    """
    from .catalog_service import get_game_generation

    clean_slug = (game_slug or "gold").replace("_national", "")
    gen = get_game_generation(clean_slug)
    is_tanoby = clean_slug in ["firered", "leafgreen"]
    is_sinnoh = clean_slug in ["diamond", "pearl", "platinum", "brilliant-diamond", "shining-pearl"]
    is_hoenn = clean_slug in ["ruby", "sapphire", "emerald"]
    is_hgss = clean_slug in ["heartgold", "soulsilver"]
    is_unova = clean_slug in ["black", "white", "black-2", "white-2"]
    is_kalos = clean_slug in ["x", "y"]
    is_gen3_plus = is_hoenn or is_tanoby or is_sinnoh or is_hgss or is_unova or is_kalos or gen >= 3

    if is_kalos or is_unova:
        sprite_slug = clean_slug
    elif is_hgss:
        sprite_slug = clean_slug
    elif is_sinnoh:
        sprite_slug = clean_slug if clean_slug in ["diamond", "pearl"] else "diamond"
    elif is_gen3_plus:
        sprite_slug = "ruby"
    else:
        sprite_slug = clean_slug if clean_slug in ["gold", "silver", "crystal"] else "gold"

    if is_tanoby:
        chambers = TANOBY_UNOWN_CHAMBERS
    elif is_sinnoh:
        chambers = SINNOH_UNOWN_CHAMBERS
    elif is_hgss:
        chambers = HGSS_UNOWN_CHAMBERS
    elif is_hoenn or is_unova or gen >= 6:
        chambers = {}
    else:
        chambers = JOHTO_UNOWN_CHAMBERS

    catalog = []
    chamber_by_letter = {}
    for ch_key, ch_data in chambers.items():
        for l in ch_data["letters"]:
            chamber_by_letter[l] = ch_data

    letters = [chr(code) for code in range(ord('a'), ord('z') + 1)]
    if is_gen3_plus:
        letters.extend(["exclamation", "question"])

    fallback_chamber = list(chambers.values())[0] if chambers else None

    for letter in letters:
        ch = chamber_by_letter.get(letter, fallback_chamber)
        if letter == "exclamation":
            display = "Unown [!]"
        elif letter == "question":
            display = "Unown [?]"
        else:
            display = f"Unown [{letter.upper()}]"

        if is_hoenn:
            chamber_key = ""
            chamber_title = ""
            chamber_name = "No disponible en Hoenn"
            chamber_badge = "hidden"
            hint = "No aparece en estado salvaje en Hoenn. Se obtiene mediante transferencia externa."
            rate_val = ""
        elif is_unova:
            chamber_key = ""
            chamber_title = ""
            chamber_name = "Teselia (Pokétransfer)"
            chamber_badge = "hidden"
            hint = "No aparece en estado salvaje en Teselia. Se obtiene mediante el Laboratorio de Pokétransfer (Ruta 15) desde juegos de 4.ª Generación."
            rate_val = ""
        elif is_kalos:
            chamber_key = ""
            chamber_title = ""
            chamber_name = "Kalos (Banco de Pokémon)"
            chamber_badge = "hidden"
            hint = "No aparece en estado salvaje en Kalos. Se obtiene transfiriéndolo desde juegos anteriores mediante el Banco de Pokémon y el Poké Trasladador."
            rate_val = ""
        elif not ch and gen >= 6:
            chamber_key = ""
            chamber_title = ""
            chamber_name = "Transferencia externa"
            chamber_badge = "hidden"
            hint = "No aparece en estado salvaje en esta edición. Se obtiene mediante transferencia externa."
            rate_val = ""
        else:
            chamber_key = ch["key"] if ch else ""
            chamber_title = ch.get("chamber_title", ch["name"]) if ch else ""
            chamber_name = ch["name"] if ch else ""
            chamber_badge = ch["badge_class"] if ch else ""
            hint = ch["secret_requirement"] if ch else ""
            rate_val = ch.get("rates", {}).get(letter, "") if ch else ""

        if is_kalos or gen >= 6:
            icon_gen = "gen6"
        elif is_unova:
            icon_gen = "gen5"
        elif is_sinnoh or is_hgss:
            icon_gen = "gen4"
        elif is_gen3_plus:
            icon_gen = "gen3"
        else:
            icon_gen = "gen2"

        sprite_norm = f"/media/pokemon/sprites/{sprite_slug}/unown/{letter}.png"
        sprite_shin = f"/media/pokemon/sprites/{sprite_slug}_shiny/unown/{letter}.png"
        sprite_norm_back = f"/media/pokemon/sprites/{sprite_slug}/back/unown/{letter}.png"
        sprite_shin_back = f"/media/pokemon/sprites/{sprite_slug}_shiny/back/unown/{letter}.png"

        catalog.append({
            "letter": letter,
            "display": display,
            "chamber": chamber_key,
            "chamber_key": chamber_key,
            "chamber_title": chamber_title,
            "chamber_name": chamber_name,
            "chamber_badge_class": chamber_badge,
            "secret_hint": hint,
            "is_legit_shiny_gen2": letter in GEN2_LEGIT_SHINY_LETTERS,
            "sprite_normal": sprite_norm,
            "sprite_shiny": sprite_shin,
            "sprite_normal_back": sprite_norm_back,
            "sprite_shiny_back": sprite_shin_back,
            "icon_url": f"/media/pokemon/icons/{icon_gen}/201-{letter}.png",
            "rate": rate_val,
        })
    return catalog


UNOWN_LETTERS_DATA = {item["letter"]: item for item in get_unown_catalog()}


