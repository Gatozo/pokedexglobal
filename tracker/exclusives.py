"""

Módulo centralizado para la gestión de versiones emparejadas y Pokémon exclusivos por edición.

Diseñado para ser escalable a todas las generaciones Pokémon presentes y futuras.

"""

from typing import Dict, List, Optional, Any

from .models import Game, Pokedex

from .catalog_service import CatalogEntry, get_pokemon_by_national_number

from .utils import get_home_vertical_offset_for_url





# Emparejamiento de juegos por slug de versión (Juego -> [Juegos Contraparte])

GAME_COUNTERPARTS: Dict[str, List[str]] = {

    # Gen 1

    'red': ['blue'],

    'blue': ['red'],

    'yellow': ['red', 'blue'],

    # Gen 2

    'gold': ['silver', 'crystal'],

    'silver': ['gold', 'crystal'],

    'crystal': ['gold', 'silver'],

    # Gen 3

    'ruby': ['sapphire'],

    'sapphire': ['ruby'],

    'emerald': ['ruby', 'sapphire'],

    'firered': ['leafgreen'],

    'leafgreen': ['firered'],

    # Gen 4

    'diamond': ['pearl'],

    'pearl': ['diamond'],

    'platinum': ['diamond', 'pearl'],

    'heartgold': ['soulsilver'],

    'soulsilver': ['heartgold'],



    # Gen 5

    'black': ['white'],

    'white': ['black'],

    'black-2': ['white-2'],

    'white-2': ['black-2'],

    # Gen 6

    'x': ['y'],

    'y': ['x'],

    'omega-ruby': ['alpha-sapphire'],

    'alpha-sapphire': ['omega-ruby'],

    # Gen 7

    'sun': ['moon'],

    'moon': ['sun'],

    'ultra-sun': ['ultra-moon'],

    'ultra-moon': ['ultra-sun'],

    'lets-go-pikachu': ['lets-go-eevee'],

    'lets-go-eevee': ['lets-go-pikachu'],

    # Gen 8

    'sword': ['shield'],

    'shield': ['sword'],

    'brilliant-diamond': ['shining-pearl'],

    'shining-pearl': ['brilliant-diamond'],

    # Gen 9

    'scarlet': ['violet'],

    'violet': ['scarlet'],

}



# Catálogo canónico de números de Pokédex Nacional exclusivos de cada versión

VERSION_EXCLUSIVES_CATALOG: Dict[str, List[int]] = {

    # Gen 1

    'red': [

        23, 24,      # Ekans, Arbok

        43, 44, 45,  # Oddish, Gloom, Vileplume

        56, 57,      # Mankey, Primeape

        58, 59,      # Growlithe, Arcanine

        123,         # Scyther

        125,         # Electabuzz

    ],

    'blue': [

        27, 28,      # Sandshrew, Sandslash

        37, 38,      # Vulpix, Ninetales

        52, 53,      # Meowth, Persian

        69, 70, 71,  # Bellsprout, Weepinbell, Victreebel

        126,         # Magmar

        127,         # Pinsir

    ],

    'yellow': [],    # Amarillo no tiene exclusivos propios bloqueados hacia Rojo/Azul

    # Gen 2

    'gold': [56, 57, 58, 59, 167, 168, 207, 216, 217, 226],

    'silver': [37, 38, 52, 53, 165, 166, 225, 227, 231, 232],

    'crystal': [251],

    # Gen 3

    'ruby': [273, 274, 275, 303, 335, 338, 381, 383],

    'sapphire': [270, 271, 272, 302, 336, 337, 380, 382],

    'emerald': [

        52, 53,                             # Meowth (Intercambio en Frente de Batalla), Persian (Evolución)

        132,                                # Ditto (Túnel del Desierto)

        151,                                # Mew (Evento Isla Suprema con Mapa Viejo)

        152, 153, 154,                      # Chikorita (Regalo Abedul), Bayleef, Meganium

        155, 156, 157,                      # Cyndaquil (Regalo Abedul), Quilava, Typhlosion

        158, 159, 160,                      # Totodile (Regalo Abedul), Croconaw, Feraligatr

        163, 164,                           # Hoothoot, Noctowl (Zona Safari expansión)

        165, 166,                           # Ledyba, Ledian (Zona Safari expansión)

        167, 168,                           # Spinarak, Ariados (Zona Safari expansión)

        179, 180, 181,                      # Mareep, Flaaffy, Ampharos (Zona Safari expansión)

        185,                                # Sudowoodo (Frente de Batalla)

        190,                                # Aipom (Zona Safari expansión)

        191, 192,                           # Sunkern, Sunflora (Zona Safari expansión)

        194, 195,                           # Wooper, Quagsire (Zona Safari expansión)

        204, 205,                           # Pineco, Forretress (Zona Safari expansión)

        207,                                # Gligar (Zona Safari expansión)

        209, 210,                           # Snubbull, Granbull (Zona Safari expansión)

        213,                                # Shuckle (Zona Safari expansión)

        216, 217,                           # Teddiursa, Ursaring (Zona Safari expansión)

        223, 224,                           # Remoraid, Octillery (Zona Safari expansión)

        228, 229,                           # Houndour, Houndoom (Zona Safari expansión)

        234,                                # Stantler (Zona Safari expansión)

        235,                                # Smeargle (Cueva Taller)

        241,                                # Miltank (Zona Safari expansión)

        249, 250,                           # Lugia, Ho-Oh (Evento Roca Ombligo con Ticket Místico)

        386,                                # Deoxys (Evento Isla Origen con Ori-Ticket)

    ],

    'firered': [

        23, 24,           # Ekans, Arbok

        43, 44, 45, 182,  # Oddish, Gloom, Vileplume, Bellossom

        54, 55,           # Psyduck, Golduck

        58, 59,           # Growlithe, Arcanine

        90, 91,           # Shellder, Cloyster

        123, 212,         # Scyther, Scizor

        125, 239,         # Electabuzz, Elekid

        194, 195,         # Wooper, Quagsire

        198,              # Murkrow

        211,              # Qwilfish

        225,              # Delibird

        227,              # Skarmory

    ],

    'leafgreen': [

        27, 28,           # Sandshrew, Sandslash

        37, 38,           # Vulpix, Ninetales

        69, 70, 71,       # Bellsprout, Weepinbell, Victreebel

        79, 80, 199,      # Slowpoke, Slowbro, Slowking

        120, 121,         # Staryu, Starmie

        126, 240,         # Magmar, Magby

        127,              # Pinsir

        183, 184, 298,    # Marill, Azumarill, Azurill

        200,              # Misdreavus

        215,              # Sneasel

        223, 224,         # Remoraid, Octillery

        226,              # Mantine

    ],

    # Gen 4

    'diamond': [

        86, 87,           # Seel, Dewgong (Surf / Supercaña en Rutas 226, 230)

        123, 212,         # Scyther (Ruta 229), Scizor

        198, 430,         # Murkrow (Bosque Vetusto y Torre Perdida por la noche), Honchkrow

        246, 247, 248,    # Larvitar (Ruta 207 con Poké Radar), Pupitar, Tyranitar

        261, 262,         # Poochyena (Ruta 214 con Poké Radar), Mightyena

        304, 305, 306,    # Aron (Forja Fuego con Poké Radar), Lairon, Aggron

        352,              # Kecleon (Ruta 210 norte con Poké Radar)

        408, 409,         # Cranidos (Fósil Cráneo en Subsuelo de Sinnoh), Rampardos

        434, 435,         # Stunky (Rutas 206, 214, 221), Skuntank

        483,              # Dialga (Columna Lanza)

    ],

    'pearl': [

        79, 80, 199,      # Slowpoke, Slowbro, Slowking

        127,              # Pinsir

        200, 429,         # Misdreavus, Mismagius

        228, 229,         # Houndour, Houndoom

        234,              # Stantler

        363, 364, 365,    # Spheal, Sealeo, Walrein

        371, 372, 373,    # Bagon, Shelgon, Salamence

        410, 411,         # Shieldon, Bastiodon

        431, 432,         # Glameow, Purugly

        484,              # Palkia

    ],

    'platinum': [

        # Ausentes por completo en Diamante y Perla (3 en Dex Regional de Sinnoh, 6 solo en Nacional)

        114, 465,         # Tangela (Gran Pantano), Tangrowth (evolución nueva de 4.ª Gen)

        357,              # Tropius (Gran Pantano)

        144, 145, 146,    # Articuno, Zapdos, Moltres (Errantes en Sinnoh tras hablar con el Prof. Oak)

        377, 378, 379,    # Regirock, Regice, Registeel (Ruinas en Platino con Regigigas de evento)

        # Nativos en Platino que en Diamante/Perla exigen Inserción Dual (Ranura 2 de GBA)

        239, 125, 466,    # Elekid, Electabuzz (Ruta 222), Electivire (D/P: Rojo Fuego en Ranura 2)

        240, 126, 467,    # Magby, Magmar (Forja Fuego), Magmortar (D/P: Verde Hoja en Ranura 2)

        207, 472,         # Gligar (Ruta 206), Gliscor (D/P: Esmeralda en Ranura 2)

    ],

    'heartgold': [

        56, 57,           # Mankey, Primeape

        58, 59,           # Growlithe, Arcanine

        138, 139,         # Omanyte, Omastar (Fósil Hélix por Golpe Roca)

        167, 168,         # Spinarak, Ariados

        207, 472,         # Gligar, Gliscor

        226, 458,         # Mantine, Mantyke

        231, 232,         # Phanpy, Donphan

        302,              # Sableye

        343, 344,         # Baltoy, Claydol

        347, 348,         # Anorith, Armaldo (Fósil Garra por Golpe Roca)

        380,              # Latias (Errante en Kanto)

        382,              # Kyogre (Torre Oculta con Esfera Azul)

    ],

    'soulsilver': [

        37, 38,           # Vulpix, Ninetales

        52, 53,           # Meowth, Persian

        140, 141,         # Kabuto, Kabutops (Fósil Domo por Golpe Roca)

        165, 166,         # Ledyba, Ledian

        216, 217,         # Teddiursa, Ursaring

        225,              # Delibird

        227,              # Skarmory

        303,              # Mawile

        316, 317,         # Gulpin, Swalot

        345, 346,         # Lileep, Cradily (Fósil Raíz por Golpe Roca)

        381,              # Latios (Errante en Kanto)

        383,              # Groudon (Torre Oculta con Esfera Roja)

    ],

    # Gen 5
    'black': [
        # Teselia (Cottonee y Whimsicott se excluyen: Petilil/Lilligant se obtienen por intercambio interno en Ciudad Esmalte)
        574, 575, 576, 629, 630, 641, 643,
        # Nacional (Manadas / Rutas; #313 Volbeat se excluye porque en Gen 5 se obtiene criando a Illumise)
        13, 14, 15, 198, 228, 229, 285, 286, 311, 430
    ],
    'white': [
        # Teselia (Petilil y Lilligant se excluyen: Cottonee/Whimsicott se obtienen por intercambio interno en Ciudad Esmalte)
        577, 578, 579, 627, 628, 642, 644,
        # Nacional (Manadas / Rutas; #314 Illumise se excluye porque en Gen 5 se obtiene criando a Volbeat con Ditto)
        10, 11, 12, 46, 47, 200, 261, 262, 312, 429,
        # Bosque Blanco (100 especies de 33 familias exclusivas frente a Ciudad Negra de Negro; #399 Bidoof / #400 Bibarel se excluyen porque Bibarel aparece salvaje en Puente Villa en Negro)
        16, 17, 18, 29, 30, 31, 32, 33, 34, 43, 44, 45, 63, 64, 65, 66, 67, 68,
        69, 70, 71, 81, 82, 92, 93, 94, 111, 112, 113, 125, 126, 137, 175, 176,
        179, 180, 181, 182, 183, 184, 187, 188, 189, 194, 195, 233, 239, 240,
        242, 265, 266, 267, 268, 269, 270, 271, 272, 273, 274, 275, 280, 281,
        282, 283, 284, 287, 288, 289, 293, 294, 295, 298, 304, 305, 306, 315,
        328, 329, 330, 341, 342, 371, 372, 373, 396, 397, 398, 403,
        404, 405, 406, 407, 440, 462, 464, 466, 467, 468, 474, 475
    ],
    # Gen 5 Secuelas (Teselia 2):
    # - #313 Volbeat / #314 Illumise excluidos por crianza multiespecie con Ditto en 5.ª Gen.
    # - #546 Cottonee / #547 Whimsicott y #548 Petilil / #549 Lilligant excluidos por intercambio NPC en Ruta 4.
    'black-2': [
        # Familia Weedle (Claro Oculto Bosque Azulejo + crianza/evolución)
        13, 14, 15,
        # Familia Magby (Polígono Hormigón)
        126, 240, 467,
        # Familia Spinarak (Manada en Ruta 22)
        167, 168,
        # Familia Sudowoodo (Manada en Ruta 20)
        185, 438,
        # Heracross (Ruta 12 / Bosque de los Perdidos)
        214,
        # Plusle (Manada en Ruta 6)
        311,
        # Familia Spoink (Montaña Reversia)
        325, 326,
        # Familia Buneary (Ciudad Porcelana)
        427, 428,
        # Familia Stunky (Misión Zona Nexo en Claros Ocultos)
        434, 435,
        # Familia Gible (Regalo variocolor de Guayo en Pueblo Ocre tras Rascacielos Negro)
        443, 444, 445,
        # Familia Gothita
        574, 575, 576,
        # Familia Vullaby
        629, 630,
        # Legendarios exclusivos de Negro 2 (Registeel, Latios, Zekrom)
        379, 381, 644,
    ],
    'white-2': [
        # Familia Caterpie
        10, 11, 12,
        # Familia Elekid
        125, 239, 466,
        # Familia Mr. Mime
        122, 439,
        # Pinsir
        127,
        # Familia Ledyba
        165, 166,
        # Familia Skitty
        300, 301,
        # Minun
        312,
        # Familia Numel
        322, 323,
        # Familia Glameow
        431, 432,
        # Familia Solosis
        577, 578, 579,
        # Familia Rufflet
        627, 628,
        # Legendarios exclusivos de Blanco 2 (Regice vía Clave Iceberg, Latias, Reshiram)
        378, 380, 643,
    ],
    # Gen 6 (Pokémon X y Pokémon Y)
    'x': [
        # Familia Staryu
        120, 121,
        # Pinsir (+ Pinsirita)
        127,
        # Familia Houndour
        228, 229,
        # Familia Poochyena
        261, 262,
        # Familia Aron
        304, 305, 306,
        # Fósiles exclusivos de X en Cueva Brillante (post-Liga): Fósil Raíz y Fósil Garra
        345, 346, 347, 348,
        # Sawk
        539,
        # Familia Swirlix
        684, 685,
        # Familia Clauncher
        692, 693,
        # Legendario exclusivo de portada
        716,
    ],
    'y': [
        # Familia Shellder
        90, 91,
        # Fósiles exclusivos de Y en Cueva Brillante (post-Liga): Fósil Hélix y Fósil Domo
        138, 139, 140, 141,
        # Heracross (+ Heracrossita)
        214,
        # Familia Larvitar
        246, 247, 248,
        # Familia Electrike
        309, 310,
        # Familia Purrloin
        509, 510,
        # Throh
        538,
        # Familia Spritzee
        682, 683,
        # Familia Skrelp
        690, 691,
        # Legendario exclusivo de portada
        717,
    ],

}



# 184 especies no nativas de Hoenn requeridas para completar la Pokédex Nacional en Pokémon Rubí y Zafiro

NON_HOENN_TRANSFERS_RUBY = [

    1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20,

    21, 22, 23, 24, 29, 30, 31, 32, 33, 34, 35, 36, 46, 47, 48, 49, 50, 51,

    52, 53, 56, 57, 58, 59, 60, 61, 62, 69, 70, 71, 77, 78, 79, 80, 83, 86,

    87, 90, 91, 92, 93, 94, 95, 96, 97, 98, 99, 102, 103, 104, 105, 106, 107,

    108, 113, 114, 115, 122, 123, 124, 125, 126, 128, 131, 132, 133, 134, 135,

    136, 137, 138, 139, 140, 141, 142, 143, 144, 145, 146, 147, 148, 149, 150,

    151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 161, 162, 163, 164, 165,

    166, 167, 168, 173, 175, 176, 179, 180, 181, 185, 186, 187, 188, 189, 190,

    191, 192, 193, 194, 195, 196, 197, 198, 199, 200, 201, 204, 205, 206, 207,

    208, 209, 210, 211, 212, 213, 215, 216, 217, 220, 221, 223, 224, 225, 226,

    228, 229, 233, 234, 235, 236, 237, 238, 239, 240, 241, 242, 243, 244, 245,

    246, 247, 248, 249, 250, 251

]



