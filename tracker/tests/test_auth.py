from django.test import TestCase, Client
from django.contrib.auth import get_user_model, authenticate
from django.urls import reverse
from tracker.models import Game, Pokedex, UserPokemonCatch
from tracker.forms import HybridLoginForm, UserRegisterForm
from tracker.views import merge_session_catches_to_user

User = get_user_model()


class AuthenticationBackendTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="AshKetchum",
            email="ash@pueblopaleta.com",
            password="PikachuPassword123!"
        )

    def test_authenticate_with_username_exact(self):
        user = authenticate(username="AshKetchum", password="PikachuPassword123!")
        self.assertIsNotNone(user)
        self.assertEqual(user.pk, self.user.pk)

    def test_authenticate_with_username_case_insensitive(self):
        user = authenticate(username="ashketchum", password="PikachuPassword123!")
        self.assertIsNotNone(user)
        self.assertEqual(user.pk, self.user.pk)

    def test_authenticate_with_email_exact(self):
        user = authenticate(username="ash@pueblopaleta.com", password="PikachuPassword123!")
        self.assertIsNotNone(user)
        self.assertEqual(user.pk, self.user.pk)

    def test_authenticate_with_email_case_insensitive(self):
        user = authenticate(username="ASH@PuebloPaleta.COM", password="PikachuPassword123!")
        self.assertIsNotNone(user)
        self.assertEqual(user.pk, self.user.pk)

    def test_authenticate_with_wrong_password(self):
        user = authenticate(username="AshKetchum", password="WrongPassword999!")
        self.assertIsNone(user)

    def test_authenticate_inactive_user(self):
        self.user.is_active = False
        self.user.save()
        user = authenticate(username="AshKetchum", password="PikachuPassword123!")
        self.assertIsNone(user)


class AuthenticationFormsTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="MistyWater",
            email="misty@cerulean.com",
            password="StarmiePassword123!"
        )

    def test_login_form_valid_with_username(self):
        form = HybridLoginForm(data={"identifier": "mistywater", "password": "StarmiePassword123!"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.get_user().pk, self.user.pk)

    def test_login_form_valid_with_email(self):
        form = HybridLoginForm(data={"identifier": "MISTY@cerulean.com", "password": "StarmiePassword123!"})
        self.assertTrue(form.is_valid())
        self.assertEqual(form.get_user().pk, self.user.pk)

    def test_login_form_invalid_credentials(self):
        form = HybridLoginForm(data={"identifier": "mistywater", "password": "wrong"})
        self.assertFalse(form.is_valid())
        self.assertIn("Usuario/correo o contraseña incorrectos", form.errors["__all__"][0])

    def test_register_form_valid(self):
        form = UserRegisterForm(data={
            "username": "BrockGym",
            "email": "brock@pewter.com",
            "password": "OnixPassword123!",
            "password_confirm": "OnixPassword123!",
        })
        self.assertTrue(form.is_valid())
        new_user = form.save()
        self.assertEqual(new_user.username, "BrockGym")
        self.assertEqual(new_user.email, "brock@pewter.com")

    def test_register_form_passwords_mismatch(self):
        form = UserRegisterForm(data={
            "username": "BrockGym",
            "email": "brock@pewter.com",
            "password": "OnixPassword123!",
            "password_confirm": "DifferentPassword123!",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("password_confirm", form.errors)

    def test_register_form_duplicate_username_case_insensitive(self):
        form = UserRegisterForm(data={
            "username": "mistywater",
            "email": "other@cerulean.com",
            "password": "ValidPassword123!",
            "password_confirm": "ValidPassword123!",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("username", form.errors)

    def test_register_form_duplicate_email_case_insensitive(self):
        form = UserRegisterForm(data={
            "username": "DifferentUser",
            "email": "MISTY@CERULEAN.COM",
            "password": "ValidPassword123!",
            "password_confirm": "ValidPassword123!",
        })
        self.assertFalse(form.is_valid())
        self.assertIn("email", form.errors)

    def test_register_form_simple_password_allowed(self):
        # Con la política flexible, una contraseña simple de 8 caracteres es permitida sin validadores de complejidad
        form = UserRegisterForm(data={
            "username": "SimpleTrainer",
            "email": "simple@paleta.com",
            "password": "12345678",
            "password_confirm": "12345678",
        })
        self.assertTrue(form.is_valid())
        user = form.save()
        self.assertTrue(user.check_password("12345678"))

    def test_register_form_password_too_long(self):
        form = UserRegisterForm(data={
            "username": "LongTrainer",
            "email": "long@paleta.com",
            "password": "a" * 33,
            "password_confirm": "a" * 33,
        })
        self.assertFalse(form.is_valid())
        self.assertIn("password", form.errors)

    def test_register_form_password_too_short(self):
        # Menos de 8 caracteres debe ser rechazado
        for short_pwd in ["123", "1234", "1234567"]:
            form = UserRegisterForm(data={
                "username": f"ShortTrainer_{len(short_pwd)}",
                "email": f"short{len(short_pwd)}@paleta.com",
                "password": short_pwd,
                "password_confirm": short_pwd,
            })
            self.assertFalse(form.is_valid())
            self.assertIn("password", form.errors)



class ViewsAndFlowTests(TestCase):
    def setUp(self):
        self.client = Client()
        self.game_red, _ = Game.objects.get_or_create(slug="red", defaults={"name": "Pokémon Red", "generation": 1})
        self.game_crystal, _ = Game.objects.get_or_create(slug="crystal", defaults={"name": "Pokémon Crystal", "generation": 2})
        self.pokedex_red, _ = Pokedex.objects.get_or_create(game=self.game_red, slug="kanto", defaults={"name": "Kanto"})
        self.pokedex_crystal, _ = Pokedex.objects.get_or_create(game=self.game_crystal, slug="johto", defaults={"name": "Johto"})

        self.user = User.objects.create_user(
            username="RedTrainer",
            email="red@indigo.com",
            password="ChampionPassword123!"
        )

    def test_root_renders_auth_portal(self):
        response = self.client.get(reverse("tracker:home"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "tracker/auth.html")
        self.assertContains(response, "Iniciar Sesión")
        self.assertContains(response, "Crear Cuenta")
        self.assertContains(response, "Modo Invitado")

    def test_guest_continue_redirects_to_game_selector(self):
        response = self.client.get(reverse("tracker:guest_continue"))
        self.assertRedirects(response, reverse("tracker:game_selector"))

    def test_login_post_with_email(self):
        response = self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "red@indigo.com",
            "password": "ChampionPassword123!",
        })
        self.assertRedirects(response, reverse("tracker:game_selector"))
        # Verificar que la sesión está autenticada
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

    def test_register_post_creates_and_logs_in(self):
        response = self.client.post(reverse("tracker:home"), {
            "action": "register",
            "username": "BlueRival",
            "email": "blue@oaklabs.com",
            "password": "RivalPassword123!",
            "password_confirm": "RivalPassword123!",
        })
        self.assertRedirects(response, reverse("tracker:game_selector"))
        new_user = User.objects.get(username="BlueRival")
        self.assertEqual(int(self.client.session["_auth_user_id"]), new_user.pk)

    def test_logout_redirects_to_home(self):
        self.client.login(username="RedTrainer", password="ChampionPassword123!")
        # GET debe ser rechazado con 405 Method Not Allowed
        get_res = self.client.get(reverse("tracker:logout"))
        self.assertEqual(get_res.status_code, 405)

        # POST debe cerrar sesión correctamente y redirigir
        response = self.client.post(reverse("tracker:logout"))
        self.assertRedirects(response, reverse("tracker:home"))
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_remember_last_game_visited(self):
        # Visitar Pokémon Cristal registra el juego visitado en sesión
        self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "crystal"}))
        self.assertEqual(self.client.session.get("last_game_slug"), "crystal")

        # El flujo global siempre conduce al selector de juego /games/
        response = self.client.get(reverse("tracker:guest_continue"))
        self.assertRedirects(response, reverse("tracker:game_selector"))


    def test_user_progress_isolation(self):
        user_a = User.objects.create_user(username="TrainerA", password="Password123!")
        user_b = User.objects.create_user(username="TrainerB", password="Password123!")

        # User A catches Bulbasaur (#1)
        UserPokemonCatch.objects.create(
            user=user_a,
            game_slug="red",
            entry_number=1,
            entry_id=1,
            is_caught=True
        )

        # User B catches Charmander (#4)
        UserPokemonCatch.objects.create(
            user=user_b,
            game_slug="red",
            entry_number=4,
            entry_id=4,
            is_caught=True
        )

        # Login as User A and view Red
        self.client.login(username="TrainerA", password="Password123!")
        res_a = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        self.assertEqual(res_a.context["caught_count"], 1)
        self.assertIn(1, res_a.context["caught_entry_ids"])
        self.assertNotIn(4, res_a.context["caught_entry_ids"])

        # Switch to User B
        self.client.login(username="TrainerB", password="Password123!")
        res_b = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        self.assertEqual(res_b.context["caught_count"], 1)
        self.assertIn(4, res_b.context["caught_entry_ids"])
        self.assertNotIn(1, res_b.context["caught_entry_ids"])

    def test_merge_guest_catches_on_registration(self):
        # Un invitado navega y captura a Pikachu (#25)
        self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        session_key = self.client.session.session_key

        UserPokemonCatch.objects.create(
            session_key=session_key,
            game_slug="red",
            entry_number=25,
            entry_id=25,
            is_caught=True
        )

        # El invitado decide registrarse
        self.client.post(reverse("tracker:home"), {
            "action": "register",
            "username": "YellowTrainer",
            "email": "yellow@viridian.com",
            "password": "PikaPikaPassword123!",
            "password_confirm": "PikaPikaPassword123!",
        })

        new_user = User.objects.get(username="YellowTrainer")
        # Verificar que la captura anónima ahora pertenece a YellowTrainer
        user_catches = UserPokemonCatch.objects.filter(user=new_user, game_slug="red", entry_number=25)
        self.assertTrue(user_catches.exists())
        self.assertTrue(user_catches.first().is_caught)

        # Verificar que no quedan capturas anónimas para esa sesión
        anon_remaining = UserPokemonCatch.objects.filter(session_key=session_key, user__isnull=True)
        self.assertEqual(anon_remaining.count(), 0)

    def test_check_username_available(self):
        res = self.client.get(reverse("tracker:check_username"), {"username": "ProfOak"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data["available"])
        self.assertTrue(data["valid_format"])

    def test_check_username_taken_case_insensitive(self):
        res = self.client.get(reverse("tracker:check_username"), {"username": "redtrainer"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertFalse(data["available"])
        self.assertTrue(data["valid_format"])
        self.assertIn("ya no está disponible", data["message"])

    def test_check_username_too_short(self):
        res = self.client.get(reverse("tracker:check_username"), {"username": "pk"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertFalse(data["available"])
        self.assertFalse(data["valid_format"])
        self.assertIn("al menos 3 caracteres", data["message"])

    def test_check_username_invalid_chars(self):
        res = self.client.get(reverse("tracker:check_username"), {"username": "red kanto!"})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertFalse(data["available"])
        self.assertFalse(data["valid_format"])
        self.assertIn("Solo se permiten letras", data["message"])

    def test_merge_guest_catches_handles_corrupt_entries_gracefully(self):
        """Asegura que capturas anónimas corruptas (entry_number=0 o game_slug vacía) no rompan el login."""
        self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        session_key = self.client.session.session_key

        # Simular registro corrupto / huérfano con entry_number=0
        UserPokemonCatch.objects.create(
            session_key=session_key,
            game_slug="",
            entry_number=0,
            entry_id=0,
            is_caught=False
        )
        # Y una captura legítima
        UserPokemonCatch.objects.create(
            session_key=session_key,
            game_slug="red",
            entry_number=1,
            entry_id=1,
            is_caught=True
        )

        # Login con usuario existente
        response = self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "redtrainer",
            "password": "ChampionPassword123!",
        })
        self.assertEqual(response.status_code, 302)
        # La captura legítima se transfirió
        self.assertTrue(UserPokemonCatch.objects.filter(user=self.user, game_slug="red", entry_number=1, is_caught=True).exists())
        # La captura corrupta fue descartada
        self.assertFalse(UserPokemonCatch.objects.filter(session_key=session_key).exists())

    def test_login_brute_force_lockout_after_5_failed_attempts(self):
        """Verifica que tras 5 intentos fallidos de login, la cuenta/IP quede bloqueada temporalmente."""
        from django.core.cache import cache
        cache.clear()

        # Realizar 4 intentos fallidos
        for i in range(4):
            res = self.client.post(reverse("tracker:home"), {
                "action": "login",
                "identifier": "redtrainer",
                "password": f"WrongPass{i}",
            })
            self.assertEqual(res.status_code, 200)
            self.assertIn("Usuario/correo o contraseña incorrectos", res.content.decode("utf-8"))

        # El 5to intento fallido activa el bloqueo
        res_5 = self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "redtrainer",
            "password": "WrongPass5",
        })
        self.assertEqual(res_5.status_code, 200)

        # El 6to intento debe estar bloqueado incluso con contraseña correcta
        res_6 = self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "redtrainer",
            "password": "ChampionPassword123!",
        })
        self.assertEqual(res_6.status_code, 200)
        self.assertIn("Demasiados intentos fallidos", res_6.content.decode("utf-8"))

        cache.clear()

    def test_next_url_open_redirect_prevention(self):
        """Verifica que cadenas maliciosas en el parámetro 'next' sean neutralizadas."""
        # URLs maliciosas con barras invertidas o externas
        malicious_urls = [
            "/\\evil.com",
            "//evil.com",
            "http://evil.com/phishing",
            "https://evil.com",
            "javascript:alert(1)",
        ]
        for bad_url in malicious_urls:
            res = self.client.get(f"/?next={bad_url}")
            self.assertEqual(res.status_code, 200)
            # El target_url debe haber sido saneado al selector de juegos por defecto
            self.assertEqual(res.context["target_url"], reverse("tracker:game_selector"))

        # URL interna legítima debe ser aceptada
        valid_res = self.client.get("/?next=/crystal/")
        self.assertEqual(valid_res.status_code, 200)
        self.assertEqual(valid_res.context["target_url"], "/crystal/")

    def test_check_username_rate_limiting(self):
        """Verifica que el endpoint check_username responda HTTP 429 tras superar el límite de 20 req/min."""
        from django.core.cache import cache
        cache.clear()

        # Realizar 20 consultas permitidas
        for i in range(20):
            res = self.client.get(reverse("tracker:check_username"), {"username": f"trainer_{i}"})
            self.assertEqual(res.status_code, 200)

        # La consulta 21 debe retornar 429 Too Many Requests
        res_blocked = self.client.get(reverse("tracker:check_username"), {"username": "trainer_over_limit"})
        self.assertEqual(res_blocked.status_code, 429)
        data = res_blocked.json()
        self.assertFalse(data["available"])
        self.assertIn("Demasiadas consultas", data["message"])

        cache.clear()


