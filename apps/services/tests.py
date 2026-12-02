import datetime
import json
import tempfile
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from apps.transportation.models import Route, Stop
from apps.transportation.nearby import haversine_m, routes_near

from .models import Facility, FacilityRoute, Hotline, OtherService
from .nearby import facilities_near_route, matching_places
from .osm_facilities import match_curated, parse_facilities, tokens


def make_route(code='04L', stops=(), source='osm'):
    r = Route.objects.create(code=code, start='A', end='B', via='', source=source, geometry_kind='none')
    for i, (name, lat, lon) in enumerate(stops, 1):
        Stop.objects.create(route=r, name=name, order=i, lat=lat, lon=lon)
    return r


class NearbyTests(TestCase):
    def test_haversine(self):
        self.assertAlmostEqual(haversine_m(10.0, 123.0, 10.0, 123.0), 0, places=3)
        self.assertAlmostEqual(haversine_m(10.0, 123.0, 10.001, 123.0), 111.2, delta=1)

    def test_routes_near_uses_closest_stop_per_route_and_radius(self):
        a = make_route('A1', [('Far', 10.3200, 123.9000), ('Close', 10.3101, 123.8901), ('Closer', 10.3100, 123.8900)])
        make_route('B2', [('Too far', 10.3300, 123.9100)])
        hits = routes_near(10.3100, 123.8900, 400)
        self.assertEqual([h['route'].code for h in hits], ['A1'])
        self.assertEqual(hits[0]['stop'], 'Closer')
        self.assertLess(hits[0]['distance'], 5)

    def test_facilities_near_route_and_matching_places(self):
        r = make_route('A1', [('S1', 10.3100, 123.8900)])
        near = Facility.objects.create(name='Near Hospital', category='hospital', lat=10.3102, lon=123.8901)
        Facility.objects.create(name='Far Hospital', category='hospital', lat=10.4, lon=124.0)
        Facility.objects.create(name='No Pin', category='hospital')
        out = facilities_near_route(r)
        self.assertEqual([x['facility'] for x in out], [near])
        self.assertEqual(list(matching_places('near hosp')), [near])
        self.assertEqual(len(list(matching_places('hospital'))), 3)         # category word matches all hospitals
        self.assertEqual(list(matching_places('')), [])


class PlaceViewTests(TestCase):
    def setUp(self):
        self.h = Facility.objects.create(name='Chong Hua Hospital', category='hospital', address='Don Mariano Cui St.', city='Cebu City',
                                         lat=10.3100, lon=123.8900, phone='(032) 255-8000', has_er=True, open_24h=True,
                                         source_url='https://chonghua.com.ph/contact/', verified_on=datetime.date(2026, 11, 30))
        self.route = make_route('04L', [('Fuente', 10.3103, 123.8902)])

    def test_slug_unique(self):
        b = Facility.objects.create(name='Chong Hua Hospital', category='hospital')
        self.assertNotEqual(b.slug, self.h.slug)

    def test_list_filter_search_and_empty(self):
        Facility.objects.create(name='Central Police', category='police')
        url = reverse('services:places')
        html = self.client.get(url).content.decode()
        self.assertIn('Chong Hua Hospital', html)
        self.assertIn('Central Police', html)
        html = self.client.get(url, {'category': 'hospital'}).content.decode()
        self.assertNotIn('Central Police', html)
        self.assertIn('No places found', self.client.get(url, {'q': 'zzzz'}).content.decode())
        self.assertEqual(self.client.get(url, {'category': 'bogus'}).status_code, 200)

    def test_detail_shows_contact_directions_and_nearby_route(self):
        html = self.client.get(self.h.get_absolute_url()).content.decode()
        self.assertIn('tel:0322558000', html)
        self.assertIn('destination=10.31,123.89', html)
        self.assertIn('04L', html)
        self.assertIn('Fuente', html)
        self.assertIn('Checked 30 November 2026', html)
        self.assertEqual(self.client.get(reverse('services:place', args=['nope'])).status_code, 404)

    def test_manual_route_link_and_no_phone_message(self):
        other = make_route('99Z', [('X', 10.5, 124.0)])
        FacilityRoute.objects.create(facility=self.h, route=other, note='Walk 3 minutes')
        html = self.client.get(self.h.get_absolute_url()).content.decode()
        self.assertIn('99Z', html)
        self.assertIn('Walk 3 minutes', html)
        bare = Facility.objects.create(name='Mystery Clinic', category='hospital')
        html = self.client.get(bare.get_absolute_url()).content.decode()
        self.assertIn('No verified phone number', html)
        self.assertIn('no map pin', html)

    def test_route_page_lists_nearby_places(self):
        html = self.client.get(reverse('transportation:route', args=['04L'])).content.decode()
        self.assertIn('Places near this route', html)
        self.assertIn('Chong Hua Hospital', html)

    def test_route_search_finds_routes_near_a_place(self):
        make_route('77Q', [('Elsewhere', 10.5, 124.0)])
        html = self.client.get(reverse('transportation:transportation'), {'q': 'Chong Hua'}).content.decode()
        self.assertIn('Places matching', html)
        self.assertIn('04L', html)
        self.assertNotIn('77Q', html)