# En Pokémon Esmeralda, 45 especies no nativas de Hoenn pueden conseguirse directamente en el juego:

# - Expansión postgame de la Zona Safari (Áreas 5 y 6): 30 especies de Johto

# - Túnel del Desierto: Ditto (#132)

# - Frente de Batalla: Sudowoodo (#185), Smeargle (#235) y Meowth (#052 por intercambio NPC) -> Persian (#053)

# - Villa Raíz: Regalo de iniciales de Johto del Prof. Abedul tras completar las 200 de Hoenn (#152-#160)

# - Eventos insulares del cartucho: Mew (#151 en Isla Suprema con Mapa Viejo), Lugia (#249) y Ho-Oh (#250 en Roca Ombligo con Ticket Místico)

# Por tanto, solo 139 especies de la Pokédex Nacional requieren transferencia externa obligatoria.

EMERALD_IN_GAME_OBTAINABLE_NON_HOENN = {

    52, 53,                             # Meowth (Intercambio en Frente de Batalla), Persian (Evolución)

    132,                                # Ditto (Túnel del Desierto)

    151,                                # Mew (Evento Isla Suprema con Mapa Viejo)

    152, 153, 154,                      # Chikorita (Regalo Abedul), Bayleef, Meganium

    155, 156, 157,                      # Cyndaquil (Regalo Abedul), Quilava, Typhlosion

    158, 159, 160,                      # Totodile (Regalo Abedul), Croconaw, Feraligatr

    163, 164, 165, 166, 167, 168,       # Hoothoot, Noctowl, Ledyba, Ledian, Spinarak, Ariados (Zona Safari)

    179, 180, 181,                      # Mareep, Flaaffy, Ampharos (Zona Safari)

    185,                                # Sudowoodo (Frente de Batalla)

    190,                                # Aipom (Zona Safari)

    191, 192,                           # Sunkern, Sunflora (Zona Safari)

    194, 195,                           # Wooper, Quagsire (Zona Safari)

    204, 205,                           # Pineco, Forretress (Zona Safari)

    207,                                # Gligar (Zona Safari)

    209, 210,                           # Snubbull, Granbull (Zona Safari)

    213,                                # Shuckle (Zona Safari)

    216, 217,                           # Teddiursa, Ursaring (Zona Safari)

    223, 224,                           # Remoraid, Octillery (Zona Safari)

    228, 229,                           # Houndour, Houndoom (Zona Safari)

    234,                                # Stantler (Zona Safari)

    235,                                # Smeargle (Cueva Taller)

    241,                                # Miltank (Zona Safari)

    249, 250,                           # Lugia, Ho-Oh (Evento Roca Ombligo con Ticket Místico)

}

EMERALD_CATCHABLE_JOHTO = EMERALD_IN_GAME_OBTAINABLE_NON_HOENN

NON_HOENN_TRANSFERS_EMERALD = [num for num in NON_HOENN_TRANSFERS_RUBY if num not in EMERALD_IN_GAME_OBTAINABLE_NON_HOENN]



# 167 especies no nativas de Kanto y de las Islas Sétima requeridas para completar la Pokédex Nacional en Pokémon Rojo Fuego

NON_KANTO_SEVII_TRANSFERS_FIRERED = sorted(list(

    # Iniciales de Johto (9)

    set(range(152, 161)) |

    # Especies de Johto ausentes en FRLG (24)

    {179, 180, 181, 185, 190, 191, 192, 196, 197, 203, 204, 205, 209, 210, 213, 216, 217, 222, 228, 229, 234, 235, 241, 251} |

    # Especies de Hoenn ausentes en FRLG (#252 a #385, 134; #386 Deoxys es evento insular en Isla Origen)

    set(range(252, 386))

))



# 90 especies requeridas mediante transferencia externa o intercambio para completar la Pokédex Nacional

# en Pokémon Diamante:

# 1. Iniciales y legendarios foráneos de Kanto, Johto y Hoenn (48 especies).

# 2. Especies de Inserción Dual exclusiva (Ranura 2 de GBA) y sus evoluciones (39 especies).

# 3. Especies completamente ausentes en estado salvaje en Sinnoh en D/P y sus evoluciones (3 especies: Tangela #114, Tangrowth #465 y Tropius #357).

# (Nota: Especies como Koffing, Ledyba, Spinarak, Poochyena, Taillow, Whismur, Shuppet y Wynaut no requieren transferencia externa

#  ya que sus evoluciones o progenitores -Weezing, Ledian, Ariados, Mightyena, Swellow, Loudred, Banette y Wobbuffet- aparecen de forma nativa en Sinnoh.

#  Gengar tampoco requiere transferencia externa ya que Gastly y Haunter aparecen salvajes en Sinnoh y Gengar se obtiene evolucionando por intercambio).

NON_SINNOH_TRANSFERS_DIAMOND = sorted(list(

    # Iniciales de Kanto, Johto y Hoenn (27)

    set(range(1, 10)) | set(range(152, 161)) | set(range(252, 261)) |

    # Legendarios y singulares de Kanto (5)

    {144, 145, 146, 150, 151} |

    # Legendarios y singulares de Johto (6)

    {243, 244, 245, 249, 250, 251} |

    # Legendarios y singulares de Hoenn (10)

    {377, 378, 379, 380, 381, 382, 383, 384, 385, 386} |

    # Inserción Dual exclusiva (Ranura 2 de GBA) y sus líneas evolutivas (39)

    {

        # Rojo Fuego: Caterpie (10-12), Ekans (23-24), Growlithe (58-59), Elekid (239, 125, 466)

        10, 11, 12, 23, 24, 58, 59, 239, 125, 466,

        # Verde Hoja: Weedle (13-15), Sandshrew (27-28), Vulpix (37-38), Magby (240, 126, 467)

        13, 14, 15, 27, 28, 37, 38, 240, 126, 467,

        # Rubí: Seedot (273-275), Mawile (303), Zangoose (335), Solrock (338)

        273, 274, 275, 303, 335, 338,

        # Zafiro: Lotad (270-272), Sableye (302), Seviper (336), Lunatone (337)

        270, 271, 272, 302, 336, 337,

        # Esmeralda: Pineco (204-205), Gligar (207, 472), Shuckle (213), Teddiursa (216-217)

        204, 205, 207, 472, 213, 216, 217

    } |

    # Especies totalmente ausentes en Sinnoh en D/P y sus evoluciones (3)

    {

        114, 465,           # Tangela, Tangrowth

        357                 # Tropius

    }

))



# 79 especies requeridas mediante transferencia externa, Parque Compi o intercambio para completar la Pokédex Nacional

# en Pokémon Platino (desclasificando a las Aves Legendarias errantes y especies nativas de la Pokédex expandida como Tangela, Tropius, Electabuzz, Magmar y Gligar):

NON_SINNOH_TRANSFERS_PLATINUM = sorted(list(

    # Iniciales de Kanto, Johto y Hoenn (27)

    set(range(1, 10)) | set(range(152, 161)) | set(range(252, 261)) |

    # Legendarios y singulares foráneos de Kanto (2: Mewtwo y Mew)

    {150, 151} |

    # Legendarios y singulares foráneos de Johto (6: Raikou, Entei, Suicune, Lugia, Ho-Oh, Celebi)

    {243, 244, 245, 249, 250, 251} |

    # Legendarios y singulares foráneos de Hoenn (7: Latias, Latios, Kyogre, Groudon, Rayquaza, Jirachi, Deoxys)

    {380, 381, 382, 383, 384, 385, 386} |

    # Especies ausentes en estado salvaje en Sinnoh en Platino (6)

    {

        328, 329, 330,      # Trapinch, Vibrava, Flygon

        366, 367, 368       # Clamperl, Huntail, Gorebyss

    } |

    # Inserción Dual exclusiva (Ranura 2 de GBA) y sus líneas evolutivas sin otra forma de obtención en Platino (31)

    {

        # Rojo Fuego: Caterpie (10-12), Ekans (23-24), Growlithe (58-59)

        10, 11, 12, 23, 24, 58, 59,

        # Verde Hoja: Weedle (13-15), Sandshrew (27-28), Vulpix (37-38)

        13, 14, 15, 27, 28, 37, 38,

        # Rubí: Seedot (273-275), Mawile (303), Zangoose (335), Solrock (338)

        273, 274, 275, 303, 335, 338,

        # Zafiro: Lotad (270-272), Sableye (302), Seviper (336), Lunatone (337)

        270, 271, 272, 302, 336, 337,

        # Esmeralda: Pineco (204-205), Shuckle (213), Teddiursa (216-217)

        204, 205, 213, 216, 217

    }

))



# Gen 4 (HeartGold y SoulSilver comparten exactamente la misma lista de transferencias obligatorias)
NON_JOHTO_KANTO_TRANSFERS_HGSS: List[int] = sorted(list(
    # Iniciales de Sinnoh (9)
    set(range(387, 396)) |
    # Fósiles inaccesibles de Sinnoh (4)
    {408, 409, 410, 411} |
    # Especies salvajes ausentes en HGSS (7)
    {425, 426, 431, 432, 434, 435, 479} |
    # Evoluciones dependientes de Sinnoh (4)
    {462, 476, 470, 471} |
    # Legendarios y singulares foráneos o de evento (18)
    {151, 251, 377, 378, 379, 385, 386, 480, 481, 482, 485, 486, 488, 489, 490, 491, 492, 493}
))

# 178 especies de generaciones anteriores (Gen 1–4) requeridas mediante el Pokétransfer de la Ruta 15
# para completar la Pokédex Nacional en Pokémon Negro (excluye especies de manada diaria, el Munchlax de Pueblo Arenisca, Snorlax y especies nativas/de evento de 5.ª Gen):
NON_UNOVA_TRANSFERS_BLACK = [
    1, 2, 3, 4, 5, 6, 7, 8, 9, 23, 24, 25, 26, 50, 51, 52, 53, 58,
    59, 72, 73, 88, 89, 96, 97, 100, 101, 109, 110, 122, 123, 128,
    133, 134, 135, 136, 144, 145, 146, 150, 151, 152, 153, 154,
    155, 156, 157, 158, 159, 160, 172, 177, 178, 185, 190, 196, 197,
    201, 203, 209, 210, 212, 216, 217, 218, 219, 227, 231, 232, 241,
    243, 244, 245, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258,
    259, 260, 263, 264, 290, 291, 292, 296, 297, 299, 300, 301, 307,
    308, 309, 310, 316, 317, 322, 323, 324, 325, 326, 327, 331, 332,
    351, 352, 355, 356, 361, 362, 377, 378, 379, 380, 381, 382, 383,
    384, 385, 386, 387, 388, 389, 390, 391, 392, 393, 394, 395, 412,
    413, 414, 417, 422, 423, 424, 427, 428, 431, 432, 434, 435, 438,
    439, 441, 442, 443, 444, 445, 451, 452, 455, 459, 460, 470,
    471, 476, 477, 478, 480, 481, 482, 483, 484, 485, 486, 487, 488,
    489, 490, 491, 492, 493
]

# 160 especies de generaciones anteriores (Gen 1–4) ausentes en Pokémon Negro 2 y Blanco 2
# que requieren transferencia desde 4.ª Gen vía Pokétransfer (Ruta 15) o intercambio desde Negro/Blanco
# (excluye todas las especies obtenibles por encuentros salvajes, 20 Claros Ocultos, 19 manadas,
# 9 fósiles, regalos, intercambios NPC, intercambios de Belinda/Julián y exclusivos de Blanco 2; cero especies Gen 5):
NON_UNOVA_TRANSFERS_B2W2 = [
    1, 2, 3, 4, 5, 6, 7, 8, 9, 16, 17, 18, 23, 24, 25, 26, 43, 44, 45, 46, 47,
    50, 51, 66, 67, 68, 69, 70, 71, 72, 73, 74, 75, 76, 77, 78, 92, 93, 94,
    100, 101, 102, 103, 104, 105, 106, 107, 115, 123, 124, 128, 137, 144, 145,
    146, 150, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160, 172, 182, 200,
    201, 212, 218, 219, 228, 229, 233, 234, 235, 236, 237, 238, 241, 243, 244,
    245, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260, 261, 262,
    263, 264, 265, 266, 267, 268, 269, 290, 291, 292, 293, 294, 295, 324, 355,
    356, 358, 361, 362, 382, 383, 384, 385, 386, 387, 388, 389, 390, 391, 392,
    393, 394, 395, 396, 397, 398, 401, 402, 403, 404, 405, 412, 413, 414, 420,
    421, 429, 433, 459, 460, 474, 477, 478, 483, 484, 487, 489, 490, 491, 492,
    493
]

# Catálogo canónico de Pokémon a transferir (Cápsula del Tiempo / Ediciones previas o externas)
# Especies ausentes en estado salvaje en la versión que requieren transferencia externa obligatoria.
VERSION_TRANSFERS_CATALOG: Dict[str, List[int]] = {
    # Gen 1 (Amarillo no tiene versión gemela y requiere transferir 13 Pokémon de Rojo/Azul)
    'yellow': [
        13, 14, 15,  # Weedle, Kakuna, Beedrill (Rojo / Azul)
        23, 24,      # Ekans, Arbok (Rojo)
        26,          # Raichu (El Pikachu inicial rehúsa evolucionar; requiere intercambio)
        52, 53,      # Meowth, Persian (Azul)
        109, 110,    # Koffing, Weezing (Rojo / Azul)
        124,         # Jynx (Rojo / Azul mediante intercambio NPC en Celeste)
        125,         # Electabuzz (Rojo)
        126,         # Magmar (Azul)
    ],
    # Gen 2 (Oro, Plata y Cristal no tienen fósiles ni iniciales ni legendarios de Kanto salvajes;
    # requieren transferencia desde Gen 1 mediante la Cápsula del Tiempo de Bill).
    'gold': [
        1, 2, 3,     # Bulbasaur, Ivysaur, Venusaur
        4, 5, 6,     # Charmander, Charmeleon, Charizard
        7, 8, 9,     # Squirtle, Wartortle, Blastoise
        138, 139,    # Omanyte, Omastar
        140, 141,    # Kabuto, Kabutops
        144, 145, 146, # Articuno, Zapdos, Moltres
        150, 151,    # Mewtwo, Mew
    ],
    'silver': [
        1, 2, 3,     # Bulbasaur, Ivysaur, Venusaur
        4, 5, 6,     # Charmander, Charmeleon, Charizard
        7, 8, 9,     # Squirtle, Wartortle, Blastoise
        138, 139,    # Omanyte, Omastar
        140, 141,    # Kabuto, Kabutops
        144, 145, 146, # Articuno, Zapdos, Moltres
        150, 151,    # Mewtwo, Mew
    ],
    'crystal': [
        1, 2, 3,        # Bulbasaur, Ivysaur, Venusaur
        4, 5, 6,        # Charmander, Charmeleon, Charizard
        7, 8, 9,        # Squirtle, Wartortle, Blastoise
        138, 139,       # Omanyte, Omastar
        140, 141,       # Kabuto, Kabutops
        144, 145, 146,  # Articuno, Zapdos, Moltres
        150, 151,       # Mewtwo, Mew
    ],
    # Gen 3 (Pokédex Nacional de Rubí, Zafiro, Esmeralda y Rojo Fuego)
    'ruby': NON_HOENN_TRANSFERS_RUBY,
    'sapphire': NON_HOENN_TRANSFERS_RUBY,
    'emerald': NON_HOENN_TRANSFERS_EMERALD,
    'firered': NON_KANTO_SEVII_TRANSFERS_FIRERED,
    'leafgreen': NON_KANTO_SEVII_TRANSFERS_FIRERED,
    # Gen 4 (Pokédex Nacional de Diamante, Perla y Platino)
    'diamond': NON_SINNOH_TRANSFERS_DIAMOND,
    'pearl': NON_SINNOH_TRANSFERS_DIAMOND,
    'platinum': NON_SINNOH_TRANSFERS_PLATINUM,
    'heartgold': NON_JOHTO_KANTO_TRANSFERS_HGSS,
    'soulsilver': NON_JOHTO_KANTO_TRANSFERS_HGSS,
    # Gen 5 (Pokédex Nacional de Pokémon Negro, Blanco, Negro 2 y Blanco 2)
    'black': NON_UNOVA_TRANSFERS_BLACK,
    'white': NON_UNOVA_TRANSFERS_BLACK,
    'black-2': NON_UNOVA_TRANSFERS_B2W2,
    'white-2': NON_UNOVA_TRANSFERS_B2W2,
    # Gen 6 (Pokédex Nacional de Pokémon X — 125 especies estrictamente Gen 1-5 ausentes en Kalos/Safari Amistad)
    'x': [
        19, 20, 52, 53, 109, 110, 137, 151, 152, 153, 154, 155, 156, 157, 158, 159, 160,
        200, 201, 233, 234, 243, 244, 245, 249, 250, 251, 252, 253, 254, 255, 256, 257, 258, 259, 260,
        287, 288, 289, 343, 344, 349, 350, 351, 377, 378, 379, 380, 381, 382, 383, 384, 385, 386,
        387, 388, 389, 390, 391, 392, 393, 394, 395, 401, 402, 420, 421, 427, 428, 429, 431, 432,
        456, 457, 474, 480, 481, 482, 483, 484, 485, 486, 487, 488, 489, 490, 491, 492, 493, 494,
        495, 496, 497, 498, 499, 500, 501, 502, 503, 546, 547, 554, 555, 562, 563, 592, 593,
        602, 603, 604, 605, 606, 626, 638, 639, 640, 641, 642, 643, 644, 645, 646, 647, 648, 649,
    ],
}



