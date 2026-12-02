import json
import tempfile
from io import StringIO
from unittest import mock

from django.core.management import call_command
from django.core.management.base import CommandError
from django.test import TestCase
from django.urls import reverse

from .models import Route, Stop
from .osm import AREAS, build_query, parse_overpass, simplify, split_name, stitch
from .routing import RoutingError, snap_route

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
        parsed = parse_overpass(SAMPLE)
        routes = {r['osm_id']: r for r in parsed}
        self.assertEqual(set(routes), {100, 102, 103})            # 100+101 merged; routes WITHOUT a line are kept
        self.assertEqual(routes[103]['kind'], 'none')
        r = routes[100]
        self.assertEqual(r['code'], '04L')
        self.assertEqual((r['start'], r['end'], r['color'], r['osm_id']), ('Lahug', 'SM City Cebu', '#FF0000', 100))
        self.assertEqual(len(r['segments']), 2)                    # both directions merged
        self.assertEqual([s['name'] for s in r['stops']], ['Lahug Terminal', 'SM City Cebu'])
        self.assertEqual((routes[102]['start'], routes[102]['end']), ('Colon', 'Carbon'))
        self.assertEqual(routes[102]['kind'], 'osm')
        self.assertTrue(routes[102]['code'].startswith('R'))      # no ref -> short generated code

    def test_split_name(self):
        self.assertEqual(split_name({'name': '17B: Ayala Center - Carbon Market'})[:2], ('Ayala Center', 'Carbon Market'))
        self.assertEqual(split_name({'from': 'A', 'to': 'B', 'via': 'C'}), ('A', 'B', 'C'))
        self.assertEqual(split_name({})[:2], ('Unknown', 'Unknown'))

    def test_simplify_keeps_ends_and_corners(self):
        line = [[0, 0], [0, 0.0005], [0, 0.001], [0.001, 0.001]]   # straight run, then a sharp turn
        out = simplify(line)
        self.assertEqual(out, [[0, 0], [0, 0.001], [0.001, 0.001]])  # collinear point dropped, corner kept

    def test_same_ref_different_routes_stay_separate(self):
        def rel(i, a, b):
            return {'type': 'relation', 'id': i, 'tags': {'ref': '01A', 'from': a, 'to': b},
                    'members': [{'type': 'way', 'ref': i, 'geometry': [{'lat': 10.3, 'lon': 123.9}, {'lat': 10.31, 'lon': 123.91}]}]}
        data = {'elements': [rel(1, 'Colon', 'Lahug'), rel(2, 'Lahug', 'Colon'), rel(3, 'Mandaue', 'Talisay')]}
        out = parse_overpass(data)
        self.assertEqual(sorted(r['code'] for r in out), ['01A', '01A-2'])   # 1+2 merged (two directions), 3 separate

    def test_stitch_joins_touching_ways(self):
        a, b, c = [[0, 0], [0, 1]], [[0, 1], [0, 2]], [[5, 5], [5, 6]]
        self.assertEqual(stitch([a, b, c]), [[[0, 0], [0, 1], [0, 2]], [[5, 5], [5, 6]]])
        self.assertEqual(stitch([a, [[0, 2], [0, 1]]]), [[[0, 0], [0, 1], [0, 2]]])   # reversed way

    def test_area_presets(self):
        self.assertLess(AREAS['island'][0], AREAS['metro'][0])
        self.assertGreater(AREAS['island'][2], AREAS['metro'][2])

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
        self.assertEqual(Route.objects.filter(source='osm').count(), 3)
        self.assertEqual(Stop.objects.filter(route=r).count(), 2)

    def test_import_keeps_routes_without_lines_and_removes_stale(self):
        stale = Route.objects.create(code='OLD', start='a', end='b', via='', source='osm', osm_id=999)
        out = self.run_cmd()
        self.assertIn('3 routes', out)
        self.assertFalse(Route.objects.filter(pk=stale.pk).exists())          # snapshot semantics
        self.assertEqual(Route.objects.get(code='NOGEO').geometry_kind, 'none')
        self.assertEqual(Route.objects.filter(source='osm').count(), 3)

    def test_import_with_snap_uses_routing(self):
        fake = mock.Mock(return_value=([[[1.0, 2.0], [1.1, 2.1]]], 1.2))
        with mock.patch('apps.transportation.management.commands.import_osm_routes.snap_route', fake):
            # route 103 has a ref but no stops -> cannot be snapped; add a 2-stop route without geometry
            data = {'elements': [
                {'type': 'node', 'id': 1, 'lat': 10.30, 'lon': 123.90, 'tags': {'name': 'A'}},
                {'type': 'node', 'id': 2, 'lat': 10.31, 'lon': 123.91, 'tags': {'name': 'B'}},
                {'type': 'relation', 'id': 7, 'tags': {'ref': 'X1', 'from': 'A', 'to': 'B'}, 'members': [
                    {'type': 'node', 'ref': 1, 'role': 'stop'}, {'type': 'node', 'ref': 2, 'role': 'stop'}]}]}
            with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False, encoding='utf-8') as f:
                json.dump(data, f)
            call_command('import_osm_routes', '--file', f.name, '--snap', stdout=StringIO())
        r = Route.objects.get(code='X1')
        self.assertEqual((r.geometry_kind, r.geometry), ('snapped', [[[1.0, 2.0], [1.1, 2.1]]]))
        self.assertEqual(fake.call_count, 1)

    def test_dry_run_and_replace_sample(self):
        Route.objects.create(code='S1', start='a', end='b', via='c')           # a sample route
        self.run_cmd('--dry-run')
        self.assertEqual(Route.objects.count(), 1)
        self.run_cmd('--replace-sample')
        self.assertFalse(Route.objects.filter(source='sample').exists())
        self.assertEqual(Route.objects.count(), 3)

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


