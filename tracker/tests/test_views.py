import json
from unittest.mock import patch
from django.contrib.auth.models import User
from django.test import TestCase, Client
from django.urls import reverse
from tracker.models import Game, Pokedex, UserPokemonCatch
from tracker.catalog_service import CatalogPokemon, CatalogEntry, get_compiled_catalog, get_catalog_entry_by_id
from tracker.tests.mocks import Pokemon, PokedexEntry, Move

class PokedexTrackerTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.game, _ = Game.objects.get_or_create(slug="red", defaults={"name": "Pokémon Red", "generation": 1})
        self.pokedex, _ = Pokedex.objects.get_or_create(game=self.game, slug="kanto", defaults={"name": "Pokédex de Kanto"})
        self.pokemon = Pokemon({"national_number": 1, "name": "bulbasaur", "display_name": "Bulbasaur", "primary_type": "grass", "secondary_type": "poison"})
        self.entry = PokedexEntry({"id": 1, "entry_number": 1, "pokemon": self.pokemon, "pokedex": self.pokedex})

    def test_pokedex_view_status_and_content(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Bulbasaur")
        self.assertContains(response, "#001")
        self.assertContains(response, "Pokémon Rojo")
        self.assertContains(response, "Planta")
        self.assertEqual(response.context["total_pokemon"], 151)
        self.assertEqual(self.game.display_name, "Pokémon Rojo")
        self.assertEqual(self.pokemon.primary_type_es, "Planta")
        self.assertEqual(self.pokemon.secondary_type_es, "Veneno")

    def test_pokedex_view_sprite_style_cookie_retro_default(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.context["is_modern_active"])
        self.assertEqual(response.context["sprite_style"], "retro")
        # El botón retro debe tener la clase de tema activo (bg-red-600)
        content = response.content.decode("utf-8")
        self.assertIn('id="btn-style-retro"', content)
        self.assertIn('bg-red-600 text-white', content)
        # El sprite debe incluir pixel-art
        self.assertIn('pixel-art', content)

    def test_pokedex_view_sprite_style_cookie_modern(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        self.client.cookies["pokedex_sprite_style"] = "modern"
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.context["is_modern_active"])
        self.assertEqual(response.context["sprite_style"], "modern")
        content = response.content.decode("utf-8")
        # El botón moderno debe tener la clase activa
        self.assertIn('id="btn-style-modern"', content)
        self.assertIn('bg-red-600 text-white', content)
        # La configuración inyectada al frontend debe reflejar isModernActive: true
        self.assertIn('isModernActive: true', content)
        self.assertIn('spriteStyle: "modern"', content)

    def test_toggle_catch_anonymous_user(self):
        url = reverse("tracker:toggle_catch")
        payload = {"entry_id": self.entry.id}
        
        # 1. Marcar como capturado
        response = self.client.post(url, data=payload, content_type="application/json")
        self.assertEqual(response.status_code, 200)
        data = response.json()
        self.assertTrue(data["success"])
        self.assertTrue(data["is_caught"])
        self.assertEqual(data["caught_count"], 1)
        self.assertEqual(data["percent"], 0.7)

        # 2. Desmarcar (liberar)
        response_toggle = self.client.post(url, data=payload, content_type="application/json")
        self.assertEqual(response_toggle.status_code, 200)
        data_toggle = response_toggle.json()
        self.assertFalse(data_toggle["is_caught"])
        self.assertEqual(data_toggle["caught_count"], 0)
        self.assertEqual(data_toggle["percent"], 0.0)

    def test_localized_text_fallback(self):
        from tracker.utils import get_localized_text, resolve_game_display_name

        # Caso 1: Tiene español e inglés -> debe devolver español
        entries_with_es = [
            {"name": "Rojo", "language": {"name": "es"}},
            {"name": "Red", "language": {"name": "en"}},
        ]
        self.assertEqual(get_localized_text(entries_with_es), "Rojo")

        # Caso 2: Solo tiene inglés -> fallback automático a inglés
        entries_only_en = [
            {"name": "Colosseum", "language": {"name": "en"}},
            {"name": "Colosseum FR", "language": {"name": "fr"}},
        ]
        self.assertEqual(get_localized_text(entries_only_en), "Colosseum")

        # Caso 3: Ningún idioma soportado -> valor default
        entries_unknown = [
            {"name": "Aka", "language": {"name": "ja"}},
        ]
        self.assertEqual(get_localized_text(entries_unknown, default="Desconocido"), "Desconocido")

    def test_resolve_game_display_name(self):
        from tracker.utils import resolve_game_display_name
        from tracker.models import GAME_NAMES_ES

        # 1. Encontrado en mapeo oficial local
        name = resolve_game_display_name("red", game_translations_map=GAME_NAMES_ES)
        self.assertEqual(name, "Pokémon Rojo")

        # 2. Resuelto desde datos de versión PokeAPI (con español)
        v_data_es = [{"name": "Ultrasol", "language": {"name": "es"}}]
        name = resolve_game_display_name("custom-sun", version_names_data=v_data_es)
        self.assertEqual(name, "Pokémon Ultrasol")

        # 3. Resuelto desde datos de versión PokeAPI (solo inglés)
        v_data_en = [{"name": "Galar Edition", "language": {"name": "en"}}]
        name = resolve_game_display_name("galar-edition", version_names_data=v_data_en)
        self.assertEqual(name, "Pokémon Galar Edition")

        # 4. Fallback final por slug limpio
        name = resolve_game_display_name("legends-za")
        self.assertEqual(name, "Pokémon Legends Za")

    def test_pokemon_type_fallback(self):
        # Tipo desconocido (ej. tipo Stellar o custom) debe hacer fallback a inglés capitalizado sin fallar
        poke = Pokemon(
            national_number=9999,
            name="stellar-mon",
            display_name="StellarMon",
            primary_type="stellar",
            secondary_type="cosmic"
        )
        self.assertEqual(poke.primary_type_es, "Stellar")
        self.assertEqual(poke.secondary_type_es, "Cosmic")

    def test_resolve_types_for_generation(self):
        from tracker.utils import resolve_types_for_generation

        # Clefairy raw_data: fairy moderna, pero normal hasta Gen 5
        clefairy_raw = {
            "past_types": [
                {
                    "generation": {"name": "generation-v"},
                    "types": [{"slot": 1, "type": {"name": "normal"}}]
                }
            ]
        }
        # En Gen 1: debe ser normal
        p1, s1 = resolve_types_for_generation(clefairy_raw, "fairy", None, generation=1)
        self.assertEqual(p1, "normal")
        self.assertIsNone(s1)

        # En Gen 5: debe ser normal
        p5, s5 = resolve_types_for_generation(clefairy_raw, "fairy", None, generation=5)
        self.assertEqual(p5, "normal")
        self.assertIsNone(s5)

        # En Gen 6+: debe ser fairy
        p6, s6 = resolve_types_for_generation(clefairy_raw, "fairy", None, generation=6)
        self.assertEqual(p6, "fairy")
        self.assertIsNone(s6)

        # Magnemite raw_data: electric/steel moderno, pero electric en Gen 1
        magnemite_raw = {
            "past_types": [
                {
                    "generation": {"name": "generation-i"},
                    "types": [{"slot": 1, "type": {"name": "electric"}}]
                }
            ]
        }
        pm1, sm1 = resolve_types_for_generation(magnemite_raw, "electric", "steel", generation=1)
        self.assertEqual(pm1, "electric")
        self.assertIsNone(sm1)

        pm2, sm2 = resolve_types_for_generation(magnemite_raw, "electric", "steel", generation=2)
        self.assertEqual(pm2, "electric")
        self.assertEqual(sm2, "steel")

    def test_pokedex_entry_historical_type_properties(self):
        # Entry con tipos históricos definidos
        clefairy = Pokemon.objects.create(
            national_number=35,
            name="clefairy",
            display_name="Clefairy",
            sprite_url="https://example.com/clefairy.png",
            primary_type="fairy",
            secondary_type=None
        )
        entry_gen1 = PokedexEntry.objects.create(
            pokedex=self.pokedex,
            pokemon=clefairy,
            entry_number=35,
            primary_type="normal",
            secondary_type=None
        )
        self.assertEqual(entry_gen1.primary_type_display, "normal")
        self.assertEqual(entry_gen1.primary_type_es, "Normal")
        self.assertIsNone(entry_gen1.secondary_type_display)
        self.assertIsNone(entry_gen1.secondary_type_es)

    def test_pokedex_view_renders_historical_types(self):
        clefairy = Pokemon.objects.create(
            national_number=35,
            name="clefairy",
            display_name="Clefairy",
            sprite_url="https://example.com/clefairy.png",
            primary_type="fairy",
            secondary_type=None
        )
        PokedexEntry.objects.create(
            pokedex=self.pokedex,
            pokemon=clefairy,
            entry_number=35,
            primary_type="normal",
            secondary_type=None
        )
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        # Debe renderizar data-type1="normal" y el badge con "Normal"
        self.assertContains(response, 'data-type1="normal"')
        self.assertContains(response, 'data-type1-es="normal"')
        self.assertContains(response, 'type-normal')

    def test_dark_type_badge_rendering(self):
        """Verifica que el tipo siniestro (dark) tenga su clase CSS y se renderice correctamente en español."""
        game_gold, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", defaults={"generation": 2})
        Pokedex.objects.get_or_create(game=game_gold, name="Pokédex de Johto", slug="johto")
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'tracker/css/pokedex.css')
        self.assertContains(response, 'type-dark')
        self.assertContains(response, 'Siniestro')

    def test_resolve_flavor_text_canonical_and_fallback(self):
        from tracker.utils import resolve_flavor_text

        # 1. Resolver desde archivo curado red_es.json
        flavor = resolve_flavor_text(1, "red")
        self.assertIn("Una rara semilla", flavor)

        # 2. Resolver con fallback a PokeAPI species_data
        mock_species = {
            "flavor_text_entries": [
                {"flavor_text": "Texto en español de prueba", "language": {"name": "es"}, "version": {"name": "gold"}},
                {"flavor_text": "English test text", "language": {"name": "en"}, "version": {"name": "silver"}}
            ]
        }
        res_es = resolve_flavor_text(999, "gold", species_data=mock_species)
        self.assertEqual(res_es, "Texto en español de prueba")

        res_en = resolve_flavor_text(999, "silver", species_data=mock_species)
        self.assertEqual(res_en, "English test text")

    def test_resolve_obtaining_info(self):
        from tracker.utils import resolve_obtaining_info

        # 1. Pokémon Inicial oficial (Bulbasaur en Rojo)
        res_starter = resolve_obtaining_info(1, "bulbasaur", "red")
        self.assertEqual(res_starter["type"], "starter")
        self.assertEqual(res_starter["badge_label"], "Inicial")
        self.assertIn("Laboratorio del Profesor Oak", res_starter["summary"])
        self.assertEqual(res_starter["locations"][0]["method"], "Elección inicial")

        # 2. Regalo genérico (no inicial)
        mock_encounters_gift = [
            {
                "location_area": {"name": "saffron-city-area"},
                "version_details": [
                    {"version": {"name": "custom_ver"}, "encounter_details": [{"method": {"name": "gift"}}]}
                ]
            }
        ]
        res_gift = resolve_obtaining_info(999, "gift_mon", "custom_ver", encounters_data=mock_encounters_gift)
        self.assertEqual(res_gift["type"], "gift")
        self.assertEqual(res_gift["badge_label"], "Regalo")

        # 3. Evolución (Ivysaur)
        mock_chain = {
            "chain": {
                "species": {"name": "bulbasaur", "url": "https://pokeapi.co/api/v2/pokemon-species/1/"},
                "evolves_to": [
                    {
                        "species": {"name": "ivysaur", "url": "https://pokeapi.co/api/v2/pokemon-species/2/"},
                        "evolution_details": [{"trigger": {"name": "level-up"}, "min_level": 16}],
                        "evolves_to": []
                    }
                ]
            }
        }
        res_evo = resolve_obtaining_info(2, "ivysaur", "red", encounters_data=[], evolution_chain_data=mock_chain, generation=1)
        self.assertEqual(res_evo["type"], "evolution")
        self.assertEqual(res_evo["badge_label"], "Evolución")
        self.assertIn("Nivel 16", res_evo["summary"])

        # 4. Filtro histórico generacional: Hitmonlee en Gen 1 no debe evolucionar de Tyrogue (#236)
        mock_tyrogue_chain = {
            "chain": {
                "species": {"name": "tyrogue", "url": "https://pokeapi.co/api/v2/pokemon-species/236/"},
                "evolves_to": [
                    {
                        "species": {"name": "hitmonlee", "url": "https://pokeapi.co/api/v2/pokemon-species/106/"},
                        "evolution_details": [{"trigger": {"name": "level-up"}, "min_level": 20, "relative_physical_stats": 1}],
                        "evolves_to": []
                    },
                    {
                        "species": {"name": "hitmonchan", "url": "https://pokeapi.co/api/v2/pokemon-species/107/"},
                        "evolution_details": [{"trigger": {"name": "level-up"}, "min_level": 20, "relative_physical_stats": -1}],
                        "evolves_to": []
                    },
                    {
                        "species": {"name": "hitmontop", "url": "https://pokeapi.co/api/v2/pokemon-species/237/"},
                        "evolution_details": [{"trigger": {"name": "level-up"}, "min_level": 20, "relative_physical_stats": 0}],
                        "evolves_to": []
                    }
                ]
            }
        }
        res_gen1_hitmonlee = resolve_obtaining_info(106, "hitmonlee", "red", evolution_chain_data=mock_tyrogue_chain, generation=1)
        self.assertEqual(res_gen1_hitmonlee["badge_label"], "Premio Dojo")
        self.assertIsNone(res_gen1_hitmonlee.get("evolution_info"))

        # En Gen 2, Tyrogue (#236 <= 251) sí es válido con condición de estadísticas
        res_gen2_hitmonlee = resolve_obtaining_info(106, "hitmonlee", "gold", evolution_chain_data=mock_tyrogue_chain, generation=2)
        self.assertIsNotNone(res_gen2_hitmonlee.get("evolution_info"))
        self.assertEqual(res_gen2_hitmonlee["evolution_info"]["from"], "Tyrogue")
        self.assertEqual(res_gen2_hitmonlee["evolution_info"]["condition"], "Nivel 20 si Ataque > Defensa")
        self.assertEqual(res_gen2_hitmonlee["evolution_info"]["text"], "Evoluciona de Tyrogue (Nivel 20 si Ataque > Defensa)")

        res_gen2_hitmonchan = resolve_obtaining_info(107, "hitmonchan", "silver", evolution_chain_data=mock_tyrogue_chain, generation=2)
        self.assertEqual(res_gen2_hitmonchan["evolution_info"]["condition"], "Nivel 20 si Defensa > Ataque")
        self.assertEqual(res_gen2_hitmonchan["evolution_info"]["text"], "Evoluciona de Tyrogue (Nivel 20 si Defensa > Ataque)")

        res_gen2_hitmontop = resolve_obtaining_info(237, "hitmontop", "silver", evolution_chain_data=mock_tyrogue_chain, generation=2)
        self.assertEqual(res_gen2_hitmontop["evolution_info"]["condition"], "Nivel 20 si Ataque = Defensa")
        self.assertEqual(res_gen2_hitmontop["evolution_info"]["text"], "Evoluciona de Tyrogue (Nivel 20 si Ataque = Defensa)")

        # 5. Exclusivo de versión (Sandshrew #27 en Rojo)
        res_exclusive = resolve_obtaining_info(27, "sandshrew", "red")
        self.assertEqual(res_exclusive["type"], "trade")
        self.assertEqual(res_exclusive["badge_label"], "Intercambio")

        # 6. Snorlax como encuentro estático único bloqueando el camino
        res_snorlax = resolve_obtaining_info(143, "snorlax", "red")
        self.assertTrue(res_snorlax.get("is_unique"))
        self.assertEqual(res_snorlax["locations"][0]["area"], "Bloqueando el camino entre las rutas 12 y 16")
        self.assertEqual(res_snorlax["locations"][0]["method"], "Despertar con Poké Flauta")

        # 7. Intercambios NPC con motes y artículos cuidados
        res_mr_mime_red = resolve_obtaining_info(122, "mr-mime", "red")
        self.assertEqual(res_mr_mime_red["type"], "trade_npc")
        self.assertEqual(
            res_mr_mime_red["summary"],
            "Intercambio en la caseta de la Ruta 2: entrega un Abra a cambio de Mr. Mime (con el mote «Marcel»)"
        )

        res_mr_mime_yellow = resolve_obtaining_info(122, "mr-mime", "yellow")
        self.assertEqual(res_mr_mime_yellow["type"], "trade_npc")
        self.assertEqual(
            res_mr_mime_yellow["summary"],
            "Intercambio en la caseta de la Ruta 2: entrega un Clefairy a cambio de Mr. Mime (con el mote «Miles»)"
        )

        res_farfetchd_red = resolve_obtaining_info(83, "farfetchd", "red")
        self.assertEqual(
            res_farfetchd_red["summary"],
            "Intercambio en Ciudad Carmín: entrega un Spearow a cambio de Farfetch'd (con el mote «Dux»)"
        )

        res_machamp_yellow = resolve_obtaining_info(68, "machamp", "yellow")
        self.assertEqual(
            res_machamp_yellow["summary"],
            "Intercambio en la Vía Subterránea de la Ruta 5: entrega un Cubone a cambio de Machoke (con el mote «Ricky»), que evoluciona inmediatamente a Machamp tras el intercambio"
        )

    def test_location_cleaning_and_biome_encounter_methods(self):
        from tracker.utils import clean_location_name, resolve_encounter_method_label, resolve_obtaining_info

        # 1. Normalización de rutas marítimas a nombres canónicos (Ruta 19, 20, 21)
        self.assertEqual(clean_location_name("kanto-sea-route-19-area"), "Ruta 19")
        self.assertEqual(clean_location_name("kanto-sea-route-20-area"), "Ruta 20")
        self.assertEqual(clean_location_name("kanto-sea-route-21-area"), "Ruta 21")
        self.assertEqual(clean_location_name("kanto-route-1-area"), "Ruta 1")

        # 2. Contextualización del método 'walk' por bioma (Opción A: Hierba alta, Cueva, Interior)
        self.assertEqual(resolve_encounter_method_label("walk", "kanto-route-1-area"), "Hierba alta")
        self.assertEqual(resolve_encounter_method_label("walk", "viridian-forest-area"), "Hierba alta")
        self.assertEqual(resolve_encounter_method_label("walk", "seafoam-islands-b1f"), "Cueva")
        self.assertEqual(resolve_encounter_method_label("walk", "mt-moon-1f"), "Cueva")
        self.assertEqual(resolve_encounter_method_label("walk", "cerulean-cave-1f"), "Cueva")
        self.assertEqual(resolve_encounter_method_label("walk", "pokemon-tower-3f"), "Interior")
        self.assertEqual(resolve_encounter_method_label("walk", "pokemon-mansion-1f"), "Interior")
        # 3. Normalización de áreas de Casino, Laboratorio y Vía Subterránea
        self.assertEqual(clean_location_name("celadon-city-prize-corner"), "Ciudad Azulona (Casino)")
        self.assertEqual(clean_location_name("cinnabar-island-cinnabar-lab"), "Isla Canela (Laboratorio)")
        self.assertEqual(clean_location_name("kanto-underground-path"), "Vía Subterránea")

        # 4. Contextualización de métodos de Casino, Intercambio y Estático
        self.assertEqual(resolve_encounter_method_label("gift", "celadon-city-prize-corner"), "Premio del Casino")
        self.assertEqual(resolve_encounter_method_label("gift", "celadon-city-prize-corner", "red", 147), "Canje de fichas (2.800)")
        self.assertEqual(resolve_encounter_method_label("gift", "celadon-city-prize-corner", "red", 63), "Canje de fichas (180)")
        self.assertEqual(resolve_encounter_method_label("npc-trade", "kanto-route-11-area"), "Intercambio NPC")
        self.assertEqual(resolve_encounter_method_label("static", "kanto-power-plant-area"), "Estático")

        # 5. Obtención de Dratini (Zona Safari + Casino con 2.800 fichas)
        mock_dratini_encounters = [
            {"location_area": {"name": "kanto-safari-zone-area"}, "version_details": [{"version": {"name": "red"}, "encounter_details": [{"method": {"name": "super-rod"}}]}]},
            {"location_area": {"name": "celadon-city-prize-corner"}, "version_details": [{"version": {"name": "red"}, "encounter_details": [{"method": {"name": "gift"}}]}]},
        ]
        res_dratini = resolve_obtaining_info(147, "dratini", "red", encounters_data=mock_dratini_encounters)
        self.assertIn("Zona Safari", res_dratini["summary"])
        self.assertIn("canjeable por 2.800 fichas en el Casino de Ciudad Azulona", res_dratini["summary"])
        areas = [l["area"] for l in res_dratini["locations"]]
        methods = [l["method"] for l in res_dratini["locations"]]
        self.assertIn("Ciudad Azulona (Casino)", areas)
        self.assertIn("Canje de fichas (2.800)", methods)

    def test_comic_modal_rendering_in_template(self):
        self.pokemon.category = "Pokémon Semilla"
        self.pokemon.save()
        self.entry.flavor_text = "Una rara semilla fue plantada en su espalda al nacer."
        self.entry.obtaining_info = {
            "type": "starter",
            "badge_label": "Inicial",
            "badge_color": "emerald",
            "summary": "Pokémon inicial a elegir en el Laboratorio del Profesor Oak",
            "locations": [{"area": "Pueblo Paleta (Laboratorio de Oak)", "method": "Elección inicial"}]
        }
        self.entry.save()

        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)

        # Verificar presencia del contenedor del modal estilo cómic
        self.assertContains(response, 'id="comic-modal"')
        self.assertContains(response, 'comic-panel')
        self.assertContains(response, 'comic-bubble')
        self.assertContains(response, 'openPokemonModal(')

        # Verificar que el HTML principal no esté sobrecargado con scripts JSON embebidos redundantes
        self.assertNotContains(response, f'<script type="application/json" id="entry-data-{self.entry.id}">')

        # Verificar endpoint AJAX de carga bajo demanda para el modal
        modal_url = reverse("tracker:catalog_entry_modal", kwargs={"entry_id": self.entry.id})
        modal_res = self.client.get(modal_url)
        self.assertEqual(modal_res.status_code, 200)
        data = modal_res.json()
        self.assertEqual(data["name"], "Bulbasaur")
        self.assertIn("Semilla", data["category"])
        self.assertIn("Una rara semilla fue plantada", data["flavor_text"])
        self.assertIn("Pueblo Paleta", str(data["obtaining"]))
        self.assertFalse(data["is_caught"])

    def test_catalog_entry_modal_404_on_invalid_id(self):
        """Verifica que el endpoint de detalle de modal responda 404 si la entrada no existe."""
        modal_url = reverse("tracker:catalog_entry_modal", kwargs={"entry_id": 999999})
        res = self.client.get(modal_url)
        self.assertEqual(res.status_code, 404)
        from tracker.utils import resolve_obtaining_info

        # 1. Ekans en Azul: debe figurar como exclusivo de Pokémon Rojo por intercambio
        res_ekans_blue = resolve_obtaining_info(23, "ekans", "blue")
        self.assertEqual(res_ekans_blue["type"], "trade")
        self.assertEqual(res_ekans_blue["badge_label"], "Intercambio")
        self.assertIn("Exclusivo de Pokémon Rojo (obtenible mediante intercambio)", res_ekans_blue["summary"])

        # 2. Sandshrew en Azul: con datos de encuentros debe ser salvaje
        mock_sandshrew_encounters = [
            {
                "location_area": {"name": "kanto-route-4-area"},
                "version_details": [{"version": {"name": "blue"}, "encounter_details": [{"method": {"name": "walk"}}]}]
            }
        ]
        res_sandshrew_blue = resolve_obtaining_info(27, "sandshrew", "blue", encounters_data=mock_sandshrew_encounters)
        self.assertEqual(res_sandshrew_blue["type"], "wild")
        self.assertEqual(res_sandshrew_blue["badge_label"], "Salvaje")
        self.assertIn("Ruta 4", res_sandshrew_blue["summary"])

        # 3. Porygon en Azul: coste de 6.500 fichas
        res_porygon_blue = resolve_obtaining_info(137, "porygon", "blue")
        self.assertEqual(res_porygon_blue["type"], "casino")
        self.assertIn("6.500 fichas", res_porygon_blue["summary"])

        # 4. Nidorino en Azul: salvaje en Zona Safari y canjeable por 1.200 fichas en Casino
        mock_nidorino_encounters = [
            {
                "location_area": {"name": "kanto-safari-zone-area"},
                "version_details": [{"version": {"name": "blue"}, "encounter_details": [{"method": {"name": "walk"}}]}]
            },
            {
                "location_area": {"name": "celadon-city-prize-corner"},
                "version_details": [{"version": {"name": "blue"}, "encounter_details": [{"method": {"name": "gift"}}]}]
            }
        ]
        res_nidorino_blue = resolve_obtaining_info(33, "nidorino", "blue", encounters_data=mock_nidorino_encounters)
        self.assertIn("1.200 fichas", res_nidorino_blue["summary"])
        casino_methods = [l["method"] for l in res_nidorino_blue["locations"] if "Casino" in l["area"]]
        self.assertIn("Canje de fichas (1.200)", casino_methods)

    def test_pokedex_view_pokemon_blue_theming(self):
        game_blue, _ = Game.objects.get_or_create(slug="blue", defaults={"name": "Pokémon Blue", "generation": 1})
        pokedex_blue, _ = Pokedex.objects.get_or_create(game=game_blue, slug="kanto", defaults={"name": "Pokédex de Kanto"})
        PokedexEntry.objects.create(pokedex=pokedex_blue, pokemon=self.pokemon, entry_number=1)

        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "blue"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pokémon Azul")
        self.assertContains(response, "text-blue-500")
        self.assertContains(response, "bg-blue-600")

    def test_independent_catch_tracking_between_red_and_blue(self):
        game_blue, _ = Game.objects.get_or_create(slug="blue", defaults={"name": "Pokémon Blue", "generation": 1})
        pokedex_blue, _ = Pokedex.objects.get_or_create(game=game_blue, slug="kanto", defaults={"name": "Pokédex de Kanto"})
        entry_blue = get_compiled_catalog("blue")[0]

        url_toggle = reverse("tracker:toggle_catch")

        # Capturar en Pokémon Azul
        resp = self.client.post(url_toggle, data={"entry_id": entry_blue.id}, content_type="application/json")
        self.assertEqual(resp.status_code, 200)
        self.assertTrue(resp.json()["is_caught"])

        # Verificar que en Pokémon Rojo sigue como NO capturado
        url_red = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        resp_red = self.client.get(url_red)
        self.assertEqual(resp_red.context["caught_count"], 0)

        # Y en Pokémon Azul figura como capturado
        url_blue = reverse("tracker:pokedex_default", kwargs={"game_slug": "blue"})
        resp_blue = self.client.get(url_blue)
        self.assertEqual(resp_blue.context["caught_count"], 1)