# Metadatos descriptivos de la mecánica de transferencia según la generación y juego

VERSION_TRANSFERS_META: Dict[str, Dict[str, Any]] = {

    'yellow': {

        'mechanic_title': 'Transferencia Link • Gen 1',

        'mechanic_badge': 'Transferencia Link',

        'description': 'Estos 13 Pokémon no aparecen salvajes ni pueden evolucionar en tu edición de Pokémon Amarillo. Para completar la Pokédex requieres conseguirlos mediante transferencia o intercambio con un jugador de Pokémon Rojo o Pokémon Azul.',

        'origins': {

            13: 'Rojo / Azul',

            14: 'Rojo / Azul',

            15: 'Rojo / Azul',

            23: 'Rojo',

            24: 'Rojo',

            26: 'Rojo / Azul',

            52: 'Azul',

            53: 'Azul',

            109: 'Rojo / Azul',

            110: 'Rojo / Azul',

            124: 'Rojo / Azul',

            125: 'Rojo',

            126: 'Azul',

        }

    },

    'gold': {

        'mechanic_title': 'Cápsula del Tiempo • Gen 1',

        'mechanic_badge': 'Cápsula del Tiempo',

        'description': 'Estos 18 Pokémon no aparecen salvajes ni pueden conseguirse en Johto o Kanto de la 2.ª Generación. Para completar la Pokédex requieres transferirlos desde la 1.ª Generación (Pokémon Rojo, Azul o Amarillo) utilizando la Cápsula del Tiempo de Bill en la planta superior del Centro Pokémon.',

        'default_origin': 'Rojo / Azul / Amarillo',

        'origins': {

            1: 'Rojo / Azul / Amarillo',

            2: 'Rojo / Azul / Amarillo',

            3: 'Rojo / Azul / Amarillo',

            4: 'Rojo / Azul / Amarillo',

            5: 'Rojo / Azul / Amarillo',

            6: 'Rojo / Azul / Amarillo',

            7: 'Rojo / Azul / Amarillo',

            8: 'Rojo / Azul / Amarillo',

            9: 'Rojo / Azul / Amarillo',

            138: 'Rojo / Azul / Amarillo',

            139: 'Rojo / Azul / Amarillo',

            140: 'Rojo / Azul / Amarillo',

            141: 'Rojo / Azul / Amarillo',

            144: 'Rojo / Azul / Amarillo',

            145: 'Rojo / Azul / Amarillo',

            146: 'Rojo / Azul / Amarillo',

            150: 'Rojo / Azul / Amarillo',

            151: 'Evento Gen 1 / Rojo / Azul',

        }

    },

    'silver': {

        'mechanic_title': 'Cápsula del Tiempo • Gen 1',

        'mechanic_badge': 'Cápsula del Tiempo',

        'description': 'Estos 18 Pokémon no aparecen salvajes ni pueden conseguirse en Johto o Kanto de la 2.ª Generación. Para completar la Pokédex requieres transferirlos desde la 1.ª Generación (Pokémon Rojo, Azul o Amarillo) utilizando la Cápsula del Tiempo de Bill en la planta superior del Centro Pokémon.',

        'default_origin': 'Rojo / Azul / Amarillo',

        'origins': {

            1: 'Rojo / Azul / Amarillo',

            2: 'Rojo / Azul / Amarillo',

            3: 'Rojo / Azul / Amarillo',

            4: 'Rojo / Azul / Amarillo',

            5: 'Rojo / Azul / Amarillo',

            6: 'Rojo / Azul / Amarillo',

            7: 'Rojo / Azul / Amarillo',

            8: 'Rojo / Azul / Amarillo',

            9: 'Rojo / Azul / Amarillo',

            138: 'Rojo / Azul / Amarillo',

            139: 'Rojo / Azul / Amarillo',

            140: 'Rojo / Azul / Amarillo',

            141: 'Rojo / Azul / Amarillo',

            144: 'Rojo / Azul / Amarillo',

            145: 'Rojo / Azul / Amarillo',

            146: 'Rojo / Azul / Amarillo',

            150: 'Rojo / Azul / Amarillo',

            151: 'Evento Gen 1 / Rojo / Azul',

        }

    },

    'crystal': {

        'mechanic_title': 'Cápsula del Tiempo • Gen 1',

        'mechanic_badge': 'Cápsula del Tiempo',

        'description': 'Estos 18 Pokémon no aparecen salvajes ni pueden conseguirse en Johto o Kanto de la 2.ª Generación. Para completar la Pokédex requieres transferirlos desde la 1.ª Generación (Pokémon Rojo, Azul o Amarillo) utilizando la Cápsula del Tiempo de Bill en la planta superior del Centro Pokémon.',

        'default_origin': 'Rojo / Azul / Amarillo',

        'origins': {

            1: 'Rojo / Azul / Amarillo',

            2: 'Rojo / Azul / Amarillo',

            3: 'Rojo / Azul / Amarillo',

            4: 'Rojo / Azul / Amarillo',

            5: 'Rojo / Azul / Amarillo',

            6: 'Rojo / Azul / Amarillo',

            7: 'Rojo / Azul / Amarillo',

            8: 'Rojo / Azul / Amarillo',

            9: 'Rojo / Azul / Amarillo',

            138: 'Rojo / Azul / Amarillo',

            139: 'Rojo / Azul / Amarillo',

            140: 'Rojo / Azul / Amarillo',

            141: 'Rojo / Azul / Amarillo',

            144: 'Rojo / Azul / Amarillo',

            145: 'Rojo / Azul / Amarillo',

            146: 'Rojo / Azul / Amarillo',

            150: 'Rojo / Azul / Amarillo',

            151: 'Evento Gen 1 / Rojo / Azul',

        }

    },

    'ruby': {

        'mechanic_title': 'Transferencia Interjuegos • Gen 3',

        'mechanic_badge': 'GBA / GameCube',

        'description': (

            'La Pokédex Nacional de Pokémon Rubí consta de 386 Pokémon. Las 184 especies no nativas de Hoenn '

            'deben ser transferidas mediante cable link desde Pokémon Rojo Fuego, Pokémon Verde Hoja o Pokémon Esmeralda, '

            'o importadas desde títulos de Nintendo GameCube (Pokémon Colosseum y Pokémon XD: Gale of Darkness). '

            '¡IMPORTANTE!: Debido al cambio de arquitectura de hardware y datos, NO ES POSIBLE transferir Pokémon '

            'de ninguna forma desde los juegos de Primera Generación (Rojo, Azul, Amarillo) ni Segunda Generación (Oro, Plata, Cristal).'

        ),

        'default_origin': 'Rojo Fuego / Verde Hoja / GameCube',

        'incompatible_warning': 'Incompatible con 1.ª y 2.ª Generación (Hardware break). Todas las transferencias deben provenir de títulos de GBA o Nintendo GameCube.',

        'origins': {

            1: 'Rojo Fuego / Verde Hoja',

            2: 'Rojo Fuego / Verde Hoja',

            3: 'Rojo Fuego / Verde Hoja',

            4: 'Rojo Fuego / Verde Hoja',

            5: 'Rojo Fuego / Verde Hoja',

            6: 'Rojo Fuego / Verde Hoja',

            7: 'Rojo Fuego / Verde Hoja',

            8: 'Rojo Fuego / Verde Hoja',

            9: 'Rojo Fuego / Verde Hoja',

            144: 'Rojo Fuego / Verde Hoja',

            145: 'Rojo Fuego / Verde Hoja',

            146: 'Rojo Fuego / Verde Hoja',

            150: 'Rojo Fuego / Verde Hoja',

            151: 'Evento Isla Suprema (Mapa Viejo)',

            152: 'Pokémon Colosseum (GameCube)',

            153: 'Pokémon Colosseum (GameCube)',

            154: 'Pokémon Colosseum (GameCube)',

            155: 'Pokémon Colosseum (GameCube)',

            156: 'Pokémon Colosseum (GameCube)',

            157: 'Pokémon Colosseum (GameCube)',

            158: 'Pokémon Colosseum (GameCube)',

            159: 'Pokémon Colosseum (GameCube)',

            160: 'Pokémon Colosseum (GameCube)',

            243: 'Pokémon Colosseum / Rojo Fuego',

            244: 'Pokémon Colosseum / Verde Hoja',

            245: 'Pokémon Colosseum / RF / VH',

            249: 'Pokémon XD: Gale of Darkness (GameCube)',

            250: 'Pokémon Colosseum (GameCube)',

            251: 'Disco Bonus Colosseum / Evento Ageto',

        }

    },

    'sapphire': {

        'mechanic_title': 'Transferencia Interjuegos • Gen 3',

        'mechanic_badge': 'GBA / GameCube',

        'description': (

            'La Pokédex Nacional de Pokémon Zafiro consta de 386 Pokémon. Las 184 especies no nativas de Hoenn '

            'deben ser transferidas mediante cable link desde Pokémon Rojo Fuego, Pokémon Verde Hoja o Pokémon Esmeralda, '

            'o importadas desde títulos de Nintendo GameCube (Pokémon Colosseum y Pokémon XD: Gale of Darkness). '

            '¡IMPORTANTE!: Debido al cambio de arquitectura de hardware y datos, NO ES POSIBLE transferir Pokémon '

            'de ninguna forma desde los juegos de Primera Generación (Rojo, Azul, Amarillo) ni Segunda Generación (Oro, Plata, Cristal).'

        ),

        'default_origin': 'Rojo Fuego / Verde Hoja / GameCube',

        'incompatible_warning': 'Incompatible con 1.ª y 2.ª Generación (Hardware break). Todas las transferencias deben provenir de títulos de GBA o Nintendo GameCube.',

        'origins': {

            1: 'Rojo Fuego / Verde Hoja',

            2: 'Rojo Fuego / Verde Hoja',

            3: 'Rojo Fuego / Verde Hoja',

            4: 'Rojo Fuego / Verde Hoja',

            5: 'Rojo Fuego / Verde Hoja',

            6: 'Rojo Fuego / Verde Hoja',

            7: 'Rojo Fuego / Verde Hoja',

            8: 'Rojo Fuego / Verde Hoja',

            9: 'Rojo Fuego / Verde Hoja',

            144: 'Rojo Fuego / Verde Hoja',

            145: 'Rojo Fuego / Verde Hoja',

            146: 'Rojo Fuego / Verde Hoja',

            150: 'Rojo Fuego / Verde Hoja',

            151: 'Evento Isla Suprema (Mapa Viejo)',

            152: 'Pokémon Colosseum (GameCube)',

            153: 'Pokémon Colosseum (GameCube)',

            154: 'Pokémon Colosseum (GameCube)',

            155: 'Pokémon Colosseum (GameCube)',

            156: 'Pokémon Colosseum (GameCube)',

            157: 'Pokémon Colosseum (GameCube)',

            158: 'Pokémon Colosseum (GameCube)',

            159: 'Pokémon Colosseum (GameCube)',

            160: 'Pokémon Colosseum (GameCube)',

            243: 'Pokémon Colosseum / Rojo Fuego',

            244: 'Pokémon Colosseum / Verde Hoja',

            245: 'Pokémon Colosseum / RF / VH',

            249: 'Pokémon XD: Gale of Darkness (GameCube)',

            250: 'Pokémon Colosseum (GameCube)',

            251: 'Disco Bonus Colosseum / Evento Ageto',

        }

    },

    'emerald': {

        'mechanic_title': 'Transferencia Interjuegos • Gen 3',

        'mechanic_badge': 'GBA / GameCube',

        'description': (

            'La Pokédex Nacional de Pokémon Esmeralda consta de 386 Pokémon. Gracias a la ampliación postgame de la Zona Safari de Hoenn, '

            'la Cueva Taller, el Túnel del Desierto, el intercambio en el Frente de Batalla, el regalo inicial de Johto del Prof. Abedul '

            'y los eventos en islas (Roca Ombligo e Isla Suprema), 45 especies de Johto y Kanto ahora son obtenibles en el propio cartucho. '

            'Las 139 especies restantes no nativas deben transferirse mediante cable link desde Pokémon Rojo Fuego, Pokémon Verde Hoja '

            'o importarse desde Nintendo GameCube (Pokémon Colosseum y Pokémon XD: Gale of Darkness). '

            '¡IMPORTANTE!: Incompatible con 1.ª y 2.ª Generación (Hardware break).'

        ),

        'default_origin': 'Rojo Fuego / Verde Hoja / GameCube',

        'incompatible_warning': 'Incompatible con 1.ª y 2.ª Generación (Hardware break). Todas las transferencias deben provenir de títulos de GBA o Nintendo GameCube.',

        'origins': {

            1: 'Rojo Fuego / Verde Hoja',

            2: 'Rojo Fuego / Verde Hoja',

            3: 'Rojo Fuego / Verde Hoja',

            4: 'Rojo Fuego / Verde Hoja',

            5: 'Rojo Fuego / Verde Hoja',

            6: 'Rojo Fuego / Verde Hoja',

            7: 'Rojo Fuego / Verde Hoja',

            8: 'Rojo Fuego / Verde Hoja',

            9: 'Rojo Fuego / Verde Hoja',

            144: 'Rojo Fuego / Verde Hoja',

            145: 'Rojo Fuego / Verde Hoja',

            146: 'Rojo Fuego / Verde Hoja',

            150: 'Rojo Fuego / Verde Hoja',

            243: 'Pokémon Colosseum / Rojo Fuego',

            244: 'Pokémon Colosseum / Verde Hoja',

            245: 'Pokémon Colosseum / RF / VH',

            251: 'Disco Bonus Colosseum / Evento Ageto',

        }

    },

    'firered': {

        'mechanic_title': 'Transferencia Interjuegos • Gen 3',

        'mechanic_badge': 'GBA / GameCube',

        'description': (

            'La Pokédex Nacional de Pokémon Rojo Fuego consta de 386 Pokémon. Las 167 especies no nativas de Kanto y de las Islas Sétima '

            'deben transferirse mediante cable link desde Pokémon Rubí, Zafiro o Esmeralda (Hoenn), '

            'o importarse desde Nintendo GameCube (Pokémon Colosseum y Pokémon XD: Gale of Darkness). '

            '¡IMPORTANTE!: Debido al salto tecnológico, es incompatible con la 1.ª y 2.ª Generación (Hardware break).'

        ),

        'altering_cave_note': (

            'Nota sobre la Cueva Cambiante: Especies como Mareep, Aipom, Pineco, Shuckle, Teddiursa, Houndour, '

            'Stantler y Smeargle fueron programadas internamente en la Cueva Cambiante para activarse mediante tarjetas del periférico '

            'Nintendo e-Reader (Mystery Event). Como dichas tarjetas nunca llegaron a distribuirse en ninguna región del mundo, '

            'en los cartuchos originales únicamente aparece Zubat (100%), siendo técnicamente imposible capturarlas allí de forma salvaje '

            'y requiriendo transferencia externa obligatoria (desde Pokémon Esmeralda o títulos de GameCube).'

        ),

        'default_origin': 'Rubí / Zafiro / Esmeralda / GameCube',

        'incompatible_warning': 'Incompatible con 1.ª y 2.ª Generación (Hardware break). Todas las transferencias deben provenir de títulos de GBA o Nintendo GameCube.',

        'origins': {

            152: 'Pokémon Esmeralda / Colosseum',

            153: 'Pokémon Esmeralda / Colosseum',

            154: 'Pokémon Esmeralda / Colosseum',

            155: 'Pokémon Esmeralda / Colosseum',

            156: 'Pokémon Esmeralda / Colosseum',

            157: 'Pokémon Esmeralda / Colosseum',

            158: 'Pokémon Esmeralda / Colosseum',

            159: 'Pokémon Esmeralda / Colosseum',

            160: 'Pokémon Esmeralda / Colosseum',

            179: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            190: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            196: 'Rubí / Zafiro / Esmeralda (Evolución Día)',

            197: 'Rubí / Zafiro / Esmeralda (Evolución Noche)',

            204: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            213: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            216: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            228: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            234: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            235: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            251: 'Disco Bonus Colosseum / Evento Ageto',

            385: 'Pokémon Channel / Disco Bonus Colosseum',

        }

    },

    'leafgreen': {

        'mechanic_title': 'Transferencia Interjuegos • Gen 3',

        'mechanic_badge': 'GBA / GameCube',

        'description': (

            'La Pokédex Nacional de Pokémon Verde Hoja consta de 386 Pokémon. Las 167 especies no nativas de Kanto y de las Islas Sétima '

            'deben transferirse mediante cable link desde Pokémon Rubí, Zafiro o Esmeralda (Hoenn), '

            'o importarse desde Nintendo GameCube (Pokémon Colosseum y Pokémon XD: Gale of Darkness). '

            '¡IMPORTANTE!: Debido al salto tecnológico, es incompatible con la 1.ª y 2.ª Generación (Hardware break).'

        ),

        'altering_cave_note': (

            'Nota sobre la Cueva Cambiante: Especies como Mareep, Aipom, Pineco, Shuckle, Teddiursa, Houndour, '

            'Stantler y Smeargle fueron programadas internamente en la Cueva Cambiante para activarse mediante tarjetas del periférico '

            'Nintendo e-Reader (Mystery Event). Como dichas tarjetas nunca llegaron a distribuirse en ninguna región del mundo, '

            'en los cartuchos originales únicamente aparece Zubat (100%), siendo técnicamente imposible capturarlas allí de forma salvaje '

            'y requiriendo transferencia externa obligatoria (desde Pokémon Esmeralda o títulos de GameCube).'

        ),

        'default_origin': 'Rubí / Zafiro / Esmeralda / GameCube',

        'incompatible_warning': 'Incompatible con 1.ª y 2.ª Generación (Hardware break). Todas las transferencias deben provenir de títulos de GBA o Nintendo GameCube.',

        'origins': {

            152: 'Pokémon Esmeralda / Colosseum',

            153: 'Pokémon Esmeralda / Colosseum',

            154: 'Pokémon Esmeralda / Colosseum',

            155: 'Pokémon Esmeralda / Colosseum',

            156: 'Pokémon Esmeralda / Colosseum',

            157: 'Pokémon Esmeralda / Colosseum',

            158: 'Pokémon Esmeralda / Colosseum',

            159: 'Pokémon Esmeralda / Colosseum',

            160: 'Pokémon Esmeralda / Colosseum',

            179: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            190: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            196: 'Rubí / Zafiro / Esmeralda (Evolución Día)',

            197: 'Rubí / Zafiro / Esmeralda (Evolución Noche)',

            204: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            213: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            216: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            228: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            234: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            235: 'Esmeralda / Colosseum (Cueva Cambiante inactiva)',

            251: 'Disco Bonus Colosseum / Evento Ageto',

            385: 'Pokémon Channel / Disco Bonus Colosseum',

        }

    },

    'diamond': {

        'mechanic_title': 'Transferencia y Parque Compi • Gen 4',

        'mechanic_badge': 'Transferir / GBA',

        'description': (

            'La Pokédex Nacional de Pokémon Diamante consta de 493 Pokémon. Estas 90 especies comprenden los iniciales '

            'y criaturas legendarias foráneas de otras regiones, las especies totalmente ausentes en estado salvaje en Sinnoh (Tangela, Tangrowth y Tropius), '

            'y aquellas especies cuya única presencia salvaje requiere cartuchos de GBA en la Ranura 2 (Inserción Dual). '

            'Se incluyen los Pokémon de Inserción Dual en este apartado debido a que dependen de hardware específico '

            '(consola Nintendo DS / DS Lite con ranura GBA y un cartucho físico original de GBA insertado en simultáneo), '

            'un método complejo de replicar para la gran mayoría de jugadores actuales. Para completar tu partida, '

            'puedes transferirlos permanentemente desde cartuchos de Game Boy Advance a través del Parque Compi en la Ruta 221, '

            'o intercambiarlos directamente con otras ediciones de Cuarta Generación.'

        ),

        'default_origin': 'Parque Compi (GBA) / Platino / HGSS',

        'origins': {

            # Iniciales y legendarios de Kanto, Johto y Hoenn

            1: 'Rojo Fuego / Verde Hoja',

            2: 'Rojo Fuego / Verde Hoja',

            3: 'Rojo Fuego / Verde Hoja',

            4: 'Rojo Fuego / Verde Hoja',

            5: 'Rojo Fuego / Verde Hoja',

            6: 'Rojo Fuego / Verde Hoja',

            7: 'Rojo Fuego / Verde Hoja',

            8: 'Rojo Fuego / Verde Hoja',

            9: 'Rojo Fuego / Verde Hoja',

            144: 'Rojo Fuego / Verde Hoja / Platino',

            145: 'Rojo Fuego / Verde Hoja / Platino',

            146: 'Rojo Fuego / Verde Hoja / Platino',

            150: 'Rojo Fuego / Verde Hoja / HGSS',

            151: 'Evento GBA (Mapa Viejo)',

            152: 'Esmeralda / HGSS',

            153: 'Esmeralda / HGSS',

            154: 'Esmeralda / HGSS',

            155: 'Esmeralda / HGSS',

            156: 'Esmeralda / HGSS',

            157: 'Esmeralda / HGSS',

            158: 'Esmeralda / HGSS',

            159: 'Esmeralda / HGSS',

            160: 'Esmeralda / HGSS',

            243: 'Rojo Fuego / HGSS',

            244: 'Verde Hoja / HGSS',

            245: 'Rojo Fuego / Verde Hoja / HGSS',

            249: 'XD: Gale of Darkness / HGSS',

            250: 'Colosseum / HGSS',

            251: 'Evento GBA / Ageto / HGSS',

            252: 'Rubí / Zafiro / Esmeralda / HGSS',

            253: 'Rubí / Zafiro / Esmeralda / HGSS',

            254: 'Rubí / Zafiro / Esmeralda / HGSS',

            255: 'Rubí / Zafiro / Esmeralda / HGSS',

            256: 'Rubí / Zafiro / Esmeralda / HGSS',

            257: 'Rubí / Zafiro / Esmeralda / HGSS',

            258: 'Rubí / Zafiro / Esmeralda / HGSS',

            259: 'Rubí / Zafiro / Esmeralda / HGSS',

            260: 'Rubí / Zafiro / Esmeralda / HGSS',

            377: 'Rubí / Zafiro / Esmeralda / Platino',

            378: 'Rubí / Zafiro / Esmeralda / Platino',

            379: 'Rubí / Zafiro / Esmeralda / Platino',

            380: 'Rubí / Esmeralda / HGSS',

            381: 'Zafiro / Esmeralda / HGSS',

            382: 'Zafiro / Esmeralda / HGSS',

            383: 'Rubí / Esmeralda / HGSS',

            384: 'Rubí / Zafiro / Esmeralda / HGSS',

            385: 'Disco Bonus Colosseum / Evento GBA',

            386: 'Evento Isla Origen (Ori-Ticket)',



            # Inserción Dual exclusiva (Ranura 2 de GBA) y sus líneas evolutivas

            10: 'GBA: Rojo Fuego / HGSS',

            11: 'GBA: Rojo Fuego / HGSS',

            12: 'GBA: Rojo Fuego / HGSS',

            13: 'GBA: Verde Hoja / HGSS',

            14: 'GBA: Verde Hoja / HGSS',

            15: 'GBA: Verde Hoja / HGSS',

            23: 'GBA: Rojo Fuego / HGSS',

            24: 'GBA: Rojo Fuego / HGSS',

            27: 'GBA: Verde Hoja / HGSS',

            28: 'GBA: Verde Hoja / HGSS',

            37: 'GBA: Verde Hoja / HGSS',

            38: 'GBA: Verde Hoja / HGSS',

            58: 'GBA: Rojo Fuego / HGSS',

            59: 'GBA: Rojo Fuego / HGSS',

            125: 'GBA: Rojo Fuego / Platino',

            126: 'GBA: Verde Hoja / Platino',

            204: 'GBA: Esmeralda / HGSS',

            205: 'GBA: Esmeralda / HGSS',

            207: 'GBA: Esmeralda / Platino / HGSS',

            213: 'GBA: Esmeralda / HGSS',

            216: 'GBA: Esmeralda / HGSS',

            217: 'GBA: Esmeralda / HGSS',

            239: 'GBA: Rojo Fuego / Platino',

            240: 'GBA: Verde Hoja / Platino',

            270: 'GBA: Zafiro / HGSS',

            271: 'GBA: Zafiro / HGSS',

            272: 'GBA: Zafiro / HGSS',

            273: 'GBA: Rubí / HGSS',

            274: 'GBA: Rubí / HGSS',

            275: 'GBA: Rubí / HGSS',

            302: 'GBA: Zafiro / HGSS',

            303: 'GBA: Rubí / HGSS',

            335: 'GBA: Rubí / HGSS',

            336: 'GBA: Zafiro / HGSS',

            337: 'GBA: Zafiro / HGSS',

            338: 'GBA: Rubí / HGSS',

            466: 'GBA: Rojo Fuego / Platino',

            467: 'GBA: Verde Hoja / Platino',

            472: 'GBA: Esmeralda / Platino / HGSS',



            # Especies totalmente ausentes en estado salvaje en Sinnoh en D/P y sus evoluciones

            114: 'GBA / Platino / HGSS',

            357: 'GBA / Platino / HGSS',

            465: 'GBA / Platino / HGSS',

        }

    },

    'pearl': {

        'mechanic_title': 'Transferencia y Parque Compi • Gen 4',

        'mechanic_badge': 'Transferir / GBA',

        'description': (

            'La Pokédex Nacional de Pokémon Perla consta de 493 Pokémon. Estas 90 especies comprenden los iniciales '

            'y criaturas legendarias foráneas de otras regiones, las especies totalmente ausentes en estado salvaje en Sinnoh (Tangela, Tangrowth y Tropius), '

            'y aquellas especies cuya única presencia salvaje requiere cartuchos de GBA en la Ranura 2 (Inserción Dual). '

            'Se incluyen los Pokémon de Inserción Dual en este apartado debido a que dependen de hardware específico '

            '(consola Nintendo DS / DS Lite con ranura GBA y un cartucho físico original de GBA insertado en simultáneo), '

            'un método complejo de replicar para la gran mayoría de jugadores actuales. Para completar tu partida, '

            'puedes transferirlos permanentemente desde cartuchos de Game Boy Advance a través del Parque Compi en la Ruta 221, '

            'o intercambiarlos directamente con otras ediciones de Cuarta Generación.'

        ),

        'default_origin': 'Parque Compi (GBA) / Platino / HGSS',

        'origins': {

            # Iniciales y legendarios de Kanto, Johto y Hoenn

            1: 'Rojo Fuego / Verde Hoja',

            2: 'Rojo Fuego / Verde Hoja',

            3: 'Rojo Fuego / Verde Hoja',

            4: 'Rojo Fuego / Verde Hoja',

            5: 'Rojo Fuego / Verde Hoja',

            6: 'Rojo Fuego / Verde Hoja',

            7: 'Rojo Fuego / Verde Hoja',

            8: 'Rojo Fuego / Verde Hoja',

            9: 'Rojo Fuego / Verde Hoja',

            144: 'Rojo Fuego / Verde Hoja / Platino',

            145: 'Rojo Fuego / Verde Hoja / Platino',

            146: 'Rojo Fuego / Verde Hoja / Platino',

            150: 'Rojo Fuego / Verde Hoja / HGSS',

            151: 'Evento GBA (Mapa Viejo)',

            152: 'Esmeralda / HGSS',

            153: 'Esmeralda / HGSS',

            154: 'Esmeralda / HGSS',

            155: 'Esmeralda / HGSS',

            156: 'Esmeralda / HGSS',

            157: 'Esmeralda / HGSS',

            158: 'Esmeralda / HGSS',

            159: 'Esmeralda / HGSS',

            160: 'Esmeralda / HGSS',

            243: 'Rojo Fuego / HGSS',

            244: 'Verde Hoja / HGSS',

            245: 'Rojo Fuego / Verde Hoja / HGSS',

            249: 'XD: Gale of Darkness / HGSS',

            250: 'Colosseum / HGSS',

            251: 'Evento GBA / Ageto / HGSS',

            252: 'Rubí / Zafiro / Esmeralda / HGSS',

            253: 'Rubí / Zafiro / Esmeralda / HGSS',

            254: 'Rubí / Zafiro / Esmeralda / HGSS',

            255: 'Rubí / Zafiro / Esmeralda / HGSS',

            256: 'Rubí / Zafiro / Esmeralda / HGSS',

            257: 'Rubí / Zafiro / Esmeralda / HGSS',

            258: 'Rubí / Zafiro / Esmeralda / HGSS',

            259: 'Rubí / Zafiro / Esmeralda / HGSS',

            260: 'Rubí / Zafiro / Esmeralda / HGSS',

            377: 'Rubí / Zafiro / Esmeralda / Platino',

            378: 'Rubí / Zafiro / Esmeralda / Platino',

            379: 'Rubí / Zafiro / Esmeralda / Platino',

            380: 'Rubí / Zafiro / Esmeralda / HGSS',

            381: 'Rubí / Zafiro / Esmeralda / HGSS',

            382: 'Zafiro / Esmeralda / HGSS',

            383: 'Rubí / Esmeralda / HGSS',

            384: 'Rubí / Zafiro / Esmeralda / HGSS',

            385: 'Evento GBA (Disco Colosseum / Channel)',

            386: 'Evento GBA (Ori-Ticket / Isla Origen)',



            # Inserción Dual exclusiva (Ranura 2 de GBA) y sus líneas evolutivas

            10: 'GBA: Rojo Fuego',

            11: 'GBA: Rojo Fuego',

            12: 'GBA: Rojo Fuego',

            23: 'GBA: Rojo Fuego',

            24: 'GBA: Rojo Fuego',

            58: 'GBA: Rojo Fuego',

            59: 'GBA: Rojo Fuego',

            239: 'GBA: Rojo Fuego',

            125: 'GBA: Rojo Fuego',

            466: 'GBA: Rojo Fuego (Electrizador)',



            13: 'GBA: Verde Hoja',

            14: 'GBA: Verde Hoja',

            15: 'GBA: Verde Hoja',

            27: 'GBA: Verde Hoja',

            28: 'GBA: Verde Hoja',

            37: 'GBA: Verde Hoja',

            38: 'GBA: Verde Hoja',

            240: 'GBA: Verde Hoja',

            126: 'GBA: Verde Hoja',

            467: 'GBA: Verde Hoja (Magmatizador)',



            273: 'GBA: Rubí',

            274: 'GBA: Rubí',

            275: 'GBA: Rubí',

            303: 'GBA: Rubí',

            335: 'GBA: Rubí',

            338: 'GBA: Rubí',



            270: 'GBA: Zafiro',

            271: 'GBA: Zafiro',

            272: 'GBA: Zafiro',

            302: 'GBA: Zafiro',

            336: 'GBA: Zafiro',

            337: 'GBA: Zafiro',



            204: 'GBA: Esmeralda',

            205: 'GBA: Esmeralda',

            207: 'GBA: Esmeralda',

            472: 'GBA: Esmeralda',

            213: 'GBA: Esmeralda',

            216: 'GBA: Esmeralda',

            217: 'GBA: Esmeralda',



            # Especies totalmente ausentes en estado salvaje en Sinnoh en D/P y sus evoluciones

            114: 'GBA / Platino / HGSS',

            357: 'GBA / Platino / HGSS',

            465: 'GBA / Platino / HGSS',

        }

    },

    'platinum': {

        'mechanic_title': 'Transferencia y Parque Compi • Gen 4',

        'mechanic_badge': 'Transferir / GBA',

        'description': (

            'La Pokédex Nacional de Pokémon Platino consta de 493 Pokémon. Estas 79 especies comprenden los iniciales '

            'y criaturas legendarias foráneas de otras regiones, las líneas evolutivas ausentes en estado salvaje en Platino (Trapinch y Clamperl), '

            'y aquellas especies cuya única presencia salvaje requiere cartuchos de GBA en la Ranura 2 (Inserción Dual). '

            'Se incluyen los Pokémon de Inserción Dual en este apartado debido a que dependen de hardware específico '

            '(consola Nintendo DS / DS Lite con ranura GBA y un cartucho físico original de GBA insertado en simultáneo), '

            'un método complejo de replicar para la gran mayoría de jugadores actuales (especies como Gengar, Electabuzz, Magmar y Gligar '

            'cuyas etapas se consiguen de forma nativa en Platino se mantienen en el juego regular). Para completar tu partida, '

            'puedes transferirlos permanentemente desde cartuchos de Game Boy Advance a través del Parque Compi en la Ruta 221, '

            'o intercambiarlos directamente con otras ediciones de Cuarta Generación.'

        ),

        'default_origin': 'Parque Compi (GBA) / D/P / HGSS',

        'origins': {

            # Iniciales de Kanto, Johto y Hoenn

            1: 'GBA: Rojo Fuego / Verde Hoja',

            2: 'GBA: Rojo Fuego / Verde Hoja',

            3: 'GBA: Rojo Fuego / Verde Hoja',

            4: 'GBA: Rojo Fuego / Verde Hoja',

            5: 'GBA: Rojo Fuego / Verde Hoja',

            6: 'GBA: Rojo Fuego / Verde Hoja',

            7: 'GBA: Rojo Fuego / Verde Hoja',

            8: 'GBA: Rojo Fuego / Verde Hoja',

            9: 'GBA: Rojo Fuego / Verde Hoja',



            152: 'GBA: Esmeralda / D/P / HGSS',

            153: 'GBA: Esmeralda / D/P / HGSS',

            154: 'GBA: Esmeralda / D/P / HGSS',

            155: 'GBA: Esmeralda / D/P / HGSS',

            156: 'GBA: Esmeralda / D/P / HGSS',

            157: 'GBA: Esmeralda / D/P / HGSS',

            158: 'GBA: Esmeralda / D/P / HGSS',

            159: 'GBA: Esmeralda / D/P / HGSS',

            160: 'GBA: Esmeralda / D/P / HGSS',



            252: 'GBA: R/Z/E / D/P',

            253: 'GBA: R/Z/E / D/P',

            254: 'GBA: R/Z/E / D/P',

            255: 'GBA: R/Z/E / D/P',

            256: 'GBA: R/Z/E / D/P',

            257: 'GBA: R/Z/E / D/P',

            258: 'GBA: R/Z/E / D/P',

            259: 'GBA: R/Z/E / D/P',

            260: 'GBA: R/Z/E / D/P',



            # Legendarios foráneos de Kanto

            150: 'GBA: Rojo Fuego / Verde Hoja',

            151: 'Evento / Parque Compi',



            # Legendarios foráneos de Johto

            243: 'GBA: Rojo Fuego / Verde Hoja',

            244: 'GBA: Rojo Fuego / Verde Hoja',

            245: 'GBA: Rojo Fuego / Verde Hoja',

            249: 'GBA / Evento Roca Ombligo',

            250: 'GBA / Evento Roca Ombligo',

            251: 'Evento / Colosseum Bonus Disc',



            # Legendarios foráneos de Hoenn

            380: 'GBA: Zafiro / Esmeralda',

            381: 'GBA: Rubí / Esmeralda',

            382: 'GBA: Zafiro / Esmeralda',

            383: 'GBA: Rubí / Esmeralda',

            384: 'GBA: R/Z/E',

            385: 'Evento / Pokémon Channel',

            386: 'GBA / Evento Isla Origen',



            # Especies ausentes en estado salvaje en Sinnoh en Platino

            328: 'Diamante / Perla (Ruta 228)',

            329: 'Evolución de Trapinch',

            330: 'Evolución de Vibrava',

            366: 'Diamante / Perla (Ruta 219)',

            367: 'Intercambio con Diente Marino',

            368: 'Intercambio con Escama Marina',



            # Inserción Dual exclusiva (Ranura 2 de GBA) y sus líneas evolutivas

            10: 'GBA: Rojo Fuego',

            11: 'GBA: Rojo Fuego',

            12: 'GBA: Rojo Fuego',

            23: 'GBA: Rojo Fuego',

            24: 'GBA: Rojo Fuego',

            58: 'GBA: Rojo Fuego',

            59: 'GBA: Rojo Fuego',



            13: 'GBA: Verde Hoja',

            14: 'GBA: Verde Hoja',

            15: 'GBA: Verde Hoja',

            27: 'GBA: Verde Hoja',

            28: 'GBA: Verde Hoja',

            37: 'GBA: Verde Hoja',

            38: 'GBA: Verde Hoja',



            273: 'GBA: Rubí',

            274: 'GBA: Rubí',

            275: 'GBA: Rubí',

            303: 'GBA: Rubí',

            335: 'GBA: Rubí',

            338: 'GBA: Rubí',



            270: 'GBA: Zafiro',

            271: 'GBA: Zafiro',

            272: 'GBA: Zafiro',

            302: 'GBA: Zafiro',

            336: 'GBA: Zafiro',

            337: 'GBA: Zafiro',



            204: 'GBA: Esmeralda',

            205: 'GBA: Esmeralda',

            213: 'GBA: Esmeralda',

            216: 'GBA: Esmeralda',

            217: 'GBA: Esmeralda',

        }

    },

    'heartgold': {

        'mechanic_title': 'Transferencia, Parque Compi e Intercambio • Gen 4',

        'mechanic_badge': 'Transferir / GBA / Sinnoh',

        'description': (

            'La Pokédex Nacional de Pokémon Oro HeartGold cuenta con 493 Pokémon. La gran mayoría de criaturas de Kanto, '

            'Johto e incluso muchas de Hoenn y Sinnoh pueden conseguirse en el cartucho gracias a las dos regiones, '

            'la Zona Safari personalizable de Baoba y las sintonías de Hoenn y Sinnoh en la Radio del Pokégear. '

            'Sin embargo, ciertas líneas como los iniciales de Sinnoh, los fósiles Cráneo y Coraza, los guardianes de los lagos '

            'y las evoluciones ligadas a rocas elementales foráneas (Leafeon, Glaceon, Magnezone, Probopass) '

            'exigen intercambio directo con Pokémon Diamante, Perla o Platino, o transferencia vía Parque Compi en la Ruta 47.'

        ),

        'default_origin': 'Intercambio con D/P/Pt o Parque Compi (GBA)',

        'origins': {

            **{n: 'Inicial de Sinnoh (Intercambio con D/P/Pt)' for n in range(387, 396)},

            408: 'Fósil Cráneo (Intercambio con Diamante / Platino)',

            409: 'Evolución de Cranidos',

            410: 'Fósil Coraza (Intercambio con Perla / Platino)',

            411: 'Evolución de Shieldon',

            425: 'Valle Eólico (Sinnoh: D/P/Pt los viernes)',

            426: 'Evolución de Drifloon',

            431: 'Salvaje en Sinnoh (Exclusivo de Perla)',

            432: 'Evolución de Glameow',

            434: 'Salvaje en Sinnoh (Exclusivo de Diamante)',

            435: 'Evolución de Stunky',

            462: 'Evolución en Monte Corona (Sinnoh: D/P/Pt)',

            479: 'Vieja Mansión en Bosque Vetusto (Sinnoh: D/P/Pt)',

            476: 'Evolución en Monte Corona (Sinnoh: D/P/Pt)',

            470: 'Evolución en Roca Musgosa (Sinnoh: D/P/Pt)',

            471: 'Evolución en Roca Hielo (Sinnoh: D/P/Pt)',

            **{n: 'Legendario de Sinnoh (Intercambio con D/P/Pt)' for n in [480, 481, 482, 485, 486, 488]},

            151: 'Mew (Evento / Parque Compi)',

            251: 'Celebi (Evento del Encinar / Distribución)',

            377: 'Regirock (Parque Compi GBA o Evento Regigigas D/P/Pt)',

            378: 'Regice (Parque Compi GBA o Evento Regigigas D/P/Pt)',

            379: 'Registeel (Parque Compi GBA o Evento Regigigas D/P/Pt)',

            385: 'Jirachi (Evento / Parque Compi)',

            386: 'Deoxys (Evento / Parque Compi)',

            489: 'Phione (Crianza de Manaphy)',

            490: 'Manaphy (Huevo de Pokémon Ranger transferido)',

            491: 'Darkrai (Evento / D/P/Pt)',

            492: 'Shaymin (Evento / D/P/Pt)',

            493: 'Arceus (Evento / Ruinas de Sinjoh)',
        }
    },
    'soulsilver': {
        'mechanic_title': 'Transferencia, Parque Compi e Intercambio • Gen 4',
        'mechanic_badge': 'Transferir / GBA / Sinnoh',
        'description': (
            'La Pokédex Nacional de Pokémon Plata SoulSilver cuenta con 493 Pokémon. La gran mayoría de criaturas de Kanto, '
            'Johto e incluso muchas de Hoenn y Sinnoh pueden conseguirse en el cartucho gracias a las dos regiones, '
            'la Zona Safari personalizable de Baoba y las sintonías de Hoenn y Sinnoh en la Radio del Pokégear. '
            'Sin embargo, ciertas líneas como los iniciales de Sinnoh, los fósiles Cráneo y Coraza, los guardianes de los lagos '
            'y las evoluciones ligadas a rocas elementales foráneas (Leafeon, Glaceon, Magnezone, Probopass) '
            'exigen intercambio directo con Pokémon Diamante, Perla o Platino, o transferencia vía Parque Compi en la Ruta 47.'
        ),
        'default_origin': 'Intercambio con D/P/Pt o Parque Compi (GBA)',
        'origins': {
            **{n: 'Inicial de Sinnoh (Intercambio con D/P/Pt)' for n in range(387, 396)},
            408: 'Fósil Cráneo (Intercambio con Diamante / Platino)',
            409: 'Evolución de Cranidos',
            410: 'Fósil Coraza (Intercambio con Perla / Platino)',
            411: 'Evolución de Shieldon',
            425: 'Valle Eólico (Sinnoh: D/P/Pt los viernes)',
            426: 'Evolución de Drifloon',
            431: 'Salvaje en Sinnoh (Exclusivo de Perla)',
            432: 'Evolución de Glameow',
            434: 'Salvaje en Sinnoh (Exclusivo de Diamante)',
            435: 'Evolución de Stunky',
            462: 'Evolución en Monte Corona (Sinnoh: D/P/Pt)',
            479: 'Vieja Mansión en Bosque Vetusto (Sinnoh: D/P/Pt)',
            476: 'Evolución en Monte Corona (Sinnoh: D/P/Pt)',
            470: 'Evolución en Roca Musgosa (Sinnoh: D/P/Pt)',
            471: 'Evolución en Roca Hielo (Sinnoh: D/P/Pt)',
            **{n: 'Legendario de Sinnoh (Intercambio con D/P/Pt)' for n in [480, 481, 482, 485, 486, 488]},
            151: 'Mew (Evento / Parque Compi)',
            251: 'Celebi (Evento del Encinar / Distribución)',
            377: 'Regirock (Parque Compi GBA o Evento Regigigas D/P/Pt)',
            378: 'Regice (Parque Compi GBA o Evento Regigigas D/P/Pt)',
            379: 'Registeel (Parque Compi GBA o Evento Regigigas D/P/Pt)',
            385: 'Jirachi (Evento / Parque Compi)',
            386: 'Deoxys (Evento / Parque Compi)',
            489: 'Phione (Crianza de Manaphy)',
            490: 'Manaphy (Huevo de Pokémon Ranger transferido)',
            491: 'Darkrai (Evento / D/P/Pt)',
            492: 'Shaymin (Evento / D/P/Pt)',
            493: 'Arceus (Evento / Ruinas de Sinjoh)',
        }
    },
    'black': {
        'mechanic_title': 'Pokétransfer • 5.ª Gen',
        'mechanic_badge': 'Pokétransfer',
        'subtitle': 'Especies de generaciones anteriores que requieren transferencia desde 4.ª Gen vía Laboratorio de Pokétransfer (Ruta 15)',
        'description': (
            'Para completar la Pokédex Nacional en <strong>Pokémon Negro</strong>, estas 178 especies foráneas '
            'de Kanto, Johto, Hoenn y Sinnoh deben transferirse desde cartuchos de 4.ª Generación '
            '(Diamante, Perla, Platino, HeartGold o SoulSilver) utilizando el minijuego del <strong>Laboratorio de Pokétransfer</strong> '
            'en la <strong>Ruta 15</strong> (requiere dos consolas Nintendo DS y haber superado la Liga Pokémon).'
        ),
        'historical_note': (
            '<strong>Nota histórica (Pokémon Dream World):</strong> Varias de estas especies de generaciones anteriores '
            'también podían obtenerse originalmente mediante el <strong>Pokémon Dream World</strong> (conectando el juego '
            'por internet con <em>Pokémon Global Link</em> mediante el Sincronizador de Juego) para luego capturarlas en el '
            '<strong>Bosque Nexo</strong> dentro de la Zona Nexo.<br><br>'
            'Este servicio oficial cerró definitivamente entre finales de 2013 y enero de 2014, por lo que actualmente el '
            'Bosque Nexo permanece vacío en partidas nuevas y el Pokétransfer o el intercambio local son las vías oficiales disponibles. '
            'No obstante, existen proyectos externos de preservación comunitaria (como emuladores locales de servidor '
            '<em>Game Sync</em> / DNS, por ejemplo <em>Entralinked</em>) que permiten emular esta mecánica de forma no oficial.'
        ),
        'default_origin': 'Pokétransfer (Ruta 15)',
        'origins': {}
    },
    'white': {
        'mechanic_title': 'Pokétransfer • 5.ª Gen',
        'mechanic_badge': 'Pokétransfer',
        'subtitle': 'Especies de generaciones anteriores que requieren transferencia desde 4.ª Gen vía Laboratorio de Pokétransfer (Ruta 15)',
        'description': (
            'Para completar la Pokédex Nacional en <strong>Pokémon Blanco</strong>, estas 178 especies foráneas '
            'de Kanto, Johto, Hoenn y Sinnoh deben transferirse desde cartuchos de 4.ª Generación '
            '(Diamante, Perla, Platino, HeartGold o SoulSilver) utilizando el minijuego del <strong>Laboratorio de Pokétransfer</strong> '
            'en la <strong>Ruta 15</strong> (requiere dos consolas Nintendo DS y haber superado la Liga Pokémon).'
        ),
        'historical_note': (
            '<strong>Nota histórica (Pokémon Dream World):</strong> Varias de estas especies de generaciones anteriores '
            'también podían obtenerse originalmente mediante el <strong>Pokémon Dream World</strong> (conectando el juego '
            'por internet con <em>Pokémon Global Link</em> mediante el Sincronizador de Juego) para luego capturarlas en el '
            '<strong>Bosque Nexo</strong> dentro de la Zona Nexo.<br><br>'
            'Este servicio oficial cerró definitivamente entre finales de 2013 y enero de 2014, por lo que actualmente el '
            'Bosque Nexo permanece vacío en partidas nuevas y el Pokétransfer o el intercambio local son las vías oficiales disponibles. '
            'No obstante, existen proyectos externos de preservación comunitaria (como emuladores locales de servidor '
            '<em>Game Sync</em> / DNS, por ejemplo <em>Entralinked</em>) que permiten emular esta mecánica de forma no oficial.'
        ),
        'default_origin': 'Pokétransfer (Ruta 15)',
        'origins': {}
    },
    'black-2': {
        'mechanic_title': 'Pokétransfer y Gen 5 • Teselia 2',
        'mechanic_badge': 'Pokétransfer',
        'subtitle': 'Especies de generaciones anteriores que requieren transferencia vía Pokétransfer (Ruta 15) o intercambio desde Negro/Blanco',
        'description': (
            'Para completar la Pokédex Nacional en <strong>Pokémon Negro 2</strong>, estas 160 especies foráneas '
            'de Kanto, Johto, Hoenn y Sinnoh deben transferirse desde cartuchos de 4.ª Generación '
            '(Diamante, Perla, Platino, HeartGold o SoulSilver) mediante el <strong>Laboratorio de Pokétransfer</strong> '
            'de la <strong>Ruta 15</strong>, o bien recibirse mediante intercambio desde <strong>Pokémon Negro</strong> '
            'o <strong>Pokémon Blanco</strong>.'
        ),
        'historical_note': (
            '<strong>Nota histórica (Pokémon Dream World y RAdar Pokémon):</strong> Varias especies de generaciones '
            'anteriores podían obtenerse originalmente mediante <strong>Pokémon Dream World / Bosque Nexo</strong> '
            '(servicio cerrado definitivamente entre finales de 2013 y enero de 2014) o a través de la aplicación '
            '<strong>RAdar Pokémon</strong> de Nintendo 3DS (inaccesible para nuevas descargas tras el cierre de la '
            'Nintendo eShop en marzo de 2023; permitía obtener entre otros a Porygon, Dialga, Palkia, Giratina, '
            'Lugia, Ho-Oh y las Formas Tótem de Tornadus, Thundurus y Landorus).<br><br>'
            'Actualmente, las vías oficiales disponibles son el Pokétransfer desde 4.ª Generación y el intercambio '
            'local entre cartuchos de 5.ª Generación; no obstante, existen proyectos externos de preservación '
            'comunitaria (como <em>Entralinked</em>) que permiten emular el Bosque Nexo de forma no oficial.'
        ),
        'default_origin': 'Pokétransfer (Ruta 15) / Gen 5',
        'origins': {}
    },
    'white-2': {
        'mechanic_title': 'Pokétransfer y Gen 5 • Teselia 2',
        'mechanic_badge': 'Pokétransfer',
        'subtitle': 'Especies de generaciones anteriores que requieren transferencia vía Pokétransfer (Ruta 15) o intercambio desde Negro/Blanco',
        'description': (
            'Para completar la Pokédex Nacional en <strong>Pokémon Blanco 2</strong>, estas 160 especies foráneas '
            'de Kanto, Johto, Hoenn y Sinnoh deben transferirse desde cartuchos de 4.ª Generación '
            '(Diamante, Perla, Platino, HeartGold o SoulSilver) mediante el <strong>Laboratorio de Pokétransfer</strong> '
            'de la <strong>Ruta 15</strong>, o bien recibirse mediante intercambio desde <strong>Pokémon Negro</strong> '
            'o <strong>Pokémon Blanco</strong>.'
        ),
        'historical_note': (
            '<strong>Nota histórica (Pokémon Dream World y RAdar Pokémon):</strong> Varias especies de generaciones '
            'anteriores podían obtenerse originalmente mediante <strong>Pokémon Dream World / Bosque Nexo</strong> '
            '(servicio cerrado definitivamente entre finales de 2013 y enero de 2014) o a través de la aplicación '
            '<strong>RAdar Pokémon</strong> de Nintendo 3DS (inaccesible para nuevas descargas tras el cierre de la '
            'Nintendo eShop en marzo de 2023; permitía obtener entre otros a Porygon, Dialga, Palkia, Giratina, '
            'Lugia, Ho-Oh y las Formas Tótem de Tornadus, Thundurus y Landorus).<br><br>'
            'Actualmente, las vías oficiales disponibles son el Pokétransfer desde 4.ª Generación y el intercambio '
            'local entre cartuchos de 5.ª Generación; no obstante, existen proyectos externos de preservación '
            'comunitaria (como <em>Entralinked</em>) que permiten emular el Bosque Nexo de forma no oficial.'
        ),
        'default_origin': 'Pokétransfer (Ruta 15) / Gen 5',
        'origins': {}
    },
    'x': {
        'mechanic_title': 'Banco de Pokémon y Poké Trasladador • Kalos',
        'mechanic_badge': 'Banco de Pokémon',
        'subtitle': 'Especies de generaciones anteriores (Gen 1–5) que requieren transferencia mediante Banco de Pokémon y Poké Trasladador',
        'description': (
            'Para completar la Pokédex Nacional de 721 especies en <strong>Pokémon X</strong>, estas 125 especies '
            'de Kanto, Johto, Hoenn, Sinnoh y Teselia que no aparecen en Kalos ni en el <strong>Safari Amistad</strong> '
            'deben transferirse desde cartuchos de 5.ª Generación (<em>Negro, Blanco, Negro 2 o Blanco 2</em>) '
            'utilizando el <strong>Poké Trasladador</strong> hacia el <strong>Banco de Pokémon</strong> en Nintendo 3DS.'
        ),
        'historical_note': (
            '<strong>Nota histórica (Nintendo eShop y servicios en línea de Nintendo 3DS):</strong> Tras el cierre '
            'definitivo de la <strong>Nintendo eShop de Nintendo 3DS</strong> el 27 de marzo de 2023, ya no es posible '
            'descargar por primera vez el <strong>Banco de Pokémon</strong> ni el <strong>Poké Trasladador</strong> '
            '(aunque siguen operando de forma gratuita para consolas que ya los tenían instalados). Asimismo, los '
            'servicios en línea de Nintendo 3DS (GTS, Intercambio Prodigioso y combate en línea) cesaron el 8 de abril '
            'de 2024; actualmente los intercambios entre consolas operan de forma local o mediante proyectos '
            'comunitarios de preservación.'
        ),
        'default_origin': 'Banco de Pokémon / Poké Trasladador',
        'origins': {}
    },
}