class RoutingTests(TestCase):
    def fake_server(self, calls):
        def fetch(url):
            calls.append(url)
            # one node per requested waypoint, nudged so the path is "longer" than a straight line
            coords = [c.split(',') for c in url.split('/driving/')[1].split('?')[0].split(';')]
            return {'code': 'Ok', 'routes': [{'geometry': {'coordinates': [[float(lo), float(la)] for lo, la in coords]}}]}
        return fetch

    def test_snap_follows_returned_path_and_chunks(self):
        stops = [[10.30 + i * 0.001, 123.90] for i in range(45)]      # 45 stops -> several chunks
        calls = []
        segments, ratio = snap_route(stops, fetch=self.fake_server(calls), chunk=20)
        self.assertEqual(len(calls), 3)                              # chunks overlap by one stop
        self.assertEqual(len(segments), 1)
        self.assertEqual(segments[0][0], [10.3, 123.9])
        self.assertAlmostEqual(segments[0][-1][0], 10.344, places=3)
        self.assertAlmostEqual(ratio, 1.0, places=1)

    def test_snap_errors(self):
        with self.assertRaises(RoutingError):
            snap_route([[10.3, 123.9]])
        with self.assertRaises(RoutingError):
            snap_route([[10.3, 123.9], [10.31, 123.9]], fetch=lambda url: {'code': 'NoRoute'})

    def test_snap_command(self):
        a = Route.objects.create(code='S1', start='a', end='b', via='', geometry_kind='straight')
        Stop.objects.create(route=a, name='1', order=1, lat=10.30, lon=123.90)
        Stop.objects.create(route=a, name='2', order=2, lat=10.31, lon=123.91)
        done = Route.objects.create(code='S2', start='a', end='b', via='', geometry_kind='osm', geometry=[[[1, 1], [2, 2]]])
        few = Route.objects.create(code='S3', start='a', end='b', via='', geometry_kind='none')
        fake = mock.Mock(return_value=([[[10.30, 123.90], [10.305, 123.903], [10.31, 123.91]]], 1.1))
        with mock.patch('apps.transportation.management.commands.snap_routes_to_roads.snap_route', fake):
            call_command('snap_routes_to_roads', '--delay', '0', stdout=StringIO())
        a.refresh_from_db(); done.refresh_from_db(); few.refresh_from_db()
        self.assertEqual((a.geometry_kind, len(a.geometry[0])), ('snapped', 3))
        self.assertEqual(done.geometry_kind, 'osm')                  # untouched without --all
        self.assertEqual(few.geometry_kind, 'none')                  # <2 stops: skipped
        self.assertEqual(fake.call_count, 1)

    def test_snap_command_fails_cleanly_when_server_down(self):
        for c in 'ABCD':
            r = Route.objects.create(code=c, start='a', end='b', via='', geometry_kind='straight')
            Stop.objects.create(route=r, name='1', order=1, lat=10.30, lon=123.90)
            Stop.objects.create(route=r, name='2', order=2, lat=10.31, lon=123.91)
        with mock.patch('apps.transportation.management.commands.snap_routes_to_roads.snap_route', side_effect=RoutingError('down')):
            with self.assertRaises(CommandError):
                call_command('snap_routes_to_roads', '--delay', '0', stdout=StringIO())
        self.assertEqual(Route.objects.filter(geometry_kind='straight').count(), 4)


