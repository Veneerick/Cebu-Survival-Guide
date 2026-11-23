from django.test import TestCase
from django.urls import reverse

from .models import period_for_hour


class SafetyTests(TestCase):
    def test_period_for_hour(self):
        self.assertEqual([period_for_hour(h) for h in (4, 5, 10, 11, 15, 16, 20, 21, 23, 0)],
                         ['night', 'morning', 'morning', 'midday', 'midday', 'evening', 'evening', 'night', 'night', 'night'])

    def test_pages(self):
        for w in ('morning', 'midday', 'evening', 'night', 'bogus'):
            self.assertEqual(self.client.get(reverse('safety:safety'), {'when': w}).status_code, 200)