# Nombres cortos amigables para los botones y pestañas (ej: "Exclusivos de Azul")

GAME_SHORT_NAMES: Dict[str, str] = {

    'red': 'Rojo',

    'blue': 'Azul',

    'yellow': 'Amarillo',

    'gold': 'Oro',

    'silver': 'Plata',

    'crystal': 'Cristal',

    'ruby': 'Rubí',

    'sapphire': 'Zafiro',

    'emerald': 'Esmeralda',

    'firered': 'Rojo Fuego',

    'leafgreen': 'Verde Hoja',

    'diamond': 'Diamante',

    'pearl': 'Perla',

    'platinum': 'Platino',

    'heartgold': 'HeartGold',

    'soulsilver': 'SoulSilver',

    'black': 'Negro',

    'white': 'Blanco',

    'black-2': 'Negro 2',

    'white-2': 'Blanco 2',

    'x': 'X',

    'y': 'Y',

    'omega-ruby': 'Rubí Omega',

    'alpha-sapphire': 'Zafiro Alfa',

    'sun': 'Sol',

    'moon': 'Luna',

    'ultra-sun': 'Ultra Sol',

    'ultra-moon': 'Ultra Luna',

    'lets-go-pikachu': 'Pikachu',

    'lets-go-eevee': 'Eevee',

    'sword': 'Espada',

    'shield': 'Escudo',

    'brilliant-diamond': 'Diamante Brillante',

    'shining-pearl': 'Perla Reluciente',

    'scarlet': 'Escarlata',

    'violet': 'Púrpura',

}



