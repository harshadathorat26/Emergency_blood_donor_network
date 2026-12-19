from unittest.mock import patch

from django.contrib.auth.models import User
from django.core.cache import cache
from django.test import TestCase, Client
from django.urls import reverse

from .models import BloodRequest, Donor, DonorResponse
from .proximity import key


class ProximityTests(TestCase):
    def setUp(self):
        cache.clear()
        self.addCleanup(cache.clear)
        city = patch('myapp.proximity.geocode_city', return_value=(18, 73))
        self.geocode = city.start()
        self.addCleanup(city.stop)
        self.owner, self.a, self.b, self.other = [
            User.objects.create(username=name) for name in ['owner', 'first', 'second', 'other']
        ]
        self.record = BloodRequest.objects.create(
            requested_by=self.owner, patient_name='Patient', blood_group='O+',
            city='Pune', hospital_name='Hospital', contact_no='9100000000')
        for user, group, lat in [(self.a, 'A+', 18.2), (self.b, 'O+', 18.05)]:
            donor = Donor.objects.create(user=user, city='Pune', phone='9200000000',
                                         blood_group=group, latitude=lat, longitude=73)
            DonorResponse.objects.create(request=self.record, donor=donor)
        self.url = reverse('interested_donors', args=[self.record.pk])
        self.post_url = reverse('share_position', args=[self.record.pk])
        self.client.force_login(self.owner)

    def post(self, user, **kwargs):
        c = Client()
        c.force_login(user)
        data = dict(token='a'*32, lat=18, lon=73, accuracy=7, age=0)
        data.update(kwargs)
        return c.post(self.post_url, data)

    def rows(self, **filters):
        return self.client.get(self.url, filters).context['rows']

    def test_private(self):
        self.assertEqual(Client().get(self.url).status_code, 302)
        for user in [self.other, self.a]:
            self.client.force_login(user)
            self.assertEqual(self.client.get(self.url).status_code, 404)
            self.assertEqual(self.client.get(self.url, HTTP_X_DONOR_LIST='refresh').status_code, 404)
            self.assertNotContains(self.client.get('/requests/'), '9200000000')
        self.assertEqual(self.post(self.other).status_code, 403)

    def test_csrf_and_invalid_readings(self):
        c = Client(enforce_csrf_checks=True)
        c.force_login(self.owner)
        self.assertEqual(c.post(self.post_url, {}).status_code, 403)
        self.assertEqual(self.client.get(self.post_url).status_code, 405)
        for bad in [{'lat': 'NaN'}, {'lon': 'inf'}, {'lat': -91}, {'lon': 181},
                    {'accuracy': -1}, {'age': 90}, {'token': ''}]:
            self.assertEqual(self.post(self.a, **bad).status_code, 400)

    def test_city_and_filters(self):
        self.assertEqual([d['name'] for d in self.rows()], ['second', 'first'])
        self.assertEqual(self.rows(group='A+')[0]['name'], 'first')
        self.assertEqual(self.rows(city='mumbai'), [])
        self.assertEqual(self.rows(live='1'), [])
        self.assertEqual(len(self.rows(radius='10')), 1)
        Donor.objects.filter(user=self.b).update(latitude=None)
        self.assertIsNone(self.rows()[-1]['distance'])
        self.geocode.return_value = None
        self.assertEqual(len(self.rows()), 2)
        self.assertEqual(self.rows(radius='50'), [])

    def test_movement_and_revocation(self):
        self.post(self.a, lat=18.0123456)
        self.assertFalse(self.rows()[0]['live'])
        self.post(self.owner)
        self.assertEqual(self.rows(live='1', radius='2')[0]['name'], 'first')
        self.assertNotContains(self.client.get(self.url), '18.0123456')
        self.post(self.a, lat=18.21)
        self.assertEqual(self.rows()[0]['name'], 'second')
        self.assertEqual(self.rows(live='1', radius='2'), [])
        self.post(self.a, action='stop')
        self.assertEqual(self.post(self.a).status_code, 409)
        self.assertEqual(self.rows(live='1'), [])
        self.assertEqual(Donor.objects.get(user=self.a).latitude, 18.2)

    def test_expired_and_fulfilled(self):
        self.post(self.a)
        self.post(self.owner)
        with patch('myapp.proximity.time', return_value=10**11):
            self.assertEqual(self.rows(live='1'), [])
        self.assertEqual(len(self.rows(live='1')), 1)
        self.client.post(reverse('mark_fulfilled', args=[self.record.pk]))
        self.assertIsNone(cache.get(key(self.record.pk, self.a.pk)))
        self.assertEqual(self.post(self.a).status_code, 409)
        self.assertEqual(self.rows(live='1'), [])

    def test_scope(self):
        self.post(self.a)
        self.post(self.owner)
        self.record.pk = None
        self.record.save()
        DonorResponse.objects.create(request=self.record, donor=self.a.donor)
        page = self.client.get(reverse('interested_donors', args=[self.record.pk]))
        self.assertFalse(page.context['origin_live'])
        self.assertFalse(page.context['rows'][0]['device'])