class FrontendInteractivityInvariantsTests(TestCase):
    """
    Pruebas automatizadas de no-regresión para los invariantes de interactividad temprana:
    - Preloads de módulos ES6 en <head>
    - Despachador prioritario temprano antes de la grilla de tarjetas
    - Carga asíncrona de main.js (type='module' async)
    - Exposición de funciones e interfaces prioritarias en window
    """
    def setUp(self):
        self.game = Game.objects.create(name="Pokémon Emerald", slug="emerald", generation=3)
        self.pokedex = Pokedex.objects.create(game=self.game, name="Pokédex Regional de Hoenn", slug="hoenn")

    def test_frontend_interactivity_invariants(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        # 1. Asegurar etiquetas modulepreload en el <head>
        self.assertIn('<link rel="modulepreload"', content)
        self.assertIn('tracker/js/main.js', content)
        self.assertIn('tracker/js/cards.js', content)
        self.assertIn('tracker/js/modal_comic.js', content)

        # 2. Asegurar que el despachador temprano esté presente antes de la grilla de tarjetas
        early_disp_pos = content.find('id="pokedex-early-dispatcher"')
        grid_pos = content.find('id="pokemon-grid"')
        self.assertNotEqual(early_disp_pos, -1, "El script 'pokedex-early-dispatcher' debe existir")
        self.assertNotEqual(grid_pos, -1, "El contenedor 'pokemon-grid' debe existir")
        self.assertLess(early_disp_pos, grid_pos, "El despachador temprano debe situarse ANTES de la grilla de tarjetas")

        # 3. Asegurar que main.js use type='module' con async
        self.assertIn('<script type="module" async', content)
        self.assertIn('tracker/js/main.js', content)

        # 4. Asegurar funciones clave expuestas inmediatamente en el despachador temprano
        self.assertIn("window.openPokemonModal =", content)
        self.assertIn("window.toggleCatch =", content)
        self.assertIn("window.toggleModalGender =", content)
        self.assertIn("window.__pokedexActionQueue =", content)
        self.assertIn("window.__pokedexReady =", content)
        self.assertIn("data-location-tags=", content)
        self.assertIn("pokedex-restoring-filters", content)
        self.assertIn('id="filter-restoring-indicator"', content)
        self.assertIn("sessionStorage.getItem('pokedex_filters_emerald_reg')", content)

    def test_modal_comic_notes_accordion_and_badge_elements(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        # 1. Verificar acordeón de notas y mecánicas
        self.assertIn('id="modal-notes-section"', content)
        self.assertIn('id="modal-notes-accordion-btn"', content)
        self.assertIn('id="modal-notes-content"', content)
        self.assertIn('id="modal-notes-title"', content)

        # 2. Verificar badges apilados en modal cómic
        self.assertIn('id="modal-pokemon-category"', content)
        self.assertIn('id="modal-form-badge"', content)
        self.assertIn('whitespace-nowrap', content)

    def test_modal_comic_obtaining_accordion_elements(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        # 1. Verificar acordeón colapsable de obtención y ubicación
        self.assertIn('id="modal-obtaining-section"', content)
        self.assertIn('id="modal-obtaining-accordion-btn"', content)
        self.assertIn('id="modal-obtaining-badge"', content)
        self.assertIn('id="modal-obtaining-summary-container"', content)
        self.assertIn('id="modal-obtaining-summary"', content)
        self.assertIn('id="modal-obtaining-cta-container"', content)
        self.assertIn('id="modal-obtaining-details"', content)
        self.assertIn('hidden mt-2.5 space-y-1.5', content)
        self.assertIn('window.toggleModalObtainingAccordion', content)

    def test_modal_comic_gender_elements(self):
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        content = response.content.decode("utf-8")

        # Verificar presencia de contenedor y elementos de género en modal cómic
        self.assertIn('id="modal-gender-container"', content)
        self.assertIn('id="modal-gender-btn"', content)
        self.assertIn('id="modal-gender-icon"', content)
        self.assertIn('id="modal-gender-label"', content)
        self.assertIn('id="modal-gender-notice"', content)
        self.assertIn('window.toggleModalGender', content)




class NationalGenerationBarTests(TestCase):
    """
    Pruebas para la barra de navegación por generaciones/regiones en Pokédex Nacional:
    - No se muestra en Gen 1 (sin Pokédex Nacional).
    - No se muestra en Gen 2 (los 251 se presentan completos sin segmentar).
    - En Gen 3 Nacional se muestran exactamente Kanto, Johto y Hoenn (ocultando Sinnoh y posteriores).
    - Kanto es la región activa por defecto (renderiza 151 tarjetas).
    - Filtrado dinámico por región reduce el DOM a la generación activa (Hoenn 135 tarjetas, Johto 100).
    - El Hero Banner preserva el acumulador total (386).
    - La última región visitada se recuerda en sesión.
    """
    def setUp(self):
        # Gen 1: Red
        self.game_r = Game.objects.create(name="Pokémon Red", slug="red", generation=1)
        self.dex_r = Pokedex.objects.create(game=self.game_r, name="Pokédex de Kanto", slug="kanto", is_national=False)

        # Gen 2: Crystal
        self.game_c = Game.objects.create(name="Pokémon Crystal", slug="crystal", generation=2)
        self.dex_c_reg = Pokedex.objects.create(game=self.game_c, name="Pokédex de Johto", slug="johto", is_national=False)
        self.dex_c_nat = Pokedex.objects.create(game=self.game_c, name="Pokédex Nacional", slug="national", is_national=True)

        # Gen 3: Emerald
        self.game_e = Game.objects.create(name="Pokémon Emerald", slug="emerald", generation=3)
        self.dex_e_reg = Pokedex.objects.create(game=self.game_e, name="Pokédex Regional de Hoenn", slug="hoenn", is_national=False)
        self.dex_e_nat = Pokedex.objects.create(game=self.game_e, name="Pokédex Nacional", slug="national", is_national=True)

    def test_generation_bar_not_shown_in_gen1(self):
        resp = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "red", "pokedex_slug": "kanto"}))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "btn-nat-gen-kanto")
        self.assertIsNone(resp.context.get("national_regions_ctx"))

    def test_generation_bar_not_shown_in_gen2(self):
        # Regional Johto
        resp_reg = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "crystal", "pokedex_slug": "johto"}))
        self.assertEqual(resp_reg.status_code, 200)
        self.assertNotContains(resp_reg, "btn-nat-gen-kanto")
        self.assertIsNone(resp_reg.context.get("national_regions_ctx"))

        # Nacional Johto (Modo Antiguo 251)
        resp_nat = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "crystal", "pokedex_slug": "national"}))
        self.assertEqual(resp_nat.status_code, 200)
        self.assertNotContains(resp_nat, "btn-nat-gen-kanto")
        self.assertIsNone(resp_nat.context.get("national_regions_ctx"))

    def test_generation_bar_not_shown_in_gen3_regional(self):
        resp = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "hoenn"}))
        self.assertEqual(resp.status_code, 200)
        self.assertNotContains(resp, "btn-nat-gen-kanto")
        self.assertIsNone(resp.context.get("national_regions_ctx"))

    def test_generation_bar_in_gen3_national_default_kanto(self):
        resp = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}))
        self.assertEqual(resp.status_code, 200)

        # 1. La barra contiene exactamente Kanto, Johto y Hoenn
        self.assertContains(resp, "btn-nat-gen-kanto")
        self.assertContains(resp, "btn-nat-gen-johto")
        self.assertContains(resp, "btn-nat-gen-hoenn")
        # Generaciones posteriores NO existen en este cartucho
        self.assertNotContains(resp, "btn-nat-gen-sinnoh")
        self.assertNotContains(resp, "btn-nat-gen-unova")
        self.assertNotContains(resp, "btn-nat-gen-paldea")

        # 2. Región activa por defecto es Kanto (#1..151)
        ctx = resp.context["national_regions_ctx"]
        self.assertEqual(ctx["active_slug"], "kanto")
        self.assertEqual(len(resp.context["entries"]), 151)
        self.assertEqual(resp.context["entries"][0].pokemon.national_number, 1)
        self.assertEqual(resp.context["entries"][-1].pokemon.national_number, 151)

        # 3. El total global del Hero Banner sigue siendo 386
        self.assertEqual(resp.context["total_pokemon"], 386)

    def test_generation_bar_in_gen3_national_hoenn_filter(self):
        resp = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}) + "?gen=hoenn")
        self.assertEqual(resp.status_code, 200)

        ctx = resp.context["national_regions_ctx"]
        self.assertEqual(ctx["active_slug"], "hoenn")
        # Exactamente 135 especies de Hoenn (252 Treecko a 386 Deoxys)
        self.assertEqual(len(resp.context["entries"]), 135)
        self.assertEqual(resp.context["entries"][0].pokemon.national_number, 252)
        self.assertEqual(resp.context["entries"][-1].pokemon.national_number, 386)
        self.assertEqual(resp.context["total_pokemon"], 386)

    def test_generation_bar_in_gen3_national_johto_filter(self):
        resp = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}) + "?gen=johto")
        self.assertEqual(resp.status_code, 200)

        ctx = resp.context["national_regions_ctx"]
        self.assertEqual(ctx["active_slug"], "johto")
        # Exactamente 100 especies de Johto (152 Chikorita a 251 Celebi)
        self.assertEqual(len(resp.context["entries"]), 100)
        self.assertEqual(resp.context["entries"][0].pokemon.national_number, 152)
        self.assertEqual(resp.context["entries"][-1].pokemon.national_number, 251)
        self.assertEqual(resp.context["total_pokemon"], 386)

    def test_generation_bar_session_persistence(self):
        # 1. Visitar con gen=hoenn
        self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}) + "?gen=hoenn")

        # 2. Visitar sin parámetro: recuerda 'hoenn' desde sesión
        resp = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}))
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.context["national_regions_ctx"]["active_slug"], "hoenn")
        self.assertEqual(len(resp.context["entries"]), 135)

    def test_generation_bar_partial_grid_ajax(self):
        url = reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}) + "?gen=hoenn"
        resp = self.client.get(url, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["X-Active-Slug"], "hoenn")
        self.assertTemplateUsed(resp, "tracker/components/_pokemon_grid_partial.html")
        self.assertNotContains(resp, "<!DOCTYPE html>")
        self.assertNotContains(resp, "<footer")
        self.assertContains(resp, "Treecko")
        self.assertContains(resp, "Deoxys")
        self.assertNotContains(resp, "Bulbasaur")

    def test_generation_bar_partial_grid_query_param(self):
        url = reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}) + "?gen=johto&partial=grid"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["X-Active-Slug"], "johto")
        self.assertTemplateUsed(resp, "tracker/components/_pokemon_grid_partial.html")
        self.assertNotContains(resp, "<!DOCTYPE html>")
        self.assertContains(resp, "Chikorita")
        self.assertContains(resp, "Celebi")
        self.assertNotContains(resp, "Treecko")
        self.assertNotContains(resp, "Bulbasaur")

    def test_generation_bar_all_filter(self):
        url = reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}) + "?gen=all&partial=grid"
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp["X-Active-Slug"], "all")
        self.assertContains(resp, "Bulbasaur")
        self.assertContains(resp, "Chikorita")
        self.assertContains(resp, "Treecko")
        self.assertContains(resp, "Deoxys")

    def test_transfers_modal_lazy_partial_and_server_config_regardless_of_active_region(self):
        # En Esmeralda Pokédex Nacional, solicitamos la pestaña de Hoenn
        base_url = reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"})
        resp = self.client.get(base_url + "?gen=hoenn")
        self.assertEqual(resp.status_code, 200)
        # La grilla activa sólo tiene Hoenn (Treecko), no tiene Bulbasaur en la grilla principal
        # El modal secundario no se incrusta en el HTML inicial, pero el botón y el config sí están presentes
        self.assertNotContains(resp, 'id="transfers-modal"')
        self.assertContains(resp, 'id="btn-transfers"')
        self.assertContains(resp, "transferEntryIds:")
        # El modal de transferir incluye especies de Kanto (ej. Bulbasaur #1) con su script de datos
        transfers_info = resp.context.get("transfers_info")
        self.assertIsNotNone(transfers_info)
        self.assertTrue(transfers_info["has_transfers"])
        first_transfer = transfers_info["transfer_list"][0]
        self.assertIsNotNone(first_transfer["entry_id"])
        # El parcial bajo demanda sí renderiza el modal de transferencias sin duplicar bloques entry-data-*
        partial_resp = self.client.get(base_url + "?partial=modal_transfers")
        self.assertEqual(partial_resp.status_code, 200)
        self.assertContains(partial_resp, 'id="transfers-modal"')
        self.assertContains(partial_resp, f'data-entry-id="{first_transfer["entry_id"]}"')
        self.assertNotContains(partial_resp, f'id="entry-data-{first_transfer["entry_id"]}"')


