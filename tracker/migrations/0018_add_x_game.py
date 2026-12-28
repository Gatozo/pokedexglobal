from django.db import migrations


def add_x_game(apps, schema_editor):
    Game = apps.get_model('tracker', 'Game')
    Pokedex = apps.get_model('tracker', 'Pokedex')

    x_game, _ = Game.objects.get_or_create(
        slug='x',
        defaults={
            'name': 'Pokémon X',
            'generation': 6,
        }
    )

    Pokedex.objects.get_or_create(
        game=x_game,
        slug='kalos',
        defaults={
            'name': 'Pokédex Regional de Kalos',
            'is_national': False,
            'pokeapi_name': 'kalos-combined',
        }
    )

    Pokedex.objects.get_or_create(
        game=x_game,
        slug='national',
        defaults={
            'name': 'Pokédex Nacional',
            'is_national': True,
            'pokeapi_name': 'national',
        }
    )


class Migration(migrations.Migration):

    dependencies = [
        ('tracker', '0017_userprofile_preferences'),
    ]

    operations = [
        migrations.RunPython(add_x_game),
    ]