class ServicesPageTests(TestCase):
    def test_hotlines_grouped_with_sources_and_warning(self):
        Hotline.objects.create(name='National Emergency Hotline', number='911', category='emergency', reliability='official',
                               description='x', source_url='https://example.org/s', verified_on=datetime.date(2026, 11, 30))
        Hotline.objects.create(name='Some Guide Number', number='(032) 233-5555', category='health', reliability='secondary', description='y')
        OtherService.objects.create(name='Hospitals', description='d', icon='hospital', facility_category='hospital')
        OtherService.objects.create(name='Disaster', description='d', icon='storm', anchor='hotlines')
        html = self.client.get(reverse('services:services')).content.decode()
        self.assertIn('tel:911', html)
        self.assertIn('tel:0322335555', html)
        self.assertIn('Confirm before relying', html)
        self.assertIn('Official source', html)
        self.assertIn('last checked on 30 November 2026', html)
        self.assertIn('places/?category=hospital', html)
        self.assertIn('href="#hotlines"', html)
        self.assertIn('Cebu City ended its own local 911', html)


class SeedTests(TestCase):
    def test_seed_loads_sourced_data_and_is_repeatable(self):
        call_command('seed_data', stdout=StringIO())
        call_command('seed_data', stdout=StringIO())
        self.assertTrue(Hotline.objects.filter(number='911', reliability='official').exists())
        self.assertFalse(Hotline.objects.filter(source_url='').filter(reliability='official').exclude(name__icontains='x').exists())
        self.assertEqual(Facility.objects.filter(name__startswith='Chong Hua').count(), 2)
        self.assertTrue(Facility.objects.get(name='Perpetual Succour Hospital').other_phones.endswith('232-2461'))
        for h in Hotline.objects.all():
            self.assertTrue(h.verified_on and h.source_url, h.name)       # every number must say where it came from
        self.assertEqual(OtherService.objects.count(), 7)


ELEMENTS = {'elements': [
    {'type': 'node', 'id': 1, 'lat': 10.3105, 'lon': 123.8930, 'tags': {'amenity': 'hospital', 'name': 'Chong Hua Hospital', 'addr:city': 'Cebu City',
                                                                        'phone': '+63 32 255 8000; +63 32 255 8001', 'emergency': 'yes', 'opening_hours': '24/7'}},
    {'type': 'way', 'id': 2, 'center': {'lat': 10.3400, 'lon': 123.9500}, 'tags': {'amenity': 'hospital', 'name': 'Chong Hua Hospital Mandaue'}},
    {'type': 'way', 'id': 3, 'center': {'lat': 10.3080, 'lon': 123.8912}, 'tags': {'amenity': 'hospital', 'name': 'Vicente Sotto Memorial Medical Center'}},
    {'type': 'node', 'id': 4, 'lat': 10.2956, 'lon': 123.9020, 'tags': {'amenity': 'police', 'name': 'Colon Police Station', 'website': 'https://example.org'}},
    {'type': 'node', 'id': 5, 'lat': 10.30, 'lon': 123.90, 'tags': {'amenity': 'police'}},                         # unnamed: skipped
    {'type': 'node', 'id': 6, 'lat': 10.30, 'lon': 123.90, 'tags': {'amenity': 'cafe', 'name': 'Not a facility'}},   # wrong type
    {'type': 'relation', 'id': 7, 'tags': {'amenity': 'fire_station', 'name': 'No Center'}},                          # no coordinates
]}


