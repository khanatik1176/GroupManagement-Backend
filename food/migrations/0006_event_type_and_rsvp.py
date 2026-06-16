from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def migrate_treat_event_type(apps, schema_editor):
    FoodPost = apps.get_model("food", "FoodPost")
    FoodPost.objects.filter(is_treat=True).update(event_type="treat")


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("food", "0005_backfill_food_expenses"),
    ]

    operations = [
        migrations.AddField(
            model_name="foodpost",
            name="event_type",
            field=models.CharField(
                choices=[("food", "Food"), ("tour", "Tour"), ("treat", "Treat")],
                default="food",
                max_length=10,
            ),
        ),
        migrations.RunPython(migrate_treat_event_type, migrations.RunPython.noop),
        migrations.CreateModel(
            name="FoodPostRSVP",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("join", "Joining"), ("not_join", "Not joining")],
                        max_length=10,
                    ),
                ),
                ("responded_at", models.DateTimeField(auto_now=True)),
                (
                    "post",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="rsvps",
                        to="food.foodpost",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="food_post_rsvps",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "unique_together": {("post", "user")},
            },
        ),
    ]
