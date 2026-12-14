import json
from unittest.mock import patch
from django.test import TestCase, Client
from django.urls import reverse
from tracker.models import Game, Pokedex, UserPokemonCatch
from tracker.catalog_service import CatalogPokemon, CatalogEntry, get_compiled_catalog, get_catalog_entry_by_id
from tracker.tests.mocks import Pokemon, PokedexEntry, Move

class FixtureExportTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import User
        self.client = Client()
        self.superuser = User.objects.create_superuser(
            username="admin_test",
            email="admin@test.com",
            password="password123"
        )
        self.staff_user = User.objects.create_user(
            username="staff_test",
            email="staff@test.com",
            password="password123",
            is_staff=True,
            is_superuser=False
        )
        self.game = Game.objects.create(name="Pokémon Red", slug="red", generation=1)
        self.pokedex = Pokedex.objects.create(game=self.game, name="Pokédex de Kanto", slug="kanto")
        self.pokemon = Pokemon.objects.create(
            national_number=1,
            name="bulbasaur",
            display_name="Bulbasaur",
            sprite_url="https://example.com/bulbasaur.png",
            primary_type="grass"
        )
        self.entry = PokedexEntry.objects.create(
            pokedex=self.pokedex,
            pokemon=self.pokemon,
            entry_number=1
        )

    def test_export_fixtures_util(self):
        import tempfile
        from pathlib import Path
        from tracker.fixtures_util import export_tracker_fixtures, get_fixture_info

        with tempfile.TemporaryDirectory() as tmp_dir:
            temp_path = Path(tmp_dir) / "test_fixtures.json"
            expected_count = Game.objects.count() + Pokedex.objects.count()
            info = export_tracker_fixtures(temp_path)
            self.assertTrue(info["exists"])
            self.assertEqual(info["records_count"], expected_count)  # Game, Pokedex
            self.assertTrue(temp_path.exists())

            # Verificar get_fixture_info
            info_check = get_fixture_info(temp_path)
            self.assertEqual(info_check["records_count"], expected_count)

    def test_export_fixtures_admin_view_permissions(self):
        url = reverse("admin:export_fixtures")

        # 1. Anónimo -> redirige a login
        resp_anon = self.client.post(url)
        self.assertEqual(resp_anon.status_code, 302)
        self.assertIn("/admin/login/", resp_anon.url)

        # 2. Staff no superusuario -> redirige a admin:index con mensaje de error
        self.client.force_login(self.staff_user)
        resp_staff = self.client.post(url, follow=True)
        self.assertEqual(resp_staff.status_code, 200)
        messages = list(resp_staff.context["messages"])
        self.assertTrue(any("Solo los superadministradores" in m.message for m in messages))

        # 3. Superusuario -> realiza exportación con éxito (mockeado para evitar sobrescribir fixtures en disco)
        self.client.force_login(self.superuser)
        with patch("tracker.admin.export_tracker_fixtures") as mock_export:
            mock_export.return_value = {
                "exists": True,
                "file_name": "pokedex_entries.json",
                "relative_path": "tracker/fixtures/pokedex_entries.json",
                "size_human": "15.0 KB",
                "records_count": 3,
            }
            resp_admin = self.client.post(url, follow=True)
            self.assertEqual(resp_admin.status_code, 200)
            mock_export.assert_called_once()
            admin_messages = list(resp_admin.context["messages"])
            self.assertTrue(any("Respaldo actualizado con éxito" in m.message for m in admin_messages))

    def test_admin_index_context_contains_fixture_info(self):
        self.client.force_login(self.superuser)
        resp = self.client.get(reverse("admin:index"))
        self.assertEqual(resp.status_code, 200)


