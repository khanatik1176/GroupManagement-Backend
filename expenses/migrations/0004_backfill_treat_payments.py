from decimal import Decimal

from django.db import migrations


def backfill_treat_payments(apps, schema_editor):
    ExpenseEntry = apps.get_model("expenses", "ExpenseEntry")
    ExpensePayment = apps.get_model("expenses", "ExpensePayment")

    for expense in ExpenseEntry.objects.filter(
        food_post__is_treat=True,
        total_amount__gt=Decimal("0.00"),
    ).select_related("food_post").prefetch_related("participants"):
        post = expense.food_post
        if not post or not post.treat_giver_id:
            continue

        participant_ids = list(expense.participants.values_list("id", flat=True))
        if participant_ids:
            count = len(participant_ids)
            share = (expense.total_amount / count).quantize(Decimal("0.01"))
            for user_id in participant_ids:
                ExpensePayment.objects.update_or_create(
                    expense=expense,
                    user_id=user_id,
                    defaults={"amount": share},
                )
            ExpensePayment.objects.filter(expense=expense).exclude(
                user_id__in=participant_ids
            ).delete()
        else:
            ExpensePayment.objects.update_or_create(
                expense=expense,
                user_id=post.treat_giver_id,
                defaults={"amount": expense.total_amount},
            )
            ExpensePayment.objects.filter(expense=expense).exclude(
                user_id=post.treat_giver_id
            ).delete()


class Migration(migrations.Migration):
    dependencies = [
        ("expenses", "0003_expense_costs_and_payments"),
    ]

    operations = [
        migrations.RunPython(backfill_treat_payments, migrations.RunPython.noop),
    ]
