from decimal import Decimal

from django.conf import settings
from django.db import models


class ExpenseEntry(models.Model):
    title = models.CharField(max_length=200)
    date = models.DateField()
    food_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    travel_cost = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    total_amount = models.DecimalField(
        max_digits=12,
        decimal_places=2,
        default=Decimal("0.00"),
    )
    notes = models.TextField(blank=True)
    food_post = models.OneToOneField(
        "food.FoodPost",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="expense",
    )
    created_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="created_expenses",
    )
    participants = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="expense_participations",
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.title} - {self.date}"

    def sync_total(self):
        self.total_amount = (self.food_cost + self.travel_cost).quantize(
            Decimal("0.01")
        )

    def save(self, *args, **kwargs):
        self.sync_total()
        super().save(*args, **kwargs)

    @property
    def participant_count(self):
        return self.participants.count()

    @property
    def per_person_share(self):
        count = self.participant_count
        if count == 0:
            return Decimal("0.00")
        return (self.total_amount / count).quantize(Decimal("0.01"))


class ExpensePayment(models.Model):
    expense = models.ForeignKey(
        ExpenseEntry,
        on_delete=models.CASCADE,
        related_name="payments",
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="expense_payments",
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, default=Decimal("0.00"))
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("expense", "user")

    def __str__(self):
        return f"{self.user_id} paid {self.amount} on expense {self.expense_id}"