class GameSelectorHubTests(TestCase):
    def setUp(self):
        from tracker.models import Game
        Game.objects.get_or_create(slug="red", defaults={"name": "Pokémon Rojo", "generation": 1})
        Game.objects.get_or_create(slug="diamond", defaults={"name": "Pokémon Diamante", "generation": 4})

    def test_game_selector_view_rendering_and_structure(self):
        url = reverse("tracker:game_selector")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, "Selección de juego")
        self.assertContains(resp, 'id="pokemon-search-input"')
        self.assertContains(resp, 'data-gen="all"')
        self.assertContains(resp, 'data-gen="1"')
        self.assertContains(resp, 'data-gen="4"')

        # Verificar presencia de tarjetas de juegos activos y no disponibles
        self.assertContains(resp, 'id="card-game-red"')
        self.assertContains(resp, 'id="card-game-diamond"')
        self.assertContains(resp, 'id="card-game-pearl"')
        self.assertContains(resp, 'id="card-game-scarlet"')

        # Verificar presencia de secciones de generación estilo cómic
        self.assertContains(resp, 'class="generation-section"')
        self.assertContains(resp, 'Generación 1')
        self.assertContains(resp, 'Kanto')
        self.assertContains(resp, 'Generación 2')
        self.assertContains(resp, 'Johto')
        self.assertIn("generation_groups", resp.context)
        self.assertEqual(len(resp.context["generation_groups"]), 9)

        # Verificar estilo de tarjeta cómic uniforme, textura y fondo temático suave
        self.assertContains(resp, 'game-title-comic')
        self.assertContains(resp, 'game-card-comic-body')
        self.assertContains(resp, 'background-color: #fff1f2;')
        # Verificar que la tarjeta es estática y no tiene animación de brinco al pasar el cursor
        self.assertNotContains(resp, 'hover:-translate-y-1')

    def test_guest_continue_redirects_to_game_selector(self):
        url = reverse("tracker:guest_continue")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 302)
        self.assertEqual(resp.url, reverse("tracker:game_selector"))

    def test_progress_bars_generation_rules_and_buttons(self):
        url = reverse("tracker:game_selector")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

        # Gen 1 (red) inicialmente sin capturas: botón Empezar y sin barra nacional
        self.assertContains(resp, 'id="card-game-red"')

        # Simular una captura en Pokémon Rojo para la sesión actual
        session = self.client.session
        session.save()
        s_key = session.session_key

        from tracker.models import UserPokemonCatch
        UserPokemonCatch.objects.create(
            session_key=s_key,
            game_slug="red",
            entry_id=1,
            entry_number=1,
            is_caught=True
        )

        resp2 = self.client.get(url)
        self.assertEqual(resp2.status_code, 200)
        # Red ahora tiene capturas -> botón debe decir Continuar
        context_games = {g["slug"]: g for g in resp2.context["games_cards"]}
        self.assertEqual(context_games["red"]["button_label"], "Continuar")
        self.assertTrue(context_games["red"]["has_started"])
        self.assertFalse(context_games["red"]["has_national_dex"])

        # Diamante (Gen 4) tiene Pokédex Nacional
        self.assertTrue(context_games["diamond"]["has_national_dex"])

        # Mascota y números canónicos de Gen 9 corregidos
        self.assertEqual(context_games["scarlet"]["mascot_num"], 1007)
        self.assertEqual(context_games["violet"]["mascot_num"], 1008)

        # Iconos de PC modernos en todas las tarjetas
        self.assertEqual(context_games["red"]["mascot_icon"], "/media/pokemon/icons/gen8/6.png")
        self.assertEqual(context_games["scarlet"]["mascot_icon"], "/media/pokemon/icons/gen8/1007.png")
        self.assertEqual(context_games["violet"]["mascot_icon"], "/media/pokemon/icons/gen8/1008.png")

        # Clases de fondo cómic y banner neutro
        self.assertContains(resp2, "game-hub-page")
        self.assertContains(resp2, "comic-header-neutral")