# Configuración específica para terceras versiones que hacen referencia a ambas versiones gemelas

THIRD_VERSION_COUNTERPART_EXCLUSIVES: Dict[str, Dict[str, Any]] = {

    'crystal': {

        'counterpart_short_name': 'Oro y Plata',

        'counterpart_name': 'Pokémon Oro o Pokémon Plata',

        'counterpart_slug': 'gold',

        'counterpart_theme': 'gold_silver',

        'exclusive_nums': [37, 38, 56, 57, 179, 180, 181, 203, 223, 224],

        'origins': {

            37: 'Plata',

            38: 'Plata',

            56: 'Oro',

            57: 'Oro',

            179: 'Oro / Plata',

            180: 'Oro / Plata',

            181: 'Oro / Plata',

            203: 'Oro / Plata',

            223: 'Oro / Plata',

            224: 'Oro / Plata',

        },

        'notice': 'Estos Pokémon <span class="underline">no aparecen salvajes</span> en tu edición de <strong>Pokémon Cristal</strong>. Para completar la Pokédex requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Oro</strong> o <strong>Pokémon Plata</strong>.',

    },

    'emerald': {

        'counterpart_short_name': 'Rubí y Zafiro',

        'counterpart_name': 'Pokémon Rubí o Pokémon Zafiro',

        'counterpart_slug': 'ruby',

        'counterpart_theme': 'ruby_sapphire',

        'exclusive_nums': [283, 284, 307, 308, 315, 335, 337],

        'origins': {

            283: 'Rubí / Zafiro',

            284: 'Rubí / Zafiro',

            307: 'Rubí / Zafiro',

            308: 'Rubí / Zafiro',

            315: 'Rubí / Zafiro',

            335: 'Rubí',

            337: 'Zafiro',

        },

        'notice': 'Estos 7 Pokémon <span class="underline">no habitan en estado salvaje</span> en tu edición de <strong>Pokémon Esmeralda</strong>. Para completar la Pokédex de Hoenn requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Rubí</strong> o <strong>Pokémon Zafiro</strong>.',

    },

    'platinum': {

        'counterpart_short_name': 'Diamante y Perla',

        'counterpart_name': 'Pokémon Diamante o Pokémon Perla',

        'counterpart_slug': 'diamond',

        'counterpart_theme': 'diamond_pearl',

        'exclusive_nums': [198, 200, 429, 430, 431, 432, 434, 435],

        'origins': {

            198: 'Diamante',      # Murkrow

            430: 'Diamante',      # Honchkrow

            434: 'Diamante',      # Stunky

            435: 'Diamante',      # Skuntank

            200: 'Perla',         # Misdreavus

            429: 'Perla',         # Mismagius

            431: 'Perla',         # Glameow

            432: 'Perla',         # Purugly

        },

        'notice': (

            'Estos 8 Pokémon <span class="underline">no habitan en estado salvaje</span> en tu edición de <strong>Pokémon Platino</strong>. '

            'Para completar la Pokédex de Sinnoh requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Diamante</strong> '

            'o <strong>Pokémon Perla</strong>.'

        ),

    }

}