class ManyRoutesViewTests(TestCase):
    def test_all_routes_reachable_when_there_are_many(self):
        for i in range(40):
            Route.objects.create(code=f'R{i:02d}', start=f'S{i}', end=f'E{i}', via='', geometry_kind='none')
        html = self.client.get(reverse('transportation:transportation')).content.decode()
        self.assertIn('All 40 routes', html)
        self.assertIn('?route=R39', html)                            # a route beyond the chip limit is still linked
        self.assertIn('No map line is available', html)
        self.assertEqual(self.client.get(reverse('transportation:transportation'), {'route': 'R39'}).status_code, 200)


class RouteReportTests(TestCase):
    def test_report_flags_straight_sample_routes_and_suggests_fix(self):
        from io import StringIO

        from django.core.management import call_command
        Route.objects.create(code='S1', start='A', end='B', via='', source='sample', geometry_kind='straight')
        Route.objects.create(code='O1', start='A', end='B', via='', source='osm', geometry_kind='osm')
        out = StringIO()
        call_command('route_report', stdout=out)
        text = out.getvalue()
        self.assertIn('2 routes in the database', text)
        self.assertIn('S1(sample)', text)
        self.assertIn('import_osm_routes --replace-sample --snap', text)
        Route.objects.filter(code='S1').delete()
        out = StringIO()
        call_command('route_report', stdout=out)
        self.assertIn('Every route follows roads', out.getvalue())


