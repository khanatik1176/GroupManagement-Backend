from datetime import date
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.db import transaction

from expenses.models import ExpenseEntry
from treats.models import TreatRecord

from .models import FoodPost, FoodPostRSVP, RSVPStatus

User = get_user_model()


def _event_notes(post):
    labels = {
        "food": "Food event",
        "tour": "Tour event",
        "treat": "Treat event",
    }
    label = labels.get(post.event_type, "Event")
    return post.description or f"{label} at {post.place_name}"


@transaction.atomic
def create_food_post_with_records(*, post, treat_giver=None):
    """Create linked expense (and treat when applicable) for a new event post."""
    ensure_food_post_records(post, treat_giver=treat_giver)


def ensure_food_post_records(post, treat_giver=None):
    """Create expense/treat rows when missing (e.g. posts created before this feature)."""
    if not ExpenseEntry.objects.filter(food_post=post).exists():
        ExpenseEntry.objects.create(
            title=f"{post.title} · {post.place_name}",
            date=post.created_at.date(),
            total_amount=Decimal("0.00"),
            notes=_event_notes(post),
            food_post=post,
            created_by=post.created_by,
        )

    giver = treat_giver or post.treat_giver
    if post.is_treat and giver and not TreatRecord.objects.filter(food_post=post).exists():
        TreatRecord.objects.create(
            title=post.title,
            description=post.description,
            giver=giver,
            date=post.created_at.date(),
            occasion=f"Treat · {post.place_name}",
            food_post=post,
            amount=None,
        )


def sync_expense_participants_from_rsvps(post):
    """Sync expense participants from users who RSVP'd as joining."""
    expense = getattr(post, "expense", None)
    if expense is None:
        return expense

    joiners = User.objects.filter(
        food_post_rsvps__post=post,
        food_post_rsvps__status=RSVPStatus.JOIN,
        is_active=True,
    ).distinct()
    expense.participants.set(joiners)

    from expenses.services import apply_treat_giver_payment

    apply_treat_giver_payment(expense)
    sync_food_treat_from_expense(expense)
    return expense


def backfill_all_food_post_records():
    """Ensure every food post has a linked expense (and treat when applicable)."""
    for post in FoodPost.objects.select_related("created_by", "treat_giver").all():
        ensure_food_post_records(post)


def sync_food_treat_from_expense(expense):
    """Keep treat amount/recipients aligned when a food expense is finalized."""
    post = expense.food_post
    if not post or not post.is_treat:
        return

    treat = getattr(post, "treat", None)
    if not treat:
        return

    treat.amount = expense.total_amount
    treat.save(update_fields=["amount"])

    participants = list(expense.participants.all())
    if participants:
        treat.recipients.set(participants)