class ProfileAndTwoFactorTests(TestCase):
    def setUp(self):
        from django.core.cache import cache
        cache.clear()
        self.client = Client()
        self.game_red, _ = Game.objects.get_or_create(slug="red", defaults={"name": "Pokémon Red", "generation": 1})
        self.pokedex_red, _ = Pokedex.objects.get_or_create(game=self.game_red, slug="kanto", defaults={"name": "Kanto"})
        self.user = User.objects.create_user(
            username="Gatoz",
            email="gatoz@example.com",
            password="TrainerPassword123!",
        )
        self.other_user = User.objects.create_user(
            username="BrockPewter",
            email="brock@example.com",
            password="OtherPassword123!",
        )

    def test_profile_requires_login(self):
        res = self.client.get(reverse("tracker:profile"))
        self.assertRedirects(res, f"{reverse('tracker:login')}?next={reverse('tracker:profile')}")

    def test_header_and_game_selector_link_to_profile_and_use_uid_storage(self):
        self.client.login(username="Gatoz", password="TrainerPassword123!")

        hub_res = self.client.get(reverse("tracker:game_selector"))
        self.assertEqual(hub_res.status_code, 200)
        hub_html = hub_res.content.decode("utf-8")
        self.assertIn(f'href="{reverse("tracker:profile")}"', hub_html)
        self.assertNotIn('hidden sm:flex h-9 items-center gap-2 bg-slate-800', hub_html)

        dex_res = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        self.assertEqual(dex_res.status_code, 200)
        dex_html = dex_res.content.decode("utf-8")
        self.assertIn(f'href="{reverse("tracker:profile")}"', dex_html)
        self.assertIn("pokedex_notifications_uid_", dex_html)

    def test_update_username_success_and_preserves_catches(self):
        UserPokemonCatch.objects.create(
            user=self.user,
            game_slug="red",
            entry_number=25,
            entry_id=25,
            is_caught=True,
        )
        self.client.login(username="Gatoz", password="TrainerPassword123!")

        res_same = self.client.get(reverse("tracker:check_username"), {"username": "Gatoz"})
        self.assertFalse(res_same.json()["available"])
        self.assertTrue(res_same.json().get("is_current"))

        res_case = self.client.get(reverse("tracker:check_username"), {"username": "gatoz"})
        self.assertTrue(res_case.json()["available"])

        res = self.client.post(reverse("tracker:profile"), {
            "action": "update_username",
            "username": "Gatoz_Champion",
            "current_password": "TrainerPassword123!",
        })
        self.assertRedirects(res, f"{reverse('tracker:profile')}#cuenta-nombre")

        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "Gatoz_Champion")
        self.assertTrue(
            UserPokemonCatch.objects.filter(user=self.user, game_slug="red", entry_number=25, is_caught=True).exists()
        )

    def test_update_username_rejects_taken_or_wrong_password(self):
        self.client.login(username="Gatoz", password="TrainerPassword123!")

        res_taken = self.client.post(reverse("tracker:profile"), {
            "action": "update_username",
            "username": "brockpewter",
            "current_password": "TrainerPassword123!",
        })
        self.assertEqual(res_taken.status_code, 200)
        self.assertIn("ya está registrado por otro usuario", res_taken.content.decode("utf-8"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.username, "Gatoz")

        res_bad_pwd = self.client.post(reverse("tracker:profile"), {
            "action": "update_username",
            "username": "NewValidName",
            "current_password": "WrongPassword!",
        })
        self.assertEqual(res_bad_pwd.status_code, 200)
        self.assertIn("contraseña actual ingresada es incorrecta", res_bad_pwd.content.decode("utf-8"))

    def test_update_email_direct_and_locked_domain_section(self):
        self.client.login(username="Gatoz", password="TrainerPassword123!")

        page = self.client.get(reverse("tracker:profile"))
        page_html = page.content.decode("utf-8")
        self.assertIn("Verificación de Correo por Dominio", page_html)
        self.assertIn('aria-disabled="true"', page_html)

        res_dup = self.client.post(reverse("tracker:profile"), {
            "action": "update_email",
            "email": "BROCK@example.com",
            "current_password": "TrainerPassword123!",
        })
        self.assertEqual(res_dup.status_code, 200)
        self.assertIn("Ya existe otra cuenta registrada con este correo", res_dup.content.decode("utf-8"))

        res_ok = self.client.post(reverse("tracker:profile"), {
            "action": "update_email",
            "email": "nuevo_gatoz@example.com",
            "current_password": "TrainerPassword123!",
        })
        self.assertRedirects(res_ok, f"{reverse('tracker:profile')}#cuenta-correo")
        self.user.refresh_from_db()
        self.assertEqual(self.user.email, "nuevo_gatoz@example.com")

        self.client.logout()
        login_res = self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "nuevo_gatoz@example.com",
            "password": "TrainerPassword123!",
        })
        self.assertRedirects(login_res, reverse("tracker:game_selector"))

    def test_update_password_keeps_session_active(self):
        self.client.login(username="Gatoz", password="TrainerPassword123!")

        res = self.client.post(reverse("tracker:profile"), {
            "action": "update_password",
            "current_password": "TrainerPassword123!",
            "new_password": "NewChampion99!",
            "new_password_confirm": "NewChampion99!",
        })
        self.assertRedirects(res, f"{reverse('tracker:profile')}#seguridad-password")
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("NewChampion99!"))

    def test_totp_setup_login_backup_code_and_disable_flow(self):
        import pyotp
        from tracker.models import get_user_profile
        from tracker.security import decrypt_totp_secret

        self.client.login(username="Gatoz", password="TrainerPassword123!")

        start_res = self.client.post(reverse("tracker:profile"), {"action": "start_2fa"})
        self.assertRedirects(start_res, f"{reverse('tracker:profile')}#seguridad-2fa")
        setup_secret = self.client.session.get("setup_2fa_secret")
        self.assertTrue(setup_secret)

        setup_page = self.client.get(reverse("tracker:profile"))
        self.assertIn("data:image/svg+xml;base64,", setup_page.content.decode("utf-8"))

        totp = pyotp.TOTP(setup_secret)
        confirm_res = self.client.post(reverse("tracker:profile"), {
            "action": "confirm_2fa",
            "code": totp.now(),
            "current_password": "TrainerPassword123!",
        }, follow=True)
        self.assertRedirects(confirm_res, f"{reverse('tracker:profile')}#seguridad-2fa")

        profile = get_user_profile(self.user)
        self.assertTrue(profile.two_factor_enabled)
        self.assertTrue(profile.totp_secret.startswith("enc1:"))
        self.assertEqual(decrypt_totp_secret(profile.totp_secret), setup_secret)
        self.assertEqual(len(profile.backup_codes), 8)

        # Códigos de respaldo visibles una sola vez tras activación, ocultos al recargar
        confirm_html = confirm_res.content.decode("utf-8")
        self.assertIn("Códigos de Respaldo", confirm_html)
        self.assertIn('id="backup-codes-grid"', confirm_html)
        self.assertIn('id="btn-copy-backup-codes"', confirm_html)
        self.assertIn('id="btn-download-backup-codes"', confirm_html)
        after_enable_page = self.client.get(reverse("tracker:profile"))
        after_enable_html = after_enable_page.content.decode("utf-8")
        self.assertNotIn('id="backup-codes-grid"', after_enable_html)
        self.assertNotIn('id="btn-copy-backup-codes"', after_enable_html)
        self.assertNotIn('id="btn-download-backup-codes"', after_enable_html)

        regen_res = self.client.post(reverse("tracker:profile"), {
            "action": "regenerate_backup_codes",
            "code": totp.now(),
            "current_password": "TrainerPassword123!",
        })
        self.assertRedirects(regen_res, f"{reverse('tracker:profile')}#seguridad-2fa", fetch_redirect_response=False)
        plain_backup_codes = list(self.client.session.get("just_generated_backup_codes", []))
        self.assertEqual(len(plain_backup_codes), 8)
        regen_page = self.client.get(reverse("tracker:profile"))
        regen_html = regen_page.content.decode("utf-8")
        self.assertIn('id="backup-codes-grid"', regen_html)
        self.assertIn('id="btn-copy-backup-codes"', regen_html)
        self.assertIn('id="btn-download-backup-codes"', regen_html)

        self.client.logout()
        self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        guest_skey = self.client.session.session_key
        UserPokemonCatch.objects.create(
            session_key=guest_skey,
            game_slug="red",
            entry_number=7,
            entry_id=7,
            is_caught=True,
        )

        step1 = self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "Gatoz",
            "password": "TrainerPassword123!",
        })
        self.assertRedirects(step1, f"{reverse('tracker:login')}?step=2fa")
        self.assertNotIn("_auth_user_id", self.client.session)
        self.assertEqual(self.client.session.get("pending_2fa_user_id"), self.user.pk)

        used_backup = plain_backup_codes[0]
        step2 = self.client.post(reverse("tracker:home"), {
            "action": "verify_2fa",
            "code": used_backup,
        })
        self.assertRedirects(step2, reverse("tracker:game_selector"))
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

        self.assertTrue(
            UserPokemonCatch.objects.filter(user=self.user, game_slug="red", entry_number=7, is_caught=True).exists()
        )
        profile.refresh_from_db()
        self.assertEqual(len(profile.backup_codes), 7)

        self.client.logout()
        self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "Gatoz",
            "password": "TrainerPassword123!",
        })
        reuse_res = self.client.post(reverse("tracker:home"), {
            "action": "verify_2fa",
            "code": used_backup,
        })
        self.assertEqual(reuse_res.status_code, 200)
        self.assertIn("Código inválido o expirado", reuse_res.content.decode("utf-8"))

        ok_res = self.client.post(reverse("tracker:home"), {
            "action": "verify_2fa",
            "code": totp.now(),
        })
        self.assertRedirects(ok_res, reverse("tracker:game_selector"))

        disable_res = self.client.post(reverse("tracker:profile"), {
            "action": "disable_2fa",
            "code": totp.now(),
            "current_password": "TrainerPassword123!",
        })
        self.assertRedirects(disable_res, f"{reverse('tracker:profile')}#seguridad-2fa")
        profile.refresh_from_db()
        self.assertFalse(profile.two_factor_enabled)
        self.assertEqual(profile.totp_secret, "")
        self.assertEqual(profile.backup_codes, [])

    def test_2fa_bruteforce_lockout(self):
        from django.core.cache import cache
        from tracker.models import get_user_profile
        from tracker.security import encrypt_totp_secret, generate_totp_secret

        cache.clear()
        profile = get_user_profile(self.user)
        profile.totp_secret = encrypt_totp_secret(generate_totp_secret())
        profile.two_factor_enabled = True
        profile.save()

        self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "Gatoz",
            "password": "TrainerPassword123!",
        })

        for _ in range(5):
            self.client.post(reverse("tracker:home"), {
                "action": "verify_2fa",
                "code": "000000",
            })

        locked_res = self.client.post(reverse("tracker:home"), {
            "action": "verify_2fa",
            "code": "000000",
        })
        self.assertEqual(locked_res.status_code, 200)
        self.assertIn("Demasiados intentos fallidos de verificación 2FA", locked_res.content.decode("utf-8"))
        cache.clear()

    def test_profile_square_nav_and_notification_filtering(self):
        # Iniciar sesión vía POST genera mensaje con tag 'notification welcome'
        self.client.post(reverse("tracker:home"), {
            "action": "login",
            "identifier": "Gatoz",
            "password": "TrainerPassword123!",
        })
        res = self.client.get(reverse("tracker:profile"))
        self.assertEqual(res.status_code, 200)
        html = res.content.decode("utf-8")

        # Banda centrada con los 4 botones cuadrados
        self.assertIn('id="profile-nav-account"', html)
        self.assertIn('id="profile-nav-preferences"', html)
        self.assertIn('id="profile-nav-pokedex"', html)
        self.assertIn('id="profile-nav-delete-account"', html)

        # El mensaje de campanita ('notification') no debe renderizarse en el perfil
        self.assertNotIn("¡Bienvenido, Entrenador Gatoz!", html)

        # Campos de nuevo nombre y nuevo correo deben iniciar vacíos (sin initial)
        self.assertNotIn('value="Gatoz"', html)
        self.assertNotIn('value="gatoz@example.com"', html)

        # Un fallo en formulario define error_section para auto-scroll
        bad_res = self.client.post(reverse("tracker:profile"), {
            "action": "update_username",
            "username": "brockpewter",
            "current_password": "TrainerPassword123!",
        })
        self.assertEqual(bad_res.status_code, 200)
        self.assertEqual(bad_res.context["error_section"], "cuenta-nombre")

    def test_profile_preferences_tab_sound_manager_and_disabled_theme(self):
        from tracker.models import get_user_profile

        self.client.login(username="Gatoz", password="TrainerPassword123!")
        res = self.client.get(reverse("tracker:profile"))
        self.assertEqual(res.status_code, 200)
        html = res.content.decode("utf-8")

        # Botón de Preferencias habilitado y panel presente
        self.assertIn('id="profile-nav-preferences"', html)
        self.assertIn('aria-controls="profile-panel-preferences"', html)
        self.assertIn('id="profile-panel-preferences"', html)
        self.assertIn('id="preferencias-sonido"', html)
        self.assertIn('id="id_sound_muted"', html)
        self.assertIn('id="id_master_volume"', html)
        self.assertIn('id="id_cries_volume"', html)
        self.assertIn('id="btn-test-pokemon-cry"', html)
        self.assertIn("Guardar Cambios", html)

        # Apartado de modo de color activo con Claro, Oscuro y Sistema (Claro por defecto)
        self.assertIn('id="preferencias-tema"', html)
        self.assertIn('id="theme-preferences-form"', html)
        self.assertIn('id="id_theme_light"', html)
        self.assertIn('id="id_theme_dark"', html)
        self.assertIn('id="id_theme_system"', html)
        self.assertIn('id="btn-reset-theme-pref"', html)
        self.assertIn('var serverTheme = "light";', html)

        # Guardar modo oscuro vía POST tradicional
        theme_save_res = self.client.post(reverse("tracker:profile"), {
            "action": "update_theme_preferences",
            "theme": "dark",
        })
        self.assertRedirects(theme_save_res, f"{reverse('tracker:profile')}#preferencias-tema")
        self.assertEqual(get_user_profile(self.user).get_theme_preference(), "dark")

        # Guardar preferencias de sonido válidas (conserva theme="dark")
        save_res = self.client.post(reverse("tracker:profile"), {
            "action": "update_sound_preferences",
            "muted": "on",
            "master_volume": "80",
            "cries_volume": "35",
        })
        self.assertRedirects(save_res, f"{reverse('tracker:profile')}#preferencias-sonido")

        profile = get_user_profile(self.user)
        self.assertEqual(profile.get_theme_preference(), "dark")
        sound_prefs = profile.get_sound_preferences()
        self.assertTrue(sound_prefs["muted"])
        self.assertEqual(sound_prefs["master_volume"], 80)
        self.assertEqual(sound_prefs["cries_volume"], 35)
        self.assertEqual(sound_prefs["music_volume"], 50)
        self.assertEqual(sound_prefs["sfx_volume"], 70)

        # Las preferencias de sonido y tema se inyectan en Pokédex, Hub y Login
        dex_res = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        self.assertEqual(dex_res.status_code, 200)
        dex_html = dex_res.content.decode("utf-8")
        self.assertIn('id="pokedex-user-audio-prefs"', dex_html)
        self.assertIn('"cries_volume": 35', dex_html)
        self.assertIn('var serverTheme = "dark";', dex_html)
        self.assertIn('data-theme-quick-toggle', dex_html)
        solrock_idx = dex_html.find('/media/pokemon/icons/bdsp/small/338.png')
        lunatone_idx = dex_html.find('/media/pokemon/icons/bdsp/small/337.png')
        self.assertNotEqual(solrock_idx, -1)
        self.assertNotEqual(lunatone_idx, -1)
        self.assertLess(solrock_idx, lunatone_idx)

        hub_res = self.client.get(reverse("tracker:game_selector"))
        hub_html = hub_res.content.decode("utf-8")
        self.assertIn('var serverTheme = "dark";', hub_html)
        self.assertIn('data-theme-quick-toggle', hub_html)
        self.assertIn('data-theme-quick-toggle', html)

        auth_res = self.client.get(reverse("tracker:home"))
        self.assertIn('var serverTheme = "dark";', auth_res.content.decode("utf-8"))

        # Validación de rango inválido mantiene pestaña Preferencias activa
        invalid_res = self.client.post(reverse("tracker:profile"), {
            "action": "update_sound_preferences",
            "master_volume": "150",
            "cries_volume": "-10",
        })
        self.assertEqual(invalid_res.status_code, 200)
        self.assertEqual(invalid_res.context["error_section"], "preferencias-sonido")
        self.assertEqual(invalid_res.context["initial_profile_tab"], "preferences")
        self.assertIn("El volumen maestro debe estar entre 0 y 100.", invalid_res.content.decode("utf-8"))

    def test_profile_async_ajax_updates_across_all_sections(self):
        import pyotp
        from tracker.models import get_user_profile

        self.client.login(username="Gatoz", password="TrainerPassword123!")
        ajax_headers = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

        # 1. Nombre de entrenador vía AJAX (éxito y error)
        bad_user_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_username",
                "username": "BrockPewter",
                "current_password": "TrainerPassword123!",
            },
            **ajax_headers,
        )
        self.assertEqual(bad_user_res.status_code, 400)
        bad_user_data = bad_user_res.json()
        self.assertFalse(bad_user_data["ok"])
        self.assertEqual(bad_user_data["sectionId"], "cuenta-nombre")
        self.assertIn("ya está registrado", bad_user_data["sectionHtml"])

        ok_user_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_username",
                "username": "Gatoz_Kalos",
                "current_password": "TrainerPassword123!",
            },
            **ajax_headers,
        )
        self.assertEqual(ok_user_res.status_code, 200)
        ok_user_data = ok_user_res.json()
        self.assertTrue(ok_user_data["ok"])
        self.assertEqual(ok_user_data["header"]["username"], "Gatoz_Kalos")
        self.assertEqual(ok_user_data["header"]["initial"], "G")
        self.assertIn('data-current-username="Gatoz_Kalos"', ok_user_data["sectionHtml"])

        # 2. Correo electrónico vía AJAX
        ok_email_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_email",
                "email": "kalos@example.com",
                "current_password": "TrainerPassword123!",
            },
            **ajax_headers,
        )
        self.assertEqual(ok_email_res.status_code, 200)
        ok_email_data = ok_email_res.json()
        self.assertTrue(ok_email_data["ok"])
        self.assertEqual(ok_email_data["sectionId"], "cuenta-correo")
        self.assertEqual(ok_email_data["header"]["email"], "kalos@example.com")
        self.assertIn("kalos@example.com", ok_email_data["sectionHtml"])

        # 3. Contraseña vía AJAX mantiene la sesión activa
        ok_pwd_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_password",
                "current_password": "TrainerPassword123!",
                "new_password": "NewKalosPassword456!",
                "new_password_confirm": "NewKalosPassword456!",
            },
            **ajax_headers,
        )
        self.assertEqual(ok_pwd_res.status_code, 200)
        self.assertTrue(ok_pwd_res.json()["ok"])
        self.assertEqual(int(self.client.session["_auth_user_id"]), self.user.pk)

        # 4. Flujo completo 2FA vía AJAX (iniciar -> confirmar -> regenerar -> desactivar)
        start_res = self.client.post(
            reverse("tracker:profile"),
            {"action": "start_2fa"},
            **ajax_headers,
        )
        self.assertEqual(start_res.status_code, 200)
        start_data = start_res.json()
        self.assertTrue(start_data["ok"])
        self.assertEqual(start_data["sectionId"], "seguridad-2fa")
        self.assertIn("totp-manual-secret", start_data["sectionHtml"])

        setup_secret = self.client.session.get("setup_2fa_secret")
        totp = pyotp.TOTP(setup_secret)

        bad_confirm_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "confirm_2fa",
                "code": "000000",
                "current_password": "NewKalosPassword456!",
            },
            **ajax_headers,
        )
        self.assertEqual(bad_confirm_res.status_code, 400)
        self.assertFalse(bad_confirm_res.json()["ok"])
        self.assertIn("El código de 6 dígitos no coincide", bad_confirm_res.json()["sectionHtml"])

        ok_confirm_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "confirm_2fa",
                "code": totp.now(),
                "current_password": "NewKalosPassword456!",
            },
            **ajax_headers,
        )
        self.assertEqual(ok_confirm_res.status_code, 200)
        ok_confirm_data = ok_confirm_res.json()
        self.assertTrue(ok_confirm_data["ok"])
        self.assertTrue(ok_confirm_data["header"]["twoFactorEnabled"])
        self.assertIn('id="btn-copy-backup-codes"', ok_confirm_data["sectionHtml"])
        self.assertIn('id="btn-download-backup-codes"', ok_confirm_data["sectionHtml"])

        disable_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "disable_2fa",
                "code": totp.now(),
                "current_password": "NewKalosPassword456!",
            },
            **ajax_headers,
        )
        self.assertEqual(disable_res.status_code, 200)
        self.assertFalse(disable_res.json()["header"]["twoFactorEnabled"])

        # 5. Gestor de sonido vía AJAX
        bad_sound_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_sound_preferences",
                "master_volume": "200",
                "cries_volume": "40",
            },
            **ajax_headers,
        )
        self.assertEqual(bad_sound_res.status_code, 400)
        self.assertFalse(bad_sound_res.json()["ok"])

        ok_sound_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_sound_preferences",
                "master_volume": "90",
                "cries_volume": "45",
            },
            **ajax_headers,
        )
        self.assertEqual(ok_sound_res.status_code, 200)
        ok_sound_data = ok_sound_res.json()
        self.assertTrue(ok_sound_data["ok"])
        self.assertEqual(ok_sound_data["sectionId"], "preferencias-sonido")
        self.assertEqual(ok_sound_data["soundPrefs"]["master_volume"], 90)
        self.assertEqual(ok_sound_data["soundPrefs"]["cries_volume"], 45)
        self.assertFalse(ok_sound_data["soundPrefs"]["muted"])
        self.assertEqual(get_user_profile(self.user).get_sound_preferences()["cries_volume"], 45)

        # 6. Modo de color (Claro / Oscuro / Sistema) vía AJAX
        bad_theme_res = self.client.post(
            reverse("tracker:profile"),
            {"action": "update_theme_preferences", "theme": "neon"},
            **ajax_headers,
        )
        self.assertEqual(bad_theme_res.status_code, 400)
        self.assertFalse(bad_theme_res.json()["ok"])
        self.assertEqual(bad_theme_res.json()["sectionId"], "preferencias-tema")

        ok_theme_res = self.client.post(
            reverse("tracker:profile"),
            {"action": "update_theme_preferences", "theme": "system"},
            **ajax_headers,
        )
        self.assertEqual(ok_theme_res.status_code, 200)
        ok_theme_data = ok_theme_res.json()
        self.assertTrue(ok_theme_data["ok"])
        self.assertEqual(ok_theme_data["sectionId"], "preferencias-tema")
        self.assertEqual(ok_theme_data["themePref"], "system")
        self.assertEqual(get_user_profile(self.user).get_theme_preference(), "system")
        self.assertEqual(get_user_profile(self.user).get_sound_preferences()["cries_volume"], 45)

        # Confirmar que no quedaron mensajes flash acumulados tras peticiones AJAX
        get_after = self.client.get(reverse("tracker:profile"))
        self.assertNotIn("Preferencias de sonido guardadas correctamente.", get_after.content.decode("utf-8"))
        self.assertNotIn("Modo de color actualizado correctamente.", get_after.content.decode("utf-8"))

    def test_profile_pokedex_section_visibility_filters_and_release_confirmation(self):
        from django.core.cache import cache
        from tracker.models import Game, Pokedex, get_user_profile

        red, _ = Game.objects.get_or_create(slug="red", defaults={"name": "Pokémon Rojo", "generation": 1})
        Pokedex.objects.get_or_create(
            game=red, slug="kanto", defaults={"name": "Pokédex de Kanto", "is_national": False}
        )
        blue, _ = Game.objects.get_or_create(slug="blue", defaults={"name": "Pokémon Azul", "generation": 1})
        Pokedex.objects.get_or_create(
            game=blue, slug="kanto", defaults={"name": "Pokédex de Kanto", "is_national": False}
        )
        emerald, _ = Game.objects.get_or_create(
            slug="emerald", defaults={"name": "Pokémon Esmeralda", "generation": 3}
        )
        Pokedex.objects.get_or_create(
            game=emerald, slug="hoenn", defaults={"name": "Pokédex de Hoenn", "is_national": False}
        )
        Pokedex.objects.get_or_create(
            game=emerald, slug="national", defaults={"name": "Pokédex Nacional", "is_national": True}
        )
        cache.delete("all_games_catalog")

        self.client.login(username="Gatoz", password="TrainerPassword123!")
        ajax_headers = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

        # 1. Sección Pokédex habilitada en perfil
        profile_res = self.client.get(reverse("tracker:profile"))
        self.assertEqual(profile_res.status_code, 200)
        profile_html = profile_res.content.decode("utf-8")
        self.assertIn('id="profile-nav-pokedex"', profile_html)
        self.assertIn('aria-controls="profile-panel-pokedex"', profile_html)
        self.assertNotIn('id="profile-nav-pokedex"\n                    disabled', profile_html)
        self.assertIn('id="pokedex-juegos"', profile_html)
        self.assertIn('id="btn-pokedex-toggle-all-gens"', profile_html)
        self.assertIn('id="pokedex-gen-panel-1"', profile_html)
        self.assertIn('data-pokedex-gen-collapse="1"', profile_html)
        self.assertIn('data-pokedex-gen-counter="1"', profile_html)
        self.assertIn('/media/pokemon/icons/gen8/10022.png', profile_html)
        self.assertIn('/media/pokemon/icons/gen8/10023.png', profile_html)
        self.assertIn('id="pokedex-filtros"', profile_html)
        self.assertIn('id="pokedex-capturas"', profile_html)

        # 2. No permitir ocultar todos los juegos disponibles
        empty_games_res = self.client.post(
            reverse("tracker:profile"),
            {"action": "update_pokedex_games"},
            **ajax_headers,
        )
        self.assertEqual(empty_games_res.status_code, 400)
        empty_data = empty_games_res.json()
        self.assertFalse(empty_data["ok"])
        self.assertEqual(empty_data["sectionId"], "pokedex-juegos")
        self.assertIn("al menos un juego visible", empty_data["message"])

        # POST tradicional con 0 juegos mantiene pestaña Pokédex activa
        empty_post_res = self.client.post(
            reverse("tracker:profile"),
            {"action": "update_pokedex_games"},
        )
        self.assertEqual(empty_post_res.status_code, 200)
        self.assertEqual(empty_post_res.context["initial_profile_tab"], "pokedex")
        self.assertEqual(empty_post_res.context["error_section"], "pokedex-juegos")

        # 3. Ocultar 'red' y activar ocultar juegos 'Próximamente'
        all_db_slugs = list(Game.objects.values_list("slug", flat=True))
        visible_without_red = [s for s in all_db_slugs if s != "red"]
        hide_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_pokedex_games",
                "visible_games": visible_without_red,
                "hide_upcoming_games": "on",
            },
            **ajax_headers,
        )
        self.assertEqual(hide_res.status_code, 200)
        hide_data = hide_res.json()
        self.assertTrue(hide_data["ok"])
        self.assertEqual(hide_data["pokedexPrefs"]["hidden_games"], ["red"])
        self.assertTrue(hide_data["pokedexPrefs"]["hide_upcoming_games"])

        # Game Hub oculta 'red' y oculta tarjetas 'Próximamente' (ej. 'scarlet')
        hub_res = self.client.get(reverse("tracker:game_selector"))
        self.assertEqual(hub_res.status_code, 200)
        hub_html = hub_res.content.decode("utf-8")
        self.assertNotIn('id="card-game-red"', hub_html)
        self.assertNotIn('id="card-game-scarlet"', hub_html)
        self.assertIn('id="card-game-blue"', hub_html)
        self.assertIn('id="card-game-emerald"', hub_html)

        # Selector del header en /blue/ tampoco muestra 'red'
        blue_res = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "blue"}))
        self.assertEqual(blue_res.status_code, 200)
        self.assertNotIn('data-game-option="red"', blue_res.content.decode("utf-8"))

        # Acceso directo por URL o API a juego oculto ('red') queda bloqueado (404) solo para este usuario
        hidden_dex_res = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"}))
        self.assertEqual(hidden_dex_res.status_code, 404)
        hidden_stones_res = self.client.get(reverse("tracker:catalog_stones_api", kwargs={"game_slug": "red"}))
        self.assertEqual(hidden_stones_res.status_code, 404)
        hidden_catch_res = self.client.post(
            reverse("tracker:toggle_catch"),
            data='{"entry_id": 1, "game_slug": "red", "is_national": false}',
            content_type="application/json",
        )
        self.assertEqual(hidden_catch_res.status_code, 404)

        # Otro usuario sí ve 'red' normalmente
        other_client = self.client.__class__()
        other_client.login(username="BrockPewter", password="TrainerPassword123!")
        self.assertEqual(
            other_client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "red"})).status_code,
            200,
        )

        # 4. Desactivar persistencia de filtros + activar siempre Regional al recargar
        filters_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "update_pokedex_filters",
                "always_start_regional": "on",
            },
            **ajax_headers,
        )
        self.assertEqual(filters_res.status_code, 200)
        filters_data = filters_res.json()
        self.assertFalse(filters_data["pokedexPrefs"]["persist_filters"])
        self.assertTrue(filters_data["pokedexPrefs"]["always_start_regional"])

        # Recargar Nacional con always_start_regional=True redirige a Regional
        nat_reload = self.client.get(
            reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"})
        )
        self.assertRedirects(nat_reload, reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"}))

        # Cambiar a Nacional vía SPA (?partial=pokedex_mode) sigue funcionando
        nat_spa = self.client.get(
            reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"}),
            {"partial": "pokedex_mode"},
            **ajax_headers,
        )
        self.assertEqual(nat_spa.status_code, 200)
        self.assertTrue(nat_spa.json()["isNational"])

        # Desactivar always_start_regional manteniendo persist_filters=False -> recargar Nacional sigue en Nacional
        filters_res2 = self.client.post(
            reverse("tracker:profile"),
            {"action": "update_pokedex_filters"},
            **ajax_headers,
        )
        self.assertEqual(filters_res2.status_code, 200)
        nat_stay = self.client.get(
            reverse("tracker:pokedex_detail", kwargs={"game_slug": "emerald", "pokedex_slug": "national"})
        )
        self.assertEqual(nat_stay.status_code, 200)
        nat_stay_html = nat_stay.content.decode("utf-8")
        self.assertIn("var persistFilters = false;", nat_stay_html)
        self.assertIn("persistFiltersOnReload: false,", nat_stay_html)

        # 5. Confirmación de seguridad al liberar
        cap_res = self.client.post(
            reverse("tracker:profile"),
            {"action": "update_pokedex_captures", "confirm_release": "on"},
            **ajax_headers,
        )
        self.assertEqual(cap_res.status_code, 200)
        self.assertTrue(cap_res.json()["pokedexPrefs"]["confirm_release"])

        emerald_res = self.client.get(reverse("tracker:pokedex_default", kwargs={"game_slug": "emerald"}))
        emerald_html = emerald_res.content.decode("utf-8")
        self.assertIn('id="confirm-release-modal"', emerald_html)
        self.assertIn("confirmRelease: true,", emerald_html)

        profile = get_user_profile(self.user)
        self.assertEqual(profile.get_pokedex_preferences()["hidden_games"], ["red"])
        self.assertTrue(profile.get_pokedex_preferences()["confirm_release"])

    def test_profile_delete_account_ui_validation_and_hard_delete(self):
        from tracker.models import UserPokemonCatch, UserProfile

        self.client.login(username="Gatoz", password="TrainerPassword123!")
        UserPokemonCatch.objects.create(
            user=self.user,
            game_slug="red",
            entry_number=25,
            entry_id=25,
            is_caught=True,
        )

        res = self.client.get(reverse("tracker:profile"))
        self.assertEqual(res.status_code, 200)
        html = res.content.decode("utf-8")
        self.assertIn('id="profile-nav-delete-account"', html)
        self.assertIn('aria-controls="profile-panel-delete-account"', html)
        self.assertIn('id="profile-panel-delete-account"', html)
        self.assertIn('id="delete-account-form"', html)
        self.assertIn('id="confirm-delete-account-modal"', html)
        self.assertNotIn('id="id_delete_account_2fa_code"', html)

        # Falta confirmación explícita del modal
        no_confirm = self.client.post(reverse("tracker:profile"), {
            "action": "delete_account",
            "current_password": "TrainerPassword123!",
            "confirm_delete": "0",
        })
        self.assertEqual(no_confirm.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.assertEqual(no_confirm.context["error_section"], "cuenta-eliminar")
        self.assertEqual(no_confirm.context["initial_profile_tab"], "delete_account")

        # Contraseña incorrecta
        bad_pwd = self.client.post(reverse("tracker:profile"), {
            "action": "delete_account",
            "current_password": "WrongPassword999!",
            "confirm_delete": "1",
        })
        self.assertEqual(bad_pwd.status_code, 200)
        self.assertIn("La contraseña actual ingresada es incorrecta.", bad_pwd.content.decode("utf-8"))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())
        self.assertTrue(UserPokemonCatch.objects.filter(user=self.user).exists())

        # Eliminación válida en cascada (User + UserProfile + UserPokemonCatch + logout)
        deleted_pk = self.user.pk
        ok_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "delete_account",
                "current_password": "TrainerPassword123!",
                "confirm_delete": "1",
            },
            follow=True,
        )
        self.assertRedirects(ok_res, reverse("tracker:home"))
        self.assertIn("eliminados permanentemente", ok_res.content.decode("utf-8"))
        self.assertFalse(User.objects.filter(pk=deleted_pk).exists())
        self.assertFalse(UserProfile.objects.filter(user_id=deleted_pk).exists())
        self.assertFalse(UserPokemonCatch.objects.filter(user_id=deleted_pk).exists())
        self.assertTrue(User.objects.filter(pk=self.other_user.pk).exists())

        # La sesión quedó cerrada
        self.assertRedirects(
            self.client.get(reverse("tracker:profile")),
            f"{reverse('tracker:login')}?next={reverse('tracker:profile')}",
        )

    def test_profile_delete_account_ajax_flow(self):
        self.client.login(username="Gatoz", password="TrainerPassword123!")
        ajax_headers = {"HTTP_X_REQUESTED_WITH": "XMLHttpRequest"}

        bad_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "delete_account",
                "current_password": "WrongPassword999!",
                "confirm_delete": "1",
            },
            **ajax_headers,
        )
        self.assertEqual(bad_res.status_code, 400)
        bad_data = bad_res.json()
        self.assertFalse(bad_data["ok"])
        self.assertEqual(bad_data["sectionId"], "cuenta-eliminar")
        self.assertIn("La contraseña actual ingresada es incorrecta.", bad_data["sectionHtml"])
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

        deleted_pk = self.user.pk
        ok_res = self.client.post(
            reverse("tracker:profile"),
            {
                "action": "delete_account",
                "current_password": "TrainerPassword123!",
                "confirm_delete": "1",
            },
            **ajax_headers,
        )
        self.assertEqual(ok_res.status_code, 200)
        ok_data = ok_res.json()
        self.assertTrue(ok_data["ok"])
        self.assertEqual(ok_data["redirectUrl"], reverse("tracker:home"))
        self.assertFalse(User.objects.filter(pk=deleted_pk).exists())

    def test_profile_delete_account_requires_2fa_when_enabled_and_enforces_lockout(self):
        import pyotp
        from django.core.cache import cache
        from tracker.models import get_user_profile
        from tracker.security import encrypt_totp_secret, generate_backup_codes

        secret = pyotp.random_base32()
        plain_codes, hashed_codes = generate_backup_codes(4)
        profile = get_user_profile(self.user)
        profile.two_factor_enabled = True
        profile.totp_secret = encrypt_totp_secret(secret)
        profile.backup_codes = hashed_codes
        profile.save()

        self.client.login(username="Gatoz", password="TrainerPassword123!")
        # Completar paso 2FA de login
        self.client.post(reverse("tracker:login"), {
            "action": "verify_2fa",
            "code": pyotp.TOTP(secret).now(),
        })

        res = self.client.get(reverse("tracker:profile"))
        self.assertIn('id="id_delete_account_2fa_code"', res.content.decode("utf-8"))

        # Sin código 2FA -> rechazado
        missing_code = self.client.post(reverse("tracker:profile"), {
            "action": "delete_account",
            "current_password": "TrainerPassword123!",
            "confirm_delete": "1",
        })
        self.assertEqual(missing_code.status_code, 200)
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

        # 5 intentos fallidos de código -> bloqueo temporal
        for _ in range(5):
            self.client.post(reverse("tracker:profile"), {
                "action": "delete_account",
                "current_password": "TrainerPassword123!",
                "code": "000000",
                "confirm_delete": "1",
            })

        locked = self.client.post(reverse("tracker:profile"), {
            "action": "delete_account",
            "current_password": "TrainerPassword123!",
            "code": plain_codes[0],
            "confirm_delete": "1",
        })
        self.assertEqual(locked.status_code, 200)
        self.assertIn("Demasiados intentos fallidos", locked.content.decode("utf-8"))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())

        # Tras limpiar caché, un código de respaldo válido permite eliminar la cuenta
        cache.clear()
        deleted_pk = self.user.pk
        ok = self.client.post(reverse("tracker:profile"), {
            "action": "delete_account",
            "current_password": "TrainerPassword123!",
            "code": plain_codes[0],
            "confirm_delete": "1",
        })
        self.assertRedirects(ok, reverse("tracker:home"))
        self.assertFalse(User.objects.filter(pk=deleted_pk).exists())

    def test_profile_delete_account_blocks_superuser(self):
        self.user.is_superuser = True
        self.user.is_staff = True
        self.user.save(update_fields=["is_superuser", "is_staff"])

        self.client.login(username="Gatoz", password="TrainerPassword123!")
        res = self.client.post(reverse("tracker:profile"), {
            "action": "delete_account",
            "current_password": "TrainerPassword123!",
            "confirm_delete": "1",
        })
        self.assertEqual(res.status_code, 200)
        self.assertIn("Las cuentas de superusuario no pueden eliminarse", res.content.decode("utf-8"))
        self.assertTrue(User.objects.filter(pk=self.user.pk).exists())




