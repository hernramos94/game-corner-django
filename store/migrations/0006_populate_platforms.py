from django.db import migrations


def link_platforms(apps, schema_editor):
    Game = apps.get_model("store", "Game")
    Platform = apps.get_model("store", "Platform")
    for game in Game.objects.all():
        name = game.platform.strip()
        if not name:
            continue
        platform, _ = Platform.objects.get_or_create(name=name)
        game.platform_fk = platform
        game.save(update_fields=["platform_fk"])


def unlink_platforms(apps, schema_editor):
    Game = apps.get_model("store", "Game")
    Game.objects.update(platform_fk=None)


class Migration(migrations.Migration):

    dependencies = [
        ("store", "0005_platform_game_platform_fk"),
    ]

    operations = [
        migrations.RunPython(link_platforms, unlink_platforms),
    ]