from django.contrib.auth.models import AbstractUser
from django.db import models


class UserRole(models.TextChoices):
    ADMIN = "admin", "Admin"
    PERMANENT = "permanent", "Permanent Member"
    TEMPORARY = "temporary", "Temporary Member"


class User(AbstractUser):
    role = models.CharField(
        max_length=20,
        choices=UserRole.choices,
        default=UserRole.TEMPORARY,
    )
    phone = models.CharField(max_length=20, blank=True)
    bio = models.TextField(blank=True)
    birthday = models.DateField(null=True, blank=True)
    avatar_color = models.CharField(max_length=7, default="#6366f1")

    class Meta:
        ordering = ["first_name", "last_name", "username"]

    @property
    def is_admin(self):
        return self.role == UserRole.ADMIN

    @property
    def full_name(self):
        name = f"{self.first_name} {self.last_name}".strip()
        return name or self.username
