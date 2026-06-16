from decimal import Decimal

from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion


def copy_total_to_food_cost(apps, schema_editor):
    ExpenseEntry = apps.get_model("expenses", "ExpenseEntry")
    for expense in ExpenseEntry.objects.all():
        if expense.total_amount and expense.total_amount > 0:
            ExpenseEntry.objects.filter(pk=expense.pk).update(
                food_cost=expense.total_amount
            )


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("expenses", "0002_expenseentry_food_post"),
    ]

    operations = [
        migrations.AddField(
            model_name="expenseentry",
            name="food_cost",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("0.00"),
                max_digits=12,
            ),
        ),
        migrations.AddField(
            model_name="expenseentry",
            name="travel_cost",
            field=models.DecimalField(
                decimal_places=2,
                default=Decimal("0.00"),
                max_digits=12,
            ),
        ),
        migrations.CreateModel(
            name="ExpensePayment",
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
                    "amount",
                    models.DecimalField(
                        decimal_places=2,
                        default=Decimal("0.00"),
                        max_digits=12,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "expense",
                    models.ForeignKey(
                        on_delete=models.deletion.CASCADE,
                        related_name="payments",
                        to="expenses.expenseentry",
                    ),
                ),
                (
                    "user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="expense_payments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={
                "unique_together": {("expense", "user")},
            },
        ),
        migrations.RunPython(copy_total_to_food_cost, migrations.RunPython.noop),
    ]
