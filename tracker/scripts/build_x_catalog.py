"""
Script para compilar los catálogos oficiales de Pokémon X (6.ª Generación — Nintendo 3DS):
- tracker/data/catalogs/x.json (Pokédex Regional de Kalos — 457 especies en 3 secciones:
  Kalos Centro 153 + Kalos Costa 153 + Kalos Montaña 151, IDs 13001..13457)
- tracker/data/catalogs/x_national.json (Pokédex Nacional — 721 especies, IDs 13501..14221)
Siguiendo estrictamente guides/especificacion-pokemon-x.md y la guía técnica maestra.
"""
import json
import os
import sys
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(BASE_DIR))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "pokedex.settings")

import django
django.setup()

from tracker.exclusives import VERSION_EXCLUSIVES_CATALOG, VERSION_TRANSFERS_CATALOG
from tracker.utils import (
    BABY_SPECIES,
    FOSSIL_POKEMON_MAP,
    NON_HATCHABLE_SPECIES,
    get_incense_for_baby,
    resolve_evolution_stone,
)

CACHE_DIR = BASE_DIR / "tracker" / "data" / "cache"
CATALOGS_DIR = BASE_DIR / "tracker" / "data" / "catalogs"

TYPE_NAMES_ES = {
    "normal": "Normal",
    "fire": "Fuego",
    "water": "Agua",
    "grass": "Planta",
    "electric": "Eléctrico",
    "ice": "Hielo",
    "fighting": "Lucha",
    "poison": "Veneno",
    "ground": "Tierra",
    "flying": "Volador",
    "psychic": "Psíquico",
    "bug": "Bicho",
    "rock": "Roca",
    "ghost": "Fantasma",
    "dragon": "Dragón",
    "steel": "Acero",
    "dark": "Siniestro",
    "fairy": "Hada",
}

DAYCARE_LOCATION = {"area": "Ruta 7 (Guardería Pokémon)", "method": "Crianza"}

# Mapeo canónico 100% Español de España (WikiDex) de las 79 áreas de PokeAPI en Pokémon X
KALOS_AREA_NAMES = {
    "ambrette-town-area": "Pueblo Petroglifo",
    "aquacorde-town-area": "Pueblo Acuarela",
    "azure-bay-area": "Bahía Azul",
    "connecting-cave-area": "Gruta Tierraunida",
    "couriway-town-area": "Pueblo Mosaico",
    "cyllage-city-area": "Ciudad Relieve",
    "friend-safari-bug": "Ciudad Batik (Safari Amistad • Tipo Bicho)",
    "friend-safari-dark": "Ciudad Batik (Safari Amistad • Tipo Siniestro)",
    "friend-safari-dragon": "Ciudad Batik (Safari Amistad • Tipo Dragón)",
    "friend-safari-electric": "Ciudad Batik (Safari Amistad • Tipo Eléctrico)",
    "friend-safari-fairy": "Ciudad Batik (Safari Amistad • Tipo Hada)",
    "friend-safari-fighting": "Ciudad Batik (Safari Amistad • Tipo Lucha)",
    "friend-safari-fire": "Ciudad Batik (Safari Amistad • Tipo Fuego)",
    "friend-safari-flying": "Ciudad Batik (Safari Amistad • Tipo Volador)",
    "friend-safari-ghost": "Ciudad Batik (Safari Amistad • Tipo Fantasma)",
    "friend-safari-grass": "Ciudad Batik (Safari Amistad • Tipo Planta)",
    "friend-safari-ground": "Ciudad Batik (Safari Amistad • Tipo Tierra)",
    "friend-safari-ice": "Ciudad Batik (Safari Amistad • Tipo Hielo)",
    "friend-safari-normal": "Ciudad Batik (Safari Amistad • Tipo Normal)",
    "friend-safari-poison": "Ciudad Batik (Safari Amistad • Tipo Veneno)",
    "friend-safari-psychic": "Ciudad Batik (Safari Amistad • Tipo Psíquico)",
    "friend-safari-rock": "Ciudad Batik (Safari Amistad • Tipo Roca)",
    "friend-safari-steel": "Ciudad Batik (Safari Amistad • Tipo Acero)",
    "friend-safari-water": "Ciudad Batik (Safari Amistad • Tipo Agua)",
    "frost-cavern-unknown-area-313": "Gruta Helada",
    "frost-cavern-unknown-area-314": "Gruta Helada",
    "frost-cavern-unknown-area-315": "Gruta Helada",
    "frost-cavern-unknown-area-316": "Gruta Helada",
    "frost-cavern-unknown-area-317": "Gruta Helada",
    "glittering-cave-unknown-area-303": "Cueva Brillante",
    "glittering-cave-unknown-area-304": "Cueva Brillante",
    "kalos-berry-fields-area": "Ruta 7 (Huerto de Bayas)",
    "kalos-route-2-area": "Ruta 2",
    "kalos-route-3-area": "Ruta 3",
    "kalos-route-4-area": "Ruta 4",
    "kalos-route-5-area": "Ruta 5",
    "kalos-route-6-area": "Ruta 6",
    "kalos-route-7-area": "Ruta 7",
    "kalos-route-8-area": "Ruta 8",
    "kalos-route-9-area": "Ruta 9",
    "kalos-route-10-area": "Ruta 10",
    "kalos-route-11-area": "Ruta 11",
    "kalos-route-12-area": "Ruta 12",
    "kalos-route-13-area": "Ruta 13",
    "kalos-route-14-area": "Ruta 14",
    "kalos-route-15-area": "Ruta 15",
    "kalos-route-16-area": "Ruta 16",
    "kalos-route-17-area": "Ruta 17",
    "kalos-route-18-area": "Ruta 18",
    "kalos-route-19-area": "Ruta 19",
    "kalos-route-20-area": "Ruta 20 (Bosque Errante)",
    "kalos-route-21-area": "Ruta 21",
    "kalos-route-22-area": "Ruta 22",
    "kalos-victory-road-outside": "Calle Victoria (Exterior)",
    "kalos-victory-road-unknown-area-322": "Calle Victoria",
    "kalos-victory-road-unknown-area-324": "Calle Victoria",
    "kalos-victory-road-unknown-area-326": "Calle Victoria",
    "kalos-victory-road-unknown-area-328": "Calle Victoria",
    "laverre-city-area": "Ciudad Romantis",
    "lost-hotel-area": "Hotel Desolación",
    "lumiose-city-area": "Ciudad Luminalia",
    "parfum-palace-area": "Palacio Cénit",
    "pokemon-village-area": "Villa Pokémon",
    "reflection-cave-unknown-area-305": "Cueva Reflejos",
    "reflection-cave-unknown-area-306": "Cueva Reflejos",
    "reflection-cave-unknown-area-307": "Cueva Reflejos",
    "reflection-cave-unknown-area-308": "Cueva Reflejos",
    "roaming-kalos-area": "Kalos (Errante post-Liga)",
    "santalune-forest-area": "Bosque de Novarte",
    "sea-spirits-den-area": "Cueva Talasia (Bahía Azul)",
    "shalour-city-area": "Ciudad Yantra",
    "team-flare-secret-hq-area": "Guarida del Team Flare",
    "terminus-cave-1f": "Cueva Desenlace (P1)",
    "terminus-cave-b1f-left": "Cueva Desenlace (S1)",
    "terminus-cave-b1f-right": "Cueva Desenlace (S1)",
    "terminus-cave-b2f": "Cueva Desenlace (S2)",
    "terminus-cave-zygardes-chamber": "Cueva Desenlace (Sala de Zygarde)",
    "tower-of-mastery-area": "Ciudad Yantra (Torre Maestra)",
    "unknown-dungeon-area": "Mazmorra Rara (Villa Pokémon)",
}

