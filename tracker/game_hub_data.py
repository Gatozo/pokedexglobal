"""
Catálogo canónico completo de juegos de la saga principal de Pokémon para el Selector de Juegos (Game Hub).
Define el orden cronológico estricto (3 por fila continua), mascotas, plataformas y estilos temáticos.
"""

MAIN_SERIES_GAMES = [
    # --- Generación 1 (Game Boy) ---
    {
        "slug": "red",
        "name": "Pokémon Rojo",
        "generation": 1,
        "platform": "Game Boy",
        "mascot_name": "Charizard",
        "mascot_num": 6,
        "header_bg": "bg-red-600",
        "header_text": "text-white",
        "badge_bg": "bg-red-500 text-white",
        "border_color": "border-red-600",
        "progress_color": "bg-red-600",
    },
    {
        "slug": "blue",
        "name": "Pokémon Azul",
        "generation": 1,
        "platform": "Game Boy",
        "mascot_name": "Blastoise",
        "mascot_num": 9,
        "header_bg": "bg-blue-600",
        "header_text": "text-white",
        "badge_bg": "bg-blue-500 text-white",
        "border_color": "border-blue-600",
        "progress_color": "bg-blue-600",
    },
    {
        "slug": "yellow",
        "name": "Pokémon Amarillo",
        "generation": 1,
        "platform": "Game Boy",
        "mascot_name": "Pikachu",
        "mascot_num": 25,
        "header_bg": "bg-amber-400",
        "header_text": "text-slate-950 font-black",
        "badge_bg": "bg-amber-400 text-slate-950",
        "border_color": "border-amber-400",
        "progress_color": "bg-amber-400",
    },

    # --- Generación 2 (Game Boy Color) ---
    {
        "slug": "gold",
        "name": "Pokémon Oro",
        "generation": 2,
        "platform": "Game Boy Color",
        "mascot_name": "Ho-Oh",
        "mascot_num": 250,
        "header_bg": "bg-[#c59b27]",
        "header_text": "text-slate-950 font-black",
        "badge_bg": "bg-[#c59b27] text-slate-950",
        "border_color": "border-[#c59b27]",
        "progress_color": "bg-[#c59b27]",
    },
    {
        "slug": "silver",
        "name": "Pokémon Plata",
        "generation": 2,
        "platform": "Game Boy Color",
        "mascot_name": "Lugia",
        "mascot_num": 249,
        "header_bg": "bg-slate-500",
        "header_text": "text-white font-black",
        "badge_bg": "bg-slate-400 text-white",
        "border_color": "border-slate-500",
        "progress_color": "bg-slate-500",
    },
    {
        "slug": "crystal",
        "name": "Pokémon Cristal",
        "generation": 2,
        "platform": "Game Boy Color",
        "mascot_name": "Suicune",
        "mascot_num": 245,
        "header_bg": "bg-sky-500",
        "header_text": "text-slate-950 font-black",
        "badge_bg": "bg-sky-400 text-slate-950",
        "border_color": "border-sky-500",
        "progress_color": "bg-sky-500",
    },

    # --- Generación 3 (Game Boy Advance) ---
    {
        "slug": "ruby",
        "name": "Pokémon Rubí",
        "generation": 3,
        "platform": "Game Boy Advance",
        "mascot_name": "Groudon",
        "mascot_num": 383,
        "header_bg": "bg-rose-900",
        "header_text": "text-rose-100 font-black",
        "badge_bg": "bg-rose-800 text-rose-100",
        "border_color": "border-rose-900",
        "progress_color": "bg-rose-800",
    },
    {
        "slug": "sapphire",
        "name": "Pokémon Zafiro",
        "generation": 3,
        "platform": "Game Boy Advance",
        "mascot_name": "Kyogre",
        "mascot_num": 382,
        "header_bg": "bg-[#0f3870]",
        "header_text": "text-sky-100 font-black",
        "badge_bg": "bg-[#0f3870] text-sky-100",
        "border_color": "border-[#0f3870]",
        "progress_color": "bg-[#0f3870]",
    },
    {
        "slug": "emerald",
        "name": "Pokémon Esmeralda",
        "generation": 3,
        "platform": "Game Boy Advance",
        "mascot_name": "Rayquaza",
        "mascot_num": 384,
        "header_bg": "bg-[#059669]",
        "header_text": "text-emerald-100 font-black",
        "badge_bg": "bg-[#059669] text-emerald-100",
        "border_color": "border-[#059669]",
        "progress_color": "bg-[#059669]",
    },
    {
        "slug": "firered",
        "name": "Pokémon Rojo Fuego",
        "generation": 3,
        "platform": "Game Boy Advance",
        "mascot_name": "Charizard",
        "mascot_num": 6,
        "header_bg": "bg-[#ea580c]",
        "header_text": "text-white font-black",
        "badge_bg": "bg-orange-600 text-white",
        "border_color": "border-orange-600",
        "progress_color": "bg-[#ea580c]",
    },
    {
        "slug": "leafgreen",
        "name": "Pokémon Verde Hoja",
        "generation": 3,
        "platform": "Game Boy Advance",
        "mascot_name": "Venusaur",
        "mascot_num": 3,
        "header_bg": "bg-[#16a34a]",
        "header_text": "text-emerald-100 font-black",
        "badge_bg": "bg-emerald-600 text-white",
        "border_color": "border-emerald-600",
        "progress_color": "bg-[#16a34a]",
    },

    # --- Generación 4 (Nintendo DS) ---
    {
        "slug": "diamond",
        "name": "Pokémon Diamante",
        "generation": 4,
        "platform": "Nintendo DS",
        "mascot_name": "Dialga",
        "mascot_num": 483,
        "header_bg": "bg-[#1e40af]",
        "header_text": "text-blue-100 font-black",
        "badge_bg": "bg-blue-700 text-white",
        "border_color": "border-blue-700",
        "progress_color": "bg-[#1e40af]",
    },
    {
        "slug": "pearl",
        "name": "Pokémon Perla",
        "generation": 4,
        "platform": "Nintendo DS",
        "mascot_name": "Palkia",
        "mascot_num": 484,
        "header_bg": "bg-[#be185d]",
        "header_text": "text-pink-100 font-black",
        "badge_bg": "bg-pink-700 text-white",
        "border_color": "border-pink-700",
        "progress_color": "bg-[#be185d]",
    },
    {
        "slug": "platinum",
        "name": "Pokémon Platino",
        "generation": 4,
        "platform": "Nintendo DS",
        "mascot_name": "Giratina",
        "mascot_num": 487,
        "header_bg": "bg-[#475569]",
        "header_text": "text-slate-100 font-black",
        "badge_bg": "bg-slate-700 text-white",
        "border_color": "border-slate-700",
        "progress_color": "bg-[#475569]",
    },
    {
        "slug": "heartgold",
        "name": "Pokémon Oro HeartGold",
        "generation": 4,
        "platform": "Nintendo DS",
        "mascot_name": "Ho-Oh",
        "mascot_num": 250,
        "header_bg": "bg-[#b45309]",
        "header_text": "text-amber-100 font-black",
        "badge_bg": "bg-amber-700 text-white",
        "border_color": "border-amber-700",
        "progress_color": "bg-[#b45309]",
    },
    {
        "slug": "soulsilver",
        "name": "Pokémon Plata SoulSilver",
        "generation": 4,
        "platform": "Nintendo DS",
        "mascot_name": "Lugia",
        "mascot_num": 249,
        "header_bg": "bg-[#64748b]",
        "header_text": "text-slate-100 font-black",
        "badge_bg": "bg-slate-600 text-white",
        "border_color": "border-slate-600",
        "progress_color": "bg-[#64748b]",
    },

    # --- Generación 5 (Nintendo DS) ---
    {
        "slug": "black",
        "name": "Pokémon Negro",
        "generation": 5,
        "platform": "Nintendo DS",
        "mascot_name": "Reshiram",
        "mascot_num": 643,
        "header_bg": "bg-slate-900",
        "header_text": "text-slate-100 font-black",
        "badge_bg": "bg-slate-800 text-white",
        "border_color": "border-slate-900",
        "progress_color": "bg-slate-900",
    },
    {
        "slug": "white",
        "name": "Pokémon Blanco",
        "generation": 5,
        "platform": "Nintendo DS",
        "mascot_name": "Zekrom",
        "mascot_num": 644,
        "header_bg": "bg-slate-200",
        "header_text": "text-slate-900 font-black",
        "badge_bg": "bg-slate-300 text-slate-900",
        "border_color": "border-slate-400",
        "progress_color": "bg-slate-400",
    },
    {
        "slug": "black-2",
        "name": "Pokémon Negro 2",
        "generation": 5,
        "platform": "Nintendo DS",
        "mascot_name": "Kyurem Negro",
        "mascot_num": 646,
        "header_bg": "bg-gradient-to-r from-[#0f172a] via-[#0c2442] to-[#0369a1]",
        "header_text": "text-sky-200 font-black",
        "badge_bg": "bg-slate-950 text-sky-300",
        "border_color": "border-slate-950",
        "progress_color": "bg-sky-600",
    },
    {
        "slug": "white-2",
        "name": "Pokémon Blanco 2",
        "generation": 5,
        "platform": "Nintendo DS",
        "mascot_name": "Kyurem Blanco",
        "mascot_num": 646,
        "header_bg": "bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c]",
        "header_text": "text-red-950 font-black",
        "badge_bg": "bg-white text-red-700",
        "border_color": "border-red-600",
        "progress_color": "bg-red-600",
    },

    # --- Generación 6 (Nintendo 3DS) ---
    {
        "slug": "x",
        "name": "Pokémon X",
        "generation": 6,
        "platform": "Nintendo 3DS",
        "mascot_name": "Xerneas",
        "mascot_num": 716,
        "header_bg": "bg-blue-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-blue-500 text-white",
        "border_color": "border-blue-600",
        "progress_color": "bg-blue-600",
    },
    {
        "slug": "y",
        "name": "Pokémon Y",
        "generation": 6,
        "platform": "Nintendo 3DS",
        "mascot_name": "Yveltal",
        "mascot_num": 717,
        "header_bg": "bg-red-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-red-500 text-white",
        "border_color": "border-red-600",
        "progress_color": "bg-red-600",
    },
    {
        "slug": "omega-ruby",
        "name": "Pokémon Rubí Omega",
        "generation": 6,
        "platform": "Nintendo 3DS",
        "mascot_name": "Groudon Primigenio",
        "mascot_num": 383,
        "header_bg": "bg-rose-800",
        "header_text": "text-rose-100 font-black",
        "badge_bg": "bg-rose-700 text-white",
        "border_color": "border-rose-800",
        "progress_color": "bg-rose-800",
    },
    {
        "slug": "alpha-sapphire",
        "name": "Pokémon Zafiro Alfa",
        "generation": 6,
        "platform": "Nintendo 3DS",
        "mascot_name": "Kyogre Primigenio",
        "mascot_num": 382,
        "header_bg": "bg-indigo-900",
        "header_text": "text-indigo-100 font-black",
        "badge_bg": "bg-indigo-800 text-white",
        "border_color": "border-indigo-900",
        "progress_color": "bg-indigo-800",
    },

    # --- Generación 7 (Nintendo 3DS & Nintendo Switch) ---
    {
        "slug": "sun",
        "name": "Pokémon Sol",
        "generation": 7,
        "platform": "Nintendo 3DS",
        "mascot_name": "Solgaleo",
        "mascot_num": 791,
        "header_bg": "bg-orange-500",
        "header_text": "text-white font-black",
        "badge_bg": "bg-orange-600 text-white",
        "border_color": "border-orange-500",
        "progress_color": "bg-orange-500",
    },
    {
        "slug": "moon",
        "name": "Pokémon Luna",
        "generation": 7,
        "platform": "Nintendo 3DS",
        "mascot_name": "Lunala",
        "mascot_num": 792,
        "header_bg": "bg-indigo-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-indigo-500 text-white",
        "border_color": "border-indigo-600",
        "progress_color": "bg-indigo-600",
    },
    {
        "slug": "ultra-sun",
        "name": "Pokémon Ultra Sol",
        "generation": 7,
        "platform": "Nintendo 3DS",
        "mascot_name": "Necrozma Melena Crepuscular",
        "mascot_num": 800,
        "header_bg": "bg-amber-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-amber-700 text-white",
        "border_color": "border-amber-600",
        "progress_color": "bg-amber-600",
    },
    {
        "slug": "ultra-moon",
        "name": "Pokémon Ultra Luna",
        "generation": 7,
        "platform": "Nintendo 3DS",
        "mascot_name": "Necrozma Alas del Alba",
        "mascot_num": 800,
        "header_bg": "bg-blue-700",
        "header_text": "text-white font-black",
        "badge_bg": "bg-blue-800 text-white",
        "border_color": "border-blue-700",
        "progress_color": "bg-blue-700",
    },
    {
        "slug": "lets-go-pikachu",
        "name": "Pokémon: Let's Go, Pikachu!",
        "generation": 7,
        "platform": "Nintendo Switch",
        "mascot_name": "Pikachu",
        "mascot_num": 25,
        "header_bg": "bg-yellow-400",
        "header_text": "text-slate-950 font-black",
        "badge_bg": "bg-yellow-500 text-slate-950",
        "border_color": "border-yellow-400",
        "progress_color": "bg-yellow-400",
    },
    {
        "slug": "lets-go-eevee",
        "name": "Pokémon: Let's Go, Eevee!",
        "generation": 7,
        "platform": "Nintendo Switch",
        "mascot_name": "Eevee",
        "mascot_num": 133,
        "header_bg": "bg-[#a16207]",
        "header_text": "text-amber-100 font-black",
        "badge_bg": "bg-[#854d0e] text-amber-100",
        "border_color": "border-[#a16207]",
        "progress_color": "bg-[#a16207]",
    },

    # --- Generación 8 (Nintendo Switch) ---
    {
        "slug": "sword",
        "name": "Pokémon Espada",
        "generation": 8,
        "platform": "Nintendo Switch",
        "mascot_name": "Zacian",
        "mascot_num": 888,
        "header_bg": "bg-cyan-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-cyan-500 text-white",
        "border_color": "border-cyan-600",
        "progress_color": "bg-cyan-600",
    },
    {
        "slug": "shield",
        "name": "Pokémon Escudo",
        "generation": 8,
        "platform": "Nintendo Switch",
        "mascot_name": "Zamazenta",
        "mascot_num": 889,
        "header_bg": "bg-rose-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-rose-500 text-white",
        "border_color": "border-rose-600",
        "progress_color": "bg-rose-600",
    },
    {
        "slug": "brilliant-diamond",
        "name": "Pokémon Diamante Brillante",
        "generation": 8,
        "platform": "Nintendo Switch",
        "mascot_name": "Dialga",
        "mascot_num": 483,
        "header_bg": "bg-sky-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-sky-500 text-white",
        "border_color": "border-sky-600",
        "progress_color": "bg-sky-600",
    },
    {
        "slug": "shining-pearl",
        "name": "Pokémon Perla Reluciente",
        "generation": 8,
        "platform": "Nintendo Switch",
        "mascot_name": "Palkia",
        "mascot_num": 484,
        "header_bg": "bg-fuchsia-600",
        "header_text": "text-white font-black",
        "badge_bg": "bg-fuchsia-500 text-white",
        "border_color": "border-fuchsia-600",
        "progress_color": "bg-fuchsia-600",
    },
    {
        "slug": "legends-arceus",
        "name": "Leyendas Pokémon: Arceus",
        "generation": 8,
        "platform": "Nintendo Switch",
        "mascot_name": "Arceus",
        "mascot_num": 493,
        "header_bg": "bg-teal-700",
        "header_text": "text-teal-100 font-black",
        "badge_bg": "bg-teal-800 text-white",
        "border_color": "border-teal-700",
        "progress_color": "bg-teal-700",
    },

    # --- Generación 9 (Nintendo Switch) ---
    {
        "slug": "scarlet",
        "name": "Pokémon Escarlata",
        "generation": 9,
        "platform": "Nintendo Switch",
        "mascot_name": "Koraidon",
        "mascot_num": 1007,
        "header_bg": "bg-red-700",
        "header_text": "text-white font-black",
        "badge_bg": "bg-red-600 text-white",
        "border_color": "border-red-700",
        "progress_color": "bg-red-700",
    },
    {
        "slug": "violet",
        "name": "Pokémon Púrpura",
        "generation": 9,
        "platform": "Nintendo Switch",
        "mascot_name": "Miraidon",
        "mascot_num": 1008,
        "header_bg": "bg-purple-700",
        "header_text": "text-white font-black",
        "badge_bg": "bg-purple-600 text-white",
        "border_color": "border-purple-700",
        "progress_color": "bg-purple-700",
    },
    {
        "slug": "legends-za",
        "name": "Leyendas Pokémon: Z-A",
        "generation": 9,
        "platform": "Nintendo Switch",
        "mascot_name": "Zygarde",
        "mascot_num": 718,
        "header_bg": "bg-emerald-700",
        "header_text": "text-emerald-100 font-black",
        "badge_bg": "bg-emerald-800 text-white",
        "border_color": "border-emerald-700",
        "progress_color": "bg-emerald-700",
    },
]

