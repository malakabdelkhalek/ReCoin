"""
Create the regular business pickups of the coming week (US11).
Run it once a day, e.g. with cron:
    0 6 * * *  cd /path/to/backend && python manage.py generate_pickups
"""
from django.core.management.base import BaseCommand

from business.services import generate_scheduled_pickups


class Command(BaseCommand):
    help = "Create the scheduled business pickups for the next 7 days."

    def add_arguments(self, parser):
        parser.add_argument("--days", type=int, default=7)

    def handle(self, *args, **options):
        created = generate_scheduled_pickups(days_ahead=options["days"])
        self.stdout.write(self.style.SUCCESS(f"{created} pickup(s) created."))
