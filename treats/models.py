from django.conf import settings
from django.db import models


class TreatRecord(models.Model):
    title = models.CharField(max_length=200)
    description = models.TextField(blank=True)
    food_post = models.OneToOneField(
        "food.FoodPost",
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="treat",
    )
    giver = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="treats_given",
    )
    recipients = models.ManyToManyField(
        settings.AUTH_USER_MODEL,
        related_name="treats_received",
        blank=True,
    )
    amount = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    date = models.DateField()
    occasion = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-date", "-created_at"]

    def __str__(self):
        return f"{self.title} by {self.giver.username}"