GAME_CARD_TINTS = {
    "red": "#fff1f2",
    "blue": "#eff6ff",
    "yellow": "#fefce8",
    "gold": "#fef9ee",
    "silver": "#f1f5f9",
    "crystal": "#ecfeff",
    "ruby": "#fff1f2",
    "sapphire": "#eff6ff",
    "emerald": "#ecfdf5",
    "firered": "#fff7ed",
    "leafgreen": "#f0fdf4",
    "diamond": "#eff6ff",
    "pearl": "#fdf2f8",
    "platinum": "#f8fafc",
    "heartgold": "#fef9ee",
    "soulsilver": "#f8fafc",
    "black": "#dce3ec",
    "white": "#eaeff5",
    "black-2": "#f0f9ff",
    "white-2": "#fef2f2",
    "x": "#eff6ff",
    "y": "#fff1f2",
    "omega-ruby": "#fff1f2",
    "alpha-sapphire": "#eef2ff",
    "sun": "#fff7ed",
    "moon": "#eef2ff",
    "ultra-sun": "#fffbeb",
    "ultra-moon": "#eff6ff",
    "lets-go-pikachu": "#fefce8",
    "lets-go-eevee": "#fef3c7",
    "sword": "#ecfeff",
    "shield": "#fff1f2",
    "brilliant-diamond": "#f0f9ff",
    "shining-pearl": "#fdf4ff",
    "legends-arceus": "#f0fdfa",
    "scarlet": "#fff1f2",
    "violet": "#faf5ff",
    "legends-za": "#ecfdf5",
}