class GameSelectorClassificationTests(TestCase):
    """Pruebas exhaustivas para la clasificación quirúrgica de métodos de obtención en el selector de juegos."""

    def test_deoxys_classification_and_exclusion_in_ruby_sapphire(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game

        # Deoxys en Rubí y Zafiro debe estar descartado
        ruby_cat = get_compiled_catalog("ruby", is_national=True)
        sapphire_cat = get_compiled_catalog("sapphire", is_national=True)
        res_ruby = _classify_catalog_for_game(ruby_cat, game_slug="ruby")
        res_sapphire = _classify_catalog_for_game(sapphire_cat, game_slug="sapphire")
        self.assertEqual(res_ruby.get(386), (False, None))
        self.assertEqual(res_sapphire.get(386), (False, None))

        # Deoxys en Esmeralda y Rojo Fuego debe ser Único
        emerald_cat = get_compiled_catalog("emerald", is_national=True)
        firered_cat = get_compiled_catalog("firered", is_national=True)
        res_emerald = _classify_catalog_for_game(emerald_cat, game_slug="emerald")
        res_firered = _classify_catalog_for_game(firered_cat, game_slug="firered")
        self.assertEqual(res_emerald.get(386), (True, "Único"))
        self.assertEqual(res_firered.get(386), (True, "Único"))

    def test_jirachi_hardware_external_method_in_rse(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game

        # Jirachi debe ser Método Externo solo en Rubí, Zafiro y Esmeralda
        for g_slug in ["ruby", "sapphire", "emerald"]:
            cat = get_compiled_catalog(g_slug, is_national=True)
            res = _classify_catalog_for_game(cat, game_slug=g_slug)
            self.assertEqual(res.get(385), (True, "Método Externo"))

        # En Rojo Fuego / Verde Hoja no es compatible
        fr_cat = get_compiled_catalog("firered", is_national=True)
        res_fr = _classify_catalog_for_game(fr_cat, game_slug="firered")
        self.assertEqual(res_fr.get(385), (False, None))

    def test_celebi_virtual_console_in_crystal_only(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game

        crystal_cat = get_compiled_catalog("crystal", is_national=True)
        res_crystal = _classify_catalog_for_game(crystal_cat, game_slug="crystal")
        self.assertEqual(res_crystal.get(251), (True, "Único"))

        gold_cat = get_compiled_catalog("gold", is_national=True)
        res_gold = _classify_catalog_for_game(gold_cat, game_slug="gold")
        self.assertEqual(res_gold.get(251), (False, None))

    def test_lugia_and_hooh_islands_and_exclusions(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game

        # Inaccesibles en Rubí y Zafiro
        for g_slug in ["ruby", "sapphire"]:
            cat = get_compiled_catalog(g_slug, is_national=True)
            res = _classify_catalog_for_game(cat, game_slug=g_slug)
            self.assertEqual(res.get(249), (False, None))
            self.assertEqual(res.get(250), (False, None))

        # Únicos en FRLG, Esmeralda y Gen 2
        for g_slug in ["crystal", "gold", "firered", "leafgreen", "emerald"]:
            cat = get_compiled_catalog(g_slug, is_national=True)
            res = _classify_catalog_for_game(cat, game_slug=g_slug)
            self.assertEqual(res.get(249), (True, "Único"))
            self.assertEqual(res.get(250), (True, "Único"))

    def test_specific_badges_casino_starter_gift(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game

        fr_cat = get_compiled_catalog("firered", is_national=True)
        res_fr = _classify_catalog_for_game(fr_cat, game_slug="firered")

        # Porygon en Casino
        self.assertEqual(res_fr.get(137), (True, "Casino"))
        # Charmander Inicial
        self.assertEqual(res_fr.get(4), (True, "Inicial"))
        # Eevee Regalo
        self.assertEqual(res_fr.get(133), (True, "Regalo"))
        # Articuno Único
        self.assertEqual(res_fr.get(144), (True, "Único"))

    def test_game_selector_search_json_payload(self):
        url = reverse("tracker:game_selector")
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)

        search_data = json.loads(resp.context["pokemon_search_json"])
        by_id = {item["id"]: item for item in search_data}

        # Deoxys (#386) no debe tener 'ruby' ni 'sapphire'
        deoxys = by_id.get(386)
        self.assertIsNotNone(deoxys)
        self.assertNotIn("ruby", deoxys["games"])
        self.assertNotIn("sapphire", deoxys["games"])
        if "emerald" in deoxys["games"]:
            self.assertEqual(deoxys["games"]["emerald"]["method_badge"], "Único")
        if "firered" in deoxys["games"]:
            self.assertEqual(deoxys["games"]["firered"]["method_badge"], "Único")

        # Jirachi (#385) debe tener Método Externo en RSE
        jirachi = by_id.get(385)
        self.assertIsNotNone(jirachi)
        for g_slug in ["ruby", "sapphire", "emerald"]:
            if g_slug in jirachi["games"]:
                self.assertEqual(jirachi["games"][g_slug]["method_badge"], "Método Externo")
        self.assertNotIn("firered", jirachi["games"])

        # Celebi (#251) no debe estar en gold ni silver
        celebi = by_id.get(251)
        self.assertIsNotNone(celebi)
        self.assertNotIn("gold", celebi["games"])
        self.assertNotIn("silver", celebi["games"])
        if "crystal" in celebi["games"]:
            self.assertEqual(celebi["games"]["crystal"]["method_badge"], "Único")

        # Porygon (#137) en firered debe ser Casino
        porygon = by_id.get(137)
        self.assertIsNotNone(porygon)
        if "firered" in porygon["games"]:
            self.assertEqual(porygon["games"]["firered"]["method_badge"], "Casino")

    def test_crianza_and_evolucion_classification(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game

        # Cleffa (#173):
        # En Oro y Plata debe ser Crianza (padres Clefairy nativos en Ruta 34 / Mt. Moon)
        # En Cristal debe ser Regalo (Huevo Extraño)
        # En Diamante debe ser Jardín Trofeo
        # En Rubí, Zafiro y Esmeralda debe estar descartado (ausencia general de Clefairy)
        gold_cat = get_compiled_catalog("gold", is_national=True)
        silver_cat = get_compiled_catalog("silver", is_national=True)
        crystal_cat = get_compiled_catalog("crystal", is_national=True)
        diamond_cat = get_compiled_catalog("diamond", is_national=True)
        ruby_cat = get_compiled_catalog("ruby", is_national=True)

        res_gold = _classify_catalog_for_game(gold_cat, game_slug="gold")
        res_silver = _classify_catalog_for_game(silver_cat, game_slug="silver")
        res_crystal = _classify_catalog_for_game(crystal_cat, game_slug="crystal")
        res_diamond = _classify_catalog_for_game(diamond_cat, game_slug="diamond")
        res_ruby = _classify_catalog_for_game(ruby_cat, game_slug="ruby")

        self.assertEqual(res_gold.get(173), (True, "Crianza"))
        self.assertEqual(res_silver.get(173), (True, "Crianza"))
        self.assertEqual(res_crystal.get(173), (True, "Regalo"))
        self.assertEqual(res_diamond.get(173), (True, "Jardín Trofeo"))
        self.assertEqual(res_ruby.get(173), (False, None))

        # Evoluciones deben tener etiqueta 'Evolución' (ej. Charizard #6)
        fr_cat = get_compiled_catalog("firered", is_national=True)
        res_fr = _classify_catalog_for_game(fr_cat, game_slug="firered")
        self.assertEqual(res_fr.get(6), (True, "Evolución"))

    def test_npc_trade_and_gen4_mythicals_classification(self):
        from tracker.catalog_service import get_compiled_catalog
        from tracker.views import _classify_catalog_for_game, _get_base_pokemon_search_index

        # 1. Intercambios NPC
        # Mr. Mime (#122) en Rojo y Rojo Fuego debe ser 'Intercambio NPC' (Ruta 2 Caseta)
        red_cat = get_compiled_catalog("red", is_national=True)
        res_red = _classify_catalog_for_game(red_cat, game_slug="red")
        self.assertEqual(res_red.get(122), (True, "Intercambio NPC"))

        # Lickitung (#108) en Rojo debe ser 'Intercambio NPC' (Ruta 18 Caseta), pero en Amarillo debe ser 'Salvaje' (Zona Safari)
        yellow_cat = get_compiled_catalog("yellow", is_national=True)
        res_yellow = _classify_catalog_for_game(yellow_cat, game_slug="yellow")
        self.assertEqual(res_red.get(108), (True, "Intercambio NPC"))
        self.assertEqual(res_yellow.get(108), (True, "Salvaje"))

        # Machamp (#68) en Amarillo debe ser 'Intercambio NPC' (Ruta 5 Vía Subterránea)
        self.assertEqual(res_yellow.get(68), (True, "Intercambio NPC"))

        # Aerodactyl (#142) en Cristal debe ser 'Intercambio NPC' (Ruta 14)
        crystal_cat = get_compiled_catalog("crystal", is_national=True)
        res_crystal = _classify_catalog_for_game(crystal_cat, game_slug="crystal")
        self.assertEqual(res_crystal.get(142), (True, "Intercambio NPC"))

        # 2. Singulares de Gen 4 (Diamante)
        diamond_cat = get_compiled_catalog("diamond", is_national=True)
        res_diamond = _classify_catalog_for_game(diamond_cat, game_slug="diamond")
        self.assertEqual(res_diamond.get(490), (True, "Método Externo"))  # Manaphy
        self.assertEqual(res_diamond.get(489), (True, "Crianza"))         # Phione
        self.assertEqual(res_diamond.get(493), (True, "Evento"))          # Arceus

        # Verificar presencia en el índice de búsqueda
        idx = _get_base_pokemon_search_index()
        self.assertIn("diamond", idx[490]["games"])
        self.assertEqual(idx[490]["games"]["diamond"]["method_badge"], "Método Externo")
        self.assertIn("diamond", idx[489]["games"])
        self.assertEqual(idx[489]["games"]["diamond"]["method_badge"], "Crianza")
        self.assertIn("diamond", idx[493]["games"])
        self.assertEqual(idx[493]["games"]["diamond"]["method_badge"], "Evento")

    def test_game_config_button_and_modal_elements(self):
        # Asegurar que existan los modelos en la base de datos de pruebas
        game_dia, _ = Game.objects.get_or_create(slug="diamond", defaults={"name": "Pokémon Diamond", "generation": 4})
        Pokedex.objects.get_or_create(game=game_dia, slug="sinnoh", defaults={"name": "Pokédex de Sinnoh"})

        game_red, _ = Game.objects.get_or_create(slug="red", defaults={"name": "Pokémon Red", "generation": 1})
        Pokedex.objects.get_or_create(game=game_red, slug="kanto", defaults={"name": "Pokédex de Kanto"})

        # En Diamante (Gen 4), el botón de configuración de partida (#btn-game-config) debe existir
        url_dia = reverse("tracker:pokedex_default", kwargs={"game_slug": "diamond"})
        resp_dia = self.client.get(url_dia)
        self.assertEqual(resp_dia.status_code, 200)
        content_dia = resp_dia.content.decode("utf-8")

        self.assertIn('id="btn-game-config"', content_dia)
        self.assertIn('id="game-config-modal"', content_dia)
        self.assertIn('id="cfg-trainer-id"', content_dia)
        self.assertIn('id="cfg-secret-id"', content_dia)
        self.assertIn('id="cfg-btn-save"', content_dia)

        # En Rojo (Gen 1), el botón de configuración de partida NO debe mostrarse
        url_red = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        resp_red = self.client.get(url_red)
        self.assertEqual(resp_red.status_code, 200)
        content_red = resp_red.content.decode("utf-8")
        self.assertNotIn('id="btn-game-config"', content_red)

    def test_feebas_game_config_and_map_elements(self):
        # Asegurar modelos para Hoenn (Esmeralda) y Kanto Remake (Rojo Fuego)
        game_eme, _ = Game.objects.get_or_create(slug="emerald", defaults={"name": "Pokémon Emerald", "generation": 3})
        Pokedex.objects.get_or_create(game=game_eme, slug="hoenn", defaults={"name": "Pokédex de Hoenn"})

        game_fr, _ = Game.objects.get_or_create(slug="firered", defaults={"name": "Pokémon FireRed", "generation": 3})
        Pokedex.objects.get_or_create(game=game_fr, slug="kanto", defaults={"name": "Pokédex de Kanto"})

        # En Esmeralda (Gen 3 Hoenn), el botón de configuración y el modal de mapa deben existir
        url_eme = reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"})
        resp_eme = self.client.get(url_eme)
        self.assertEqual(resp_eme.status_code, 200)
        content_eme = resp_eme.content.decode("utf-8")

        self.assertIn('id="btn-game-config"', content_eme)
        self.assertIn('id="game-config-modal"', content_eme)
        self.assertIn('id="cfg-trainer-id"', content_eme)
        self.assertIn('id="cfg-feebas-word1"', content_eme)
        self.assertIn('id="cfg-feebas-word2"', content_eme)
        self.assertIn('id="feebas-phrase-accordion-btn"', content_eme)
        self.assertIn('id="feebas-map-modal"', content_eme)
        self.assertIn('/media/maps/emerald/route-119.png', content_eme)

        # En Rojo Fuego (Gen 3 Kanto), no debe haber configuración de Feebas ni modal de mapa
        url_fr = reverse("tracker:pokedex_default", kwargs={"game_slug": "firered"})
        resp_fr = self.client.get(url_fr)
        self.assertEqual(resp_fr.status_code, 200)
        content_fr = resp_fr.content.decode("utf-8")
        self.assertNotIn('id="btn-game-config"', content_fr)
        self.assertNotIn('id="feebas-map-modal"', content_fr)

    def test_feebas_gen4_game_config_and_map_elements(self):
        # Asegurar modelos para Sinnoh (Diamante)
        game_dia, _ = Game.objects.get_or_create(slug="diamond", defaults={"name": "Pokémon Diamond", "generation": 4})
        Pokedex.objects.get_or_create(game=game_dia, slug="sinnoh", defaults={"name": "Pokédex de Sinnoh"})

        url_dia = reverse("tracker:pokedex_default", kwargs={"game_slug": "diamond"})
        resp_dia = self.client.get(url_dia)
        self.assertEqual(resp_dia.status_code, 200)
        content_dia = resp_dia.content.decode("utf-8")

        self.assertIn('id="btn-game-config"', content_dia)
        self.assertIn('id="game-config-modal"', content_dia)
        self.assertIn('id="cfg-trainer-id"', content_dia)
        self.assertIn('id="cfg-secret-id"', content_dia)
        self.assertIn('id="cfg-feebas-gen4-today"', content_dia)
        self.assertIn('id="cfg-feebas-gen4-yesterday"', content_dia)
        self.assertIn('id="cfg-feebas-gen4-seed"', content_dia)
        self.assertIn('id="feebas-gen4-accordion-btn"', content_dia)
        self.assertIn('id="feebas-map-modal"', content_dia)
        self.assertIn('/media/maps/diamond/mt-coronet-b1f.png', content_dia)

    def test_white_forest_game_config_and_modal_elements(self):
        """Verifica que el configurador y modal de Entrenadores del Bosque Blanco sea exclusivo de Pokémon Blanco."""
        game_white, _ = Game.objects.get_or_create(slug="white", defaults={"name": "Pokémon Blanco", "generation": 5})
        Pokedex.objects.get_or_create(game=game_white, slug="unova", defaults={"name": "Pokédex de Teselia", "is_national": False})
        Pokedex.objects.get_or_create(game=game_white, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        game_black, _ = Game.objects.get_or_create(slug="black", defaults={"name": "Pokémon Negro", "generation": 5})
        Pokedex.objects.get_or_create(game=game_black, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        # En Pokémon Blanco (Nacional), debe renderizarse el botón de configuración, sección Bosque Blanco y modal dedicado
        url_white_nat = reverse("tracker:pokedex_detail", kwargs={"game_slug": "white", "pokedex_slug": "national"})
        resp_white = self.client.get(url_white_nat)
        self.assertEqual(resp_white.status_code, 200)
        html_white = resp_white.content.decode("utf-8")

        self.assertIn('id="btn-game-config"', html_white)
        self.assertIn('id="game-config-modal"', html_white)
        self.assertIn('id="cfg-white-forest-summary"', html_white)
        self.assertIn('id="btn-open-white-forest-config"', html_white)
        self.assertIn('id="white-forest-modal"', html_white)
        self.assertIn('id="wf-residents-grid"', html_white)
        self.assertIn('id="wf-selected-counter"', html_white)
        self.assertIn('data-tag="white_forest"', html_white)
        self.assertIn('data-tag="dark_grass"', html_white)

        # En Pokémon Negro (Nacional), NO debe renderizarse el botón de configuración ni el modal de Bosque Blanco
        url_black_nat = reverse("tracker:pokedex_detail", kwargs={"game_slug": "black", "pokedex_slug": "national"})
        resp_black = self.client.get(url_black_nat)
        self.assertEqual(resp_black.status_code, 200)
        html_black = resp_black.content.decode("utf-8")

        self.assertNotIn('id="btn-game-config"', html_black)
        self.assertNotIn('id="white-forest-modal"', html_black)
        self.assertNotIn('id="cfg-white-forest-summary"', html_black)
        self.assertNotIn('data-tag="white_forest"', html_black)
        self.assertIn('data-tag="dark_grass"', html_black)

    def test_gen2_excludes_game_config_and_hgss_includes_primo_plus_dark_css_invariants(self):
        """Verifica que Oro, Plata y Cristal no muestren #btn-game-config (ni Cástor de HGSS) y que pokedex.css preserve contraste oscuro en Oro."""
        for slug, name in [("gold", "Pokémon Oro"), ("silver", "Pokémon Plata"), ("crystal", "Pokémon Cristal")]:
            game, _ = Game.objects.get_or_create(slug=slug, defaults={"name": name, "generation": 2})
            Pokedex.objects.get_or_create(game=game, slug="johto", defaults={"name": "Pokédex de Johto", "is_national": False})
            resp = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": slug}))
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode("utf-8")
            self.assertNotIn('id="btn-game-config"', html)
            self.assertNotIn('id="cfg-hgss-trainer-id"', html)

        for slug, name in [("heartgold", "Pokémon HeartGold"), ("soulsilver", "Pokémon SoulSilver")]:
            game, _ = Game.objects.get_or_create(slug=slug, defaults={"name": name, "generation": 4})
            Pokedex.objects.get_or_create(game=game, slug="johto", defaults={"name": "Pokédex de Johto", "is_national": False})
            resp = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": slug}))
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode("utf-8")
            self.assertIn('id="btn-game-config"', html)
            self.assertIn('id="cfg-hgss-trainer-id"', html)

        from pathlib import Path
        from django.conf import settings
        css_path = Path(settings.BASE_DIR) / "tracker" / "static" / "tracker" / "css" / "pokedex.css"
        css_content = css_path.read_text(encoding="utf-8")
        self.assertNotIn('[class*="bg-[#c59b27]"]', css_content)
        self.assertIn('.bg-\\[\\#c59b27\\]', css_content)
        self.assertIn(':where(:not(.bg-white):not(.bg-white *):not(#progress-card):not(#progress-card *))', css_content)
        self.assertIn('html.dark #btn-transfers [class*="text-[#9e7514]"]', css_content)
        self.assertIn('html.dark body[data-game="gold"] #progress-card #stat-caught:not(.text-amber-600)', css_content)

    def test_black_toolbar_filters_regional_vs_national_and_gen4_regression(self):
        """Verifica distribución de filtros en Gen 5 (Bebés/Supercaña solo Nacional, sin Hora del Día, con Estaciones y Encuentros Especiales) y no regresión en Gen 4."""
        game_black, _ = Game.objects.get_or_create(slug="black", defaults={"name": "Pokémon Negro", "generation": 5})
        Pokedex.objects.get_or_create(game=game_black, slug="unova", defaults={"name": "Pokédex de Teselia", "is_national": False})
        Pokedex.objects.get_or_create(game=game_black, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        # 1. Pokémon Negro - Regional (Teselia): sin Bebés, sin Supercaña, sin Hora del Día, sin Pesca con Caña; con Estaciones y Encuentros Especiales
        resp_reg = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "black"}))
        self.assertEqual(resp_reg.status_code, 200)
        html_reg = resp_reg.content.decode("utf-8")

        self.assertNotIn('data-tag="baby"', html_reg)
        self.assertNotIn('data-tag="rod_super"', html_reg)
        self.assertNotIn('data-tag="rod_any"', html_reg)
        self.assertNotIn('>Pesca con Caña<', html_reg)
        self.assertNotIn('>Hora del Día<', html_reg)
        self.assertIn('>Estaciones<', html_reg)
        self.assertIn('data-tag="season_spring"', html_reg)
        self.assertIn('data-tag="season_summer"', html_reg)
        self.assertIn('data-tag="season_autumn"', html_reg)
        self.assertIn('data-tag="season_winter"', html_reg)
        self.assertIn('>Encuentros Especiales<', html_reg)
        for spot_tag in ("spot_grass", "spot_dust", "spot_bridge", "spot_surf"):
            self.assertIn(f'data-tag="{spot_tag}"', html_reg)
        self.assertNotIn('data-tag="spot_fishing"', html_reg)
        self.assertIn('data-season-sprites=', html_reg)

        # 2. Pokémon Negro - Nacional: recupera Bebés, Supercaña (en columna central) y Pesca sobre sombras; mantiene Estaciones/Especiales, sin Hora del Día ni Caña Vieja/Buena
        resp_nat = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "black", "pokedex_slug": "national"}) + "?gen=unova")
        self.assertEqual(resp_nat.status_code, 200)
        html_nat = resp_nat.content.decode("utf-8")

        self.assertIn('data-tag="baby"', html_nat)
        self.assertIn('data-tag="rod_super"', html_nat)
        self.assertNotIn('>Pesca con Caña<', html_nat)
        self.assertNotIn('data-tag="rod_old"', html_nat)
        self.assertNotIn('>Hora del Día<', html_nat)
        self.assertIn('>Estaciones<', html_nat)
        self.assertIn('>Encuentros Especiales<', html_nat)
        self.assertIn('data-tag="spot_fishing"', html_nat)
        self.assertIn('data-season-sprites=', html_nat)

        # 3. No regresión Gen 4 (Diamante): conserva Bebés, Pesca con Caña y Hora del Día, sin Estaciones ni Encuentros Especiales
        game_dia, _ = Game.objects.get_or_create(slug="diamond", defaults={"name": "Pokémon Diamond", "generation": 4})
        Pokedex.objects.get_or_create(game=game_dia, slug="sinnoh", defaults={"name": "Pokédex de Sinnoh", "is_national": False})
        resp_dia = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "diamond"}))
        self.assertEqual(resp_dia.status_code, 200)
        html_dia = resp_dia.content.decode("utf-8")

        self.assertIn('data-tag="baby"', html_dia)
        self.assertIn('>Pesca con Caña<', html_dia)
        self.assertIn('>Hora del Día<', html_dia)
        self.assertNotIn('data-tag="season_spring"', html_dia)
        self.assertNotIn('>Encuentros Especiales<', html_dia)

    def test_modal_and_catch_isolation_across_games_emerald_gold_crystal_hg_ss(self):
        """Reproduce Esmeralda -> Oro -> Cristal -> Esmeralda y valida que Seedot no se cruce con Furret ni en modal ni en captura."""
        from tracker.catalog_service import get_compiled_catalog, clear_catalog_memory_cache

        clear_catalog_memory_cache()
        for slug, name, gen, dex_slug, dex_name in [
            ("emerald", "Pokémon Esmeralda", 3, "hoenn", "Pokédex de Hoenn"),
            ("gold", "Pokémon Oro", 2, "johto", "Pokédex de Johto"),
            ("crystal", "Pokémon Cristal", 2, "johto", "Pokédex de Johto"),
        ]:
            g, _ = Game.objects.get_or_create(slug=slug, defaults={"name": name, "generation": gen})
            Pokedex.objects.get_or_create(game=g, slug=dex_slug, defaults={"name": dex_name, "is_national": False})

        # Simular navegación: Esmeralda -> Oro -> Cristal -> Esmeralda
        for slug in ("emerald", "gold", "crystal", "emerald"):
            resp = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": slug}))
            self.assertEqual(resp.status_code, 200)
            if slug == "emerald":
                self.assertIn("isNational: false", resp.content.decode("utf-8"))

        seedot = next(e for e in get_compiled_catalog("emerald", is_national=False) if e.pokemon.national_number == 273)

        # Solicitar el modal de Seedot con el contexto de Esmeralda
        modal_url = reverse("tracker:catalog_entry_modal", kwargs={"entry_id": seedot.id}) + "?game=emerald&national=0"
        modal_resp = self.client.get(modal_url)
        self.assertEqual(modal_resp.status_code, 200)
        modal_data = modal_resp.json()
        self.assertEqual(modal_data["name"], "Seedot")
        self.assertEqual(modal_data["number"], "022")
        self.assertIn("emerald", modal_data["sprite_retro"])

        # Capturar Seedot pasando game_slug e is_national debe persistir en emerald (#273 nacional), no en crystal
        toggle_resp = self.client.post(
            reverse("tracker:toggle_catch"),
            data=json.dumps({
                "entry_id": seedot.id,
                "is_shiny": False,
                "game_slug": "emerald",
                "is_national": False,
            }),
            content_type="application/json",
        )
        self.assertEqual(toggle_resp.status_code, 200)
        self.assertTrue(UserPokemonCatch.objects.filter(game_slug="emerald", entry_id=seedot.id, entry_number=273, is_caught=True).exists())
        self.assertFalse(UserPokemonCatch.objects.filter(game_slug="crystal", is_caught=True).exists())

    def test_black2_toolbar_hidden_grottos_and_unown_toggle(self):
        """Verifica barra de filtros de Negro 2 (Claros Ocultos, Bebés regional, sin btn-game-config) y toggle Unown (28 formas)."""
        game_b2, _ = Game.objects.get_or_create(slug="black-2", defaults={"name": "Pokémon Negro 2", "generation": 5})
        Pokedex.objects.get_or_create(game=game_b2, slug="unova", defaults={"name": "Pokédex de Teselia", "is_national": False})
        Pokedex.objects.get_or_create(game=game_b2, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        resp_reg = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "black-2"}))
        self.assertEqual(resp_reg.status_code, 200)
        html_reg = resp_reg.content.decode("utf-8")
        self.assertIn('data-tag="hidden_grotto"', html_reg)
        self.assertIn('data-tag="baby"', html_reg)
        self.assertNotIn('id="btn-game-config"', html_reg)
        self.assertNotIn('id="white-forest-modal"', html_reg)

        resp_nat = self.client.get(reverse("tracker:pokedex_detail", kwargs={"game_slug": "black-2", "pokedex_slug": "national"}))
        self.assertEqual(resp_nat.status_code, 200)
        unown_entry = resp_nat.context["unown_entry"]
        self.assertIsNotNone(unown_entry)
        self.assertEqual(resp_nat.context["unown_total_forms"], 28)

        resp_toggle = self.client.post(
            reverse("tracker:toggle_unown_catch"),
            data=json.dumps({"entry_id": unown_entry.id, "letter": "question", "is_shiny": False}),
            content_type="application/json",
        )
        self.assertEqual(resp_toggle.status_code, 200)
        payload = resp_toggle.json()
        self.assertTrue(payload["success"])
        self.assertEqual(payload["unown_total_forms"], 28)
        self.assertEqual(payload["unown_normal_count"], 1)

    def test_black2_and_white2_modal_themes(self):
        """Verifica que Negro 2 y Blanco 2 aplican sus paletas en Exclusivos, Transferir y resto de modales."""
        from django.template.loader import render_to_string
        from tracker.exclusives import _get_game_modal_theme

        game_b2, _ = Game.objects.get_or_create(slug="black-2", defaults={"name": "Pokémon Negro 2", "generation": 5})
        Pokedex.objects.get_or_create(game=game_b2, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        nat_url = reverse("tracker:pokedex_detail", kwargs={"game_slug": "black-2", "pokedex_slug": "national"})
        resp_excl = self.client.get(nat_url, {"partial": "modal_exclusives"})
        self.assertEqual(resp_excl.status_code, 200)
        html_excl = resp_excl.content.decode("utf-8")

        # Exclusivos de Blanco 2 visto desde Negro 2: degradado blanco->rojo + texto carmesí oscuro, acordeón propio sin azul por defecto
        self.assertIn('data-own-theme="black2"', html_excl)
        self.assertIn("bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c] text-red-950 border-b-4", html_excl)
        self.assertNotIn("bg-rose-700 text-white", html_excl)
        self.assertNotIn('id="exclusives-own-accordion" class="border-2 border-slate-950 rounded-xl overflow-hidden shadow-[2px_2px_0px_0px_#0f172a] bg-blue-50"', html_excl)

        resp_trans = self.client.get(nat_url, {"partial": "modal_transfers"})
        self.assertEqual(resp_trans.status_code, 200)
        html_trans = resp_trans.content.decode("utf-8")

        # Transferir en Negro 2: usa paleta black2 (#0f172a / sky-600), no indigo
        self.assertNotIn("bg-indigo-600", html_trans)
        self.assertNotIn("bg-indigo-50/90", html_trans)
        self.assertIn('id="transfers-progress-bar" class="bg-sky-600', html_trans)

        # Blanco 2 en modales cómic, piedras, unown, banner y transferir
        game_w2 = Game(slug="white-2", name="Pokémon Blanco 2", generation=5)
        w2_theme = _get_game_modal_theme("white-2")
        self.assertEqual(w2_theme["header_bg"], "bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c] text-red-950")
        self.assertEqual(w2_theme["progress_bar"], "bg-red-600")

        for tpl_name in (
            "tracker/components/_modal_comic.html",
            "tracker/components/_modal_stones.html",
            "tracker/components/_unown_modal.html",
            "tracker/components/_hero_banner.html",
        ):
            rendered = render_to_string(
                tpl_name,
                {"game": game_w2, "pokedex": {"name": "Pokédex de Teselia"}, "unown_total_forms": 28, "is_unova": True},
            )
            self.assertIn("bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c]", rendered, tpl_name)
            self.assertIn("text-red-950", rendered, tpl_name)
            self.assertNotIn("bg-red-600 text-white", rendered, tpl_name)

        excl_w2_html = render_to_string(
            "tracker/components/_modal_exclusives.html",
            {
                "game": game_w2,
                "exclusives_info": {
                    "has_exclusives": True,
                    "counterpart_theme": "black2",
                    "own_theme": "white2",
                    "own_theme_classes": w2_theme,
                    "counterpart_short_name": "Negro 2",
                    "counterpart_name": "Pokémon Negro 2",
                    "counterpart_total": 1,
                    "counterpart_caught": 0,
                    "counterpart_percent": 0,
                    "own_total": 1,
                    "counterpart_list": [
                        {"national_number": 574, "number": "125", "name": "Gothita", "origin_badge": "Solo Negro 2", "primary_type": "psychic", "primary_type_es": "Psíquico"},
                        {"national_number": 577, "number": "128", "name": "Solosis", "origin_badge": "Solo Blanco 2", "primary_type": "psychic", "primary_type_es": "Psíquico"},
                    ],
                    "own_list": [],
                },
            },
        )
        self.assertIn("bg-[#0f172a] text-sky-200", excl_w2_html)
        self.assertIn("bg-slate-900 text-sky-200 border-slate-950", excl_w2_html)
        self.assertIn("bg-red-50 text-red-900 border-red-700", excl_w2_html)
        self.assertNotIn("bg-blue-100 text-blue-900 border-blue-950", excl_w2_html)

    def test_white2_toolbar_hidden_grottos_themes_and_unown_toggle(self):
        """Verifica barra de filtros, modales, tema Blanco 2, /games/ y toggle Unown (28 formas) en white-2."""
        # Selector de juegos incluye Pokémon Blanco 2
        resp_games = self.client.get(reverse("tracker:game_selector"))
        self.assertEqual(resp_games.status_code, 200)
        games_html = resp_games.content.decode("utf-8")
        self.assertIn("Pokémon Blanco 2", games_html)
        self.assertIn("/white-2/", games_html)
        self.assertIn("game-gen-badge-comic", games_html)
        self.assertIn("game-platform-comic", games_html)
        self.assertIn("bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c]", games_html)

        # Pokédex Regional de Blanco 2 (301 entradas: #000 Victini + Teselia)
        resp_reg = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "white-2"}))
        self.assertEqual(resp_reg.status_code, 200)
        self.assertEqual(resp_reg.context["total_pokemon"], 301)
        html_reg = resp_reg.content.decode("utf-8")

        self.assertIn('data-game="white-2"', html_reg)
        self.assertIn("#000", html_reg)
        self.assertIn("Reshiram", html_reg)
        self.assertIn('data-tag="hidden_grotto"', html_reg)
        self.assertIn('data-tag="dream_radar"', html_reg)
        self.assertIn('data-tag="baby"', html_reg)
        self.assertIn("data-location-tags=", html_reg)
        self.assertNotIn('data-tag="white_forest"', html_reg)
        self.assertNotIn('id="btn-game-config"', html_reg)
        self.assertNotIn('id="white-forest-modal"', html_reg)

        # Presencia de modales base, carga diferida de modales secundarios y tematización white2
        self.assertIn('id="comic-modal"', html_reg)
        self.assertIn('id="stone-location-modal"', html_reg)
        self.assertNotIn('id="exclusives-modal"', html_reg)
        self.assertIn('id="btn-exclusives"', html_reg)
        self.assertIn('id="pokedex-mode-switch"', html_reg)
        self.assertIn("Regional", html_reg)
        self.assertIn("Nacional", html_reg)
        self.assertIn("bg-gradient-to-r from-[#f8fafc] via-[#fee2e2] to-[#b91c1c] text-red-950", html_reg)

        resp_reg_excl = self.client.get(
            reverse("tracker:pokedex_default", kwargs={"game_slug": "white-2"}),
            {"partial": "modal_exclusives"},
        )
        self.assertEqual(resp_reg_excl.status_code, 200)
        self.assertIn('id="exclusives-modal"', resp_reg_excl.content.decode("utf-8"))

        # Pokédex Nacional de Blanco 2 (649 entradas, incluye Manadas y modales diferidos de Transferencias / Unown)
        w2_nat_url = reverse("tracker:pokedex_detail", kwargs={"game_slug": "white-2", "pokedex_slug": "national"})
        resp_nat = self.client.get(w2_nat_url)
        self.assertEqual(resp_nat.status_code, 200)
        self.assertEqual(resp_nat.context["total_pokemon"], 649)
        html_nat = resp_nat.content.decode("utf-8")
        self.assertIn('data-tag="swarm"', html_nat)
        self.assertNotIn('id="transfers-modal"', html_nat)
        self.assertNotIn('id="unown-modal"', html_nat)
        self.assertIn('id="btn-transfers"', html_nat)
        self.assertIn("hasUnownModal: true", html_nat)

        resp_nat_trans = self.client.get(w2_nat_url, {"partial": "modal_transfers"})
        self.assertEqual(resp_nat_trans.status_code, 200)
        self.assertIn('id="transfers-modal"', resp_nat_trans.content.decode("utf-8"))

        resp_nat_unown = self.client.get(w2_nat_url, {"partial": "modal_unown"})
        self.assertEqual(resp_nat_unown.status_code, 200)
        self.assertIn('id="unown-modal"', resp_nat_unown.content.decode("utf-8"))

        # Toggle de 28 formas de Unown (#201 -> ID 11701 en white-2 nacional)
        unown_url = reverse("tracker:toggle_unown_catch")
        for letter in [chr(c) for c in range(ord("a"), ord("z") + 1)] + ["exclamation", "question"]:
            r_unown = self.client.post(
                unown_url,
                data=json.dumps({
                    "entry_id": 11701,
                    "letter": letter,
                    "is_shiny": False,
                    "game_slug": "white-2",
                    "is_national": True,
                }),
                content_type="application/json",
            )
            self.assertEqual(r_unown.status_code, 200)

        catch_rec = UserPokemonCatch.objects.filter(game_slug="white-2", entry_number=201).first()
        self.assertIsNotNone(catch_rec)
        self.assertTrue(catch_rec.is_caught)
        self.assertEqual(len(catch_rec.unown_forms_caught.get("normal", [])), 28)

    def test_spa_pokedex_mode_partial_switch_contract(self):
        """Verifica el endpoint SPA ?partial=pokedex_mode y los contenedores del switcher Regional <-> Nacional."""
        resp_full = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "white-2"}))
        self.assertEqual(resp_full.status_code, 200)
        full_html = resp_full.content.decode("utf-8")
        self.assertIn('id="pokedex-hero-shell"', full_html)
        self.assertIn('id="pokedex-mode-modals"', full_html)
        self.assertIn('id="pokedex-loading-label"', full_html)
        self.assertIn("pokedex-switching-mode", full_html)
        self.assertIn("window.switchPokedexMode =", full_html)
        self.assertIn("tracker/js/pokedex_mode.js", full_html)

        # Parcial Nacional (?partial=pokedex_mode)
        url_nat = reverse("tracker:pokedex_detail", kwargs={"game_slug": "white-2", "pokedex_slug": "national"})
        r_nat = self.client.get(url_nat, {"partial": "pokedex_mode"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r_nat.status_code, 200)
        data_nat = json.loads(r_nat.content)
        self.assertEqual(data_nat["gameSlug"], "white-2")
        self.assertEqual(data_nat["pokedexSlug"], "national")
        self.assertTrue(data_nat["isNational"])
        self.assertIn('id="btn-transfers"', data_nat["heroHtml"])
        self.assertIn('id="national-generation-bar"', data_nat["heroHtml"])
        self.assertIn('data-tag="swarm"', data_nat["heroHtml"])
        self.assertNotIn('id="transfers-modal"', data_nat["modalsHtml"])
        self.assertNotIn('id="unown-modal"', data_nat["modalsHtml"])
        self.assertNotIn('id="exclusives-modal"', data_nat["modalsHtml"])
        self.assertTrue(data_nat["hasUnownModal"])
        self.assertIsInstance(data_nat["transferEntryIds"], list)
        self.assertIsInstance(data_nat["exclusiveCounterpartEntryIds"], list)
        self.assertIn("pokemon-card", data_nat["gridHtml"])

        # Parcial Regional (?partial=pokedex_mode)
        url_reg = reverse("tracker:pokedex_detail", kwargs={"game_slug": "white-2", "pokedex_slug": "unova"})
        r_reg = self.client.get(url_reg, {"partial": "pokedex_mode"}, HTTP_X_REQUESTED_WITH="XMLHttpRequest")
        self.assertEqual(r_reg.status_code, 200)
        data_reg = json.loads(r_reg.content)
        self.assertEqual(data_reg["gameSlug"], "white-2")
        self.assertEqual(data_reg["pokedexSlug"], "unova")
        self.assertFalse(data_reg["isNational"])
        self.assertFalse(data_reg["hasUnownModal"])
        self.assertEqual(data_reg["transferEntryIds"], [])
        self.assertNotIn('id="national-generation-bar"', data_reg["heroHtml"])
        self.assertNotIn('id="btn-transfers"', data_reg["heroHtml"])
        self.assertNotIn('id="exclusives-modal"', data_reg["modalsHtml"])
        self.assertNotIn('id="transfers-modal"', data_reg["modalsHtml"])
        self.assertNotIn('id="unown-modal"', data_reg["modalsHtml"])
        self.assertIn("#000", data_reg["gridHtml"])

    def test_catalog_stones_api_lazy_endpoint_and_not_in_initial_html(self):
        """Verifica que el catálogo de piedras no se incruste en el HTML inicial y sí se sirva filtrado por juego."""
        resp_html = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "white-2"}))
        self.assertEqual(resp_html.status_code, 200)
        html = resp_html.content.decode("utf-8")
        self.assertNotIn("evolutionStonesCatalog:", html)
        self.assertIn('stonesApiUrl: "/api/catalog/white-2/stones/"', html)

        resp_api = self.client.get(reverse("tracker:catalog_stones_api", kwargs={"game_slug": "white-2"}))
        self.assertEqual(resp_api.status_code, 200)
        self.assertIn("max-age=86400", resp_api.headers.get("Cache-Control", ""))
        payload = json.loads(resp_api.content)
        self.assertIn("water-stone", payload)
        self.assertEqual(list(payload["water-stone"]["games"].keys()), ["white-2"])

    def test_black2_regional_national_catch_sync_and_no_entry_number_collision(self):
        """
        Verifica que capturar en Nacional (ej. Solosis) se refleje en Regional (grilla y exclusivos),
        que Pokémon solo-Nacionales (Bulbasaur) devuelvan national_number y no inflen el progreso Regional,
        y que Snivy Regional (#001) y Bulbasaur Nacional (#001) no colisionen en BD.
        """
        game_b2, _ = Game.objects.get_or_create(slug="black-2", defaults={"name": "Pokémon Negro 2", "generation": 5})
        Pokedex.objects.get_or_create(game=game_b2, slug="unova", defaults={"name": "Pokédex de Teselia", "is_national": False})
        Pokedex.objects.get_or_create(game=game_b2, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        reg_cat = get_compiled_catalog("black-2", is_national=False)
        nat_cat = get_compiled_catalog("black-2", is_national=True)
        solosis_reg = next(e for e in reg_cat if e.pokemon.national_number == 577)
        solosis_nat = next(e for e in nat_cat if e.pokemon.national_number == 577)
        bulbasaur_nat = next(e for e in nat_cat if e.pokemon.national_number == 1)
        snivy_reg = next(e for e in reg_cat if e.pokemon.national_number == 495)

        toggle_url = reverse("tracker:toggle_catch")

        # 1. Capturar Solosis en Nacional
        r_sol = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": solosis_nat.id,
                "is_shiny": False,
                "game_slug": "black-2",
                "is_national": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_sol.status_code, 200)
        d_sol = r_sol.json()
        self.assertTrue(d_sol["is_caught"])
        self.assertEqual(d_sol["national_number"], 577)
        self.assertEqual(d_sol["caught_count"], 1)
        self.assertEqual(d_sol["total_count"], 649)

        # Al abrir Regional, Solosis (ID regional) aparece capturado en grilla y en exclusivos regionales (1/14) con aviso de post-juego
        resp_reg = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "black-2"}))
        self.assertEqual(resp_reg.status_code, 200)
        self.assertEqual(resp_reg.context["caught_count"], 1)
        self.assertIn(solosis_reg.id, resp_reg.context["caught_entry_ids"])
        self.assertEqual(resp_reg.context["exclusives_info"]["counterpart_caught"], 1)
        self.assertEqual(resp_reg.context["exclusives_info"]["counterpart_total"], 14)
        self.assertTrue(resp_reg.context["exclusives_info"]["is_regional_filtered"])

        resp_reg_excl = self.client.get(
            reverse("tracker:pokedex_default", kwargs={"game_slug": "black-2"}),
            {"partial": "modal_exclusives"},
        )
        self.assertEqual(resp_reg_excl.status_code, 200)
        self.assertContains(resp_reg_excl, 'id="excl-card-577"')
        self.assertContains(resp_reg_excl, '✓ Atrapado')
        self.assertContains(resp_reg_excl, 'id="exclusives-regional-filter-note"')
        self.assertNotContains(resp_reg_excl, 'id="excl-card-378"')  # Regice solo-Nacional no aparece en Regional

        # En Nacional sí aparecen los 26 exclusivos completos (incluyendo Regice #378) y sin el aviso regional
        resp_nat_excl = self.client.get(
            reverse("tracker:pokedex_detail", kwargs={"game_slug": "black-2", "pokedex_slug": "national"}),
            {"partial": "modal_exclusives"},
        )
        self.assertEqual(resp_nat_excl.status_code, 200)
        self.assertContains(resp_nat_excl, 'id="excl-card-378"')
        self.assertNotContains(resp_nat_excl, 'id="exclusives-regional-filter-note"')

        # 2. Capturar Bulbasaur en Nacional (devuelve national_number=1 y total=649, no infla Regional)
        r_bulb = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": bulbasaur_nat.id,
                "is_shiny": False,
                "game_slug": "black-2",
                "is_national": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_bulb.status_code, 200)
        d_bulb = r_bulb.json()
        self.assertEqual(d_bulb["national_number"], 1)
        self.assertEqual(d_bulb["caught_count"], 2)
        self.assertEqual(d_bulb["total_count"], 649)

        resp_reg_after_bulb = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "black-2"}))
        self.assertEqual(resp_reg_after_bulb.context["caught_count"], 1)

        # 3. Capturar Snivy en Regional (#001 Teselia) no pisa ni colisiona con Bulbasaur (#001 Nacional)
        r_snivy = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": snivy_reg.id,
                "is_shiny": False,
                "game_slug": "black-2",
                "is_national": False,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_snivy.status_code, 200)
        d_snivy = r_snivy.json()
        self.assertEqual(d_snivy["national_number"], 495)
        self.assertEqual(d_snivy["caught_count"], 2)
        self.assertEqual(d_snivy["total_count"], 301)

        resp_nat_final = self.client.get(
            reverse("tracker:pokedex_detail", kwargs={"game_slug": "black-2", "pokedex_slug": "national"})
        )
        self.assertEqual(resp_nat_final.context["caught_count"], 3)

    def test_legacy_regional_catch_migrates_cleanly_on_national_toggle(self):
        """Verifica que filas legadas con entry_number regional migren sin colisiones al conmutar en Nacional."""
        Game.objects.get_or_create(slug="black-2", defaults={"name": "Pokémon Negro 2", "generation": 5})
        reg_cat = get_compiled_catalog("black-2", is_national=False)
        nat_cat = get_compiled_catalog("black-2", is_national=True)
        solosis_reg = next(e for e in reg_cat if e.pokemon.national_number == 577)
        solosis_nat = next(e for e in nat_cat if e.pokemon.national_number == 577)
        snivy_reg = next(e for e in reg_cat if e.pokemon.national_number == 495)
        bulbasaur_nat = next(e for e in nat_cat if e.pokemon.national_number == 1)

        # Inicializar sesión antes de insertar filas legadas de sesión
        self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "black-2"}))
        session_key = self.client.session.session_key

        UserPokemonCatch.objects.create(
            session_key=session_key,
            game_slug="black-2",
            entry_id=solosis_reg.id,
            entry_number=solosis_reg.entry_number,  # 139 legado
            is_caught=True,
        )
        UserPokemonCatch.objects.create(
            session_key=session_key,
            game_slug="black-2",
            entry_id=snivy_reg.id,
            entry_number=snivy_reg.entry_number,  # 1 legado (colisionaría con Bulbasaur #1)
            is_caught=True,
        )

        toggle_url = reverse("tracker:toggle_catch")

        # Liberar Solosis desde Nacional debe encontrar la fila legada #139 y dejar is_caught=False
        r_sol = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": solosis_nat.id,
                "is_shiny": False,
                "game_slug": "black-2",
                "is_national": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_sol.status_code, 200)
        self.assertFalse(r_sol.json()["is_caught"])

        # Capturar Bulbasaur (#1 Nacional) reubica a Snivy (#495) sin error de unicidad ni pérdida de captura
        r_bulb = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": bulbasaur_nat.id,
                "is_shiny": False,
                "game_slug": "black-2",
                "is_national": True,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_bulb.status_code, 200)
        self.assertTrue(r_bulb.json()["is_caught"])
        self.assertTrue(
            UserPokemonCatch.objects.filter(session_key=session_key, game_slug="black-2", entry_number=495, is_caught=True).exists()
        )
        self.assertTrue(
            UserPokemonCatch.objects.filter(session_key=session_key, game_slug="black-2", entry_number=1, is_caught=True).exists()
        )

    def test_header_game_selector_grouped_by_generation_and_logical_order(self):
        """Verifica orden cronológico lógico y agrupación por generación (sin consolas ni remakes) en el header."""
        from django.core.cache import cache
        from tracker.views import _get_cached_all_games

        sample_games = [
            ("Pokémon Yellow", "yellow", 1),
            ("Pokémon Blue", "blue", 1),
            ("Pokémon Red", "red", 1),
            ("Pokémon Crystal", "crystal", 2),
            ("Pokémon Silver", "silver", 2),
            ("Pokémon Gold", "gold", 2),
            ("Pokémon LeafGreen", "leafgreen", 3),
            ("Pokémon FireRed", "firered", 3),
            ("Pokémon Emerald", "emerald", 3),
            ("Pokémon Sapphire", "sapphire", 3),
            ("Pokémon Ruby", "ruby", 3),
            ("Pokémon SoulSilver", "soulsilver", 4),
            ("Pokémon HeartGold", "heartgold", 4),
            ("Pokémon Platinum", "platinum", 4),
            ("Pokémon Pearl", "pearl", 4),
            ("Pokémon Diamond", "diamond", 4),
            ("Pokémon Black 2", "black-2", 5),
            ("Pokémon White", "white", 5),
            ("Pokémon Black", "black", 5),
        ]
        for g_name, g_slug, g_gen in sample_games:
            Game.objects.get_or_create(slug=g_slug, defaults={"name": g_name, "generation": g_gen})

        cache.delete("all_games_catalog")
        ordered_slugs = [g.slug for g in _get_cached_all_games()]
        expected_order = [
            "red", "blue", "yellow",
            "gold", "silver", "crystal",
            "ruby", "sapphire", "emerald", "firered", "leafgreen",
            "diamond", "pearl", "platinum", "heartgold", "soulsilver",
            "black", "white", "black-2", "white-2",
            "x",
        ]
        self.assertEqual(ordered_slugs, expected_order)

        resp = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "white-2"}))
        self.assertEqual(resp.status_code, 200)
        html = resp.content.decode("utf-8")

        self.assertIn('id="game-select-widget"', html)
        self.assertIn('id="game-select-btn"', html)
        self.assertIn('id="game-select-dropdown"', html)
        self.assertIn("window.toggleGameSelectDropdown =", html)
        self.assertIn("window.toggleGameSelectGen =", html)

        # Extraer el bloque del dropdown para validar etiquetas, acordeón inicial y orden exacto
        start_idx = html.find('id="game-select-dropdown"')
        end_idx = html.find('id="pokedex-mode-switch"', start_idx)
        dropdown_html = html[start_idx:end_idx]

        for gen in range(1, 6):
            self.assertIn(f"Generación {gen}", dropdown_html)
            self.assertIn(f'data-game-gen-btn="{gen}"', dropdown_html)
            self.assertIn(f'id="game-select-gen-panel-{gen}"', dropdown_html)
        # Solo la generación activa (Gen 5 para white-2) inicia desplegada
        self.assertIn('data-game-gen-btn="5"\n                                aria-expanded="true"', dropdown_html)
        self.assertIn('data-game-gen-btn="1"\n                                aria-expanded="false"', dropdown_html)
        for forbidden in ("Remake", "Game Boy", "Nintendo DS", "Secuelas"):
            self.assertNotIn(forbidden, dropdown_html)

        positions = [dropdown_html.find(f'data-game-option="{s}"') for s in expected_order]
        self.assertTrue(all(p != -1 for p in positions))
        self.assertEqual(positions, sorted(positions))


