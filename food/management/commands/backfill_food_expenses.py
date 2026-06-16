from django.core.management.base import BaseCommand

from food.services import backfill_all_food_post_records


class Command(BaseCommand):
    help = "Create missing expense/treat records for existing food posts."

    def handle(self, *args, **options):
        backfill_all_food_post_records()
        self.stdout.write(self.style.SUCCESS("Food expense backfill complete."))