GAME_PLATFORMS_MAP = {
    "red": ["Game Boy", "Nintendo 3DS"],
    "blue": ["Game Boy", "Nintendo 3DS"],
    "yellow": ["Game Boy", "Nintendo 3DS"],
    "gold": ["Game Boy Color", "Nintendo 3DS"],
    "silver": ["Game Boy Color", "Nintendo 3DS"],
    "crystal": ["Game Boy Color", "Nintendo 3DS"],
    "firered": ["Game Boy Advance", "Nintendo Switch"],
    "leafgreen": ["Game Boy Advance", "Nintendo Switch"],
}

AVAILABLE_CONSOLES = [
    {"slug": "gb", "name": "Game Boy", "short_name": "GB"},
    {"slug": "gbc", "name": "Game Boy Color", "short_name": "GBC"},
    {"slug": "gba", "name": "Game Boy Advance", "short_name": "GBA"},
    {"slug": "nds", "name": "Nintendo DS", "short_name": "DS"},
    {"slug": "3ds", "name": "Nintendo 3DS", "short_name": "3DS"},
    {"slug": "switch", "name": "Nintendo Switch", "short_name": "Switch"},
]

MASCOT_HOME_IDS = {
    "x": "716-active",        # Xerneas Forma Activa (colorida)
    "omega-ruby": 10077,      # Groudon Primigenio
    "alpha-sapphire": 10078,  # Kyogre Primigenio
    "platinum": 10007,        # Giratina Forma Origen
    "black-2": 10022,         # Kyurem Negro
    "white-2": 10023,         # Kyurem Blanco
    "ultra-sun": 10155,       # Necrozma Melena Crepuscular
    "ultra-moon": 10156,      # Necrozma Alas del Alba
}