class OverpassFallbackTests(TestCase):
    def fake_opener(self, results):
        calls = []

        def opener(req, timeout=0):
            calls.append(req.full_url)
            r = results[len(calls) - 1]
            if isinstance(r, Exception):
                raise r
            return mock.MagicMock(__enter__=lambda s: mock.MagicMock(read=lambda: json.dumps(r).encode()), __exit__=lambda *a: False)
        return opener, calls

    def test_falls_back_to_next_server_after_timeout_and_runtime_error(self):
        import urllib.error
        from apps.transportation.management.commands.import_osm_routes import fetch_overpass
        good = {'elements': [{'type': 'node', 'id': 1}]}
        opener, calls = self.fake_opener([TimeoutError('timed out'), {'elements': [], 'remark': 'runtime error: Query timed out'}, good])
        with mock.patch('json.load', side_effect=lambda f: json.loads(f.read())):
            data, used = fetch_overpass('q', ['http://a', 'http://b', 'http://c'], opener=opener)
        self.assertEqual((data, used), (good, 'http://c'))
        self.assertEqual(calls, ['http://a', 'http://b', 'http://c'])

    def test_all_servers_failing_names_each_one(self):
        from apps.transportation.management.commands.import_osm_routes import OverpassError, fetch_overpass
        opener, _ = self.fake_opener([TimeoutError('slow'), OSError('refused')])
        with self.assertRaises(OverpassError) as cm:
            fetch_overpass('q', ['http://a', 'http://b'], opener=opener)
        self.assertIn('http://a: slow', str(cm.exception))
        self.assertIn('http://b: refused', str(cm.exception))

    def test_split_bbox_covers_the_area(self):
        from apps.transportation.management.commands.import_osm_routes import split_bbox
        tiles = split_bbox((10.0, 123.0, 11.0, 124.0), 2)
        self.assertEqual(len(tiles), 4)
        self.assertEqual((min(t[0] for t in tiles), min(t[1] for t in tiles), max(t[2] for t in tiles), max(t[3] for t in tiles)), (10.0, 123.0, 11.0, 124.0))

    def test_tiled_import_merges_overlapping_results(self):
        rel = {'type': 'relation', 'id': 5, 'tags': {'type': 'route', 'route': 'bus', 'ref': '04L', 'from': 'A', 'to': 'B'},
               'members': [{'type': 'way', 'ref': 9, 'role': '', 'geometry': [{'lat': 10.30, 'lon': 123.90}, {'lat': 10.31, 'lon': 123.91}]}]}
        fake = mock.Mock(return_value=({'elements': [rel]}, 'http://x'))
        with mock.patch('apps.transportation.management.commands.import_osm_routes.fetch_overpass', fake):
            call_command('import_osm_routes', '--tiles', '2', '--cache-dir', tempfile.mkdtemp(), stdout=StringIO())
        self.assertEqual(fake.call_count, 4)
        self.assertEqual(Route.objects.filter(source='osm').count(), 1)       # same relation seen in 4 tiles, saved once


class OverpassResumeTests(TestCase):
    REL = {'type': 'relation', 'id': 5, 'tags': {'type': 'route', 'route': 'bus', 'ref': '04L', 'from': 'A', 'to': 'B'},
           'members': [{'type': 'way', 'ref': 9, 'role': '', 'geometry': [{'lat': 10.30, 'lon': 123.90}, {'lat': 10.31, 'lon': 123.91}]}]}

    def run_cmd(self, cache, fake, *extra):
        out = StringIO()
        mod = 'apps.transportation.management.commands.import_osm_routes'
        with mock.patch(mod + '.fetch_overpass', fake), mock.patch(mod + '.time.sleep'):
            call_command('import_osm_routes', '--tiles', '2', '--cache-dir', cache, *extra, stdout=out)
        return out.getvalue()

    def test_failed_part_is_retried_and_a_rerun_reuses_saved_parts(self):
        from apps.transportation.management.commands.import_osm_routes import OverpassError
        cache = tempfile.mkdtemp()
        ok = ({'elements': [self.REL]}, 'http://x')
        fake = mock.Mock(side_effect=[ok, OverpassError('busy'), ok, ok, ok])      # part 2 fails once, then works
        text = self.run_cmd(cache, fake)
        self.assertIn('retrying in 20s', text)
        self.assertEqual(fake.call_count, 5)
        again = mock.Mock(side_effect=AssertionError('should not download again'))
        text = self.run_cmd(cache, again)                                           # everything is saved: no downloads
        self.assertIn('reused saved result', text)
        self.assertEqual(again.call_count, 0)

    def test_gives_up_after_retries_but_keeps_finished_parts(self):
        from apps.transportation.management.commands.import_osm_routes import OverpassError
        cache = tempfile.mkdtemp()
        ok = ({'elements': [self.REL]}, 'http://x')
        fake = mock.Mock(side_effect=[ok, OverpassError('a'), OverpassError('b'), OverpassError('c')])
        with self.assertRaises(CommandError) as cm:
            self.run_cmd(cache, fake)
        self.assertIn('run the same command again', str(cm.exception))
        self.assertEqual(Route.objects.count(), 0)                                  # nothing half-imported
        resume = mock.Mock(return_value=ok)
        self.run_cmd(cache, resume)
        self.assertEqual(resume.call_count, 3)                                      # only parts 2-4 fetched
        self.assertEqual(Route.objects.filter(source='osm').count(), 1)
