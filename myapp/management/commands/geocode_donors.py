import time

from django.core.management.base import BaseCommand
from django.db.models import Q

from myapp.geo import geocode_city
from myapp.models import Donor


class Command(BaseCommand):
    help = 'Look up missing coordinates for existing donors.'

    def handle(self, *args, **options):
        donors = Donor.objects.filter(Q(latitude__isnull=True) | Q(longitude__isnull=True))
        succeeded = failed = 0
        for index, donor in enumerate(donors):
            if index:
                time.sleep(1)
            coords = geocode_city(donor.city)
            if coords is None:
                failed += 1
                status = 'failed'
            else:
                donor.latitude, donor.longitude = coords
                donor.save(update_fields=['latitude', 'longitude'])
                succeeded += 1
                status = 'saved'
            self.stdout.write(f'Donor {donor.pk} ({donor.city}): {status}')
        self.stdout.write(f'{succeeded} succeeded, {failed} failed.')