for _g in MAIN_SERIES_GAMES:
    _g["card_bg"] = GAME_CARD_TINTS.get(_g["slug"], "#f8fafc")
    _g["platforms"] = GAME_PLATFORMS_MAP.get(_g["slug"], [_g["platform"]])
    _g["mascot_home_id"] = MASCOT_HOME_IDS.get(_g["slug"], _g["mascot_num"])
    _g["mascot_home_sprite"] = f"/media/pokemon/home/{_g['mascot_home_id']}.png"

MAIN_SERIES_ORDER_MAP = {item["slug"]: idx for idx, item in enumerate(MAIN_SERIES_GAMES)}

GAME_SWATCH_CLASSES = {
    item["slug"]: (
        "bg-white" if item["slug"] == "white"
        else "bg-[#1d5fd6]" if item["slug"] == "sapphire"
        else "bg-gradient-to-br from-slate-900 to-sky-500" if item["slug"] == "black-2"
        else "bg-gradient-to-br from-white to-red-500" if item["slug"] == "white-2"
        else item["progress_color"]
    )
    for item in MAIN_SERIES_GAMES
}

GENERATIONS_METADATA = [
    {
        "generation": 1,
        "region_name": "Kanto",
        "platform": "Game Boy",
        "subgroups": [
            {"slugs": ["red", "blue", "yellow"], "title": "Trío Original"}
        ]
    },
    {
        "generation": 2,
        "region_name": "Johto",
        "platform": "Game Boy Color",
        "subgroups": [
            {"slugs": ["gold", "silver", "crystal"], "title": "Trío Original"}
        ]
    },
    {
        "generation": 3,
        "region_name": "Hoenn / Kanto",
        "platform": "Game Boy Advance",
        "subgroups": [
            {"slugs": ["ruby", "sapphire", "emerald"], "title": "Trío de Hoenn"},
            {"slugs": ["firered", "leafgreen"], "title": "Remakes de Kanto"}
        ]
    },
    {
        "generation": 4,
        "region_name": "Sinnoh / Johto",
        "platform": "Nintendo DS",
        "subgroups": [
            {"slugs": ["diamond", "pearl", "platinum"], "title": "Trío de Sinnoh"},
            {"slugs": ["heartgold", "soulsilver"], "title": "Remakes de Johto"}
        ]
    },
    {
        "generation": 5,
        "region_name": "Teselia (Unova)",
        "platform": "Nintendo DS",
        "subgroups": [
            {"slugs": ["black", "white"], "title": "Ediciones Originales"},
            {"slugs": ["black-2", "white-2"], "title": "Secuelas"}
        ]
    },
    {
        "generation": 6,
        "region_name": "Kalos / Hoenn",
        "platform": "Nintendo 3DS",
        "subgroups": [
            {"slugs": ["x", "y"], "title": "Ediciones Originales"},
            {"slugs": ["omega-ruby", "alpha-sapphire"], "title": "Remakes de Hoenn"}
        ]
    },
    {
        "generation": 7,
        "region_name": "Alola / Kanto",
        "platform": "Nintendo 3DS / Switch",
        "subgroups": [
            {"slugs": ["sun", "moon"], "title": "Ediciones Originales"},
            {"slugs": ["ultra-sun", "ultra-moon"], "title": "Ediciones Ultra"},
            {"slugs": ["lets-go-pikachu", "lets-go-eevee"], "title": "Remakes de Kanto"}
        ]
    },
    {
        "generation": 8,
        "region_name": "Galar / Sinnoh / Hisui",
        "platform": "Nintendo Switch",
        "subgroups": [
            {"slugs": ["sword", "shield"], "title": "Ediciones Originales"},
            {"slugs": ["brilliant-diamond", "shining-pearl"], "title": "Remakes de Sinnoh"},
            {"slugs": ["legends-arceus"], "title": "Saga Leyendas"}
        ]
    },
    {
        "generation": 9,
        "region_name": "Paldea / Kalos",
        "platform": "Nintendo Switch",
        "subgroups": [
            {"slugs": ["scarlet", "violet"], "title": "Ediciones Originales"},
            {"slugs": ["legends-za"], "title": "Saga Leyendas"}
        ]
    },
]