# Avisos contextuales personalizados para juegos de versiones emparejadas estándar
GAME_VERSION_EXCLUSIVES_NOTICES: Dict[str, str] = {
    'black': (
        'Estos Pokémon <span class="underline">no aparecen salvajes</span> en tu edición de <strong>Pokémon Negro</strong>. '
        'Para completar la Pokédex requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Blanco</strong>.<br><br>'
        '<strong>Mecánica del Bosque Blanco:</strong> En <em>Pokémon Blanco</em> se ubica el <strong>Bosque Blanco</strong> '
        '(el cual sustituye a la <em>Ciudad Negra</em> de Pokémon Negro). En este bosque habitan de forma salvaje hasta 33 familias clásicas exclusivas '
        '(100 especies de generaciones 1 a 4) dependiendo de los residentes presentes, los cuales pueden renovarse o invitarse visitando a otros jugadores '
        'mediante la <strong>Zona Nexo</strong>. Por tanto, todas estas especies foráneas pueden obtenerse mediante intercambio '
        'local entre cartuchos de 5.ª Generación sin necesidad de conectar con juegos de generaciones anteriores (Pokétransfer) ni secuelas.<br><br>'
        '<strong>Nota sobre Cottonee y Petilil:</strong> Aunque en estado salvaje Cottonee es exclusivo de Negro y Petilil de Blanco, '
        'ambos han sido excluidos de este panel debido a que es posible obtener a Petilil legalmente en Pokémon Negro mediante intercambio '
        'interno con un NPC en <strong>Ciudad Esmalte</strong> a cambio de tu Cottonee (y viceversa en Pokémon Blanco).'
    ),
    'white': (
        'Estos Pokémon <span class="underline">no aparecen salvajes</span> en tu edición de <strong>Pokémon Blanco</strong>. '
        'Para completar la Pokédex requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Negro</strong>.<br><br>'
        '<strong>Mecánica del Bosque Blanco:</strong> En tu edición de <strong>Pokémon Blanco</strong> cuentas de forma nativa con el '
        '<strong>Bosque Blanco</strong> (exclusivo frente a la <em>Ciudad Negra</em> de Pokémon Negro), donde aparecen hasta 33 familias exclusivas '
        '(100 especies clásicas de Gen 1–4) según los residentes activos o invitados desde otra partida mediante la <strong>Zona Nexo</strong>.<br><br>'
        '<strong>Nota sobre Cottonee y Petilil:</strong> Aunque en estado salvaje Petilil es exclusivo de Blanco y Cottonee de Negro, '
        'ambos han sido excluidos de este panel debido a que es posible obtener a Cottonee legalmente en Pokémon Blanco mediante intercambio '
        'interno con un NPC en <strong>Ciudad Esmalte</strong> a cambio de tu Petilil (y viceversa en Pokémon Negro).'
    ),
    'black-2': (
        'Estos Pokémon <span class="underline">no aparecen salvajes</span> en tu edición de <strong>Pokémon Negro 2</strong>. '
        'Para completar la Pokédex requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Blanco 2</strong>.<br><br>'
        '<strong>Sistema Clave (Regice):</strong> Puedes capturar a <strong>Regice</strong> dentro de tu propia partida de Negro 2 '
        'en las <strong>Ruinas Subterráneas</strong> si recibes la <strong>Clave Iceberg</strong> desde Pokémon Blanco 2 mediante '
        '<strong>Nexo Teselia</strong>.<br><br>'
        '<strong>Intercambios de Ciudad Mayólica (Belinda / Julián):</strong> Al completar las 51 llamadas del Videomisor, el personaje '
        'depende del género de tu protagonista: con <strong>Rizzo</strong> (Presentadora <strong>Belinda</strong>) recibes '
        '<em>Meowth, Shieldon, Mawile y Teddiursa</em>; con <strong>Nanci</strong> (Presentador <strong>Julián</strong>) recibes '
        '<em>Mankey, Cranidos, Sableye y Phanpy</em>.<br><br>'
        '<strong>Especies depuradas:</strong> <em>Petilil/Cottonee</em> quedan fuera porque se consiguen por intercambio NPC en la '
        '<strong>Ruta 4</strong>, y <em>Volbeat/Illumise</em> quedan fuera porque en 5.ª Generación se obtienen criando con Ditto.'
    ),
    'white-2': (
        'Estos Pokémon <span class="underline">no aparecen salvajes</span> en tu edición de <strong>Pokémon Blanco 2</strong>. '
        'Para completar la Pokédex requieres conseguirlos mediante intercambio con un jugador de <strong>Pokémon Negro 2</strong>.<br><br>'
        '<strong>Sistema Clave (Registeel):</strong> Puedes capturar a <strong>Registeel</strong> dentro de tu propia partida de Blanco 2 '
        'en las <strong>Ruinas Subterráneas</strong> si recibes la <strong>Clave Hierro</strong> desde Pokémon Negro 2 mediante '
        '<strong>Nexo Teselia</strong>.<br><br>'
        '<strong>Intercambios de Ciudad Mayólica (Belinda / Julián):</strong> Al completar las 51 llamadas del Videomisor, el personaje '
        'depende del género de tu protagonista: con <strong>Rizzo</strong> (Presentadora <strong>Belinda</strong>) recibes '
        '<em>Meowth, Shieldon, Mawile y Teddiursa</em>; con <strong>Nanci</strong> (Presentador <strong>Julián</strong>) recibes '
        '<em>Mankey, Cranidos, Sableye y Phanpy</em>.<br><br>'
        '<strong>Especies depuradas:</strong> <em>Cottonee/Petilil</em> quedan fuera porque en Blanco 2 obtienes a Cottonee por intercambio NPC en la '
        '<strong>Ruta 4</strong>, y <em>Volbeat/Illumise</em> quedan fuera porque en 5.ª Generación criar Illumise produce ambos al 50 %.'
    ),
    'x': (
        'Estos Pokémon <span class="underline">no aparecen salvajes de forma directa</span> en tu edición de <strong>Pokémon X</strong> '
        'y pertenecen de forma nativa a <strong>Pokémon Y</strong>.<br><br>'
        '<strong>Megapiedras exclusivas cruzadas:</strong> En <strong>Pokémon X</strong> obtienes <em>Charizardita X, Mewtwoita X, Pinsirita, '
        'Tyranitarita</em> (para Tyranitar, exclusivo de Y) y <em>Manectricita</em> (para Manectric, exclusivo de Y); mientras que en '
        '<strong>Pokémon Y</strong> se obtienen <em>Charizardita Y, Mewtwoita Y, Heracrossita, Aggronita</em> (para Aggron, exclusivo de X) '
        'y <em>Houndoomita</em> (para Houndoom, exclusivo de X).<br><br>'
        '<strong>Safari Amistad (Ciudad Batik):</strong> Varias líneas exclusivas salvajes de Pokémon Y (<em>Cloyster, Heracross, Pupitar, '
        'Manectric, Liepard, Throh y Spritzee</em>) pueden capturarse en Pokémon X si cuentas con códigos de amigo cuyos Safaris coincidan con sus tipos. '
        'En cambio, <em>Yveltal, Skrelp/Dragalge, Omanyte/Omastar</em> (Fósil Hélix) y <em>Kabuto/Kabutops</em> (Fósil Domo) requieren intercambio con Pokémon Y.'
    ),
}





