from django.urls import path
from . import views

app_name = "tracker"

urlpatterns = [
    path("", views.auth_portal_view, name="home"),
    path("login/", views.auth_portal_view, name="login"),
    path("register/", views.register_view, name="register"),
    path("guest/", views.guest_continue_view, name="guest_continue"),
    path("logout/", views.logout_view, name="logout"),
    path("profile/", views.profile_view, name="profile"),
    path("games/", views.game_selector_view, name="game_selector"),
    path("legal/", views.legal_page_view, {"slug": "terminos"}, name="legal_index"),
    path("legal/terminos/", views.legal_page_view, {"slug": "terminos"}, name="legal_terms"),
    path("legal/privacidad/", views.legal_page_view, {"slug": "privacidad"}, name="legal_privacy"),
    path("legal/cookies/", views.legal_page_view, {"slug": "cookies"}, name="legal_cookies"),
    path("legal/creditos/", views.legal_page_view, {"slug": "creditos"}, name="legal_credits"),
    path("<slug:game_slug>/", views.pokedex_view, name="pokedex_default"),
    path("<slug:game_slug>/<slug:pokedex_slug>/", views.pokedex_view, name="pokedex_detail"),
    path("api/catch/toggle/", views.toggle_catch, name="toggle_catch"),
    path("api/unown-catch/toggle/", views.toggle_unown_catch, name="toggle_unown_catch"),
    path("api/form-catch/toggle/", views.toggle_form_catch, name="toggle_form_catch"),
    path("api/game-item/toggle/", views.toggle_game_item, name="toggle_game_item"),
    path("api/auth/check-username/", views.check_username, name="check_username"),
    path("api/catalog/entry/<int:entry_id>/modal/", views.catalog_entry_modal, name="catalog_entry_modal"),
    path("api/catalog/<slug:game_slug>/stones/", views.catalog_stones_api, name="catalog_stones_api"),
]


