from decimal import Decimal

from django.db.models import Sum

from .models import ExpenseEntry, ExpensePayment


def apply_treat_giver_payment(expense: ExpenseEntry):
    """If this is a treat, mark every participant share as paid (giver covers the bill)."""
    post = expense.food_post
    if not post or not post.is_treat or not post.treat_giver_id:
        return
    if expense.total_amount <= 0:
        return

    participant_ids = list(expense.participants.values_list("id", flat=True))
    if participant_ids:
        share = expense.per_person_share
        for user_id in participant_ids:
            ExpensePayment.objects.update_or_create(
                expense=expense,
                user_id=user_id,
                defaults={"amount": share},
            )
        expense.payments.exclude(user_id__in=participant_ids).delete()
    else:
        ExpensePayment.objects.update_or_create(
            expense=expense,
            user_id=post.treat_giver_id,
            defaults={"amount": expense.total_amount},
        )
        expense.payments.exclude(user_id=post.treat_giver_id).delete()


def build_expense_balances(expense: ExpenseEntry):
    share = expense.per_person_share
    payments = {p.user_id: p.amount for p in expense.payments.all()}
    balances = []
    total_remaining = Decimal("0.00")

    for participant in expense.participants.all():
        paid = payments.get(participant.id, Decimal("0.00"))
        remaining = (share - paid).quantize(Decimal("0.01"))
        if remaining > 0:
            total_remaining += remaining
        balances.append(
            {
                "user": participant,
                "share_amount": share,
                "paid_amount": paid,
                "remaining_amount": remaining,
                "is_fully_paid": remaining <= 0,
            }
        )

    total_paid = expense.payments.aggregate(total=Sum("amount"))["total"] or Decimal(
        "0.00"
    )

    post = expense.food_post
    if post and post.is_treat and expense.total_amount > 0:
        total_paid = expense.total_amount
        total_remaining = Decimal("0.00")
        for item in balances:
            item["paid_amount"] = item["share_amount"]
            item["remaining_amount"] = Decimal("0.00")
            item["is_fully_paid"] = True

    return balances, total_paid, total_remaining