def _build_exclusive_item(

    national_num: int,

    current_pokedex: Pokedex,

    current_generation: int,

    caught_entry_ids: set,

    is_counterpart: bool,

    origin_badge: Optional[str] = None,

    entries_by_num: Optional[Dict[int, CatalogEntry]] = None,

    shiny_caught_entry_ids: Optional[set] = None

) -> Optional[Dict[str, Any]]:

    """Construye los datos estructurados de un Pokémon exclusivo o faltante para la plantilla."""

    if entries_by_num and national_num in entries_by_num:

        entry = entries_by_num[national_num]

    else:

        game_slug = current_pokedex.game.slug if (current_pokedex and hasattr(current_pokedex, 'game') and current_pokedex.game) else ""

        from .catalog_service import get_compiled_catalog

        entry = None

        if game_slug:

            nat_catalog = get_compiled_catalog(game_slug, is_national=True) or []

            entry = next((e for e in nat_catalog if e.pokemon and e.pokemon.national_number == national_num), None)

            if not entry:

                reg_catalog = get_compiled_catalog(game_slug, is_national=False) or []

                entry = next((e for e in reg_catalog if e.pokemon and e.pokemon.national_number == national_num), None)



    if entry:

        pokemon = entry.pokemon

        entry_id = entry.id

        number = entry.entry_number

        is_caught = entry.id in caught_entry_ids

        is_shiny_caught = (entry.id in shiny_caught_entry_ids) if shiny_caught_entry_ids else False

        primary_type = entry.primary_type_display

        primary_type_es = entry.primary_type_es

        secondary_type = entry.secondary_type_display

        secondary_type_es = entry.secondary_type_es

        sprite_retro = entry.game_sprite_url or pokemon.sprite_url

        sprite_modern = pokemon.sprite_url

        sprite_retro_shiny = entry.game_sprite_shiny_url

        sprite_modern_shiny = entry.modern_sprite_shiny_url

        obtaining_summary = entry.obtaining_info.get('summary', '') if entry.obtaining_info else ''

        evolution_stone = entry.evolution_stone

    else:

        # Fallback a catálogo en memoria en O(1)

        pokemon = get_pokemon_by_national_number(national_num)

        if not pokemon:

            return None

        entry_id = None

        number = pokemon.national_number

        is_caught = False

        is_shiny_caught = False

        primary_type = pokemon.primary_type

        primary_type_es = pokemon.primary_type_es

        secondary_type = pokemon.secondary_type

        secondary_type_es = pokemon.secondary_type_es

        sprite_retro = pokemon.sprite_url

        sprite_modern = pokemon.sprite_url

        sprite_retro_shiny = pokemon.sprite_shiny_url

        sprite_modern_shiny = pokemon.artwork_shiny_url

        obtaining_summary = ''

        evolution_stone = None



    game_slug = current_pokedex.game.slug if (current_pokedex and hasattr(current_pokedex, 'game') and current_pokedex.game) else ""

    if current_generation == 2 and game_slug and (not sprite_retro_shiny or "pokeapi" in sprite_retro_shiny.lower()):

        from django.conf import settings

        from pathlib import Path

        local_rel = f"pokemon/sprites/{game_slug}_shiny/{national_num}.png"

        if (Path(settings.MEDIA_ROOT) / local_rel).exists() or True:

            sprite_retro_shiny = f"{settings.MEDIA_URL}{local_rel}"



    pc_icon_url = pokemon.get_pc_icon_url(generation=current_generation)

    if game_slug == 'emerald' and national_num == 386:

        pc_icon_url = "/media/pokemon/icons/gen3/10003.png"

        sprite_retro = "/media/pokemon/sprites/emerald/386-speed.png"

        sprite_retro_shiny = "/media/pokemon/sprites/emerald_shiny/386-speed.png"



    return {

        'entry_id': entry_id,

        'national_number': national_num,

        'number': getattr(entry, 'display_number', None) or f"{number:03d}",

        'name': pokemon.display_name,

        'primary_type': (primary_type or '').lower(),

        'primary_type_es': primary_type_es,

        'secondary_type': (secondary_type or '').lower(),

        'secondary_type_es': secondary_type_es or '',

        'sprite_retro': sprite_retro,

        'sprite_modern': sprite_modern,

        'sprite_retro_shiny': sprite_retro_shiny,

        'sprite_modern_shiny': sprite_modern_shiny,

        'home_vertical_offset': get_home_vertical_offset_for_url(sprite_modern),

        'pc_icon_url': pc_icon_url,

        'is_caught': is_caught,

        'is_shiny_caught': is_shiny_caught,

        'summary': obtaining_summary,

        'is_counterpart': is_counterpart,

        'origin_badge': origin_badge,

        'evolution_stone': evolution_stone,

        'pokemon_slug': getattr(pokemon, 'name', '') if pokemon else '',

    }





# Paleta compartida por edición para los modales de Exclusivos y Transferir
GAME_MODAL_THEMES: Dict[str, Dict[str, str]] = {
    'red': {
        'header_bg': 'bg-red-600 text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#0f172a]',
        'dot': 'bg-red-500',
        'btn_dot': 'bg-red-600',
        'caught_text': 'text-red-600',
        'btn_text': 'text-red-600 group-hover:text-red-800',
        'progress_bar': 'bg-red-600',
        'acc_bg': 'bg-red-50',
        'acc_btn': 'bg-red-100/90 hover:bg-red-100 text-red-950',
        'acc_title': 'text-red-950',
        'acc_muted': 'text-red-900',
        'acc_badge_border': 'border-red-950',
        'acc_box': 'bg-red-50/80 border-red-200 text-red-950',
        'badge': 'border-red-950 bg-red-100 text-red-900',
    },
    'blue': {
        'header_bg': 'bg-blue-600 text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#0f172a]',
        'dot': 'bg-blue-500',
        'btn_dot': 'bg-blue-600',
        'caught_text': 'text-blue-600',
        'btn_text': 'text-blue-600 group-hover:text-blue-800',
        'progress_bar': 'bg-blue-600',
        'acc_bg': 'bg-blue-50',
        'acc_btn': 'bg-blue-100/90 hover:bg-blue-100 text-blue-950',
        'acc_title': 'text-blue-950',
        'acc_muted': 'text-blue-900',
        'acc_badge_border': 'border-blue-950',
        'acc_box': 'bg-blue-50/80 border-blue-200 text-blue-950',
        'badge': 'border-blue-950 bg-blue-100 text-blue-900',
    },
    'amber': {
        'header_bg': 'bg-amber-400 text-slate-950',
        'header_title': 'text-slate-950',
        'dot': 'bg-amber-500',
        'btn_dot': 'bg-amber-500',
        'caught_text': 'text-amber-600',
        'btn_text': 'text-amber-600 group-hover:text-amber-800',
        'progress_bar': 'bg-amber-400',
        'acc_bg': 'bg-amber-50',
        'acc_btn': 'bg-amber-100/90 hover:bg-amber-100 text-amber-950',
        'acc_title': 'text-amber-950',
        'acc_muted': 'text-amber-900',
        'acc_badge_border': 'border-amber-950',
        'acc_box': 'bg-amber-50/80 border-amber-200 text-amber-950',
        'badge': 'border-amber-950 bg-amber-100 text-amber-950',
    },
    'gold': {
        'header_bg': 'bg-[#c59b27] text-slate-950',
        'header_title': 'text-slate-950',
        'dot': 'bg-[#c59b27]',
        'btn_dot': 'bg-[#c59b27]',
        'caught_text': 'text-[#9e7514]',
        'btn_text': 'text-[#9e7514] group-hover:text-[#78590c]',
        'progress_bar': 'bg-[#c59b27]',
        'acc_bg': 'bg-amber-50',
        'acc_btn': 'bg-amber-100/90 hover:bg-amber-100 text-amber-950',
        'acc_title': 'text-amber-950',
        'acc_muted': 'text-amber-900',
        'acc_badge_border': 'border-amber-950',
        'acc_box': 'bg-amber-50/80 border-amber-200 text-amber-950',
        'badge': 'border-amber-950 bg-amber-100 text-amber-950',
    },
    'heartgold': {
        'header_bg': 'bg-[#b45309] text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#78350f]',
        'dot': 'bg-[#b45309]',
        'btn_dot': 'bg-[#b45309]',
        'caught_text': 'text-[#b45309]',
        'btn_text': 'text-amber-700 group-hover:text-amber-900',
        'progress_bar': 'bg-[#b45309]',
        'acc_bg': 'bg-amber-50',
        'acc_btn': 'bg-amber-100/90 hover:bg-amber-100 text-amber-950',
        'acc_title': 'text-amber-950',
        'acc_muted': 'text-amber-900',
        'acc_badge_border': 'border-amber-950',
        'acc_box': 'bg-amber-50/80 border-amber-200 text-amber-950',
        'badge': 'border-amber-950 bg-amber-100 text-amber-950',
    },
    'silver': {
        'header_bg': 'bg-slate-600 text-white',
        'header_title': 'text-slate-100 [text-shadow:2px_2px_0px_#0f172a]',
        'dot': 'bg-slate-400',
        'btn_dot': 'bg-slate-500',
        'caught_text': 'text-slate-600',
        'btn_text': 'text-slate-600 group-hover:text-slate-800',
        'progress_bar': 'bg-slate-500',
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-900',
        'acc_title': 'text-slate-900',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
        'badge': 'border-slate-950 bg-slate-200 text-slate-800',
    },
    'soulsilver': {
        'header_bg': 'bg-[#475569] text-slate-100',
        'header_title': 'text-slate-100 [text-shadow:2px_2px_0px_#1e293b]',
        'dot': 'bg-slate-400',
        'btn_dot': 'bg-slate-500',
        'caught_text': 'text-slate-600',
        'btn_text': 'text-slate-600 group-hover:text-slate-800',
        'progress_bar': 'bg-slate-500',
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-900',
        'acc_title': 'text-slate-900',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
        'badge': 'border-slate-950 bg-slate-200 text-slate-800',
    },
    'crystal': {
        'header_bg': 'bg-sky-600 text-white',
        'header_title': 'text-sky-100 [text-shadow:2px_2px_0px_#0f172a]',
        'dot': 'bg-sky-500',
        'btn_dot': 'bg-sky-500',
        'caught_text': 'text-sky-600',
        'btn_text': 'text-sky-600 group-hover:text-sky-800',
        'progress_bar': 'bg-sky-500',
        'acc_bg': 'bg-sky-50',
        'acc_btn': 'bg-sky-100/90 hover:bg-sky-100 text-sky-950',
        'acc_title': 'text-sky-950',
        'acc_muted': 'text-sky-900',
        'acc_badge_border': 'border-sky-950',
        'acc_box': 'bg-sky-50/80 border-sky-200 text-sky-950',
        'badge': 'border-sky-950 bg-sky-100 text-sky-900',
    },
    'ruby': {
        'header_bg': 'bg-rose-900 text-rose-100',
        'header_title': 'text-rose-100 [text-shadow:2px_2px_0px_#475569]',
        'dot': 'bg-rose-900',
        'btn_dot': 'bg-rose-900',
        'caught_text': 'text-rose-900',
        'btn_text': 'text-rose-900 group-hover:text-rose-950',
        'progress_bar': 'bg-rose-900',
        'acc_bg': 'bg-rose-50',
        'acc_btn': 'bg-rose-100/90 hover:bg-rose-100 text-rose-950',
        'acc_title': 'text-rose-950',
        'acc_muted': 'text-rose-900',
        'acc_badge_border': 'border-rose-950',
        'acc_box': 'bg-rose-50/80 border-rose-200 text-rose-950',
        'badge': 'border-rose-950 bg-rose-100 text-rose-900',
    },
    'sapphire': {
        'header_bg': 'bg-[#0f3870] text-sky-100',
        'header_title': 'text-sky-100 [text-shadow:2px_2px_0px_#071a33]',
        'dot': 'bg-[#0f3870]',
        'btn_dot': 'bg-[#0f3870]',
        'caught_text': 'text-[#0f3870]',
        'btn_text': 'text-[#0f3870] group-hover:text-[#0a254a]',
        'progress_bar': 'bg-[#0f3870]',
        'acc_bg': 'bg-sky-50',
        'acc_btn': 'bg-sky-100/90 hover:bg-sky-100 text-sky-950',
        'acc_title': 'text-sky-950',
        'acc_muted': 'text-sky-900',
        'acc_badge_border': 'border-sky-950',
        'acc_box': 'bg-sky-50/80 border-sky-200 text-sky-950',
        'badge': 'border-sky-950 bg-sky-100 text-[#0f3870]',
    },
    'emerald': {
        'header_bg': 'bg-[#059669] text-emerald-100',
        'header_title': 'text-emerald-100 [text-shadow:2px_2px_0px_#064e3b]',
        'dot': 'bg-[#059669]',
        'btn_dot': 'bg-emerald-600',
        'caught_text': 'text-[#059669]',
        'btn_text': 'text-emerald-700 group-hover:text-emerald-900',
        'progress_bar': 'bg-[#059669]',
        'acc_bg': 'bg-emerald-50',
        'acc_btn': 'bg-emerald-100/90 hover:bg-emerald-100 text-emerald-950',
        'acc_title': 'text-emerald-950',
        'acc_muted': 'text-emerald-900',
        'acc_badge_border': 'border-emerald-950',
        'acc_box': 'bg-emerald-50/80 border-emerald-200 text-emerald-950',
        'badge': 'border-emerald-950 bg-emerald-100 text-emerald-900',
    },
    'firered': {
        'header_bg': 'bg-[#ea580c] text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#7c2d12]',
        'dot': 'bg-[#ea580c]',
        'btn_dot': 'bg-[#ea580c]',
        'caught_text': 'text-[#ea580c]',
        'btn_text': 'text-orange-600 group-hover:text-orange-800',
        'progress_bar': 'bg-[#ea580c]',
        'acc_bg': 'bg-orange-50',
        'acc_btn': 'bg-orange-100/90 hover:bg-orange-100 text-orange-950',
        'acc_title': 'text-orange-950',
        'acc_muted': 'text-orange-900',
        'acc_badge_border': 'border-orange-950',
        'acc_box': 'bg-orange-50/80 border-orange-200 text-orange-950',
        'badge': 'border-orange-950 bg-orange-100 text-orange-900',
    },
    'leafgreen': {
        'header_bg': 'bg-[#16a34a] text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#14532d]',
        'dot': 'bg-[#16a34a]',
        'btn_dot': 'bg-emerald-600',
        'caught_text': 'text-[#16a34a]',
        'btn_text': 'text-emerald-700 group-hover:text-emerald-900',
        'progress_bar': 'bg-[#16a34a]',
        'acc_bg': 'bg-emerald-50',
        'acc_btn': 'bg-emerald-100/90 hover:bg-emerald-100 text-emerald-950',
        'acc_title': 'text-emerald-950',
        'acc_muted': 'text-emerald-900',
        'acc_badge_border': 'border-emerald-950',
        'acc_box': 'bg-emerald-50/80 border-emerald-200 text-emerald-950',
        'badge': 'border-emerald-950 bg-emerald-100 text-emerald-900',
    },
    'diamond': {
        'header_bg': 'bg-[#1e40af] text-blue-100',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#172554]',
        'dot': 'bg-[#1e40af]',
        'btn_dot': 'bg-blue-600',
        'caught_text': 'text-[#1e40af]',
        'btn_text': 'text-blue-600 group-hover:text-blue-800',
        'progress_bar': 'bg-[#1e40af]',
        'acc_bg': 'bg-blue-50',
        'acc_btn': 'bg-blue-100/90 hover:bg-blue-100 text-blue-950',
        'acc_title': 'text-blue-950',
        'acc_muted': 'text-blue-900',
        'acc_badge_border': 'border-blue-950',
        'acc_box': 'bg-blue-50/80 border-blue-200 text-blue-950',
        'badge': 'border-blue-950 bg-blue-100 text-blue-900',
    },
    'pearl': {
        'header_bg': 'bg-[#be185d] text-pink-100',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#831843]',
        'dot': 'bg-[#be185d]',
        'btn_dot': 'bg-pink-500',
        'caught_text': 'text-[#be185d]',
        'btn_text': 'text-pink-600 group-hover:text-pink-800',
        'progress_bar': 'bg-[#be185d]',
        'acc_bg': 'bg-pink-50',
        'acc_btn': 'bg-pink-100/90 hover:bg-pink-100 text-pink-950',
        'acc_title': 'text-pink-950',
        'acc_muted': 'text-pink-900',
        'acc_badge_border': 'border-pink-950',
        'acc_box': 'bg-pink-50/80 border-pink-200 text-pink-950',
        'badge': 'border-pink-950 bg-pink-100 text-pink-900',
    },
    'platinum': {
        'header_bg': 'bg-[#475569] text-slate-100',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#1e293b]',
        'dot': 'bg-[#475569]',
        'btn_dot': 'bg-[#475569]',
        'caught_text': 'text-[#475569]',
        'btn_text': 'text-slate-700 group-hover:text-slate-950',
        'progress_bar': 'bg-[#475569]',
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-950',
        'acc_title': 'text-slate-950',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
        'badge': 'border-slate-950 bg-slate-200 text-slate-900',
    },
    'black': {
        'header_bg': 'bg-slate-900 text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#020617]',
        'dot': 'bg-slate-900',
        'btn_dot': 'bg-slate-900',
        'caught_text': 'text-slate-900',
        'btn_text': 'text-slate-900 group-hover:text-black',
        'progress_bar': 'bg-slate-900',
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-950',
        'acc_title': 'text-slate-950',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
        'badge': 'border-slate-950 bg-slate-900 text-white',
    },
    'white': {
        'header_bg': 'bg-slate-200 text-slate-950',
        'header_title': 'text-slate-950',
        'dot': 'bg-slate-300 border border-slate-950',
        'btn_dot': 'bg-white',
        'caught_text': 'text-slate-800',
        'btn_text': 'text-slate-800 group-hover:text-slate-950',
        'progress_bar': 'bg-slate-400',
        'acc_bg': 'bg-slate-50',
        'acc_btn': 'bg-slate-200/80 hover:bg-slate-200 text-slate-950',
        'acc_title': 'text-slate-950',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
        'badge': 'border-slate-950 bg-white text-slate-900',
    },
    'black2': {
        'header_bg': 'bg-[#0f172a] text-sky-200',
        'header_title': 'text-sky-200 [text-shadow:2px_2px_0px_#020617]',
        'dot': 'bg-sky-500',
        'btn_dot': 'bg-[#0f172a] border-sky-400',
        'caught_text': 'text-sky-700',
        'btn_text': 'text-sky-700 group-hover:text-sky-900',
        'progress_bar': 'bg-sky-600',
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-950',
        'acc_title': 'text-slate-950',
        'acc_muted': 'text-sky-900',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-sky-50/80 border-sky-300 text-slate-900',
        'badge': 'border-slate-950 bg-slate-900 text-sky-200',
    },
    'white2': {
        'header_bg': 'bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c] text-red-950',
        'header_title': 'text-red-950',
        'dot': 'bg-red-600',
        'btn_dot': 'bg-white border-red-600',
        'caught_text': 'text-red-700',
        'btn_text': 'text-red-700 group-hover:text-red-900',
        'progress_bar': 'bg-red-600',
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-red-950',
        'acc_title': 'text-red-950',
        'acc_muted': 'text-red-800',
        'acc_badge_border': 'border-red-950',
        'acc_box': 'bg-red-50/80 border-red-300 text-red-950',
        'badge': 'border-red-700 bg-red-50 text-red-900',
    },
    'x': {
        'header_bg': 'bg-blue-600 text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#1e3a8a]',
        'dot': 'bg-blue-500',
        'btn_dot': 'bg-blue-600',
        'caught_text': 'text-blue-700',
        'btn_text': 'text-blue-700 group-hover:text-blue-900',
        'progress_bar': 'bg-blue-600',
        'acc_bg': 'bg-blue-50',
        'acc_btn': 'bg-blue-100/90 hover:bg-blue-100 text-blue-950',
        'acc_title': 'text-blue-950',
        'acc_muted': 'text-blue-800',
        'acc_badge_border': 'border-blue-950',
        'acc_box': 'bg-blue-50/80 border-blue-200 text-blue-950',
        'badge': 'border-blue-900 bg-blue-100 text-blue-950',
    },
    'y': {
        'header_bg': 'bg-red-600 text-white',
        'header_title': 'text-white [text-shadow:2px_2px_0px_#7f1d1d]',
        'dot': 'bg-red-500',
        'btn_dot': 'bg-red-600',
        'caught_text': 'text-red-700',
        'btn_text': 'text-red-700 group-hover:text-red-900',
        'progress_bar': 'bg-red-600',
        'acc_bg': 'bg-red-50',
        'acc_btn': 'bg-red-100/90 hover:bg-red-100 text-red-950',
        'acc_title': 'text-red-950',
        'acc_muted': 'text-red-800',
        'acc_badge_border': 'border-red-950',
        'acc_box': 'bg-red-50/80 border-red-200 text-red-950',
        'badge': 'border-red-900 bg-red-100 text-red-950',
    },
}