class Gen2MechanicsAndExclusivesTests(TestCase):
    """Pruebas de mecánicas de Gen 1 y Gen 2: exclusivos, transferencias, crianza, piedras y Unown.
    Desacopladas de FixtureExportTests para eliminar el overhead de hashing de usuarios administradores.
    """
    def setUp(self):
        self.client = Client()
        self.game = Game.objects.create(name="Pokémon Red", slug="red", generation=1)
        self.pokedex = Pokedex.objects.create(game=self.game, name="Pokédex de Kanto", slug="kanto")
        self.pokemon = Pokemon.objects.create(
            national_number=1,
            name="bulbasaur",
            display_name="Bulbasaur",
            sprite_url="https://example.com/bulbasaur.png",
            primary_type="grass"
        )
        self.entry = PokedexEntry.objects.create(
            pokedex=self.pokedex,
            pokemon=self.pokemon,
            entry_number=1
        )

    def test_pc_icon_url_and_fallback(self):
        icon_url = self.pokemon.get_pc_icon_url(generation=1)
        self.assertTrue(icon_url.startswith("/media/pokemon/icons/") or icon_url.startswith("https://"))
        self.assertIn("1.png", icon_url)
        self.assertEqual(self.entry.pc_icon_url, icon_url)

    def test_version_exclusives_catalog_and_context(self):
        from tracker.exclusives import get_version_exclusives_context, VERSION_EXCLUSIVES_CATALOG, GAME_COUNTERPARTS

        # 1. Crear juego azul y entradas necesarias
        blue_game = Game.objects.create(name="Pokémon Blue", slug="blue", generation=1)
        blue_dex = Pokedex.objects.create(game=blue_game, name="Pokédex de Kanto", slug="kanto")
        sandshrew = Pokemon.objects.create(
            national_number=27,
            name="sandshrew",
            display_name="Sandshrew",
            sprite_url="https://example.com/sandshrew.png",
            primary_type="ground"
        )
        entry_sandshrew = PokedexEntry.objects.create(
            pokedex=self.pokedex,  # en el pokedex de Red
            pokemon=sandshrew,
            entry_number=27
        )

        # 2. Contexto de exclusivos para Rojo
        ctx_red = get_version_exclusives_context(self.game, self.pokedex, set())
        self.assertIsNotNone(ctx_red)
        self.assertEqual(ctx_red["button_label"], "Exclusivos")
        self.assertEqual(ctx_red["full_button_label"], "Exclusivos de Azul")
        self.assertEqual(ctx_red["counterpart_slug"], "blue")
        self.assertEqual(ctx_red["counterpart_short_name"], "Azul")
        self.assertEqual(ctx_red["counterpart_name"], "Pokémon Azul")
        self.assertEqual(ctx_red["counterpart_theme"], "blue")
        self.assertEqual(ctx_red["own_theme"], "red")
        self.assertIn(27, [p["national_number"] for p in ctx_red["counterpart_list"]])

        # 3. Contexto de exclusivos para Azul
        ctx_blue = get_version_exclusives_context(blue_game, blue_dex, set())
        self.assertIsNotNone(ctx_blue)
        self.assertEqual(ctx_blue["button_label"], "Exclusivos")
        self.assertEqual(ctx_blue["full_button_label"], "Exclusivos de Rojo")
        self.assertEqual(ctx_blue["counterpart_slug"], "red")
        self.assertEqual(ctx_blue["counterpart_short_name"], "Rojo")
        self.assertEqual(ctx_blue["counterpart_name"], "Pokémon Rojo")
        self.assertEqual(ctx_blue["counterpart_theme"], "red")
        self.assertEqual(ctx_blue["own_theme"], "blue")

    def test_pokedex_view_renders_exclusives_button_and_modal(self):
        # Crear contraparte Blue para que se active el botón
        Game.objects.get_or_create(name="Pokémon Blue", slug="blue", generation=1)

        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "id=\"btn-exclusives\"")
        self.assertNotContains(response, "id=\"exclusives-modal\"")

        partial_resp = self.client.get(url + "?partial=modal_exclusives")
        self.assertEqual(partial_resp.status_code, 200)
        self.assertContains(partial_resp, "Exclusivos de Azul")
        self.assertContains(partial_resp, "id=\"exclusives-modal\"")
        self.assertContains(partial_resp, "id=\"tab-btn-counterpart\"")
        self.assertContains(partial_resp, "id=\"tab-btn-own\"")

    def test_yellow_version_transfers_and_missing_pokemon(self):
        from tracker.exclusives import get_version_transfers_context, get_version_exclusives_context, VERSION_TRANSFERS_CATALOG
        from tracker.utils import STARTERS_BY_GAME, YELLOW_SPECIAL_CASES, GAME_CASINO_PRIZES

        yellow_game = Game.objects.create(name="Pokémon Yellow", slug="yellow", generation=1)
        yellow_dex = Pokedex.objects.create(game=yellow_game, name="Pokédex de Kanto", slug="kanto")

        yellow_missing = VERSION_TRANSFERS_CATALOG['yellow']
        for num in yellow_missing:
            p, _ = Pokemon.objects.get_or_create(
                national_number=num,
                defaults={"name": f"poke-{num}", "display_name": f"Poke {num}", "primary_type": "normal"}
            )
            PokedexEntry.objects.get_or_create(pokedex=yellow_dex, pokemon=p, defaults={"entry_number": num})

        # En Amarillo no hay versión gemela, por lo que exclusives es None
        ctx_excl = get_version_exclusives_context(yellow_game, yellow_dex, set())
        self.assertIsNone(ctx_excl)

        # Pero transfers contiene los 13 Pokémon
        ctx_yellow = get_version_transfers_context(yellow_game, yellow_dex, set())
        self.assertIsNotNone(ctx_yellow)
        self.assertEqual(ctx_yellow["button_label"], "Transferir")
        self.assertEqual(ctx_yellow["full_button_label"], "Pokémon a Transferir")
        self.assertEqual(ctx_yellow["mechanic_badge"], "Transferencia Link")
        self.assertEqual(len(ctx_yellow["transfer_list"]), 13)

        # Verificar badges de origen para los Pokémon creados
        list_map = {item["national_number"]: item for item in ctx_yellow["transfer_list"]}
        self.assertEqual(list_map[13]["origin_badge"], "Rojo / Azul")
        self.assertEqual(list_map[23]["origin_badge"], "Rojo")
        self.assertEqual(list_map[52]["origin_badge"], "Azul")

        # Verificar configuración de Amarillo en utils
        self.assertIn(25, STARTERS_BY_GAME['yellow'])
        self.assertEqual(STARTERS_BY_GAME['yellow'][25]["locations"][0]["area"], "Pueblo Paleta (Laboratorio de Oak)")
        self.assertIn(1, YELLOW_SPECIAL_CASES)  # Bulbasaur de regalo
        self.assertIn(4, YELLOW_SPECIAL_CASES)  # Charmander de regalo
        self.assertIn(7, YELLOW_SPECIAL_CASES)  # Squirtle de regalo
        self.assertIn(68, YELLOW_SPECIAL_CASES) # Machamp intercambio NPC
        self.assertIn('yellow', GAME_CASINO_PRIZES)

    def test_yellow_pokedex_view_rendering(self):
        Game.objects.get_or_create(name="Pokémon Red", slug="red", generation=1)
        Game.objects.get_or_create(name="Pokémon Blue", slug="blue", generation=1)
        yellow_game, _ = Game.objects.get_or_create(name="Pokémon Yellow", slug="yellow", generation=1)
        yellow_dex, _ = Pokedex.objects.get_or_create(game=yellow_game, name="Pokédex de Kanto", slug="kanto")

        pikachu = Pokemon.objects.create(
            national_number=25,
            name="pikachu",
            display_name="Pikachu",
            primary_type="electric"
        )
        PokedexEntry.objects.create(pokedex=yellow_dex, pokemon=pikachu, entry_number=25)

        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "yellow"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Pokémon a Transferir")
        self.assertContains(response, "Pokémon Amarillo")
        self.assertContains(response, "id=\"btn-transfers\"")
        self.assertNotContains(response, "id=\"transfers-modal\"")
        self.assertNotContains(response, "id=\"btn-exclusives\"")

        partial_resp = self.client.get(url + "?partial=modal_transfers")
        self.assertEqual(partial_resp.status_code, 200)
        self.assertContains(partial_resp, "id=\"transfers-modal\"")

    def test_items_catalog_and_utils(self):
        from tracker.utils import get_items_catalog, get_item

        catalog = get_items_catalog()
        self.assertIn("items", catalog)
        self.assertIn("by_id", catalog)
        self.assertGreater(catalog["meta"].get("total_items", 0), 2000)

        # Comprobar Poké Ball
        poke_ball = get_item("poke-ball")
        self.assertIsNotNone(poke_ball)
        self.assertEqual(poke_ball["name_es"], "Poké Ball")
        self.assertEqual(poke_ball["pocket"], "pokeballs")
        self.assertTrue(poke_ball["has_sprite"])
        self.assertTrue(poke_ball["sprite_url"].endswith("poke-ball.png"))

        # Comprobar consulta por ID
        item_master = get_item(1)
        self.assertIsNotNone(item_master)
        self.assertEqual(item_master["slug"], "master-ball")

        # Comprobar Fósil Hélix
        helix = get_item("helix-fossil")
        self.assertIsNotNone(helix)
        self.assertEqual(helix["name_es"], "Fósil Hélix")
        self.assertTrue(helix["has_sprite"])

    def test_evolution_stones_catalog_and_locations(self):
        import os
        from django.conf import settings
        from tracker.utils import get_evolution_stones_catalog, resolve_evolution_stone

        catalog = get_evolution_stones_catalog()
        self.assertIn("moon-stone", catalog)
        self.assertIn("fire-stone", catalog)
        self.assertIn("water-stone", catalog)
        self.assertIn("thunder-stone", catalog)
        self.assertIn("leaf-stone", catalog)

        # 1. Verificar que cada imagen de piedra existe físicamente en media/items/
        for slug, stone in catalog.items():
            icon_rel = stone["icon_url"].lstrip("/")
            full_path = os.path.join(settings.BASE_DIR, icon_rel)
            self.assertTrue(os.path.exists(full_path), f"La imagen {full_path} para la piedra {slug} no existe.")

        # 2. Verificar datos de Piedra Lunar en Rojo
        moon_stone = resolve_evolution_stone(item_slug="moon-stone", game_slug="red")
        self.assertIsNotNone(moon_stone)
        self.assertEqual(moon_stone["name"], "Piedra Lunar")
        self.assertFalse(moon_stone["is_purchasable"])
        self.assertGreaterEqual(len(moon_stone["locations"]), 4)
        areas = [l["area"] for l in moon_stone["locations"]]
        self.assertTrue(any("Monte Moon" in a for a in areas))
        self.assertTrue(any("Guarida Rocket" in a for a in areas))

        # 3. Verificar datos de Piedra Fuego en Azul
        fire_stone = resolve_evolution_stone(text_hint="usando Piedra Fuego", game_slug="blue")
        self.assertIsNotNone(fire_stone)
        self.assertEqual(fire_stone["slug"], "fire-stone")
        self.assertTrue(fire_stone["is_purchasable"])
        self.assertEqual(fire_stone["price"], 2100)

    def test_evolution_stone_pokedex_entry_property(self):
        import json
        # Crear Pokémon Clefable con obtención por evolución con Piedra Lunar
        pokemon_clefable = Pokemon.objects.create(
            national_number=36,
            name="clefable",
            display_name="Clefable",
            sprite_url="https://example.com/clefable.png",
            primary_type="fairy"
        )
        entry_clefable = PokedexEntry.objects.create(
            pokedex=self.pokedex,
            pokemon=pokemon_clefable,
            entry_number=36,
            obtaining_info={
                "type": "evolution",
                "summary": "Evoluciona de Clefairy usando Piedra Lunar",
                "evolution_info": {
                    "from": "Clefairy",
                    "trigger": "use-item",
                    "condition": "usando Piedra Lunar",
                    "text": "Evoluciona de Clefairy usando Piedra Lunar",
                    "item_slug": "moon-stone",
                    "item_name": "Piedra Lunar",
                    "item_icon": "/media/items/moon-stone.png"
                }
            }
        )

        # La propiedad evolution_stone debe estar presente en Clefable
        stone = entry_clefable.evolution_stone
        self.assertIsNotNone(stone)
        self.assertEqual(stone["slug"], "moon-stone")
        self.assertEqual(stone["name"], "Piedra Lunar")
        self.assertEqual(stone["icon_url"], "/media/items/moon-stone.png")
        self.assertFalse(stone["is_purchasable"])

        # En Bulbasaur (entry normal de setUp) debe ser None
        self.assertIsNone(self.entry.evolution_stone)

        # Verificar serialización en modal_data_json
        modal_json = json.loads(entry_clefable.modal_data_json)
        self.assertIn("evolution_stone", modal_json)
        self.assertEqual(modal_json["evolution_stone"]["slug"], "moon-stone")

    def test_pokemon_cries_local_resolution_and_fallback(self):
        """Verifica que los gritos devuelven rutas locales /media/... o fallback externo según existencia."""
        # Bulbasaur en juego retro (Gen 1)
        cry_url = self.entry.cry_url
        self.assertTrue(cry_url.startswith("/media/pokemon/cries/") or cry_url.startswith("https://"))
        self.assertTrue(self.pokemon.cry_legacy_url.startswith("/media/pokemon/cries/") or self.pokemon.cry_legacy_url.startswith("https://"))

        # Método flexible con selector de grito moderno y variaciones
        modern_url = self.pokemon.get_cry_url(kind="latest")
        self.assertTrue(modern_url.startswith("/media/pokemon/cries/latest/") or modern_url.startswith("https://"))

        # Crear Pikachu en Pokémon Amarillo
        game_yellow = Game.objects.create(name="Pokémon Yellow", slug="yellow", generation=1)
        pokedex_yellow = Pokedex.objects.create(game=game_yellow, name="Pokédex de Kanto", slug="kanto")
        pikachu = Pokemon.objects.create(
            national_number=25,
            name="pikachu",
            display_name="Pikachu",
            sprite_url="https://example.com/pikachu.png",
            primary_type="electric"
        )
        entry_yellow_pika = PokedexEntry.objects.create(
            pokedex=pokedex_yellow,
            pokemon=pikachu,
            entry_number=25
        )

        # En amarillo debe resolver al sonido especial si existe en disco
        yellow_cry = entry_yellow_pika.cry_url
        if yellow_cry.endswith(".wav"):
            self.assertEqual(yellow_cry, "/media/pokemon/cries/yellow/25.wav")
        else:
            self.assertTrue("25" in yellow_cry)

        # Variaciones de Pikachu (Cosplay y Starter Let's Go) y Eevee
        cosplay_cry = pikachu.get_cry_url(kind="latest", variation_id=10080)
        self.assertIn("10080", cosplay_cry)
        eevee_starter_cry = self.pokemon.get_cry_url(kind="latest", variation_id=10159)
        self.assertIn("10159", eevee_starter_cry)

    def test_gold_pokedex_view_and_exclusives(self):
        """Verifica la Pokédex de Johto, Pokédex Nacional y exclusividades de Pokémon Oro."""
        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        Game.objects.get_or_create(name="Pokémon Silver", slug="silver", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")
        nat_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex Nacional", slug="national", is_national=True)

        chikorita, _ = Pokemon.objects.get_or_create(
            national_number=152,
            defaults={"name": "chikorita", "display_name": "Chikorita", "primary_type": "grass"}
        )
        PokedexEntry.objects.get_or_create(pokedex=johto_dex, entry_number=1, defaults={"pokemon": chikorita})
        PokedexEntry.objects.get_or_create(pokedex=nat_dex, entry_number=152, defaults={"pokemon": chikorita})

        # Probar vista por defecto (/gold/ -> Pokédex de Johto)
        url_default = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})
        resp_default = self.client.get(url_default)
        self.assertEqual(resp_default.status_code, 200)
        self.assertContains(resp_default, "Pokémon Oro")
        self.assertContains(resp_default, "Pokédex de Johto")
        self.assertContains(resp_default, "Región Johto")
        resp_default_excl = self.client.get(url_default + "?partial=modal_exclusives")
        self.assertEqual(resp_default_excl.status_code, 200)
        self.assertContains(resp_default_excl, "Exclusivos de Plata")

        # Verificar que en la Pokédex de Johto, la primera entrada es Chikorita (#001) y Bulbasaur es #226
        entries_default = resp_default.context["entries"]
        self.assertEqual(entries_default[0].pokemon.name, "chikorita")
        self.assertEqual(entries_default[0].entry_number, 1)
        bulbasaur_default = next(e for e in entries_default if e.pokemon.name == "bulbasaur")
        self.assertEqual(bulbasaur_default.entry_number, 226)

        # Probar vista específica (/gold/national/ -> Pokédex Nacional)
        url_nat = reverse("tracker:pokedex_detail", kwargs={"game_slug": "gold", "pokedex_slug": "national"})
        resp_nat = self.client.get(url_nat)
        self.assertEqual(resp_nat.status_code, 200)
        self.assertContains(resp_nat, "Pokédex Nacional")

        # Verificar que en la Pokédex Nacional, el orden cambia al orden nacional: #001 Bulbasaur y #152 Chikorita
        entries_nat = resp_nat.context["entries"]
        self.assertEqual(entries_nat[0].pokemon.name, "bulbasaur")
        self.assertEqual(entries_nat[0].entry_number, 1)
        chikorita_nat = next(e for e in entries_nat if e.pokemon.name == "chikorita")
        self.assertEqual(chikorita_nat.entry_number, 152)
        celebi_nat = entries_nat[-1]
        self.assertEqual(celebi_nat.pokemon.name, "celebi")
        self.assertEqual(celebi_nat.entry_number, 251)

        # Probar contexto de exclusividades
        from tracker.exclusives import get_version_exclusives_context
        ctx_gold = get_version_exclusives_context(gold_game, johto_dex, set())
        self.assertIsNotNone(ctx_gold)
        self.assertEqual(ctx_gold["counterpart_short_name"], "Plata")
        self.assertEqual(ctx_gold["counterpart_theme"], "silver")
        self.assertEqual(ctx_gold["own_theme"], "gold")
        self.assertEqual(ctx_gold["button_label"], "Exclusivos")
        self.assertEqual(ctx_gold["full_button_label"], "Exclusivos de Plata")

    def test_gold_exclusives_shinydex_sprites_and_status(self):
        """Verifica que el modal de exclusivos incluya sprites shiny y estados al estar activa la Shinydex."""
        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        Game.objects.get_or_create(name="Pokémon Silver", slug="silver", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")

        # Vulpix (#37) es exclusivo de Plata
        vulpix, _ = Pokemon.objects.get_or_create(
            national_number=37,
            defaults={"name": "vulpix", "display_name": "Vulpix", "primary_type": "fire"}
        )
        entry_vulpix, _ = PokedexEntry.objects.get_or_create(
            pokedex=johto_dex, entry_number=125, defaults={"pokemon": vulpix}
        )

        from tracker.catalog_service import get_compiled_catalog
        gold_catalog = get_compiled_catalog("gold")
        vulpix_cat_entry = next((e for e in gold_catalog if e.pokemon and e.pokemon.national_number == 37), None)
        target_id = vulpix_cat_entry.id if vulpix_cat_entry else entry_vulpix.id

        from tracker.exclusives import get_version_exclusives_context
        ctx = get_version_exclusives_context(gold_game, johto_dex, set(), shiny_caught_entry_ids={target_id})
        self.assertIsNotNone(ctx)
        vulpix_item = next((p for p in ctx["counterpart_list"] if p["national_number"] == 37), None)
        self.assertIsNotNone(vulpix_item)
        self.assertTrue(vulpix_item["is_shiny_caught"])
        self.assertFalse(vulpix_item["is_caught"])
        self.assertIn("gold_shiny/37.png", vulpix_item["sprite_retro_shiny"])

        # Probar renderizado de plantilla con cookie de Shinydex y parcial de exclusivos bajo demanda
        self.client.cookies["pokedex_shinydex_gold"] = "1"
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})
        resp = self.client.get(url)
        self.assertEqual(resp.status_code, 200)
        self.assertContains(resp, 'data-sprite-retro-shiny="')
        self.assertContains(resp, 'data-shiny-caught="')
        resp_excl = self.client.get(url + "?partial=modal_exclusives")
        self.assertEqual(resp_excl.status_code, 200)
        self.assertContains(resp_excl, 'id="excl-img-37"')
        self.assertContains(resp_excl, 'gold_shiny/37.png')

    def test_gold_starters_and_skeletons(self):
        """Verifica la configuración de iniciales de Pokémon Oro con el Profesor Elm y los esqueletos de juegos futuros."""
        from tracker.utils import STARTERS_BY_GAME, resolve_obtaining_info

        # Iniciales de Johto
        self.assertIn('gold', STARTERS_BY_GAME)
        self.assertIn('silver', STARTERS_BY_GAME)
        for starter_id in [152, 155, 158]:
            self.assertIn(starter_id, STARTERS_BY_GAME['gold'])
            info = STARTERS_BY_GAME['gold'][starter_id]
            self.assertEqual(info["type"], "starter")
            self.assertEqual(info["badge_label"], "Inicial")
            self.assertIn("Profesor Elm", info["summary"])
            self.assertIn("Pueblo Primavera", info["summary"])
            self.assertEqual(info["locations"][0]["area"], "Pueblo Primavera (Laboratorio de Elm)")
            self.assertEqual(info["locations"][0]["method"], "Elección inicial")

        # Verificar resolve_obtaining_info para Chikorita en Oro
        res_chikorita = resolve_obtaining_info(152, "chikorita", "gold")
        self.assertEqual(res_chikorita["type"], "starter")
        self.assertEqual(res_chikorita["badge_label"], "Inicial")
        self.assertIn("Profesor Elm", res_chikorita["summary"])

        # Verificar esqueletos de juegos futuros
        for g in ['ruby', 'sapphire', 'emerald', 'firered', 'leafgreen', 'diamond', 'pearl', 'platinum']:
            self.assertIn(g, STARTERS_BY_GAME)

    def test_gold_location_translations_and_biomes(self):
        """Verifica la traducción al español de áreas, cuevas, torres y métodos de encuentro en Johto."""
        from tracker.utils import clean_location_name, resolve_encounter_method_label

        # Pueblos y ciudades
        self.assertEqual(clean_location_name("new-bark-town-area"), "Pueblo Primavera")
        self.assertEqual(clean_location_name("cherrygrove-city-area"), "Ciudad Cerezo")
        self.assertEqual(clean_location_name("violet-city-area"), "Ciudad Malva")
        self.assertEqual(clean_location_name("goldenrod-city-area"), "Ciudad Trigal")
        self.assertEqual(clean_location_name("goldenrod-city-game-corner"), "Ciudad Trigal (Casino)")
        self.assertEqual(clean_location_name("cianwood-city-area"), "Ciudad Orquídea")
        self.assertEqual(clean_location_name("blackthorn-city-area"), "Ciudad Endrino")

        # Mazmorras, cuevas y torres
        self.assertEqual(clean_location_name("sprout-tower-2f"), "Torre Bellsprout (2P)")
        self.assertEqual(clean_location_name("burned-tower-1f"), "Torre Quemada (1P)")
        self.assertEqual(clean_location_name("bell-tower-roof"), "Torre Hojalata (Tejado)")
        self.assertEqual(clean_location_name("slowpoke-well-1f"), "Pozo Slowpoke (1P)")
        self.assertEqual(clean_location_name("union-cave-b2f"), "Cueva Unión (Sótano 2)")
        self.assertEqual(clean_location_name("ice-path-1f"), "Ruta Helada (1P)")
        self.assertEqual(clean_location_name("dragons-den-area"), "Guarida Dragón")
        self.assertEqual(clean_location_name("lake-of-rage-area"), "Lago de la Furia")
        self.assertEqual(clean_location_name("mt-mortar-b1f"), "Monte Mortero (Sótano)")
        self.assertEqual(clean_location_name("mt-silver-top"), "Monte Plateado (Cima)")

        # Rutas con prefijo Johto
        self.assertEqual(clean_location_name("johto-route-29-area"), "Ruta 29")
        self.assertEqual(clean_location_name("johto-sea-route-40-area"), "Ruta 40")
        self.assertEqual(clean_location_name("kanto-victory-road-1-1f"), "Calle Victoria (1P)")

        # Biomas: 'walk' en cuevas debe ser 'Cueva', y en interiores 'Interior'
        self.assertEqual(resolve_encounter_method_label("walk", "dark-cave-violet-city-entrance"), "Cueva")
        self.assertEqual(resolve_encounter_method_label("walk", "sprout-tower-2f"), "Interior")
        self.assertEqual(resolve_encounter_method_label("walk", "johto-route-29-area"), "Hierba alta")

        # Métodos de Gen 2
        self.assertEqual(resolve_encounter_method_label("headbutt-normal", "johto-route-29-area"), "Golpe Cabeza")
        self.assertEqual(resolve_encounter_method_label("rock-smash", "ruins-of-alph-outside"), "Golpe Roca")
        self.assertEqual(resolve_encounter_method_label("squirt-bottle", "johto-route-36-area"), "Regadera")
        self.assertEqual(resolve_encounter_method_label("roaming-grass", "roaming-johto-area"), "Pokémon errante")

    def test_gold_casinos_and_obtaining(self):
        """Verifica precios de casinos de Ciudad Trigal y Ciudad Azulona en Pokémon Oro."""
        from tracker.utils import GAME_CASINO_PRIZES, resolve_obtaining_info

        self.assertIn('gold', GAME_CASINO_PRIZES)
        self.assertEqual(GAME_CASINO_PRIZES['gold'][63], 200)    # Abra (Trigal)
        self.assertEqual(GAME_CASINO_PRIZES['gold'][23], 700)    # Ekans (Trigal)
        self.assertEqual(GAME_CASINO_PRIZES['gold'][147], 2100)  # Dratini (Trigal)
        self.assertEqual(GAME_CASINO_PRIZES['gold'][122], 3333)  # Mr. Mime (Azulona)
        self.assertEqual(GAME_CASINO_PRIZES['gold'][133], 6666)  # Eevee (Azulona)
        self.assertEqual(GAME_CASINO_PRIZES['gold'][137], 9999)  # Porygon (Azulona)

        # Ekans: solo en Casino de Ciudad Trigal
        mock_ekans = [{
            "location_area": {"name": "goldenrod-city-game-corner"},
            "version_details": [{"version": {"name": "gold"}, "encounter_details": [{"method": {"name": "gift"}}]}]
        }]
        res_ekans = resolve_obtaining_info(23, "ekans", "gold", encounters_data=mock_ekans)
        self.assertEqual(res_ekans["type"], "casino")
        self.assertEqual(res_ekans["badge_label"], "Premio Casino")
        self.assertIn("700 fichas", res_ekans["summary"])
        self.assertIn("Casino de Ciudad Trigal", res_ekans["summary"])
        self.assertEqual(res_ekans["locations"][0]["method"], "Canje de fichas (700)")

        # Porygon: en Casino de Ciudad Azulona
        mock_porygon = [{
            "location_area": {"name": "celadon-city-prize-corner"},
            "version_details": [{"version": {"name": "gold"}, "encounter_details": [{"method": {"name": "gift"}}]}]
        }]
        res_porygon = resolve_obtaining_info(137, "porygon", "gold", encounters_data=mock_porygon)
        self.assertEqual(res_porygon["type"], "casino")
        self.assertIn("9.999 fichas", res_porygon["summary"])
        self.assertIn("Casino de Ciudad Azulona", res_porygon["summary"])

    def test_gold_special_cases(self):
        """Verifica casos especiales de Pokémon Oro: exclusivos, Cápsula del Tiempo, regalos y estáticos."""
        from tracker.utils import resolve_obtaining_info, GAME_SPECIAL_CASES

        self.assertIn('gold', GAME_SPECIAL_CASES)

        # Exclusivos de Plata por intercambio (ej. Phanpy #231)
        res_phanpy = resolve_obtaining_info(231, "phanpy", "gold")
        self.assertEqual(res_phanpy["type"], "trade")
        self.assertEqual(res_phanpy["badge_label"], "Intercambio")
        self.assertIn("Exclusivo de Pokémon Plata", res_phanpy["summary"])

        # Iniciales de Kanto transferibles vía Cápsula del Tiempo
        res_bulba = resolve_obtaining_info(1, "bulbasaur", "gold")
        self.assertEqual(res_bulba["type"], "trade")
        self.assertIn("Cápsula del Tiempo", res_bulba["summary"])

        # Intercambio NPC: Onix en Ciudad Malva
        res_onix = resolve_obtaining_info(95, "onix", "gold")
        self.assertEqual(res_onix["type"], "trade_npc")
        self.assertIn("Rocky", res_onix["summary"])

        # Regalo especial: Togepi (Huevo Misterioso)
        res_togepi = resolve_obtaining_info(175, "togepi", "gold")
        self.assertEqual(res_togepi["type"], "gift")
        self.assertEqual(res_togepi["badge_label"], "Huevo Regalo")
        self.assertIn("Huevo Misterioso", res_togepi["summary"])

        # Estático: Sudowoodo con Regadera
        res_sudo = resolve_obtaining_info(185, "sudowoodo", "gold")
        self.assertEqual(res_sudo["type"], "special")
        self.assertIn("Regadera", res_sudo["summary"])

        # Legendario: Ho-Oh y Lugia
        res_hooh = resolve_obtaining_info(250, "ho-oh", "gold")
        self.assertEqual(res_hooh["type"], "legendary")
        self.assertIn("Ala Arcoíris", res_hooh["summary"])

        res_lugia = resolve_obtaining_info(249, "lugia", "gold")
        self.assertEqual(res_lugia["type"], "legendary")
        self.assertIn("Ala Plateada", res_lugia["summary"])

    def test_breeding_baby_pokemon_gold(self):
        """Verifica que los Pokémon bebé sin encuentros salvajes en Oro se obtengan por Crianza y Huevo Extraño."""
        from tracker.utils import resolve_obtaining_info

        # Pichu (#172)
        res_pichu = resolve_obtaining_info(172, "pichu", "gold", encounters_data=[], generation=2)
        self.assertEqual(res_pichu["type"], "breeding")
        self.assertEqual(res_pichu["badge_label"], "Crianza")
        self.assertEqual(res_pichu["badge_color"], "pink")
        self.assertIn("Ruta 34 (Guardería Pokémon)", res_pichu["summary"])
        self.assertIn("Huevo Extraño", res_pichu["summary"])
        self.assertEqual(len(res_pichu["locations"]), 2)
        self.assertEqual(res_pichu["locations"][0]["method"], "Crianza de huevo")
        self.assertIn("Huevo Extraño", res_pichu["locations"][1]["method"])

        # Cleffa (#173) y Smoochum (#238)
        for num, name in [(173, "cleffa"), (238, "smoochum")]:
            res = resolve_obtaining_info(num, name, "gold", encounters_data=[], generation=2)
            self.assertEqual(res["type"], "breeding")
            self.assertEqual(res["badge_label"], "Crianza")
            self.assertEqual(res["badge_color"], "pink")

    def test_wild_base_pokemon_breeding_gold(self):
        """Verifica que los Pokémon fase base salvajes en Gen 2 incluyan Crianza en Guardería y badge compuesto."""
        from tracker.utils import resolve_obtaining_info

        mock_encounters = [{
            "location_area": {"name": "johto-route-32-area"},
            "version_details": [{"version": {"name": "gold"}, "encounter_details": [{"method": {"name": "walk"}}]}]
        }]
        res_mareep = resolve_obtaining_info(179, "mareep", "gold", encounters_data=mock_encounters, generation=2)
        self.assertEqual(res_mareep["type"], "wild")
        self.assertEqual(res_mareep["badge_label"], "Salvaje / Crianza")
        self.assertIn("Guardería Pokémon", res_mareep["summary"])
        areas = [loc["area"] for loc in res_mareep["locations"]]
        self.assertIn("Ruta 32", areas)
        self.assertIn("Ruta 34 (Guardería Pokémon)", areas)

    def test_evolved_pokemon_no_breeding_gold(self):
        """Verifica que formas evolucionadas no reciban método de Crianza (los huevos eclosionan en fase base)."""
        from tracker.utils import resolve_obtaining_info

        mock_evo_chain = {
            "chain": {
                "species": {"name": "pichu", "url": "https://pokeapi.co/api/v2/pokemon-species/172/"},
                "evolves_to": [{
                    "species": {"name": "pikachu", "url": "https://pokeapi.co/api/v2/pokemon-species/25/"},
                    "evolution_details": [{"trigger": {"name": "level-up"}, "min_happiness": 220}],
                    "evolves_to": [{
                        "species": {"name": "raichu", "url": "https://pokeapi.co/api/v2/pokemon-species/26/"},
                        "evolution_details": [{"trigger": {"name": "use-item"}, "item": {"name": "thunder-stone"}}],
                        "evolves_to": []
                    }]
                }]
            }
        }
        res_raichu = resolve_obtaining_info(26, "raichu", "gold", encounters_data=[], evolution_chain_data=mock_evo_chain, generation=2)
        self.assertEqual(res_raichu["type"], "evolution")
        self.assertEqual(res_raichu["badge_label"], "Evolución")
        self.assertNotEqual(res_raichu["badge_label"], "Crianza")
        self.assertEqual(len(res_raichu["locations"]), 0)

    def test_gen1_isolation_no_breeding(self):
        """Verifica que en 1ª Generación (Rojo/Azul/Amarillo) no exista el método de Crianza."""
        from tracker.utils import resolve_obtaining_info

        mock_encounters = [{
            "location_area": {"name": "viridian-forest-area"},
            "version_details": [{"version": {"name": "red"}, "encounter_details": [{"method": {"name": "walk"}}]}]
        }]
        res_pikachu = resolve_obtaining_info(25, "pikachu", "red", encounters_data=mock_encounters, generation=1)
        self.assertEqual(res_pikachu["type"], "wild")
        self.assertEqual(res_pikachu["badge_label"], "Salvaje")
        self.assertNotIn("Crianza", res_pikachu["badge_label"])
        areas = [loc["area"] for loc in res_pikachu["locations"]]
        self.assertNotIn("Guardería", "".join(areas))

    def test_non_breedable_species_gold(self):
        """Verifica que especies no reproductoras (legendarios, Ditto, Unown) no tengan Crianza."""
        from tracker.utils import resolve_obtaining_info

        # Ditto (#132)
        mock_ditto = [{
            "location_area": {"name": "johto-route-34-area"},
            "version_details": [{"version": {"name": "gold"}, "encounter_details": [{"method": {"name": "walk"}}]}]
        }]
        res_ditto = resolve_obtaining_info(132, "ditto", "gold", encounters_data=mock_ditto, generation=2)
        self.assertEqual(res_ditto["badge_label"], "Salvaje")
        self.assertNotIn("Crianza", res_ditto["badge_label"])
        methods = [loc["method"] for loc in res_ditto["locations"]]
        self.assertNotIn("Crianza de huevo", methods)

        # Lugia (#249)
        res_lugia = resolve_obtaining_info(249, "lugia", "gold", generation=2)
        self.assertEqual(res_lugia["type"], "legendary")
        self.assertNotIn("Crianza", res_lugia["badge_label"])

    def test_gen2_evolution_stones_locations_and_not_purchasable(self):
        """Verifica que en Oro las piedras no se puedan comprar y tengan ubicaciones propias de Johto/Kanto Gen 2."""
        from tracker.utils import resolve_evolution_stone

        # Piedra Solar (introducida en Gen 2)
        sun_stone = resolve_evolution_stone(item_slug="sun-stone", game_slug="gold")
        self.assertIsNotNone(sun_stone)
        self.assertEqual(sun_stone["name"], "Piedra Solar")
        self.assertFalse(sun_stone["is_purchasable"])
        self.assertIsNone(sun_stone["price"])
        self.assertGreaterEqual(len(sun_stone["locations"]), 1)
        self.assertTrue(any("Parque Nacional" in loc["area"] for loc in sun_stone["locations"]))

        # Piedra Fuego en Oro (NO se compra en Ciudad Azulona, se obtiene con el abuelo de Bill o PokéGear)
        fire_stone = resolve_evolution_stone(item_slug="fire-stone", game_slug="gold")
        self.assertIsNotNone(fire_stone)
        self.assertFalse(fire_stone["is_purchasable"])
        self.assertIsNone(fire_stone["price"])
        areas = [loc["area"] for loc in fire_stone["locations"]]
        self.assertTrue(any("Ruta 25" in a for a in areas))
        self.assertFalse(any("Centro Comercial de Ciudad Azulona" in a for a in areas))

    def test_gen2_trade_evolution_items(self):
        """Verifica que los objetos de intercambio con objeto equipado existan con datos y ubicaciones de Oro."""
        from tracker.utils import resolve_evolution_stone

        # Revestimiento Metálico
        metal_coat = resolve_evolution_stone(item_slug="metal-coat", game_slug="gold")
        self.assertIsNotNone(metal_coat)
        self.assertEqual(metal_coat["name"], "Revestimiento Metálico")
        self.assertFalse(metal_coat["is_purchasable"])
        areas_mc = [loc["area"] for loc in metal_coat["locations"]]
        self.assertTrue(any("S.S. Aqua" in a for a in areas_mc))

        # Roca del Rey
        kings_rock = resolve_evolution_stone(item_slug="kings-rock", game_slug="gold")
        self.assertIsNotNone(kings_rock)
        self.assertEqual(kings_rock["name"], "Roca del Rey")
        areas_kr = [loc["area"] for loc in kings_rock["locations"]]
        self.assertTrue(any("Pozo Slowpoke" in a for a in areas_kr))

        # Escama Dragón
        dragon_scale = resolve_evolution_stone(item_slug="dragon-scale", game_slug="gold")
        self.assertIsNotNone(dragon_scale)
        self.assertEqual(dragon_scale["name"], "Escama Dragón")
        areas_ds = [loc["area"] for loc in dragon_scale["locations"]]
        self.assertTrue(any("Monte Mortero" in a for a in areas_ds))

        # Mejora
        up_grade = resolve_evolution_stone(item_slug="up-grade", game_slug="gold")
        self.assertIsNotNone(up_grade)
        self.assertEqual(up_grade["name"], "Mejora")
        areas_ug = [loc["area"] for loc in up_grade["locations"]]
        self.assertTrue(any("Silph S.A." in a for a in areas_ug))

    def test_trade_evolution_obtaining_info_and_property(self):
        """Verifica que un Pokémon de evolución por intercambio equipado registre el objeto y su propiedad."""
        from tracker.utils import resolve_obtaining_info

        mock_steelix_chain = {
            "chain": {
                "species": {"name": "onix", "url": "https://pokeapi.co/api/v2/pokemon-species/95/"},
                "evolves_to": [{
                    "species": {"name": "steelix", "url": "https://pokeapi.co/api/v2/pokemon-species/208/"},
                    "evolution_details": [{
                        "trigger": {"name": "trade"},
                        "held_item": {"name": "metal-coat"}
                    }],
                    "evolves_to": []
                }]
            }
        }
        res_steelix = resolve_obtaining_info(208, "steelix", "gold", encounters_data=[], evolution_chain_data=mock_steelix_chain, generation=2)
        evo = res_steelix.get("evolution_info", {})
        self.assertEqual(evo.get("item_slug"), "metal-coat")
        self.assertEqual(evo.get("item_name"), "Revestimiento Metálico")
        self.assertIn("Intercambio equipado con Revestimiento Metálico", evo.get("condition", ""))

        # Crear entrada en Pokédex de Oro y validar la propiedad evolution_stone
        game_gold = Game.objects.create(name="Pokémon Gold", slug="gold", generation=2)
        pokedex_gold = Pokedex.objects.create(game=game_gold, name="Pokédex de Johto", slug="johto")
        pokemon_steelix = Pokemon.objects.create(
            national_number=208,
            name="steelix",
            display_name="Steelix",
            sprite_url="https://example.com/steelix.png",
            primary_type="steel",
            secondary_type="ground"
        )
        entry_steelix = PokedexEntry.objects.create(
            pokedex=pokedex_gold,
            pokemon=pokemon_steelix,
            entry_number=63,
            obtaining_info=res_steelix
        )
        stone = entry_steelix.evolution_stone
        self.assertIsNotNone(stone)
        self.assertEqual(stone["slug"], "metal-coat")
        self.assertEqual(stone["name"], "Revestimiento Metálico")
        self.assertFalse(stone["is_purchasable"])
        self.assertTrue(any("S.S. Aqua" in loc["area"] for loc in stone["locations"]))

    def test_strict_version_isolation_for_evolution_items(self):
        """Verifica que no haya filtración de ubicaciones de objetos evolutivos entre versiones."""
        from tracker.utils import resolve_evolution_stone

        # En Rojo, el Revestimiento Metálico no existe -> locations debe ser vacío
        metal_coat_red = resolve_evolution_stone(item_slug="metal-coat", game_slug="red")
        self.assertIsNotNone(metal_coat_red)
        self.assertEqual(len(metal_coat_red["locations"]), 0)

        # En Oro, la Piedra Trueno tiene ubicaciones de Johto/Kanto Gen 2 y ninguna de la tienda de Azulona
        thunder_stone_gold = resolve_evolution_stone(item_slug="thunder-stone", game_slug="gold")
        self.assertIsNotNone(thunder_stone_gold)
        areas = [l["area"] for l in thunder_stone_gold["locations"]]
        self.assertFalse(any("Centro Comercial de Ciudad Azulona" in a for a in areas))
        self.assertTrue(any("Ruta 25" in a for a in areas) or any("Ruta 38" in a for a in areas))

    def test_gold_version_transfers_and_time_capsule(self):
        """Verifica que en Oro y Plata se genere el contexto de 18 Pokémon a transferir vía Cápsula del Tiempo."""
        from tracker.exclusives import get_version_transfers_context, VERSION_TRANSFERS_CATALOG

        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")

        transfers_nums = VERSION_TRANSFERS_CATALOG['gold']
        self.assertEqual(len(transfers_nums), 18)
        self.assertNotIn(251, transfers_nums)  # Celebi no es de transferir Gen 1

        for num in transfers_nums:
            p, _ = Pokemon.objects.get_or_create(
                national_number=num,
                defaults={"name": f"poke-{num}", "display_name": f"Poke {num}", "primary_type": "normal"}
            )
            PokedexEntry.objects.get_or_create(pokedex=johto_dex, pokemon=p, defaults={"entry_number": num})

        ctx_trans = get_version_transfers_context(gold_game, johto_dex, set())
        self.assertIsNotNone(ctx_trans)
        self.assertEqual(ctx_trans["button_label"], "Transferir")
        self.assertEqual(ctx_trans["full_button_label"], "Pokémon a Transferir")
        self.assertEqual(ctx_trans["mechanic_badge"], "Cápsula del Tiempo")
        self.assertIn("Cápsula del Tiempo", ctx_trans["description"])
        self.assertEqual(ctx_trans["total"], 18)

        # Probar vista renderizada de Oro: debe contener ambos botones y modal de transferencias bajo demanda
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "id=\"btn-exclusives\"")
        self.assertContains(response, "id=\"btn-transfers\"")
        self.assertNotContains(response, "id=\"transfers-modal\"")

        partial_resp = self.client.get(url + "?partial=modal_transfers")
        self.assertEqual(partial_resp.status_code, 200)
        self.assertContains(partial_resp, "id=\"transfers-modal\"")

    def test_shinydex_button_generation_exclusivity(self):
        """Verifica que el botón de Shinydex NO aparezca en Gen 1 (Rojo/Azul/Amarillo) y SÍ en Gen >= 2 (Oro)."""
        # Gen 1: Rojo
        url_red = reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})
        res_red = self.client.get(url_red)
        self.assertEqual(res_red.status_code, 200)
        self.assertNotContains(res_red, "id=\"btn-toggle-shinydex\"")

        # Gen 2: Oro
        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")
        url_gold = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})
        res_gold = self.client.get(url_gold)
        self.assertEqual(res_gold.status_code, 200)
        self.assertContains(res_gold, "id=\"btn-toggle-shinydex\"")
        self.assertContains(res_gold, "star-piece.png")

    def test_shinydex_server_side_cookie_rendering(self):
        """Verifica que con la cookie activa, el servidor renderiza directamente la Shinydex instantáneamente."""
        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")
        p, _ = Pokemon.objects.get_or_create(national_number=152, defaults={"name": "chikorita", "display_name": "Chikorita", "primary_type": "grass"})
        PokedexEntry.objects.get_or_create(pokedex=johto_dex, pokemon=p, defaults={"entry_number": 1})

        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})
        self.client.cookies["pokedex_shinydex_gold"] = "1"
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)
        self.assertContains(res, "Progreso Shinydex")
        self.assertContains(res, "drop-shadow-[0_0_10px_rgba(245,158,11,1)]")
        self.assertContains(res, "gold_shiny/152.png")

    def test_shinydex_catch_independence(self):
        """Verifica la total independencia entre la captura normal y la captura shiny."""
        url = reverse("tracker:toggle_catch")

        # 1. Capturar normal
        res_norm = self.client.post(url, data={"entry_id": self.entry.id, "is_shiny": False}, content_type="application/json")
        self.assertEqual(res_norm.status_code, 200)
        d_norm = res_norm.json()
        self.assertTrue(d_norm["is_caught"])
        self.assertFalse(d_norm["is_shiny"])
        self.assertEqual(d_norm["caught_count"], 1)

        # Registro en BD
        catch = UserPokemonCatch.objects.get(entry_id=self.entry.id)
        self.assertTrue(catch.is_caught)
        self.assertFalse(catch.is_shiny)

        # 2. Capturar shiny
        res_shiny = self.client.post(url, data={"entry_id": self.entry.id, "is_shiny": True}, content_type="application/json")
        self.assertEqual(res_shiny.status_code, 200)
        d_shiny = res_shiny.json()
        self.assertTrue(d_shiny["is_caught"])  # En contexto shiny, is_caught refleja catch_record.is_shiny
        self.assertTrue(d_shiny["is_shiny"])
        self.assertEqual(d_shiny["caught_count"], 1)

        # Registro en BD: ambos deben estar capturados
        catch.refresh_from_db()
        self.assertTrue(catch.is_caught)
        self.assertTrue(catch.is_shiny)

        # 3. Liberar normal (la captura shiny debe permanecer intacta)
        res_rel_norm = self.client.post(url, data={"entry_id": self.entry.id, "is_shiny": False}, content_type="application/json")
        self.assertEqual(res_rel_norm.status_code, 200)
        d_rel_norm = res_rel_norm.json()
        self.assertFalse(d_rel_norm["is_caught"])
        self.assertEqual(d_rel_norm["caught_count"], 0)

        catch.refresh_from_db()
        self.assertFalse(catch.is_caught)
        self.assertTrue(catch.is_shiny)

        # 4. Liberar shiny
        res_rel_shiny = self.client.post(url, data={"entry_id": self.entry.id, "is_shiny": True}, content_type="application/json")
        self.assertEqual(res_rel_shiny.status_code, 200)
        d_rel_shiny = res_rel_shiny.json()
        self.assertFalse(d_rel_shiny["is_caught"])
        self.assertEqual(d_rel_shiny["caught_count"], 0)

        catch.refresh_from_db()
        self.assertFalse(catch.is_caught)
        self.assertFalse(catch.is_shiny)

    def test_pokemon_and_pokedex_entry_shiny_properties(self):
        """Verifica que las propiedades de sprites shiny se generen adecuadamente."""
        self.assertIn("shiny/1.png", self.pokemon.sprite_shiny_url)
        self.assertIn("official-artwork/shiny/1.png", self.pokemon.artwork_shiny_url)
        self.assertIn("shiny/1.png", self.entry.modern_sprite_shiny_url)

        # Para juego Gen 2 Oro
        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")
        entry_gold, _ = PokedexEntry.objects.get_or_create(pokedex=johto_dex, pokemon=self.pokemon, defaults={"entry_number": 1})
        self.assertTrue(
            entry_gold.game_sprite_shiny_url.endswith("/pokemon/sprites/gold_shiny/1.png") or
            "gold/shiny/1.png" in entry_gold.game_sprite_shiny_url
        )

        # modal_data_json debe incluir las claves shiny
        import json
        data = json.loads(entry_gold.modal_data_json)
        self.assertIn("sprite_retro_shiny", data)
        self.assertIn("sprite_modern_shiny", data)
        self.assertIn("is_shiny_caught", data)

    def test_unown_properties_and_f_form(self):
        """Verifica que el Pokémon 201 (Unown) apunte a la forma F y sus URLs shiny."""
        unown = Pokemon.objects.create(
            national_number=201,
            name="unown",
            display_name="Unown",
            sprite_url="https://example.com/unown.png",
            primary_type="psychic"
        )
        self.assertIn("201-f.png", unown.sprite_shiny_url)
        self.assertIn("201-f.png", unown.artwork_shiny_url)

    def test_unown_chambers_and_shiny_legitimacy(self):
        """Verifica la distribución histórica de cámaras de Ruinas Alfa y la restricción shiny de Gen 2 (I y V)."""
        from tracker.unown_data import UNOWN_LETTERS_DATA, UNOWN_CHAMBERS

        self.assertEqual(len(UNOWN_LETTERS_DATA), 26)
        
        # Solo 'i' y 'v' pueden ser shinies legítimos en Gen 2 por los IVs/DVs
        legit_shinies = [k for k, v in UNOWN_LETTERS_DATA.items() if v["is_legit_shiny_gen2"]]
        self.assertEqual(sorted(legit_shinies), ["i", "v"])

        # Verificación de cámaras
        chamber_counts = {}
        for l_info in UNOWN_LETTERS_DATA.values():
            c = l_info["chamber"]
            chamber_counts[c] = chamber_counts.get(c, 0) + 1

        self.assertEqual(chamber_counts["kabuto"], 11)
        self.assertEqual(chamber_counts["omanyte"], 7)
        self.assertEqual(chamber_counts["aerodactyl"], 5)
        self.assertEqual(chamber_counts["ho_oh"], 3)
        self.assertEqual(sum(chamber_counts.values()), 26)

        # 4 cámaras definidas con sus pistas
        self.assertEqual(len(UNOWN_CHAMBERS), 4)
        for ch_key in ["kabuto", "omanyte", "aerodactyl", "ho_oh"]:
            self.assertIn(ch_key, UNOWN_CHAMBERS)
            self.assertTrue(len(UNOWN_CHAMBERS[ch_key]["secret_requirement"]) > 0)

    def test_toggle_unown_catch_ajax(self):
        """Verifica el endpoint AJAX para conmutar letras Unown tanto normales como shinies."""
        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")
        unown = Pokemon.objects.create(
            national_number=201,
            name="unown",
            display_name="Unown",
            sprite_url="https://example.com/unown.png",
            primary_type="psychic"
        )
        unown_entry = PokedexEntry.objects.create(pokedex=johto_dex, pokemon=unown, entry_number=61)

        url = reverse("tracker:toggle_unown_catch")

        # 1. Capturar letra 'a' en normal
        res1 = self.client.post(url, data={
            "entry_id": unown_entry.id,
            "letter": "a",
            "is_shiny": False
        }, content_type="application/json")
        self.assertEqual(res1.status_code, 200)
        d1 = res1.json()
        self.assertTrue(d1["success"])
        self.assertTrue(d1["is_caught"])
        self.assertTrue(d1["entry_is_caught"])
        self.assertFalse(d1["entry_is_shiny"])
        self.assertEqual(d1["unown_normal_count"], 1)
        self.assertEqual(d1["unown_shiny_count"], 0)

        # 2. Capturar letra 'f' en shiny
        res2 = self.client.post(url, data={
            "entry_id": unown_entry.id,
            "letter": "f",
            "is_shiny": True
        }, content_type="application/json")
        self.assertEqual(res2.status_code, 200)
        d2 = res2.json()
        self.assertTrue(d2["is_caught"])
        self.assertTrue(d2["entry_is_caught"])
        self.assertTrue(d2["entry_is_shiny"])
        self.assertEqual(d2["unown_normal_count"], 1)
        self.assertEqual(d2["unown_shiny_count"], 1)

        # 3. Liberar letra 'a' en normal (queda 0 normales, por lo que entry_is_caught debe pasar a False)
        res3 = self.client.post(url, data={
            "entry_id": unown_entry.id,
            "letter": "a",
            "is_shiny": False
        }, content_type="application/json")
        self.assertEqual(res3.status_code, 200)
        d3 = res3.json()
        self.assertFalse(d3["is_caught"])
        self.assertFalse(d3["entry_is_caught"])
        # Shiny f sigue capturado
        self.assertTrue(d3["entry_is_shiny"])
        self.assertEqual(d3["unown_normal_count"], 0)
        self.assertEqual(d3["unown_shiny_count"], 1)

    def test_unown_modal_rendered_in_view(self):
        """Verifica que el modal de Unown y las notas históricas se rendericen en la vista de Pokédex."""
        from django.core.cache import cache
        cache.clear()

        gold_game, _ = Game.objects.get_or_create(name="Pokémon Gold", slug="gold", generation=2)
        johto_dex, _ = Pokedex.objects.get_or_create(game=gold_game, name="Pokédex de Johto", slug="johto")
        unown = Pokemon.objects.create(
            national_number=201,
            name="unown",
            display_name="Unown",
            sprite_url="https://example.com/unown.png",
            primary_type="psychic"
        )
        PokedexEntry.objects.create(pokedex=johto_dex, pokemon=unown, entry_number=61)

        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "gold"})

        # 1. Modo Normal: el modal se carga bajo demanda via ?partial=modal_unown y el HTML inicial marca hasUnownModal
        response = self.client.get(url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'id="unown-modal"')
        self.assertContains(response, 'hasUnownModal: true')
        self.assertContains(response, 'id="modal-unowndex-btn"')
        self.assertContains(response, 'id="modal-unowndex-header-btn"')
        self.assertContains(response, 'switchToUnownModal()')
        self.assertIn("unown_catalog", response.context)
        self.assertEqual(len(response.context["unown_catalog"]), 26)

        partial_normal = self.client.get(url + "?partial=modal_unown")
        self.assertEqual(partial_normal.status_code, 200)
        self.assertContains(partial_normal, 'id="unown-modal"')
        self.assertContains(partial_normal, "Bloc Unown • Unowndex")
        self.assertContains(partial_normal, 'id="unown-historical-note" class="hidden ')
        self.assertNotContains(partial_normal, '★ Shiny Gen 2')
        self.assertNotContains(partial_normal, 'unown-legit-shiny-badge')
        self.assertNotContains(partial_normal, "¡Aquí puedes coleccionar libremente las 26 formas shiny!")

        # 2. Modo Shinydex: la nota en el parcial se renderiza visible sin clase hidden
        self.client.cookies["pokedex_shinydex_gold"] = "1"
        res_shiny = self.client.get(url + "?partial=modal_unown")
        self.assertEqual(res_shiny.status_code, 200)
        self.assertContains(res_shiny, 'id="unown-historical-note"')
        self.assertNotContains(res_shiny, 'id="unown-historical-note" class="hidden')
        self.assertContains(res_shiny, 'id="unown-historical-accordion-btn"')
        self.assertNotContains(res_shiny, '★ Shiny Gen 2')
        self.assertNotContains(res_shiny, 'unown-legit-shiny-badge')

    def test_silver_game_and_pokedexes(self):
        """Verifica que el modelo Game y Pokédex soporte Plata correctamente."""
        silver_game = Game.objects.create(name="Pokémon Silver", slug="silver", generation=2)
        self.assertEqual(silver_game.display_name, "Pokémon Plata")
        self.assertEqual(silver_game.generation, 2)

        johto_dex = Pokedex.objects.create(game=silver_game, name="Pokédex de Johto", slug="johto")
        self.assertFalse(johto_dex.is_national)

        national_dex = Pokedex.objects.create(game=silver_game, name="Pokédex Nacional", slug="national", is_national=True)
        self.assertTrue(national_dex.is_national)

    def test_silver_sprites_normal_and_shiny(self):
        """Verifica que los sprites locales de Plata (normal y shiny) existan y estén alineados en 56x56."""
        from django.conf import settings
        from pathlib import Path
        from PIL import Image

        # Comprobar existencia y dimensiones de sprites reales en media
        for num in [249, 250, 201]:
            norm_path = Path(settings.MEDIA_ROOT) / "pokemon" / "sprites" / "silver" / f"{num}.png"
            shiny_path = Path(settings.MEDIA_ROOT) / "pokemon" / "sprites" / "silver_shiny" / f"{num}.png"
            self.assertTrue(norm_path.exists(), f"Sprite normal #{num} debe existir")
            self.assertTrue(shiny_path.exists(), f"Sprite shiny #{num} debe existir")

            im_norm = Image.open(norm_path)
            im_shiny = Image.open(shiny_path)
            self.assertEqual(im_norm.size, (56, 56))
            self.assertEqual(im_shiny.size, (56, 56))

        # Comprobar resolución en PokedexEntry
        silver_game = Game.objects.create(name="Pokémon Silver", slug="silver", generation=2)
        johto_dex = Pokedex.objects.create(game=silver_game, name="Pokédex de Johto", slug="johto")
        lugia = Pokemon.objects.create(national_number=249, name="lugia", display_name="Lugia", primary_type="psychic", secondary_type="flying")
        entry_lugia = PokedexEntry.objects.create(pokedex=johto_dex, pokemon=lugia, entry_number=247)
        self.assertTrue(entry_lugia.game_sprite_shiny_url.endswith("/pokemon/sprites/silver_shiny/249.png"))

    def test_silver_flavor_texts_and_special_cases(self):
        """Verifica descripciones oficiales en español de Plata y catálogo de casos especiales."""
        from tracker.utils import resolve_flavor_text, SILVER_SPECIAL_CASES, GAME_CASINO_PRIZES

        mock_lugia = {
            "flavor_text_entries": [
                {"flavor_text": "Duerme en una dorsal marina. Si bate sus alas, puede causar tormentas de 40 días.", "language": {"name": "es"}, "version": {"name": "x"}},
                {"flavor_text": "Dicen que es el guardián de los mares. Hay rumores de que fue visto en una noche de tormenta.", "language": {"name": "es"}, "version": {"name": "y"}},
            ]
        }
        res_silver = resolve_flavor_text(249, "silver", species_data=mock_lugia)
        self.assertIn("guardián de los mares", res_silver)

        # Casos especiales de Plata: Lugia nv 40, Ho-Oh nv 70
        self.assertIn("nivel 40", SILVER_SPECIAL_CASES[249]["summary"])
        self.assertIn("nivel 70", SILVER_SPECIAL_CASES[250]["summary"])

        # Casino Plata
        self.assertEqual(GAME_CASINO_PRIZES["silver"][27], 700)
        self.assertEqual(GAME_CASINO_PRIZES["silver"][63], 200)
        self.assertEqual(GAME_CASINO_PRIZES["silver"][147], 2100)

    def test_silver_exclusives_modal_and_shinydex(self):
        """Verifica el modal de exclusivos para Plata (contraparte Oro en dorado y modo shiny)."""
        from tracker.exclusives import get_version_exclusives_context

        silver_game = Game.objects.create(name="Pokémon Silver", slug="silver", generation=2)
        Game.objects.create(name="Pokémon Gold", slug="gold", generation=2)
        johto_dex = Pokedex.objects.create(game=silver_game, name="Pokédex de Johto", slug="johto")
        vulpix = Pokemon.objects.create(national_number=37, name="vulpix", display_name="Vulpix", primary_type="fire")
        PokedexEntry.objects.create(pokedex=johto_dex, pokemon=vulpix, entry_number=125)

        ctx_excl = get_version_exclusives_context(silver_game, johto_dex, set())
        self.assertIsNotNone(ctx_excl)
        self.assertEqual(ctx_excl["counterpart_theme"], "gold")
        self.assertEqual(ctx_excl["own_theme"], "silver")
        self.assertIn("Oro", ctx_excl["counterpart_name"])

        # Probar vista renderizada
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "silver"})
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)

        # En modo Shinydex con cookie
        self.client.cookies["pokedex_shinydex_silver"] = "1"
        res_shiny = self.client.get(url)
        self.assertEqual(res_shiny.status_code, 200)
        self.assertTrue(res_shiny.context["is_shinydex_active"])

    def test_gyarados_and_gen2_obtaining_adjustments(self):
        """Verifica que Gyarados tenga etiqueta de Encuentro Variocolor garantizado, no sea único, y liste todas sus zonas."""
        from tracker.utils import GOLD_SPECIAL_CASES, SILVER_SPECIAL_CASES, CRYSTAL_SPECIAL_CASES

        for g, sc in [("gold", GOLD_SPECIAL_CASES), ("silver", SILVER_SPECIAL_CASES), ("crystal", CRYSTAL_SPECIAL_CASES)]:
            gya = sc[130]
            self.assertEqual(gya["badge_label"], "Encuentro Variocolor")
            self.assertFalse(gya["is_unique"])
            self.assertIn("garantizado", gya["summary"])
            self.assertGreaterEqual(len(gya["locations"]), 3)
            areas = [loc["area"] for loc in gya["locations"]]
            self.assertIn("Lago de la Furia", areas)
            self.assertIn("Ciudad Fucsia", areas)

        # Verificar Caterpie y Weedle en Plata
        self.assertEqual(SILVER_SPECIAL_CASES[10]["badge_label"], "Parque Nacional")
        self.assertNotIn(13, SILVER_SPECIAL_CASES)

        # Verificar que Houndour y Houndoom no estén en GOLD_SPECIAL_CASES como exclusivos
        self.assertNotIn(228, GOLD_SPECIAL_CASES)
        self.assertNotIn(229, GOLD_SPECIAL_CASES)

    def test_crystal_special_cases_and_odd_egg(self):
        """Verifica los casos especiales de Cristal: Huevo Extraño, Suicune estático, Celebi y legendarios."""
        from tracker.utils import GOLD_SPECIAL_CASES, CRYSTAL_SPECIAL_CASES

        # 1. Huevo Extraño exclusivo de Cristal (los 7 bebés Pokémon)
        odd_egg_babies = [172, 173, 174, 236, 238, 239, 240]
        for baby_num in odd_egg_babies:
            self.assertIn(baby_num, CRYSTAL_SPECIAL_CASES)
            case = CRYSTAL_SPECIAL_CASES[baby_num]
            self.assertIn("Huevo Extraño", case["badge_label"])
            self.assertIn("Puño Mareo", case["summary"])

        # 2. Tyrogue en Oro NO debe tener Huevo Extraño
        self.assertNotIn("Huevo Extraño", GOLD_SPECIAL_CASES[236]["summary"])

        # 3. Suicune es estático en Torre Hojalata en Cristal (no errante)
        suicune_case = CRYSTAL_SPECIAL_CASES[245]
        self.assertEqual(suicune_case["badge_label"], "Legendario Estático")
        self.assertIn("Campana Transparente", suicune_case["summary"])
        self.assertIn("Torre Hojalata", suicune_case["locations"][0]["area"])

        # 4. Celebi es capturable legalmente en la Consola Virtual de 3DS en el Encinar
        celebi_case = CRYSTAL_SPECIAL_CASES[251]
        self.assertEqual(celebi_case["badge_label"], "Mítico Capturable")
        self.assertIn("Altar del Encinar", celebi_case["summary"])
        self.assertIn("GS Ball", celebi_case["summary"])

        # 5. Ho-Oh y Lugia a nivel 60 en Cristal
        self.assertIn("nivel 60", CRYSTAL_SPECIAL_CASES[250]["summary"])
        self.assertIn("nivel 60", CRYSTAL_SPECIAL_CASES[249]["summary"])

        # 6. Aves legendarias no nativas en Gen 2 (transferencia desde Gen 1 vía Cápsula del Tiempo)
        for bird_num in [144, 145, 146]:
            self.assertIn(bird_num, CRYSTAL_SPECIAL_CASES)
            self.assertEqual(CRYSTAL_SPECIAL_CASES[bird_num]["type"], "trade")
            self.assertIn("Cápsula del Tiempo", CRYSTAL_SPECIAL_CASES[bird_num]["summary"])

    def test_crystal_exclusives_transfers_and_view(self):
        """Verifica la lógica de exclusivos, transferencias y la vista de la Pokédex de Cristal."""
        from tracker.exclusives import (
            GAME_COUNTERPARTS,
            VERSION_EXCLUSIVES_CATALOG,
            VERSION_TRANSFERS_CATALOG,
            get_version_exclusives_context,
            get_version_transfers_context,
        )

        # 1. Emparejamiento
        self.assertIn("gold", GAME_COUNTERPARTS["crystal"])
        self.assertIn("silver", GAME_COUNTERPARTS["crystal"])

        # 2. Catálogos de exclusivos y transferencias
        # En exclusivos de Cristal solo debe estar Celebi (capturable legal en 3DS VC)
        self.assertEqual(VERSION_EXCLUSIVES_CATALOG["crystal"], [251])
        # Las transferencias corresponden a 18 especies de Gen 1 vía Cápsula del Tiempo
        self.assertEqual(len(VERSION_TRANSFERS_CATALOG["crystal"]), 18)
        self.assertIn(144, VERSION_TRANSFERS_CATALOG["crystal"])  # Articuno
        self.assertIn(145, VERSION_TRANSFERS_CATALOG["crystal"])  # Zapdos
        self.assertIn(146, VERSION_TRANSFERS_CATALOG["crystal"])  # Moltres

        # Catálogo de contrapartes para Cristal (Oro y Plata)
        from tracker.exclusives import THIRD_VERSION_COUNTERPART_EXCLUSIVES
        crystal_counterpart_conf = THIRD_VERSION_COUNTERPART_EXCLUSIVES["crystal"]
        self.assertEqual(crystal_counterpart_conf["counterpart_short_name"], "Oro y Plata")
        self.assertEqual(len(crystal_counterpart_conf["exclusive_nums"]), 10)
        self.assertIn(37, crystal_counterpart_conf["exclusive_nums"])  # Vulpix
        self.assertIn(56, crystal_counterpart_conf["exclusive_nums"])  # Mankey
        self.assertIn(179, crystal_counterpart_conf["exclusive_nums"])  # Mareep

        # 3. Contexto de transferencias para Cristal
        crystal_game = Game.objects.get_or_create(slug="crystal", defaults={"name": "Pokémon Cristal", "generation": 2})[0]
        johto_dex = Pokedex.objects.get_or_create(game=crystal_game, slug="johto", defaults={"name": "Pokédex de Johto"})[0]
        ctx_transfers = get_version_transfers_context(crystal_game, johto_dex, set())
        self.assertIsNotNone(ctx_transfers)
        self.assertTrue(ctx_transfers["has_transfers"])
        self.assertGreaterEqual(ctx_transfers["total"], 1)

        # 4. Contexto de exclusivos para Cristal (referencia a Oro y Plata)
        celebi, _ = Pokemon.objects.get_or_create(
            national_number=251,
            defaults={"name": "celebi", "display_name": "Celebi", "primary_type": "psychic", "secondary_type": "grass"}
        )
        PokedexEntry.objects.get_or_create(pokedex=johto_dex, entry_number=251, defaults={"pokemon": celebi})

        vulpix, _ = Pokemon.objects.get_or_create(
            national_number=37,
            defaults={"name": "vulpix", "display_name": "Vulpix", "primary_type": "fire"}
        )
        PokedexEntry.objects.get_or_create(pokedex=johto_dex, entry_number=125, defaults={"pokemon": vulpix})

        ctx_excl = get_version_exclusives_context(crystal_game, johto_dex, set())
        self.assertIsNotNone(ctx_excl)
        self.assertEqual(ctx_excl["counterpart_short_name"], "Oro y Plata")
        self.assertEqual(ctx_excl["own_total"], 1)  # Solo Celebi
        self.assertGreaterEqual(ctx_excl["counterpart_total"], 1)  # Vulpix
        self.assertEqual(ctx_excl["own_theme"], "crystal")
        self.assertEqual(ctx_excl["counterpart_theme"], "gold_silver")
        self.assertIn("Oro", ctx_excl["counterpart_name"])
        self.assertIn("Plata", ctx_excl["counterpart_name"])

        # 5. Vista HTTP y Shinydex
        url = reverse("tracker:pokedex_default", kwargs={"game_slug": "crystal"})
        res = self.client.get(url)
        self.assertEqual(res.status_code, 200)

        self.client.cookies["pokedex_shinydex_crystal"] = "1"
        res_shiny = self.client.get(url)
        self.assertEqual(res_shiny.status_code, 200)
        self.assertTrue(res_shiny.context["is_shinydex_active"])

    def test_gen2_authentic_gbc_flavor_texts(self):
        """Verifica que las descripciones en español de Oro, Plata y Cristal correspondan fielmente al texto original de GBC."""
        from tracker.utils import resolve_flavor_text, get_cached_flavor_texts

        # 1. Verificar carga de los archivos JSON locales curados
        gold_cache = get_cached_flavor_texts("gold")
        silver_cache = get_cached_flavor_texts("silver")
        crystal_cache = get_cached_flavor_texts("crystal")

        self.assertEqual(len(gold_cache), 251, "Oro debe contener los 251 Pokémon de las dos primeras generaciones")
        self.assertEqual(len(silver_cache), 251, "Plata debe contener los 251 Pokémon de las dos primeras generaciones")
        self.assertEqual(len(crystal_cache), 251, "Cristal debe contener los 251 Pokémon de las dos primeras generaciones")

        # Comprobar que ninguna entrada esté vacía
        for num in range(1, 252):
            key = str(num)
            self.assertTrue(bool(gold_cache.get(key, {}).get("flavor_text_es")), f"Texto vacío en Oro #{num}")
            self.assertTrue(bool(silver_cache.get(key, {}).get("flavor_text_es")), f"Texto vacío en Plata #{num}")
            self.assertTrue(bool(crystal_cache.get(key, {}).get("flavor_text_es")), f"Texto vacío en Cristal #{num}")

        # 2. Verificar Bulbasaur (#1) - textos GBC auténticos
        res_bulba_gold = resolve_flavor_text(1, "gold")
        res_bulba_silver = resolve_flavor_text(1, "silver")
        res_bulba_crystal = resolve_flavor_text(1, "crystal")

        self.assertIn("La semilla de su lomo está llena de nutrientes", res_bulba_gold)
        self.assertIn("Lleva una semilla en su lomo desde que nació", res_bulba_silver)
        self.assertIn("Cuando es joven, crece con los nutrientes que almacena en las semillas", res_bulba_crystal)

        # 3. Verificar Chikorita (#152) - textos GBC auténticos
        res_chiko_gold = resolve_flavor_text(152, "gold")
        res_chiko_silver = resolve_flavor_text(152, "silver")
        res_chiko_crystal = resolve_flavor_text(152, "crystal")

        self.assertIn("Un dulce aroma se desprende de la hoja de su cabeza", res_chiko_gold)
        self.assertIn("Sus hojas aromáticas son capaces de medir la humedad", res_chiko_silver)
        self.assertIn("Le encanta disfrutar del sol. Usa la hoja que tiene en la cabeza", res_chiko_crystal)

        # 4. Verificar Celebi (#251) - textos GBC auténticos
        res_celebi_gold = resolve_flavor_text(251, "gold")
        res_celebi_silver = resolve_flavor_text(251, "silver")
        res_celebi_crystal = resolve_flavor_text(251, "crystal")

        self.assertIn("Este Pokémon vaga por el tiempo", res_celebi_gold)
        self.assertIn("deja tras de sí un huevo traído del futuro", res_celebi_silver)
        self.assertIn("Conocido como el guardián del bosque", res_celebi_crystal)

        # 5. Asegurar que no se utilizan fallbacks modernos (como Let's Go o X/Y)
        self.assertNotIn("A una edad temprana", res_bulba_crystal)

    def test_crystal_animated_sprites_and_modal_integration(self):
        """Verifica la existencia y resolución de sprites animados exclusivos de Cristal en el modal cómic."""
        from django.conf import settings
        from pathlib import Path
        import json

        # 1. Comprobar existencia de archivos locales animados
        anim_dir = Path(settings.MEDIA_ROOT) / "pokemon" / "sprites" / "crystal_animated"
        shiny_anim_dir = Path(settings.MEDIA_ROOT) / "pokemon" / "sprites" / "crystal_animated_shiny"

        self.assertTrue(anim_dir.exists(), "Debe existir directorio crystal_animated")
        self.assertTrue(shiny_anim_dir.exists(), "Debe existir directorio crystal_animated_shiny")

        # Comprobar especies clave: Chikorita (#152) y Celebi (#251)
        for num in [152, 251]:
            normal_file = anim_dir / f"{num}.gif"
            shiny_file = shiny_anim_dir / f"{num}.gif"
            self.assertTrue(normal_file.exists(), f"Sprite animado #{num} debe existir")
            self.assertTrue(shiny_file.exists(), f"Sprite animado shiny #{num} debe existir")
            self.assertGreater(normal_file.stat().st_size, 0)
            self.assertGreater(shiny_file.stat().st_size, 0)

        # 2. Configurar entradas de Pokédex para Cristal y Oro
        crystal_game, _ = Game.objects.get_or_create(slug="crystal", defaults={"name": "Pokémon Cristal", "generation": 2})
        gold_game, _ = Game.objects.get_or_create(slug="gold", defaults={"name": "Pokémon Gold", "generation": 2})

        dex_crys, _ = Pokedex.objects.get_or_create(game=crystal_game, slug="johto", defaults={"name": "Pokédex de Johto"})
        dex_gold, _ = Pokedex.objects.get_or_create(game=gold_game, slug="johto", defaults={"name": "Pokédex de Johto"})

        chiko, _ = Pokemon.objects.get_or_create(
            national_number=152,
            defaults={"name": "chikorita", "display_name": "Chikorita", "primary_type": "grass"}
        )

        entry_crys, _ = PokedexEntry.objects.get_or_create(pokedex=dex_crys, pokemon=chiko, defaults={"entry_number": 1})
        entry_gold, _ = PokedexEntry.objects.get_or_create(pokedex=dex_gold, pokemon=chiko, defaults={"entry_number": 1})

        # 3. Validar propiedades modal_retro_sprite_url y modal_retro_sprite_shiny_url
        self.assertIn("crystal_animated/152.gif", entry_crys.modal_retro_sprite_url)
        self.assertIn("crystal_animated_shiny/152.gif", entry_crys.modal_retro_sprite_shiny_url)

        # En Oro no debe usar GIFs animados sino sus sprites PNG
        self.assertNotIn(".gif", entry_gold.modal_retro_sprite_url)
        self.assertNotIn(".gif", entry_gold.modal_retro_sprite_shiny_url)

        # 4. Validar serialización en modal_data_json
        modal_crys_data = json.loads(entry_crys.modal_data_json)
        self.assertTrue(modal_crys_data["sprite_retro"].endswith("crystal_animated/152.gif"))
        self.assertTrue(modal_crys_data["sprite_retro_shiny"].endswith("crystal_animated_shiny/152.gif"))

        modal_gold_data = json.loads(entry_gold.modal_data_json)
        self.assertFalse(modal_gold_data["sprite_retro"].endswith(".gif"))
        self.assertFalse(modal_gold_data["sprite_retro_shiny"].endswith(".gif"))