class FooterAndLegalPagesTests(TestCase):
    """Pruebas del footer unificado y las páginas legales/de transparencia (/legal/...)."""

    def setUp(self):
        self.game, _ = Game.objects.get_or_create(
            slug="red",
            defaults={"name": "Pokémon Rojo", "generation": 1},
        )
        Pokedex.objects.get_or_create(
            game=self.game,
            slug="kanto",
            defaults={
                "name": "Pokédex de Kanto",
                "is_national": False,
                "pokeapi_name": "kanto",
            },
        )
        self.user = User.objects.create_user(
            username="legal_trainer",
            email="legal@example.com",
            password="StrongPassword123!",
        )

    def _assert_unified_footer(self, resp):
        html = resp.content.decode("utf-8")
        self.assertIn("<footer", html)
        self.assertIn('aria-label="Información legal"', html)
        for url_name in (
            "tracker:legal_terms",
            "tracker:legal_privacy",
            "tracker:legal_cookies",
            "tracker:legal_credits",
        ):
            self.assertIn(f'href="{reverse(url_name)}"', html)
        self.assertIn("Nintendo, Creatures Inc., GAME FREAK inc.", html)
        self.assertNotIn('href="#"', html[html.find("<footer"):])

    def test_legal_routes_render_without_game_slug_collision(self):
        routes = [
            ("tracker:legal_index", "Términos y Condiciones"),
            ("tracker:legal_terms", "Términos y Condiciones"),
            ("tracker:legal_privacy", "Política de Privacidad"),
            ("tracker:legal_cookies", "Política de Cookies y Almacenamiento"),
            ("tracker:legal_credits", "Créditos y Atribuciones"),
        ]
        for url_name, expected_heading in routes:
            with self.subTest(url_name=url_name):
                resp = self.client.get(reverse(url_name))
                self.assertEqual(resp.status_code, 200)
                self.assertTemplateUsed(resp, "tracker/legal_page.html")
                self.assertContains(resp, expected_heading)
                self.assertContains(resp, "Borrador base v0.1")
                self._assert_unified_footer(resp)

    def test_legal_contact_email_renders_only_when_configured(self):
        resp_empty = self.client.get(reverse("tracker:legal_privacy"))
        self.assertContains(resp_empty, "Pendiente de completar antes de producción")
        self.assertNotContains(resp_empty, "mailto:")

        with self.settings(SITE_CONTACT_EMAIL="privacidad@pokedexglobal.example"):
            resp_set = self.client.get(reverse("tracker:legal_privacy"))
            self.assertContains(resp_set, 'mailto:privacidad@pokedexglobal.example')

    def test_unified_footer_present_across_all_main_views(self):
        # Portal de acceso (incluye enlace de aceptación en el registro)
        resp_auth = self.client.get(reverse("tracker:home"))
        self.assertEqual(resp_auth.status_code, 200)
        self._assert_unified_footer(resp_auth)
        self.assertContains(resp_auth, "Al crear una cuenta aceptas los")

        # Game Hub
        resp_hub = self.client.get(reverse("tracker:game_selector"))
        self.assertEqual(resp_hub.status_code, 200)
        self._assert_unified_footer(resp_hub)

        # Pokédex Detail
        resp_dex = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        self.assertEqual(resp_dex.status_code, 200)
        self._assert_unified_footer(resp_dex)

        # Perfil autenticado
        self.client.force_login(self.user)
        resp_profile = self.client.get(reverse("tracker:profile"))
        self.assertEqual(resp_profile.status_code, 200)
        self._assert_unified_footer(resp_profile)
        self.assertContains(resp_profile, "Mi Perfil y Seguridad")

    def test_game_properties_post_dexit_rods_regions_and_template_themes(self):
        """Verifica region_name, has_national_dex, cañas por mecánica, legends-za y tematización de SoulSilver/FRLG."""
        from tracker.catalog_service import get_game_generation
        from tracker.models import GAME_NAMES_ES
        from tracker.unown_data import get_game_unown_chambers, get_unown_catalog

        self.assertIn("legends-za", GAME_NAMES_ES)
        self.assertEqual(get_game_generation("legends-za"), 9)

        # Propiedades de región, Nacional y cañas en distintas generaciones (incluyendo Gen 6, BDSP y Post-Dexit)
        samples = [
            ("red", 1, "Kanto", False, True, False),
            ("black", 5, "Teselia", True, False, True),
            ("x", 6, "Kalos", True, True, False),
            ("omega-ruby", 6, "Hoenn", True, True, False),
            ("sun", 7, "Alola", True, False, False),
            ("lets-go-pikachu", 7, "Kanto", False, False, False),
            ("sword", 8, "Galar", False, False, False),
            ("brilliant-diamond", 8, "Sinnoh", True, True, False),
            ("legends-arceus", 8, "Hisui", False, False, False),
            ("scarlet", 9, "Paldea", False, False, False),
            ("legends-za", 9, "Kalos", False, False, False),
        ]
        for slug, gen, exp_region, exp_nat, exp_classic_rods, exp_single_super in samples:
            g = Game(slug=slug, name=slug, generation=gen)
            self.assertEqual(g.region_name, exp_region, slug)
            self.assertEqual(g.has_national_dex, exp_nat, slug)
            self.assertEqual(g.has_classic_rods, exp_classic_rods, slug)
            self.assertEqual(g.has_single_super_rod, exp_single_super, slug)

        # Game Hub: Post-Dexit y LGPE no deben marcar has_national_dex=True; BDSP sí
        resp_hub = self.client.get(reverse("tracker:game_selector"))
        self.assertEqual(resp_hub.status_code, 200)
        cards_by_slug = {c["slug"]: c for c in resp_hub.context["games_cards"]}
        self.assertFalse(cards_by_slug["lets-go-pikachu"]["has_national_dex"])
        self.assertFalse(cards_by_slug["sword"]["has_national_dex"])
        self.assertTrue(cards_by_slug["brilliant-diamond"]["has_national_dex"])
        self.assertFalse(cards_by_slug["legends-arceus"]["has_national_dex"])
        self.assertFalse(cards_by_slug["scarlet"]["has_national_dex"])
        self.assertFalse(cards_by_slug["legends-za"]["has_national_dex"])

        # Unown en Gen 6+ no cae al fallback de Johto Gen 2
        self.assertEqual(get_game_unown_chambers("x"), {})
        unown_x = get_unown_catalog("x")
        self.assertEqual(len(unown_x), 28)
        self.assertEqual(unown_x[0]["chamber_key"], "")

        # SoulSilver, FireRed y LeafGreen aplican su paleta propia (no fallback rojo) en hero y modales base
        for slug, expected_bg in [
            ("soulsilver", "bg-[#475569]"),
            ("firered", "bg-[#ea580c]"),
            ("leafgreen", "bg-[#16a34a]"),
        ]:
            Game.objects.get_or_create(slug=slug, defaults={"name": GAME_NAMES_ES[slug], "generation": get_game_generation(slug)})
            game_obj = Game.objects.get(slug=slug)
            if not game_obj.pokedexes.exists():
                Pokedex.objects.create(game=game_obj, slug="regional", name="Pokédex Regional", is_national=False)
            resp = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": slug}))
            self.assertEqual(resp.status_code, 200)
            html = resp.content.decode("utf-8")
            self.assertIn(expected_bg, html, f"{slug} debe renderizar {expected_bg}")