INDOOR_OR_CAVE_RAW = {
    "connecting-cave-area",
    "frost-cavern-unknown-area-313",
    "frost-cavern-unknown-area-314",
    "frost-cavern-unknown-area-315",
    "frost-cavern-unknown-area-316",
    "frost-cavern-unknown-area-317",
    "glittering-cave-unknown-area-303",
    "glittering-cave-unknown-area-304",
    "kalos-victory-road-unknown-area-322",
    "kalos-victory-road-unknown-area-324",
    "kalos-victory-road-unknown-area-326",
    "kalos-victory-road-unknown-area-328",
    "lost-hotel-area",
    "reflection-cave-unknown-area-305",
    "reflection-cave-unknown-area-306",
    "reflection-cave-unknown-area-307",
    "reflection-cave-unknown-area-308",
    "terminus-cave-1f",
    "terminus-cave-b1f-left",
    "terminus-cave-b1f-right",
    "terminus-cave-b2f",
    "terminus-cave-zygardes-chamber",
    "unknown-dungeon-area",
}

INCENSE_PARENTS = {183, 184, 202, 315, 407, 358, 185, 122, 113, 242, 143, 226}

# Fósiles en Pokémon X (Modelo A Kalos + Modelo B/E Cueva Brillante)
FOSSIL_DETAILS_X = {
    696: ("Fósil Mandíbula", "Elección en la Cueva Brillante (frente al Fósil Aleta); restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
    698: ("Fósil Aleta", "Elección en la Cueva Brillante (frente al Fósil Mandíbula); restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
    142: ("Ámbar Viejo", "Obtenido con Golpe Roca en las rocas de la Cueva Brillante; restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
    345: ("Fósil Raíz", "Exclusivo de Pokémon X: obtenido con Golpe Roca en la Cueva Brillante tras superar la Liga Pokémon; restaurar en Pueblo Petroglifo."),
    347: ("Fósil Garra", "Exclusivo de Pokémon X: obtenido con Golpe Roca en la Cueva Brillante tras superar la Liga Pokémon; restaurar en Pueblo Petroglifo."),
    408: ("Fósil Cráneo", "Obtenido con Golpe Roca en la Cueva Brillante tras superar la Liga Pokémon; restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
    410: ("Fósil Coraza", "Obtenido con Golpe Roca en la Cueva Brillante tras superar la Liga Pokémon; restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
    564: ("Fósil Tapa", "Obtenido con Golpe Roca en la Cueva Brillante tras superar la Liga Pokémon; restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
    566: ("Fósil Pluma", "Obtenido con Golpe Roca en la Cueva Brillante tras superar la Liga Pokémon; restaurar en el Instituto Paleontológico de Pueblo Petroglifo."),
}

# Regalos, iniciales, estáticos, intercambios NPC y legendarios/singulares de Pokémon X
SPECIAL_OBTAINING_X = {
    # Iniciales de Kalos
    650: {
        "type": "starter",
        "badge_label": "Inicial",
        "badge_color": "emerald",
        "summary": "Elegir como inicial de Kalos entregado por Benigno en Pueblo Acuarela (o recibido de Xana en Pueblo Boceto post-Liga con el mote «Chespinete» si elegiste a Fennekin; también por crianza).",
        "locations": [
            {"area": "Pueblo Acuarela", "method": "Elección de Inicial de Kalos (Benigno / Prof. Ciprés)"},
            {"area": "Pueblo Boceto", "method": "Intercambio NPC con Xana (post-Liga si elegiste Fennekin)"},
            DAYCARE_LOCATION,
        ],
    },
    653: {
        "type": "starter",
        "badge_label": "Inicial",
        "badge_color": "amber",
        "summary": "Elegir como inicial de Kalos entregado por Benigno en Pueblo Acuarela (o recibido de Xana en Pueblo Boceto post-Liga con el mote «Fennechín» si elegiste a Froakie; también por crianza).",
        "locations": [
            {"area": "Pueblo Acuarela", "method": "Elección de Inicial de Kalos (Benigno / Prof. Ciprés)"},
            {"area": "Pueblo Boceto", "method": "Intercambio NPC con Xana (post-Liga si elegiste Froakie)"},
            DAYCARE_LOCATION,
        ],
    },
    656: {
        "type": "starter",
        "badge_label": "Inicial",
        "badge_color": "sky",
        "summary": "Elegir como inicial de Kalos entregado por Benigno en Pueblo Acuarela (o recibido de Xana en Pueblo Boceto post-Liga con el mote «Froakikín» si elegiste a Chespin; también por crianza).",
        "locations": [
            {"area": "Pueblo Acuarela", "method": "Elección de Inicial de Kalos (Benigno / Prof. Ciprés)"},
            {"area": "Pueblo Boceto", "method": "Intercambio NPC con Xana (post-Liga si elegiste Chespin)"},
            DAYCARE_LOCATION,
        ],
    },
    # Iniciales de Kanto (regalo del Profesor Ciprés en Ciudad Luminalia)
    1: {
        "type": "gift",
        "badge_label": "Regalo del juego",
        "badge_color": "emerald",
        "summary": "Elegir como regalo del Profesor Ciprés en su laboratorio de Ciudad Luminalia (equipado con Venusaurita; también mediante crianza de Ivysaur del Safari Amistad).",
        "locations": [
            {"area": "Ciudad Luminalia (Laboratorio del Profesor Ciprés)", "method": "Regalo del juego (elección de inicial de Kanto + Venusaurita)"},
            DAYCARE_LOCATION,
        ],
    },
    4: {
        "type": "gift",
        "badge_label": "Regalo del juego",
        "badge_color": "amber",
        "summary": "Elegir como regalo del Profesor Ciprés en su laboratorio de Ciudad Luminalia (equipado con Charizardita X; también mediante crianza de Charmeleon del Safari Amistad).",
        "locations": [
            {"area": "Ciudad Luminalia (Laboratorio del Profesor Ciprés)", "method": "Regalo del juego (elección de inicial de Kanto + Charizardita X)"},
            DAYCARE_LOCATION,
        ],
    },
    7: {
        "type": "gift",
        "badge_label": "Regalo del juego",
        "badge_color": "sky",
        "summary": "Elegir como regalo del Profesor Ciprés en su laboratorio de Ciudad Luminalia (equipado con Blastoisita; también mediante crianza de Wartortle del Safari Amistad).",
        "locations": [
            {"area": "Ciudad Luminalia (Laboratorio del Profesor Ciprés)", "method": "Regalo del juego (elección de inicial de Kanto + Blastoisita)"},
            DAYCARE_LOCATION,
        ],
    },
    # Regalos de historia
    131: {
        "type": "gift",
        "badge_label": "Regalo / Salvaje",
        "badge_color": "sky",
        "summary": "Regalo de un NPC en la Ruta 12 al Nv. 30 (también aparece salvaje haciendo Surf en la Ruta 12 y en el Safari Amistad de tipo Hielo, además de crianza).",
        "locations": [
            {"area": "Ruta 12", "method": "Regalo del juego (Nv. 30)"},
            {"area": "Ruta 12", "method": "Surf"},
            DAYCARE_LOCATION,
        ],
    },
    448: {
        "type": "gift",
        "badge_label": "Regalo / Evolución",
        "badge_color": "blue",
        "summary": "Regalo de la Líder de Gimnasio Corelia en la Torre Maestra (Ciudad Yantra) al Nv. 32 equipado con Lucarita (o evolucionando a Riolu por amistad durante el día).",
        "locations": [
            {"area": "Ciudad Yantra (Torre Maestra)", "method": "Regalo del juego (Corelia • Nv. 32 con Lucarita)"},
        ],
    },
    # Intercambios NPC oficiales de Pokémon X (motes verificados en WikiDex)
    83: {
        "type": "wild",
        "badge_label": "Salvaje / Intercambio NPC",
        "badge_color": "emerald",
        "summary": "Salvaje en la Ruta 22. Además, en Ciudad Novarte puedes obtener a Farfetch'd (mote «Sr. Puerró», Nv. 10) mediante intercambio NPC entregando un Bunnelby.",
        "locations": [
            {"area": "Ruta 22", "method": "Hierba alta"},
            {"area": "Ciudad Novarte", "method": "Intercambio NPC (por Bunnelby)"},
            DAYCARE_LOCATION,
        ],
    },
    208: {
        "type": "trade_npc",
        "badge_label": "Intercambio NPC",
        "badge_color": "purple",
        "summary": "En Ciudad Relieve recibes a Steelix (mote «Titanix», Nv. 20) mediante intercambio NPC entregando un Luvdisc; también evoluciona de Onix por intercambio equipado con Revestimiento Metálico.",
        "locations": [
            {"area": "Ciudad Relieve", "method": "Intercambio NPC (por Luvdisc)"},
        ],
    },
    625: {
        "type": "trade_npc",
        "badge_label": "Intercambio NPC",
        "badge_color": "purple",
        "summary": "En Ciudad Fractal recibes a Bisharp (mote «Sharpblade», Nv. 50) mediante intercambio NPC entregando un Jigglypuff; también evoluciona de Pawniard al Nv. 52.",
        "locations": [
            {"area": "Ciudad Fractal", "method": "Intercambio NPC (por Jigglypuff)"},
        ],
    },
    280: {
        "type": "wild",
        "badge_label": "Salvaje / Intercambio NPC",
        "badge_color": "emerald",
        "summary": "Salvaje en la Ruta 4. Además, en el post-Liga, la Campeona Dianta intercambia en el Café Soleil (Ciudad Luminalia) un Ralts al Nv. 5 equipado con Gardevoirita a cambio de cualquier Pokémon.",
        "locations": [
            {"area": "Ruta 4", "method": "Flores amarillas / rojas"},
            {"area": "Ciudad Luminalia (Café Soleil)", "method": "Intercambio NPC con Dianta (post-Liga • con Gardevoirita)"},
            DAYCARE_LOCATION,
        ],
    },
    # Estáticos y legendarios de Kalos
    143: {
        "type": "wild",
        "badge_label": "Estático",
        "badge_color": "amber",
        "summary": "Encuentro estático único al Nv. 15 bloqueando el puente de la Ruta 7 (despertado con la Poké Flauta tras recuperarla en el Palacio Cénit; también por crianza sin Incienso Lento).",
        "locations": [
            {"area": "Ruta 7", "method": "Encuentro estático (Nv. 15 con Poké Flauta)"},
            DAYCARE_LOCATION,
        ],
    },
    144: {
        "type": "legendary",
        "badge_label": "Legendario",
        "badge_color": "sky",
        "summary": "Tras superar la Liga Pokémon, aparece errante por Kalos únicamente si elegiste a Chespin como inicial. Tras encontrarlo 10 veces, espera en la Cueva Talasia (Bahía Azul) al Nv. 70.",
        "locations": [
            {"area": "Cueva Talasia (Bahía Azul)", "method": "Encuentro estático post-Liga (Nv. 70 • si elegiste Chespin)"},
        ],
    },
    145: {
        "type": "legendary",
        "badge_label": "Legendario",
        "badge_color": "amber",
        "summary": "Tras superar la Liga Pokémon, aparece errante por Kalos únicamente si elegiste a Fennekin como inicial. Tras encontrarlo 10 veces, espera en la Cueva Talasia (Bahía Azul) al Nv. 70.",
        "locations": [
            {"area": "Cueva Talasia (Bahía Azul)", "method": "Encuentro estático post-Liga (Nv. 70 • si elegiste Fennekin)"},
        ],
    },
    146: {
        "type": "legendary",
        "badge_label": "Legendario",
        "badge_color": "rose",
        "summary": "Tras superar la Liga Pokémon, aparece errante por Kalos únicamente si elegiste a Froakie como inicial. Tras encontrarlo 10 veces, espera en la Cueva Talasia (Bahía Azul) al Nv. 70.",
        "locations": [
            {"area": "Cueva Talasia (Bahía Azul)", "method": "Encuentro estático post-Liga (Nv. 70 • si elegiste Froakie)"},
        ],
    },
    150: {
        "type": "legendary",
        "badge_label": "Legendario",
        "badge_color": "purple",
        "summary": "Encuentro estático post-Liga en la Mazmorra Rara (Villa Pokémon) al Nv. 70. Al capturarlo obtienes la Mewtwoita X (exclusiva de Pokémon X).",
        "locations": [
            {"area": "Mazmorra Rara (Villa Pokémon)", "method": "Encuentro estático post-Liga (Nv. 70 • incluye Mewtwoita X)"},
        ],
    },
    716: {
        "type": "legendary",
        "badge_label": "Exclusivo X",
        "badge_color": "blue",
        "summary": "Legendario exclusivo de Pokémon X. Encuentro obligatorio de historia al Nv. 50 en la Guarida del Team Flare.",
        "locations": [
            {"area": "Guarida del Team Flare", "method": "Encuentro estático de historia (Nv. 50 • exclusivo Pokémon X)"},
        ],
    },
    718: {
        "type": "legendary",
        "badge_label": "Legendario",
        "badge_color": "emerald",
        "summary": "Encuentro estático post-Liga al Nv. 70 en la cámara más profunda de la Cueva Desenlace.",
        "locations": [
            {"area": "Cueva Desenlace (Sala de Zygarde)", "method": "Encuentro estático post-Liga (Nv. 70)"},
        ],
    },
    # Singulares de 6.ª Generación (eventos históricos de X/Y; jamás en Transferir)
    719: {
        "type": "mythical",
        "badge_label": "Evento del juego",
        "badge_color": "purple",
        "summary": "Pokémon singular de 6.ª Generación distribuido mediante código de evento oficial para Pokémon X/Y (no capturable en estado salvaje).",
        "locations": [],
    },
    720: {
        "type": "mythical",
        "badge_label": "Evento del juego",
        "badge_color": "purple",
        "summary": "Pokémon singular de 6.ª Generación distribuido mediante evento oficial para Pokémon X/Y (no capturable en estado salvaje).",
        "locations": [],
    },
    721: {
        "type": "mythical",
        "badge_label": "Evento del juego",
        "badge_color": "purple",
        "summary": "Pokémon singular de 6.ª Generación distribuido mediante evento oficial para Pokémon X/Y (no capturable en estado salvaje).",
        "locations": [],
    },
}

SPECIAL_NOTES_X = {
    129: [{
        "title": "Intercambio en hoteles de Kalos",
        "text": "En los hoteles de Kalos (excepto el Gran Hotel Ricachilton), un Pescador te ofrece intercambiar un Magikarp (mote «Karpirinha», Nv. 5) por tu Gyarados tras hablar con él 4 días.",
        "tag": "Intercambio",
        "icon": "/media/items/rule-book.png",
    }],
    133: [{
        "title": "Intercambio en hoteles de Kalos",
        "text": "En los hoteles de Kalos (excepto el Gran Hotel Ricachilton), una Criada te ofrece intercambiar un Eevee (mote «Fortunyet», Nv. 5 con Caramelo raro) por cualquier Pokémon tras hablar con ella 4 días.",
        "tag": "Intercambio",
        "icon": "/media/items/rule-book.png",
    }],
    255: [{
        "title": "Evento de lanzamiento (Regalo Misterioso)",
        "text": "Durante el lanzamiento de Pokémon X/Y se distribuyó un Torchic especial con habilidad oculta Impulso equipado con la Blazikenita mediante Regalo Misterioso. Por ello, sus crías también pueden obtenerse por intercambio convencional en 6.ª Generación sin transferir desde 5.ª.",
        "tag": "Evento",
        "icon": "/media/items/blazikenite.png",
    }],
    479: [{
        "title": "Aparición semanal y cambio de forma",
        "text": "Rotom aparece los martes en los cubos de basura móviles del Hotel Desolación. En la P2 del Laboratorio del Profesor Ciprés (Ciudad Luminalia) puedes cambiar sus formas de electrodoméstico.",
        "tag": "Formas",
        "icon": "/media/items/rule-book.png",
    }],
    354: [{
        "title": "Aparición semanal",
        "text": "Banette aparece los jueves en los cubos de basura móviles de la Villa Pokémon.",
        "tag": "Semanal",
        "icon": "/media/items/rule-book.png",
    }],
    716: [{
        "title": "Formas de Xerneas",
        "text": "Xerneas cuenta con dos formas oficiales: Forma Activa (astas iluminadas en combate, mostrada por defecto) y Forma Relajada (astas azul celeste fuera de combate).",
        "tag": "Formas",
        "icon": "/media/items/rule-book.png",
    }],
}

# Torchic fue distribuido por evento oficial en lanzamiento de X/Y (con Blazikenita e Impulso),
# por lo que sus crías pueden intercambiarse convencionalmente en 6.ª Gen sin requerir 5.ª Gen.
TORCHIC_LINE_OBTAINING_X = {
    255: {
        "type": "event",
        "badge_label": "Evento / Intercambio",
        "badge_color": "amber",
        "summary": "No aparece salvaje en Kalos ni en el Safari Amistad. Se distribuyó por evento oficial (Regalo Misterioso con Blazikenita y habilidad oculta Impulso) y también puede conseguirse mediante intercambio convencional (cría de otro entrenador en 6.ª Gen).",
        "locations": [
            {
                "area": "Evento Regalo Misterioso (X/Y)",
                "method": "Distribución oficial de lanzamiento (Impulso + Blazikenita)",
            },
            {
                "area": "Intercambio convencional / Crianza",
                "method": "Cría de un Torchic obtenido en 6.ª Gen (sin transferir desde 5.ª)",
            },
            {
                "area": "Banco de Pokémon / Poké Trasladador",
                "method": "Transferencia alternativa desde 5.ª generación",
            },
        ],
    },
    256: {
        "type": "evolution",
        "badge_label": "Evolución",
        "badge_color": "indigo",
        "summary": "Evoluciona de Torchic (Nivel 16), obtenido originalmente mediante el evento de lanzamiento de X/Y, intercambio convencional o transferencia.",
        "locations": [
            {
                "area": "Banco de Pokémon / Poké Trasladador",
                "method": "Transferencia alternativa desde 5.ª generación",
            },
        ],
    },
    257: {
        "type": "evolution",
        "badge_label": "Evolución",
        "badge_color": "indigo",
        "summary": "Evoluciona de Combusken (Nivel 36), a partir de un Torchic del evento de lanzamiento de X/Y, intercambio convencional o transferencia.",
        "locations": [
            {
                "area": "Banco de Pokémon / Poké Trasladador",
                "method": "Transferencia alternativa desde 5.ª generación",
            },
        ],
    },
}


def format_method_es(method_raw: str, area_raw: str, conditions: list[str]) -> str:
    """Convierte el método crudo de PokeAPI al Español Oficial de España sin falsos positivos de Surf/Radar."""
    if area_raw.startswith("friend-safari-"):
        type_raw = area_raw.removeprefix("friend-safari-")
        type_es = TYPE_NAMES_ES.get(type_raw, type_raw.capitalize())
        return f"Safari Amistad (Tipo {type_es})"

    m = method_raw.lower()
    if m == "horde":
        return "Horda (5 Pokémon)"
    if m == "surf":
        return "Surf"
    if m == "old-rod":
        return "Caña Vieja"
    if m == "good-rod":
        return "Caña Buena"
    if m == "super-rod":
        return "Supercaña"
    if m == "rock-smash":
        return "Golpe Roca"
    if m == "yellow-flowers":
        return "Flores amarillas"
    if m == "red-flowers":
        return "Flores rojas"
    if m == "purple-flowers":
        return "Flores moradas"
    if m == "rough-terrain":
        return "Terreno escabroso"
    if m == "berry-trees":
        return "Árbol de bayas"
    if m == "ceiling-ambush":
        return "Emboscada (caída del techo)"
    if m == "ground-ambush":
        return "Emboscada en el suelo"
    if m == "rustling-bush-ambush":
        return "Emboscada en arbusto"
    if m == "sky-ambush":
        return "Emboscada aérea"
    if m == "trash-can-ambush":
        if "trash-can-type-tuesday" in conditions:
            return "Cubo de basura (martes)"
        if "trash-can-type-thursday" in conditions:
            return "Cubo de basura (jueves)"
        return "Cubo de basura"
    if m == "static":
        return "Encuentro estático"
    if m == "gift":
        return "Regalo del juego"
    if m == "walk":
        return "Caminando" if area_raw in INDOOR_OR_CAVE_RAW else "Hierba alta"
    return "Hierba alta"


def build_locations_from_encounters(raw_encs: list[dict], *, include_friend_safari: bool) -> list[dict]:
    seen = set()
    grouped: dict[str, list[str]] = {}
    for enc in raw_encs:
        area_raw = enc.get("area_raw", "")
        method_raw = enc.get("method_raw", "walk")
        conds = enc.get("conditions", [])

        if area_raw.startswith("friend-safari-") and not include_friend_safari:
            continue
        if method_raw in ("gift", "static") and area_raw in (
            "aquacorde-town-area", "lumiose-city-area", "tower-of-mastery-area",
            "team-flare-secret-hq-area", "terminus-cave-zygardes-chamber",
            "unknown-dungeon-area", "sea-spirits-den-area", "roaming-kalos-area",
        ):
            continue

        area_es = KALOS_AREA_NAMES.get(area_raw)
        if not area_es:
            continue
        method_es = format_method_es(method_raw, area_raw, conds)
        key = (area_es, method_es)
        if key in seen:
            continue
        seen.add(key)
        grouped.setdefault(area_es, []).append(method_es)

    locs = []
    for area_es, methods in grouped.items():
        locs.append({"area": area_es, "method": " / ".join(methods)})
    return locs


def build_entry(
    *,
    entry_id: int,
    entry_number: int,
    display_number: str,
    nat_id: int,
    is_regional: bool,
    kalos_section: str | None,
    species_721: dict,
    evos_gen6: dict,
    encounters_x: dict,
    descriptions_x: dict,
    y_exclusives: set[int],
    x_exclusives: set[int],
    x_transfers: set[int],
) -> dict:
    sp = species_721[str(nat_id)]
    p_type = sp["primary_type"]
    s_type = sp.get("secondary_type")

    evo_raw = evos_gen6.get(str(nat_id))
    evo_info = None
    if evo_raw:
        evo_info = {
            "from": evo_raw.get("from") or evo_raw.get("from_name", ""),
            "text": evo_raw["text"],
            "trigger": evo_raw["trigger"],
            "condition": evo_raw["condition"],
            "item_slug": evo_raw.get("item_slug"),
        }

    is_base_form = evo_info is None
    is_baby = nat_id in BABY_SPECIES
    is_hatchable = (is_base_form or is_baby) and (nat_id not in NON_HATCHABLE_SPECIES)
    if nat_id == 489:  # Excepción canónica Phione
        is_hatchable = True

    raw_encs = encounters_x.get(str(nat_id), [])
    non_safari_locs = build_locations_from_encounters(raw_encs, include_friend_safari=False)
    all_wild_locs = build_locations_from_encounters(raw_encs, include_friend_safari=not is_regional)
    if is_regional and not non_safari_locs:
        # En Regional no filtramos safaris post-Liga si ya hay ruta local; solo si no tiene ruta
        wild_locs = non_safari_locs
    else:
        wild_locs = all_wild_locs

    evolution_stone = None
    notes = list(SPECIAL_NOTES_X.get(nat_id, []))

    # Resolver piedra/objeto evolutivo o incienso/fósil interactivo
    if nat_id in FOSSIL_POKEMON_MAP:
        evolution_stone = resolve_evolution_stone(FOSSIL_POKEMON_MAP[nat_id], "x")
    elif evo_info and evo_info.get("item_slug"):
        evolution_stone = resolve_evolution_stone(evo_info["item_slug"], "x")
    elif is_baby:
        incense_slug = get_incense_for_baby(nat_id, 6)
        if incense_slug:
            evolution_stone = resolve_evolution_stone(incense_slug, "x")

    # Construir obtaining_info respetando estrictamente la pureza de datos
    if nat_id in SPECIAL_OBTAINING_X:
        spec = SPECIAL_OBTAINING_X[nat_id]
        locs = [dict(l) for l in spec["locations"]]
        if not is_regional:
            for wl in wild_locs:
                if wl["area"] not in {l["area"] for l in locs}:
                    locs.append(wl)
        obtaining = {
            "type": spec["type"],
            "badge_label": spec["badge_label"],
            "badge_color": spec["badge_color"],
            "summary": spec["summary"],
            "locations": locs,
            "evolution_info": evo_info,
        }
    elif nat_id in FOSSIL_DETAILS_X:
        f_name, f_desc = FOSSIL_DETAILS_X[nat_id]
        locs = [{"area": "Pueblo Petroglifo (Instituto Paleontológico)", "method": f"Restaurar {f_name}"}]
        if is_hatchable:
            locs.append(DAYCARE_LOCATION)
        badge_lbl = "Fósil (Exclusivo X)" if nat_id in x_exclusives else "Fósil"
        obtaining = {
            "type": "fossil",
            "badge_label": badge_lbl,
            "badge_color": "amber",
            "summary": f"{f_desc} (También obtenible mediante crianza)." if is_hatchable else f_desc,
            "locations": locs,
            "evolution_info": evo_info,
        }
    elif nat_id in y_exclusives:
        # Exclusivo de Pokémon Y (aunque algunos aparecen en Safari Amistad en Nacional)
        safari_only_locs = [l for l in wild_locs if "Safari Amistad" in l["area"]]
        if nat_id in (138, 140):
            f_y = "Fósil Hélix" if nat_id == 138 else "Fósil Domo"
            summary = f"Exclusivo de Pokémon Y ({f_y} en la Cueva Brillante post-Liga). Requiere intercambio con Pokémon Y."
        elif nat_id == 717:
            summary = "Legendario exclusivo de Pokémon Y (Guarida del Team Flare). Requiere intercambio con Pokémon Y."
        elif safari_only_locs:
            summary = (
                "Exclusivo salvaje de Pokémon Y. Requiere intercambio con Pokémon Y o captura en el Safari Amistad de Ciudad Batik mediante códigos de amigo."
            )
        else:
            summary = "Exclusivo de Pokémon Y. Requiere intercambio con un jugador de Pokémon Y."
        obtaining = {
            "type": "trade",
            "badge_label": "Exclusivo Y",
            "badge_color": "rose",
            "summary": summary,
            "locations": safari_only_locs if not is_regional else [],
            "evolution_info": evo_info,
        }
    elif nat_id in x_transfers:
        obtaining = {
            "type": "transfer",
            "badge_label": "Banco de Pokémon",
            "badge_color": "amber",
            "summary": "No aparece en estado salvaje en Kalos ni en el Safari Amistad. Requiere transferencia desde 5.ª Generación mediante el Banco de Pokémon y el Poké Trasladador.",
            "locations": [
                {"area": "Banco de Pokémon / Poké Trasladador", "method": "Transferencia desde 5.ª generación (Banco de Pokémon)"}
            ],
            "evolution_info": evo_info,
        }
    elif wild_locs:
        locs = list(wild_locs)
        if is_hatchable:
            locs.append(DAYCARE_LOCATION)
        areas_preview = ", ".join(l["area"] for l in wild_locs[:3])
        if len(wild_locs) > 3:
            areas_preview += f" y {len(wild_locs) - 3} zonas más"
        if nat_id in x_exclusives:
            badge_lbl, badge_col = "Exclusivo X", "blue"
            summary = f"Exclusivo de Pokémon X. Salvaje en {areas_preview}."
        elif all("Safari Amistad" in l["area"] for l in wild_locs):
            badge_lbl, badge_col = "Safari Amistad", "emerald"
            summary = f"Capturable en el {areas_preview} (post-Liga, requiere códigos de amigo)."
        else:
            badge_lbl, badge_col = "Salvaje", "emerald"
            summary = f"Capturable en estado salvaje en {areas_preview}."
        if is_hatchable:
            summary += " También obtenible mediante crianza."
        obtaining = {
            "type": "wild",
            "badge_label": badge_lbl,
            "badge_color": badge_col,
            "summary": summary,
            "locations": locs,
            "evolution_info": evo_info,
        }
    elif evo_info:
        # Evolución pura (locations estrictamente vacío)
        badge_lbl = "Exclusivo X" if nat_id in x_exclusives else "Evolución"
        badge_col = "blue" if nat_id in x_exclusives else "indigo"
        obtaining = {
            "type": "evolution",
            "badge_label": badge_lbl,
            "badge_color": badge_col,
            "summary": f"{evo_info['text']}.",
            "locations": [],
            "evolution_info": evo_info,
        }
    elif is_hatchable:
        # Especie base o bebé obtenible por crianza de su evolución nativa en Kalos
        incense_slug = get_incense_for_baby(nat_id, 6) if is_baby else None
        if incense_slug and evolution_stone:
            summary = f"Obtenible mediante crianza en la Guardería Pokémon de la Ruta 7 equipando {evolution_stone['name_es']} a su progenitor."
        elif nat_id in (29, 32):
            summary = "Obtenible mediante crianza en la Guardería Pokémon de la Ruta 7 (Nidoran♀ y Nidoran♂ nacen al 50 % al criar con Ditto)."
        elif nat_id in (313, 314):
            summary = "Obtenible mediante crianza en la Guardería Pokémon de la Ruta 7 (Volbeat e Illumise nacen al 50 %)."
        else:
            summary = "Obtenible criando a su evolución capturable en Kalos en la Guardería Pokémon de la Ruta 7."
        obtaining = {
            "type": "breeding",
            "badge_label": "Crianza",
            "badge_color": "amber",
            "summary": summary,
            "locations": [DAYCARE_LOCATION],
            "evolution_info": evo_info,
        }
    else:
        obtaining = {
            "type": "transfer",
            "badge_label": "Banco de Pokémon",
            "badge_color": "amber",
            "summary": "Requiere transferencia desde generaciones anteriores mediante el Banco de Pokémon y el Poké Trasladador.",
            "locations": [
                {"area": "Banco de Pokémon / Poké Trasladador", "method": "Transferencia desde 5.ª generación (Banco de Pokémon)"}
            ],
            "evolution_info": evo_info,
        }

    if evo_info is None:
        obtaining.pop("evolution_info", None)

    # Rutas multimedia (Unown usa forma F en grid; Xerneas usa Forma Activa colorida en HOME)
    is_unown = (nat_id == 201)
    is_xerneas = (nat_id == 716)
    home_stem = "201-f" if is_unown else ("716-active" if is_xerneas else str(nat_id))
    grid_stem = "unown/f" if is_unown else str(nat_id)
    icon_stem = "201-f" if is_unown else str(nat_id)

    game_data = {
        "generation": 6,
        "game_slug": "x",
        "game_name": "Pokémon X",
        "is_regional": is_regional,
    }
    if kalos_section:
        game_data["kalos_section"] = kalos_section
        game_data["kalos_section_number"] = display_number

    if nat_id in TORCHIC_LINE_OBTAINING_X:
        override = dict(TORCHIC_LINE_OBTAINING_X[nat_id])
        if obtaining.get("evolution_info"):
            override["evolution_info"] = obtaining["evolution_info"]
        obtaining = override

    return {
        "id": entry_id,
        "entry_number": entry_number,
        "display_number": display_number,
        "game_slug": "x",
        "is_hatchable": is_hatchable,
        "pokemon": {
            "national_number": nat_id,
            "name": sp["name"],
            "display_name": sp["display_name"],
            "category": sp.get("category", "Pokémon"),
            "height": sp.get("height", 0),
            "weight": sp.get("weight", 0),
            "sprite_url": f"/media/pokemon/home/{home_stem}.png",
            "sprite_shiny_url": None,
            "artwork_shiny_url": f"/media/pokemon/home/shiny/{home_stem}.png",
            "primary_type": p_type,
            "secondary_type": s_type,
        },
        "primary_type": p_type,
        "primary_type_display": p_type.capitalize(),
        "primary_type_es": TYPE_NAMES_ES.get(p_type, p_type.capitalize()),
        "secondary_type": s_type,
        "secondary_type_display": s_type.capitalize() if s_type else "",
        "secondary_type_es": TYPE_NAMES_ES.get(s_type, s_type.capitalize()) if s_type else "",
        "game_sprite_url": f"/media/pokemon/sprites/x/{grid_stem}.png",
        "game_sprite_shiny_url": f"/media/pokemon/sprites/x_shiny/{grid_stem}.png",
        "game_sprite_back_url": f"/media/pokemon/sprites/x/back/{grid_stem}.png",
        "game_sprite_shiny_back_url": f"/media/pokemon/sprites/x_shiny/back/{grid_stem}.png",
        "modern_sprite_shiny_url": f"/media/pokemon/home/shiny/{home_stem}.png",
        "modal_retro_sprite_url": f"/media/pokemon/sprites/x_animated/{grid_stem}.gif",
        "modal_retro_sprite_shiny_url": f"/media/pokemon/sprites/x_animated_shiny/{grid_stem}.gif",
        "modal_retro_sprite_back_url": f"/media/pokemon/sprites/x_animated/back/{grid_stem}.gif",
        "modal_retro_sprite_shiny_back_url": f"/media/pokemon/sprites/x_animated_shiny/back/{grid_stem}.gif",
        "pc_icon_url": f"/media/pokemon/icons/gen6/{icon_stem}.png",
        "cry_url": f"/media/pokemon/cries/latest/{nat_id}.ogg",
        "flavor_text": descriptions_x.get(str(nat_id), ""),
        "obtaining_info": obtaining,
        "evolution_stone": evolution_stone,
        "notes": notes,
        "game_data": game_data,
    }


def main():
    print("Compilando catálogos oficiales de Pokémon X...")
    with open(CACHE_DIR / "pokemon_721_species.json", "r", encoding="utf-8") as f:
        species_721 = json.load(f)
    with open(CACHE_DIR / "gen6_evolutions.json", "r", encoding="utf-8") as f:
        evos_gen6 = json.load(f)
    with open(CACHE_DIR / "kalos_pokedex_457.json", "r", encoding="utf-8") as f:
        kalos_457 = json.load(f)
    with open(CACHE_DIR / "encounters_x.json", "r", encoding="utf-8") as f:
        encounters_x = json.load(f)
    with open(CACHE_DIR / "wikidex_x_descriptions.json", "r", encoding="utf-8") as f:
        descriptions_x = json.load(f)

    x_exclusives = set(VERSION_EXCLUSIVES_CATALOG["x"])
    y_exclusives = set(VERSION_EXCLUSIVES_CATALOG["y"])
    x_transfers = set(VERSION_TRANSFERS_CATALOG["x"])

    # 1. Catálogo Regional de Kalos (457 especies, IDs 13001..13457)
    regional_entries = []
    for item in kalos_457:
        e_num = int(item["entry_number"])
        regional_entries.append(
            build_entry(
                entry_id=13000 + e_num,
                entry_number=e_num,
                display_number=item["display_number"],
                nat_id=int(item["national_number"]),
                is_regional=True,
                kalos_section=item["section"],
                species_721=species_721,
                evos_gen6=evos_gen6,
                encounters_x=encounters_x,
                descriptions_x=descriptions_x,
                y_exclusives=y_exclusives,
                x_exclusives=x_exclusives,
                x_transfers=x_transfers,
            )
        )

    # 2. Catálogo Nacional (721 especies, IDs 13501..14221)
    national_entries = []
    for nat_id in range(1, 722):
        national_entries.append(
            build_entry(
                entry_id=13500 + nat_id,
                entry_number=nat_id,
                display_number=f"{nat_id:03d}",
                nat_id=nat_id,
                is_regional=False,
                kalos_section=None,
                species_721=species_721,
                evos_gen6=evos_gen6,
                encounters_x=encounters_x,
                descriptions_x=descriptions_x,
                y_exclusives=y_exclusives,
                x_exclusives=x_exclusives,
                x_transfers=x_transfers,
            )
        )

    CATALOGS_DIR.mkdir(parents=True, exist_ok=True)
    reg_path = CATALOGS_DIR / "x.json"
    nat_path = CATALOGS_DIR / "x_national.json"
    with open(reg_path, "w", encoding="utf-8") as f:
        json.dump(regional_entries, f, ensure_ascii=False, indent=2)
    with open(nat_path, "w", encoding="utf-8") as f:
        json.dump(national_entries, f, ensure_ascii=False, indent=2)

    print(f"[OK] {reg_path.name}: {len(regional_entries)} entradas (IDs {regional_entries[0]['id']}..{regional_entries[-1]['id']})")
    print(f"[OK] {nat_path.name}: {len(national_entries)} entradas (IDs {national_entries[0]['id']}..{national_entries[-1]['id']})")


if __name__ == "__main__":
    main()
