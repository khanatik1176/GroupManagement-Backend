from datetime import date
from decimal import Decimal

from django.db import migrations


def backfill_food_expenses(apps, schema_editor):
    FoodPost = apps.get_model("food", "FoodPost")
    ExpenseEntry = apps.get_model("expenses", "ExpenseEntry")
    TreatRecord = apps.get_model("treats", "TreatRecord")

    for post in FoodPost.objects.select_related("created_by", "treat_giver").all():
        if not ExpenseEntry.objects.filter(food_post=post).exists():
            ExpenseEntry.objects.create(
                title=f"{post.title} · {post.place_name}",
                date=post.created_at.date() if post.created_at else date.today(),
                total_amount=Decimal("0.00"),
                notes=post.description or f"Food outing at {post.place_name}",
                food_post_id=post.id,
                created_by_id=post.created_by_id,
            )

        if post.is_treat and post.treat_giver_id:
            if not TreatRecord.objects.filter(food_post=post).exists():
                TreatRecord.objects.create(
                    title=post.title,
                    description=post.description,
                    giver_id=post.treat_giver_id,
                    date=post.created_at.date() if post.created_at else date.today(),
                    occasion=f"Food treat · {post.place_name}",
                    food_post_id=post.id,
                    amount=None,
                )


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("food", "0004_foodpost_is_treat_treat_giver"),
        ("expenses", "0002_expenseentry_food_post"),
        ("treats", "0002_treatrecord_food_post"),
    ]

    operations = [
        migrations.RunPython(backfill_food_expenses, noop),
    ]