class ModernHomeVerticalCenteringTests(TestCase):
    """Verifica el centrado vertical al 100% de los renders de Pokémon HOME en Modo Moderno."""

    def test_home_vertical_offsets_lookup_and_normalization(self):
        from tracker.utils import get_home_vertical_offsets, get_home_vertical_offset_for_url

        offsets = get_home_vertical_offsets()
        self.assertGreater(len(offsets), 500)
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/264.png"), "-31.3%")
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/shiny/264.png"), "-31.3%")
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/263.png"), "-23.6%")
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/658.png"), "-23.5%")
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/female/668.png"), "-7.5%")
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/back/255.png"), "-10.5%")
        # Especies ya centradas y sprites retro/3DS no reciben offset
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/home/663.png"), "")
        self.assertEqual(get_home_vertical_offset_for_url("/media/pokemon/sprites/x/264.png"), "")
        self.assertEqual(get_home_vertical_offset_for_url(""), "")

    def test_pokedex_detail_cards_modals_and_api_expose_home_vertical_offsets(self):
        from pathlib import Path
        from django.conf import settings
        from tracker.catalog_service import get_compiled_catalog

        game_x, _ = Game.objects.get_or_create(slug="x", defaults={"name": "Pokémon X", "generation": 6})
        Pokedex.objects.get_or_create(game=game_x, slug="regional", defaults={"name": "Pokédex de Kalos", "is_national": False})
        Pokedex.objects.get_or_create(game=game_x, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True})

        # 1. Cookie retro vs modern en <body data-sprite-style="..."> y tarjeta de Linoone (#264)
        url_x = reverse("tracker:pokedex_default", kwargs={"game_slug": "x"})
        resp_retro = self.client.get(url_x)
        self.assertEqual(resp_retro.status_code, 200)
        self.assertContains(resp_retro, 'data-sprite-style="retro"')

        self.client.cookies["pokedex_sprite_style"] = "modern"
        resp_modern = self.client.get(url_x)
        self.assertEqual(resp_modern.status_code, 200)
        html_modern = resp_modern.content.decode("utf-8")
        self.assertIn('data-sprite-style="modern"', html_modern)
        self.assertIn('data-home-y="-31.3%" style="--pg-home-y: -31.3%;"', html_modern)

        # 2. API de modal incluye home_y para base, hembra (Pyroar #668) y formas (Deerling #585)
        cat_x = get_compiled_catalog("x", is_national=False)
        linoone_entry = next(e for e in cat_x if e.pokemon.national_number == 264)
        pyroar_entry = next(e for e in cat_x if e.pokemon.national_number == 668)
        talonflame_entry = next(e for e in cat_x if e.pokemon.national_number == 663)

        r_linoone = self.client.get(f"/api/catalog/entry/{linoone_entry.id}/modal/?game=x&national=0")
        self.assertEqual(r_linoone.status_code, 200)
        self.assertEqual(r_linoone.json()["home_y"], "-31.3%")

        r_talonflame = self.client.get(f"/api/catalog/entry/{talonflame_entry.id}/modal/?game=x&national=0")
        self.assertEqual(r_talonflame.status_code, 200)
        self.assertEqual(r_talonflame.json()["home_y"], "")

        r_pyroar = self.client.get(f"/api/catalog/entry/{pyroar_entry.id}/modal/?game=x&national=0")
        self.assertEqual(r_pyroar.status_code, 200)
        pyroar_payload = r_pyroar.json()
        self.assertEqual(pyroar_payload["home_y"], "-5%")
        self.assertEqual(pyroar_payload["gender_info"]["female_sprites"]["home_y"], "-7.5%")

        # 3. Modales parciales (Exclusivos y Transferencias) incluyen home-centered-img y --pg-home-y
        resp_excl = self.client.get(f"{url_x}?partial=modal_exclusives")
        self.assertEqual(resp_excl.status_code, 200)
        excl_html = resp_excl.content.decode("utf-8")
        self.assertIn("home-centered-img", excl_html)
        self.assertIn("--pg-home-y:", excl_html)

        url_x_nat = reverse("tracker:pokedex_detail", kwargs={"game_slug": "x", "pokedex_slug": "national"})
        resp_trans = self.client.get(f"{url_x_nat}?partial=modal_transfers")
        self.assertEqual(resp_trans.status_code, 200)
        trans_html = resp_trans.content.decode("utf-8")
        self.assertIn("home-centered-img", trans_html)
        self.assertIn("--pg-home-y:", trans_html)

        # 4. CSS aplica translate solo en Modo Moderno para preservar transform (hover:scale-110)
        css_path = Path(settings.BASE_DIR) / "tracker" / "static" / "tracker" / "css" / "pokedex.css"
        css_text = css_path.read_text(encoding="utf-8")
        self.assertIn('body[data-sprite-style="modern"] .pokemon-img[data-home-y]', css_text)
        self.assertIn('body[data-sprite-style="modern"] .home-centered-img[data-home-y]', css_text)
        self.assertIn("translate: 0 var(--pg-home-y, 0%);", css_text)


