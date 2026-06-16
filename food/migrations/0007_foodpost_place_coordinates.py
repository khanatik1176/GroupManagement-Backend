from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("food", "0006_event_type_and_rsvp"),
    ]

    operations = [
        migrations.AddField(
            model_name="foodpost",
            name="place_latitude",
            field=models.DecimalField(
                blank=True, decimal_places=6, max_digits=9, null=True
            ),
        ),
        migrations.AddField(
            model_name="foodpost",
            name="place_longitude",
            field=models.DecimalField(
                blank=True, decimal_places=6, max_digits=9, null=True
            ),
        ),
    ]
