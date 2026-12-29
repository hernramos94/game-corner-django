import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("store", "0006_populate_platforms"),
    ]

    operations = [
        migrations.RemoveField(model_name="game", name="platform"),
        migrations.RenameField(
            model_name="game", old_name="platform_fk", new_name="platform"
        ),
        migrations.AlterField(
            model_name="game",
            name="platform",
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT, to="store.platform"
            ),
        ),
    ]