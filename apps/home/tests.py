from django.test import TestCase

# Create your tests here.


class ReferrerPolicyTests(TestCase):
    def test_site_sends_a_referer_to_openstreetmap_tile_servers(self):
        from django.urls import reverse
        resp = self.client.get(reverse('transportation:transportation'))
        self.assertEqual(resp['Referrer-Policy'], 'strict-origin-when-cross-origin')

    def test_map_scripts_set_referrer_policy_on_tile_layers(self):
        from django.conf import settings
        for name in ('routemap.js', 'placesmap.js'):
            src = (settings.BASE_DIR / 'static' / 'js' / name).read_text(encoding='utf-8')
            self.assertIn("referrerPolicy: 'strict-origin-when-cross-origin'", src, name)