def _resolve_game_theme_key(slug: str) -> str:
    """Devuelve la clave de tema compartida para una edición."""
    if slug == 'x':
        return 'x'
    if slug == 'y':
        return 'y'
    if slug in ['sapphire']:
        return 'sapphire'
    if slug in ['ruby']:
        return 'ruby'
    if slug in ['emerald']:
        return 'emerald'
    if slug in ['firered']:
        return 'firered'
    if slug in ['leafgreen']:
        return 'leafgreen'
    if slug in ['diamond', 'brilliant-diamond']:
        return 'diamond'
    if slug in ['pearl', 'shining-pearl']:
        return 'pearl'
    if slug in ['blue', 'moon', 'shield', 'violet']:
        return 'blue'
    if slug in ['white']:
        return 'white'
    if slug in ['crystal']:
        return 'crystal'
    if slug in ['gold', 'heartgold']:
        return 'gold'
    if slug in ['silver', 'soulsilver']:
        return 'silver'
    if slug in ['yellow']:
        return 'amber'
    if slug in ['platinum']:
        return 'platinum'
    if slug in ['black']:
        return 'black'
    if slug in ['black-2']:
        return 'black2'
    if slug in ['white-2']:
        return 'white2'
    return 'red'


DUAL_COUNTERPART_ACCORDION_THEMES: Dict[str, Dict[str, str]] = {
    'gold_silver': {
        'acc_bg': 'bg-amber-50',
        'acc_btn': 'bg-amber-100/90 hover:bg-amber-100 text-amber-950',
        'acc_title': 'text-amber-950',
        'acc_muted': 'text-amber-900',
        'acc_badge_border': 'border-amber-950',
        'acc_box': 'bg-amber-50/80 border-amber-200 text-amber-950',
    },
    'ruby_sapphire': {
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-950',
        'acc_title': 'text-slate-950',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
    },
    'diamond_pearl': {
        'acc_bg': 'bg-slate-100',
        'acc_btn': 'bg-slate-200/90 hover:bg-slate-200 text-slate-950',
        'acc_title': 'text-slate-950',
        'acc_muted': 'text-slate-700',
        'acc_badge_border': 'border-slate-950',
        'acc_box': 'bg-slate-100 border-slate-300 text-slate-900',
    },
}


def _get_game_modal_theme(slug: str) -> Dict[str, str]:
    """Obtiene la paleta de clases UI correspondiente al slug de la edición."""
    if slug in GAME_MODAL_THEMES:
        return GAME_MODAL_THEMES[slug]
    return GAME_MODAL_THEMES.get(_resolve_game_theme_key(slug), GAME_MODAL_THEMES['red'])


def _get_counterpart_modal_theme(counterpart_theme: str, counterpart_slug: str) -> Dict[str, str]:
    """Obtiene las clases UI para notas de la edición contraparte (simple o dual)."""
    if counterpart_theme in DUAL_COUNTERPART_ACCORDION_THEMES:
        return DUAL_COUNTERPART_ACCORDION_THEMES[counterpart_theme]
    return _get_game_modal_theme(counterpart_slug)


def get_version_exclusives_context(

    current_game: Game,

    current_pokedex: Pokedex,

    caught_entry_ids: set,

    entries_by_num: Optional[Dict[int, CatalogEntry]] = None,

    shiny_caught_entry_ids: Optional[set] = None

) -> Optional[Dict[str, Any]]:

    """

    Retorna el contexto completo para el botón y el modal de exclusivos de versión / Pokémon a transferir.

    Si el juego no tiene contrapartes o no tiene exclusivos/faltantes registrados, devuelve None.

    """

    counterparts = GAME_COUNTERPARTS.get(current_game.slug, [])

    if not counterparts:

        return None



    current_gen = current_game.generation

    current_short_name = GAME_SHORT_NAMES.get(current_game.slug, current_game.slug.title())



    # Si es Amarillo o no tiene contraparte, este juego no maneja exclusivos de versión gemela

    if current_game.slug == 'yellow':

        return None



    own_theme = _resolve_game_theme_key(current_game.slug)



    if current_game.slug in THIRD_VERSION_COUNTERPART_EXCLUSIVES:

        conf = THIRD_VERSION_COUNTERPART_EXCLUSIVES[current_game.slug]

        counterpart_short_name = conf['counterpart_short_name']

        counterpart_name = conf['counterpart_name']

        counterpart_slug = conf.get('counterpart_slug', counterparts[0])

        counterpart_theme = conf.get('counterpart_theme', 'gold')

        counterpart_exclusive_nums = conf['exclusive_nums']

        origins = conf.get('origins', {})

        notice = conf.get('notice')

        own_exclusive_nums = VERSION_EXCLUSIVES_CATALOG.get(current_game.slug, [])

    else:

        counterpart_slug = counterparts[0]

        counterpart_short_name = GAME_SHORT_NAMES.get(counterpart_slug, counterpart_slug.title())

        counterpart_exclusive_nums = VERSION_EXCLUSIVES_CATALOG.get(counterpart_slug, [])

        own_exclusive_nums = VERSION_EXCLUSIVES_CATALOG.get(current_game.slug, [])

        origins = {}

        notice = GAME_VERSION_EXCLUSIVES_NOTICES.get(current_game.slug)

        counterpart_theme = _resolve_game_theme_key(counterpart_slug)

        counterpart_game = Game.objects.filter(slug=counterpart_slug).first()

        counterpart_name = counterpart_game.display_name if counterpart_game else f"Pokémon {counterpart_short_name}"



    if not counterpart_exclusive_nums and not own_exclusive_nums:

        return None

    is_regional_mode = not (current_pokedex and getattr(current_pokedex, 'is_national', False))
    hidden_national_counterpart_count = 0
    hidden_national_own_count = 0

    if is_regional_mode:
        if entries_by_num:
            reg_nums = set(entries_by_num.keys())
        else:
            from .catalog_service import get_compiled_catalog
            reg_catalog = get_compiled_catalog(current_game.slug, is_national=False) or []
            reg_nums = {e.pokemon.national_number for e in reg_catalog if e.pokemon}

        if reg_nums:
            filtered_counterpart = [n for n in counterpart_exclusive_nums if n in reg_nums]
            filtered_own = [n for n in own_exclusive_nums if n in reg_nums]
            hidden_national_counterpart_count = len(counterpart_exclusive_nums) - len(filtered_counterpart)
            hidden_national_own_count = len(own_exclusive_nums) - len(filtered_own)
            counterpart_exclusive_nums = filtered_counterpart
            own_exclusive_nums = filtered_own

    hidden_national_total = hidden_national_counterpart_count + hidden_national_own_count

    button_label = "Exclusivos"

    full_button_label = f"Exclusivos de {counterpart_short_name}"



    # 1. Construir lista de exclusivos de la contraparte

    counterpart_list = []

    for num in counterpart_exclusive_nums:

        item = _build_exclusive_item(

            num,

            current_pokedex,

            current_gen,

            caught_entry_ids,

            is_counterpart=True,

            origin_badge=origins.get(num),

            entries_by_num=entries_by_num,

            shiny_caught_entry_ids=shiny_caught_entry_ids

        )

        if item:

            counterpart_list.append(item)



    # 2. Construir lista de exclusivos de la propia versión

    own_list = []

    for num in own_exclusive_nums:

        item = _build_exclusive_item(

            num, current_pokedex, current_gen, caught_entry_ids, is_counterpart=False, entries_by_num=entries_by_num, shiny_caught_entry_ids=shiny_caught_entry_ids

        )

        if item:

            own_list.append(item)



    # Estadísticas de exclusivos

    counterpart_total = len(counterpart_list)

    counterpart_caught = sum(1 for p in counterpart_list if p['is_caught'])

    counterpart_percent = round((counterpart_caught / counterpart_total * 100), 1) if counterpart_total else 0

    counterpart_shiny_caught = sum(1 for p in counterpart_list if p['is_shiny_caught'])

    counterpart_shiny_percent = round((counterpart_shiny_caught / counterpart_total * 100), 1) if counterpart_total else 0



    own_total = len(own_list)

    own_caught = sum(1 for p in own_list if p['is_caught'])

    own_shiny_caught = sum(1 for p in own_list if p['is_shiny_caught'])



    return {

        'has_exclusives': True,

        'button_label': button_label,

        'full_button_label': full_button_label,

        'counterpart_slug': counterpart_slug,

        'counterpart_short_name': counterpart_short_name,

        'current_short_name': current_short_name,

        'counterpart_name': counterpart_name,

        'counterpart_theme': counterpart_theme,

        'counterpart_theme_classes': _get_counterpart_modal_theme(counterpart_theme, counterpart_slug),

        'own_theme': own_theme,

        'own_theme_classes': _get_game_modal_theme(current_game.slug),

        'notice': notice,

        'counterpart_list': counterpart_list,

        'own_list': own_list,

        'counterpart_total': counterpart_total,

        'counterpart_caught': counterpart_caught,

        'counterpart_percent': counterpart_percent,

        'counterpart_shiny_caught': counterpart_shiny_caught,

        'counterpart_shiny_percent': counterpart_shiny_percent,

        'own_total': own_total,

        'own_caught': own_caught,

        'own_shiny_caught': own_shiny_caught,

        'counterpart_entry_ids': [p['entry_id'] for p in counterpart_list if p.get('entry_id')],

        'counterpart_caught_ids': [p['entry_id'] for p in counterpart_list if p.get('entry_id') and p.get('is_caught')],

        'counterpart_shiny_caught_ids': [p['entry_id'] for p in counterpart_list if p.get('entry_id') and p.get('is_shiny_caught')],

        'is_regional_filtered': is_regional_mode and hidden_national_total > 0,

        'hidden_national_counterpart_count': hidden_national_counterpart_count,

        'hidden_national_own_count': hidden_national_own_count,

        'hidden_national_total': hidden_national_total,

    }





def get_version_transfers_context(

    current_game: Game,

    current_pokedex: Pokedex,

    caught_entry_ids: set,

    entries_by_num: Optional[Dict[int, CatalogEntry]] = None

) -> Optional[Dict[str, Any]]:

    """

    Retorna el contexto para el botón y el modal independiente de Pokémon a Transferir

    (Cápsula del Tiempo, transferencias intergeneracionales o faltantes de ediciones previas).

    Si el juego no requiere transferencias externas, devuelve None.

    """

    if (current_game.generation >= 3 or current_game.slug in ['ruby', 'sapphire', 'emerald', 'firered', 'leafgreen']) and current_pokedex and not current_pokedex.is_national and current_pokedex.slug != 'national':

        return None



    transfer_nums = VERSION_TRANSFERS_CATALOG.get(current_game.slug, [])

    if not transfer_nums:

        return None



    meta = VERSION_TRANSFERS_META.get(current_game.slug, {})

    mechanic_title = meta.get("mechanic_title", "Pokémon a Transferir")

    mechanic_badge = meta.get("mechanic_badge", "Transferencia")

    description = meta.get("description", "Pokémon requeridos mediante transferencia externa para completar la Pokédex.")

    incompatible_warning = meta.get("incompatible_warning", "")

    altering_cave_note = meta.get("altering_cave_note", "")

    historical_note = meta.get("historical_note", "")

    notes_count = 1 + int(bool(incompatible_warning)) + int(bool(altering_cave_note)) + int(bool(historical_note))

    origins_map = meta.get("origins", {})

    default_origin = meta.get("default_origin", "Transferencia Externa")



    transfer_list = []

    for num in transfer_nums:

        origin = origins_map.get(num, default_origin)

        item = _build_exclusive_item(

            num,

            current_pokedex,

            current_game.generation,

            caught_entry_ids,

            is_counterpart=False,

            origin_badge=origin,

            entries_by_num=entries_by_num

        )

        if item:

            transfer_list.append(item)



    total = len(transfer_list)

    caught = sum(1 for p in transfer_list if p['is_caught'])

    percent = round((caught / total * 100), 1) if total else 0



    return {

        'has_transfers': True,

        'button_label': "Transferir",

        'full_button_label': "Pokémon a Transferir",

        'mechanic_title': mechanic_title,

        'mechanic_badge': mechanic_badge,

        'description': description,

        'incompatible_warning': incompatible_warning,

        'altering_cave_note': altering_cave_note,

        'historical_note': historical_note,

        'notes_count': notes_count,

        'transfer_list': transfer_list,

        'total': total,

        'caught': caught,

        'percent': percent,

        'theme': _get_game_modal_theme(current_game.slug),

        'transfer_entry_ids': [p['entry_id'] for p in transfer_list if p.get('entry_id')],

        'transfer_caught_ids': [p['entry_id'] for p in transfer_list if p.get('entry_id') and p.get('is_caught')],

    }