class VivillonCollectionModalTests(TestCase):
    """Pruebas del modal dedicado de Vivillon (#666) y del endpoint genérico forms_caught."""

    def test_modal_vivillon_partial_and_generic_form_toggle(self):
        url_x = reverse("tracker:pokedex_default", kwargs={"game_slug": "x"})
        resp_main = self.client.get(url_x)
        self.assertEqual(resp_main.status_code, 200)
        self.assertContains(resp_main, "hasVivillonModal: true")

        resp_modal = self.client.get(f"{url_x}?partial=modal_vivillon")
        self.assertEqual(resp_modal.status_code, 200)
        html = resp_modal.content.decode("utf-8")
        self.assertIn('id="vivillon-modal"', html)
        self.assertIn("18 Motivos Regionales", html)
        self.assertIn("2 Motivos de Evento", html)
        self.assertIn('id="vivillon-card-meadow"', html)
        self.assertIn('id="vivillon-card-poke-ball"', html)

        cat_x = get_compiled_catalog("x", is_national=False)
        viv_entry = next(e for e in cat_x if e.pokemon.national_number == 666)
        toggle_url = reverse("tracker:toggle_form_catch")

        # Forma inválida -> 400
        r_bad = self.client.post(
            toggle_url,
            data=json.dumps({"entry_id": viv_entry.id, "form_key": "no-existe", "game_slug": "x"}),
            content_type="application/json",
        )
        self.assertEqual(r_bad.status_code, 400)

        # Marcar 'meadow' normal -> Vivillon queda atrapado y se guarda en forms_caught
        r_add = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": viv_entry.id,
                "form_key": "meadow",
                "is_shiny": False,
                "game_slug": "x",
                "is_national": False,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_add.status_code, 200)
        d_add = r_add.json()
        self.assertTrue(d_add["success"])
        self.assertTrue(d_add["is_caught"])
        self.assertEqual(d_add["forms_normal_count"], 1)
        self.assertEqual(d_add["forms_shiny_count"], 0)
        self.assertEqual(d_add["forms_total"], 20)
        self.assertTrue(d_add["entry_is_caught"])
        self.assertFalse(d_add["entry_is_shiny"])

        # Marcar 'poke-ball' shiny -> independencia normal vs shiny
        r_shiny = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": viv_entry.id,
                "form_key": "poke-ball",
                "is_shiny": True,
                "game_slug": "x",
                "is_national": False,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_shiny.status_code, 200)
        d_shiny = r_shiny.json()
        self.assertEqual(d_shiny["forms_normal_count"], 1)
        self.assertEqual(d_shiny["forms_shiny_count"], 1)
        self.assertTrue(d_shiny["entry_is_caught"])
        self.assertTrue(d_shiny["entry_is_shiny"])

        row = UserPokemonCatch.objects.get(game_slug="x", entry_number=666)
        self.assertEqual(row.unown_forms_caught, {})
        self.assertEqual(row.forms_caught, {"normal": ["meadow"], "shiny": ["poke-ball"]})

        # Desmarcar 'meadow' normal -> normal pasa a pendiente, shiny sigue atrapado
        r_rem = self.client.post(
            toggle_url,
            data=json.dumps({
                "entry_id": viv_entry.id,
                "form_key": "meadow",
                "is_shiny": False,
                "game_slug": "x",
                "is_national": False,
            }),
            content_type="application/json",
        )
        self.assertEqual(r_rem.status_code, 200)
        d_rem = r_rem.json()
        self.assertFalse(d_rem["is_caught"])
        self.assertEqual(d_rem["forms_normal_count"], 0)
        self.assertFalse(d_rem["entry_is_caught"])
        self.assertTrue(d_rem["entry_is_shiny"])


