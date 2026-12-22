"""
Nightly job of Sprint 4:
    python manage.py run_etl                 warehouse, forecasts and alerts
    python manage.py run_etl --no-forecast   without the forecasts (faster)

Every night at 2:00 with cron:
    0 2 * * * cd /path/to/backend && /path/to/venv/bin/python manage.py run_etl
"""
from django.core.management.base import BaseCommand
from django.utils import timezone

from analytics.etl import run_etl
from analytics.forecast import run_forecasts
from analytics.fraud import scan


class Command(BaseCommand):
    help = "Fill the data warehouse, compute the forecasts and look for unusual declarations."

    def add_arguments(self, parser):
        parser.add_argument("--no-forecast", action="store_true")

    def handle(self, *args, **options):
        self.stdout.write(f"Warehouse: {run_etl()} verified lines.")
        if not options["no_forecast"]:
            self.stdout.write(f"Forecasts: {run_forecasts(timezone.localdate())} materials.")
        self.stdout.write(f"Declarations to check: {scan()}.")
        self.stdout.write(self.style.SUCCESS("Done."))
