import os

from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model

User = get_user_model()


class Command(BaseCommand):
    help = "Seed default admin and sample members"

    def handle(self, *args, **options):
        admin_password = os.getenv("SEED_ADMIN_PASSWORD", "admin123")
        member_password = os.getenv("SEED_MEMBER_PASSWORD", "member123")

        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={
                "email": "admin@group.local",
                "first_name": "System",
                "last_name": "Admin",
                "role": "admin",
                "is_staff": True,
                "is_superuser": True,
                "avatar_color": "#22d3ee",
                "birthday": "1995-01-15",
            },
        )
        if created:
            admin.set_password(admin_password)
            admin.save()
            self.stdout.write(self.style.SUCCESS("Created admin user"))
        else:
            self.stdout.write("Admin user already exists")

        members = [
            {
                "username": "alice",
                "first_name": "Alice",
                "last_name": "Khan",
                "role": "permanent",
                "birthday": "1998-06-20",
                "avatar_color": "#a78bfa",
            },
            {
                "username": "bob",
                "first_name": "Bob",
                "last_name": "Rahman",
                "role": "permanent",
                "birthday": "1999-03-10",
                "avatar_color": "#34d399",
            },
            {
                "username": "charlie",
                "first_name": "Charlie",
                "last_name": "Ahmed",
                "role": "temporary",
                "birthday": "2000-11-05",
                "avatar_color": "#f472b6",
            },
        ]

        for data in members:
            user, created = User.objects.get_or_create(
                username=data["username"],
                defaults={
                    "email": f"{data['username']}@group.local",
                    "first_name": data["first_name"],
                    "last_name": data["last_name"],
                    "role": data["role"],
                    "birthday": data["birthday"],
                    "avatar_color": data["avatar_color"],
                },
            )
            if created:
                user.set_password(member_password)
                user.save()
                self.stdout.write(self.style.SUCCESS(f"Created user: {user.username}"))

        self.stdout.write(self.style.SUCCESS("Seed complete"))
        self.stdout.write("Admin login: admin / admin123")
        self.stdout.write("Member login: alice / member123")
