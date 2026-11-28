from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("booking", "0002_alter_bus_options"),
    ]

    operations = [
        migrations.RenameField(
            model_name="bus", old_name="distination", new_name="destination"
        ),
        migrations.RenameField(
            model_name="train", old_name="distination", new_name="destination"
        ),
        migrations.RenameField(
            model_name="flight", old_name="distination", new_name="destination"
        ),
        migrations.AlterModelOptions(
            name="bus",
            options={"verbose_name": "Bus"},
        ),
        migrations.AddField(
            model_name="booking",
            name="passengers",
            field=models.PositiveSmallIntegerField(default=1),
        ),
        migrations.AddField(
            model_name="booking",
            name="total_price",
            field=models.FloatField(default=0),
        ),
    ]
