import json
import tempfile
from io import StringIO

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from .models import Route, Stop
from .osm import build_query, parse_overpass, simplify, split_name

# A tiny Overpass-style response: two directions of route 04L (same ref), one route without ref.
SAMPLE = {'elements': [
    {'type': 'node', 'id': 1, 'lat': 10.3270, 'lon': 123.9000, 'tags': {'name': 'Lahug Terminal'}},
    {'type': 'node', 'id': 2, 'lat': 10.3115, 'lon': 123.9180, 'tags': {'name': 'SM City Cebu'}},
    {'type': 'relation', 'id': 100, 'tags': {'type': 'route', 'route': 'bus', 'ref': '04L', 'name': '04L: Lahug => SM City Cebu',
                                              'network': 'LTFRB Region VII', 'colour': '#ff0000'},
     'members': [
         {'type': 'node', 'ref': 1, 'role': 'stop', 'lat': 10.3270, 'lon': 123.9000},
         {'type': 'way', 'ref': 9, 'role': '', 'geometry': [
             {'lat': 10.3270, 'lon': 123.9000}, {'lat': 10.3200, 'lon': 123.9100}, {'lat': 10.3115, 'lon': 123.9180}]},
         {'type': 'node', 'ref': 2, 'role': 'stop', 'lat': 10.3115, 'lon': 123.9180}]},
    {'type': 'relation', 'id': 101, 'tags': {'type': 'route', 'route': 'bus', 'ref': '04L', 'name': '04L: SM City Cebu => Lahug'},
     'members': [{'type': 'way', 'ref': 10, 'geometry': [{'lat': 10.3115, 'lon': 123.9181}, {'lat': 10.3270, 'lon': 123.9001}]}]},
    {'type': 'relation', 'id': 102, 'tags': {'type': 'route', 'route': 'share_taxi', 'name': 'Colon - Carbon'},
     'members': [{'type': 'way', 'ref': 11, 'geometry': [{'lat': 10.2956, 'lon': 123.9020}, {'lat': 10.2925, 'lon': 123.9010}]}]},
    {'type': 'relation', 'id': 103, 'tags': {'type': 'route', 'route': 'bus', 'ref': 'NOGEO'}, 'members': []},
]}


class OsmParserTests(TestCase):
    def test_parse_and_merge_directions(self):
        routes = {r['code']: r for r in parse_overpass(SAMPLE)}
        self.assertEqual(set(routes), {'04L', 'OSM102'})          # route with no geometry dropped
        r = routes['04L']
        self.assertEqual((r['start'], r['end'], r['color'], r['osm_id']), ('Lahug', 'SM City Cebu', '#FF0000', 100))
        self.assertEqual(len(r['segments']), 2)                    # both directions merged
        self.assertEqual([s['name'] for s in r['stops']], ['Lahug Terminal', 'SM City Cebu'])
        self.assertEqual((routes['OSM102']['start'], routes['OSM102']['end']), ('Colon', 'Carbon'))

    def test_split_name(self):
        self.assertEqual(split_name({'name': '17B: Ayala Center - Carbon Market'})[:2], ('Ayala Center', 'Carbon Market'))
        self.assertEqual(split_name({'from': 'A', 'to': 'B', 'via': 'C'}), ('A', 'B', 'C'))
        self.assertEqual(split_name({})[:2], ('Unknown', 'Unknown'))

    def test_simplify_keeps_ends_and_corners(self):
        line = [[0, 0], [0, 0.0005], [0, 0.001], [0.001, 0.001]]   # straight run, then a sharp turn
        out = simplify(line)
        self.assertEqual(out, [[0, 0], [0, 0.001], [0.001, 0.001]])  # collinear point dropped, corner kept

    def test_query_contains_bbox_and_network(self):
        q = build_query((10.1, 123.7, 10.5, 124.0), network='LTFRB')
        self.assertIn('(10.1,123.7,10.5,124.0)', q)
        self.assertIn('["network"~"LTFRB"]', q)


class ImportCommandTests(TestCase):
    def run_cmd(self, *args):
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
            json.dump(SAMPLE, f)
        out = StringIO()
        call_command('import_osm_routes', '--file', f.name, *args, stdout=out)
        return out.getvalue()

    def test_import_saves_routes_and_stops(self):
        self.run_cmd()
        r = Route.objects.get(code='04L')
        self.assertEqual((r.source, r.osm_id), ('osm', 100))
        self.assertEqual(r.stops.count(), 2)
        self.assertAlmostEqual(r.stops.first().lat, 10.327, places=3)
        self.run_cmd()                                             # idempotent
        self.assertEqual(Route.objects.filter(source='osm').count(), 2)
        self.assertEqual(Stop.objects.filter(route=r).count(), 2)

    def test_dry_run_and_replace_sample(self):
        Route.objects.create(code='S1', start='a', end='b', via='c')           # a sample route
        self.run_cmd('--dry-run')
        self.assertEqual(Route.objects.count(), 1)
        self.run_cmd('--replace-sample')
        self.assertFalse(Route.objects.filter(source='sample').exists())
        self.assertEqual(Route.objects.count(), 2)

    def test_sample_route_with_same_code_is_replaced(self):
        Route.objects.create(code='04L', start='x', end='y', via='z')
        self.run_cmd()
        self.assertEqual(Route.objects.get(code='04L').source, 'osm')

    def test_bad_file_changes_nothing(self):
        Route.objects.create(code='S1', start='a', end='b', via='c')
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False) as f:
            json.dump({'elements': []}, f)
        with self.assertRaises(CommandError):
            call_command('import_osm_routes', '--file', f.name, '--replace-sample')
        self.assertEqual(Route.objects.count(), 1)

    def test_print_query(self):
        out = StringIO()
        call_command('import_osm_routes', '--print-query', stdout=out)
        self.assertIn('[out:json]', out.getvalue())


class MapViewTests(TestCase):
    def setUp(self):
        r = Route.objects.create(code='04L', start='Lahug', end='Colon', via='Mango', geometry=[[[10.32, 123.9], [10.29, 123.9]]])
        Stop.objects.create(route=r, name='Colon', order=1, lat=10.2956, lon=123.902)
        Stop.objects.create(route=r, name='No coords', order=2)

    def test_pages_embed_map_data(self):
        html = self.client.get(reverse('transportation:transportation')).content.decode()
        self.assertIn('id="map-data"', html)
        self.assertIn('leaflet.js', html)
        self.assertIn('OpenStreetMap', html)                       # attribution is added by routemap.js; script is loaded
        data = json.loads(html.split('id="map-data" type="application/json">')[1].split('</script>')[0])
        self.assertEqual(data['routes'][0]['stops'], [{'name': 'Colon', 'lat': 10.2956, 'lon': 123.902, 'n': 1}])
        detail = self.client.get(reverse('transportation:route', args=['04l']))
        self.assertEqual(detail.status_code, 200)
        self.assertContains(detail, 'data-detail="1"')

    def test_subquery_search_still_works(self):
        html = self.client.get(reverse('transportation:transportation'), {'q': 'Colon'}).content.decode()
        self.assertIn('04L', html)
        self.assertIn('No routes match', self.client.get(reverse('transportation:transportation'), {'q': 'zzz'}).content.decode())