class OsmFacilityTests(TestCase):
    def test_parse(self):
        items = {i['name']: i for i in parse_facilities(ELEMENTS)}
        self.assertEqual(set(items), {'Chong Hua Hospital', 'Chong Hua Hospital Mandaue', 'Vicente Sotto Memorial Medical Center', 'Colon Police Station'})
        c = items['Chong Hua Hospital']
        self.assertEqual((c['osm_ref'], c['phone'], c['has_er'], c['open_24h']), ('node/1', '+63 32 255 8000', True, True))
        self.assertEqual(c['other_phones'], '+63 32 255 8001')
        self.assertEqual(items['Chong Hua Hospital Mandaue']['lat'], 10.34)           # way uses its centre
        self.assertEqual(items['Colon Police Station']['website'], 'https://example.org')

    def test_tokens_fold_accents(self):
        self.assertEqual(tokens("Cebu Doctors' University Hospital"), {'cebu', 'doctors', 'university', 'hospital'})
        self.assertIn('osmena', tokens('Fuente Osmeña'))

    def test_matching_is_careful_with_two_campuses(self):
        a = Facility.objects.create(name='Chong Hua Hospital (Fuente Osmeña)', category='hospital', city='Cebu City')
        b = Facility.objects.create(name='Chong Hua Hospital (Mandaue)', category='hospital', city='Mandaue City')
        cur = [a, b]
        generic = {'name': 'Chong Hua Hospital', 'category': 'hospital', 'city': '', 'address': ''}
        self.assertEqual(match_curated(generic, cur), (None, 'ambiguous'))
        self.assertEqual(match_curated(dict(generic, name='Chong Hua Hospital Mandaue'), cur)[0], b)
        self.assertEqual(match_curated(dict(generic, city='Mandaue City'), cur)[0], b)
        self.assertEqual(match_curated(dict(generic, category='police'), cur), (None, None))

    def run_import(self, *args, data=ELEMENTS):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(data, f)
        out = StringIO()
        call_command('import_osm_facilities', '--file', f.name, *args, stdout=out)
        return out.getvalue()

    def test_import_enriches_curated_and_never_overwrites_it(self):
        vs = Facility.objects.create(name='Vicente Sotto Memorial Medical Center', category='hospital', phone='(032) 111-1111',
                                     lat=10.30807, lon=123.89129, source='curated')
        cd = Facility.objects.create(name='Chong Hua Hospital (Mandaue)', category='hospital', phone='(032) 233-8000', city='Mandaue City', source='curated')
        out = self.run_import()
        vs.refresh_from_db(); cd.refresh_from_db()
        self.assertEqual((vs.lat, vs.phone), (10.30807, '(032) 111-1111'))         # untouched, not duplicated
        self.assertEqual((cd.lat, cd.lon, cd.phone), (10.34, 123.95, '(032) 233-8000'))   # gained a pin only
        self.assertFalse(Facility.objects.filter(source='osm', name__icontains='Vicente').exists())
        self.assertTrue(Facility.objects.filter(source='osm', name='Colon Police Station').exists())
        self.assertIn('gave coordinates to curated entries', out)

    def test_ambiguous_skipped_and_reported(self):
        Facility.objects.create(name='Chong Hua Hospital (Fuente Osmeña)', category='hospital', city='Cebu City', source='curated')
        Facility.objects.create(name='Chong Hua Hospital (Mandaue)', category='hospital', city='Mandaue City', source='curated')
        nocity = {'elements': [{'type': 'node', 'id': 1, 'lat': 10.3105, 'lon': 123.8930,
                                'tags': {'amenity': 'hospital', 'name': 'Chong Hua Hospital'}}]}
        out = self.run_import(data=nocity)
        self.assertIn('matches several curated entries', out)
        self.assertFalse(Facility.objects.filter(source='osm', name='Chong Hua Hospital').exists())

    def test_idempotent_stale_removed_dry_run_and_errors(self):
        stale = Facility.objects.create(name='Old', category='police', source='osm', osm_ref='node/999')
        self.run_import('--dry-run')
        self.assertTrue(Facility.objects.filter(pk=stale.pk).exists())
        self.run_import()
        self.run_import()
        self.assertFalse(Facility.objects.filter(pk=stale.pk).exists())
        self.assertEqual(Facility.objects.filter(source='osm').count(), 4)
        with self.assertRaises(CommandError):
            self.run_import(data={'elements': []})


class TicketPlaceTests(TestCase):
    def setUp(self):
        call_command('seed_data', stdout=StringIO())

    def test_ticket_places_seeded_with_sources(self):
        names = set(Facility.objects.filter(category='tickets').values_list('name', flat=True))
        self.assertEqual(len(names), 6)
        self.assertIn('Cebu South Bus Terminal', names)
        self.assertIn('Mactan-Cebu International Airport', names)
        for f in Facility.objects.filter(category='tickets'):
            self.assertTrue(f.source_url and f.verified_on, f.name)

    def test_tile_and_list_page(self):
        self.assertIn('places/?category=tickets', self.client.get(reverse('services:services')).content.decode())
        html = self.client.get(reverse('services:places'), {'category': 'tickets'}).content.decode()
        self.assertIn('Ticket outlets', html)
        self.assertIn('Cebu Pier 3', html)
        self.assertIn('travel words', html)                     # link to the language page

    def test_detail_has_no_911_wording_for_tickets(self):
        pier = Facility.objects.get(name__startswith='Cebu Pier 1')
        html = self.client.get(pier.get_absolute_url()).content.decode()
        self.assertIn('ask at the ticket counter', html)
        self.assertNotIn('call 911', html)
        self.assertIn('call 911', self.client.get(Facility.objects.get(name__startswith='Vicente').get_absolute_url()).content.decode())

    def test_bus_terminal_links_to_nearby_routes(self):
        route = make_route('21C', [('Terminal stop', 10.2977, 123.8935)])
        html = self.client.get(Facility.objects.get(name='Cebu South Bus Terminal').get_absolute_url()).content.decode()
        self.assertIn('21C', html)
        self.assertIn('Terminal stop', html)

    def test_osm_terminals_parse_as_tickets(self):
        data = {'elements': [
            {'type': 'node', 'id': 10, 'lat': 10.29, 'lon': 123.9, 'tags': {'amenity': 'ferry_terminal', 'name': 'Pier 1'}},
            {'type': 'node', 'id': 11, 'lat': 10.30, 'lon': 123.9, 'tags': {'amenity': 'bus_station', 'name': 'Some Terminal'}}]}
        self.assertEqual({i['category'] for i in parse_facilities(data)}, {'tickets'})
        from .osm_facilities import build_query
        self.assertIn('ferry_terminal|bus_station', build_query((10.0, 123.0, 11.0, 124.0)))