class MegaEvolutionsModalTests(TestCase):
    """Pruebas del modal de Megaevoluciones / Megapiedras y persistencia independiente en UserGameItem."""

    def test_hero_keystone_button_modal_partial_and_game_item_toggle(self):
        from tracker.models import UserGameItem

        url_x = reverse("tracker:pokedex_default", kwargs={"game_slug": "x"})
        resp_main = self.client.get(url_x)
        self.assertEqual(resp_main.status_code, 200)
        html_main = resp_main.content.decode("utf-8")
        self.assertIn('id="btn-open-megas"', html_main)
        self.assertIn("/media/items/key-stone.png", html_main)
        self.assertIn("hasMegasModal: true", html_main)
        # El botón de la piedra activadora aparece a la izquierda del botón Shinydex
        self.assertLess(html_main.index('id="btn-open-megas"'), html_main.index('id="btn-toggle-shinydex"'))

        resp_modal = self.client.get(f"{url_x}?partial=modal_megas")
        self.assertEqual(resp_modal.status_code, 200)
        html_modal = resp_modal.content.decode("utf-8")
        self.assertIn('id="megas-modal"', html_modal)
        self.assertIn("0 / 28", html_modal)
        self.assertIn('id="mega-card-charizardite-x"', html_modal)
        self.assertIn('id="mega-card-charizardite-y"', html_modal)
        self.assertIn("mega-stone-slot", html_modal)

        toggle_url = reverse("tracker:toggle_game_item")

        # Megapiedra inválida -> 400
        r_bad = self.client.post(
            toggle_url,
            data=json.dumps({"game_slug": "x", "item_type": "megastone", "item_key": "fake-stone"}),
            content_type="application/json",
        )
        self.assertEqual(r_bad.status_code, 400)

        # Marcar Charizardita X como obtenida -> se guarda en UserGameItem SIN tocar UserPokemonCatch
        r_add = self.client.post(
            toggle_url,
            data=json.dumps({"game_slug": "x", "item_type": "megastone", "item_key": "charizardite-x"}),
            content_type="application/json",
        )
        self.assertEqual(r_add.status_code, 200)
        d_add = r_add.json()
        self.assertTrue(d_add["success"])
        self.assertTrue(d_add["is_obtained"])
        self.assertEqual(d_add["obtained_count"], 1)
        self.assertEqual(d_add["total_count"], 28)

        self.assertTrue(
            UserGameItem.objects.filter(game_slug="x", item_type="megastone", item_key="charizardite-x").exists()
        )
        # Charizard (#6) NO se marca automáticamente como capturado
        self.assertFalse(UserPokemonCatch.objects.filter(game_slug="x", entry_number=6, is_caught=True).exists())

        # Desmarcar Charizardita X -> se elimina de UserGameItem
        r_rem = self.client.post(
            toggle_url,
            data=json.dumps({"game_slug": "x", "item_type": "megastone", "item_key": "charizardite-x"}),
            content_type="application/json",
        )
        self.assertEqual(r_rem.status_code, 200)
        d_rem = r_rem.json()
        self.assertFalse(d_rem["is_obtained"])
        self.assertEqual(d_rem["obtained_count"], 0)
        self.assertFalse(
            UserGameItem.objects.filter(game_slug="x", item_type="megastone", item_key="charizardite-x").exists()
        )













