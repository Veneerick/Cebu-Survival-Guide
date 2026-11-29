import json
import urllib.error
import urllib.parse
import urllib.request

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.transportation.models import Route, Stop
from apps.transportation.osm import build_query, parse_overpass

# Metro Cebu: south, west, north, east
DEFAULT_BBOX = '10.15,123.70,10.55,124.05'
ENDPOINT = 'https://overpass-api.de/api/interpreter'


class Command(BaseCommand):
    help = ('Import jeepney/bus routes (geometry + stops) for Metro Cebu from OpenStreetMap. '
            'Run with no options to query the Overpass API, or use --file with raw Overpass/OSM JSON.')

    def add_arguments(self, parser):
        parser.add_argument('--file', help='Read Overpass JSON from this file instead of the network.')
        parser.add_argument('--bbox', default=DEFAULT_BBOX, help='south,west,north,east (default: Metro Cebu).')
        parser.add_argument('--network', help='Only routes whose network tag matches this regex, e.g. "LTFRB".')
        parser.add_argument('--endpoint', default=ENDPOINT, help='Overpass API endpoint.')
        parser.add_argument('--replace-sample', action='store_true', help='Delete the built-in sample routes after a successful import.')
        parser.add_argument('--dry-run', action='store_true', help='Parse and report, but do not write to the database.')
        parser.add_argument('--print-query', action='store_true', help='Print the Overpass query (to paste into overpass-turbo.eu) and exit.')

    def handle(self, *args, **o):
        try:
            bbox = tuple(float(x) for x in o['bbox'].split(','))
            assert len(bbox) == 4
        except (ValueError, AssertionError):
            raise CommandError('--bbox must be four numbers: south,west,north,east')
        query = build_query(bbox, o['network'])
        if o['print_query']:
            self.stdout.write(query)
            return

        if o['file']:
            try:
                with open(o['file'], encoding='utf-8') as f:
                    data = json.load(f)
            except (OSError, ValueError) as exc:
                raise CommandError(f'Could not read {o["file"]}: {exc}')
        else:
            self.stdout.write('Querying Overpass (this can take up to a minute)...')
            req = urllib.request.Request(
                o['endpoint'], data=urllib.parse.urlencode({'data': query}).encode(),
                headers={'User-Agent': 'CebuSurvivalGuide/1.0 (student project)'})
            try:
                with urllib.request.urlopen(req, timeout=240) as resp:
                    data = json.load(resp)
            except urllib.error.HTTPError as exc:
                hint = ' The server is busy or rate-limiting; wait a few minutes and retry.' if exc.code in (429, 504) else ''
                raise CommandError(f'Overpass returned HTTP {exc.code}.{hint}')
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                raise CommandError(f'Could not reach Overpass: {exc}. '
                                   'Run with --print-query, paste the query into overpass-turbo.eu, '
                                   'export the raw OSM JSON, then use --file.')

        routes = parse_overpass(data)
        if not routes:
            raise CommandError('No routes with geometry found. Nothing was changed.')
        with_stops = sum(1 for r in routes if r['stops'])
        self.stdout.write(f'Found {len(routes)} routes ({with_stops} with stops, '
                          f'{len(routes) - with_stops} without).')
        if o['dry_run']:
            for r in routes[:15]:
                self.stdout.write(f"  {r['code']:>8}  {r['start']} -> {r['end']}  "
                                  f"({len(r['segments'])} segments, {len(r['stops'])} stops)")
            self.stdout.write('Dry run: nothing saved.')
            return

        with transaction.atomic():
            for r in routes:
                existing = Route.objects.filter(code=r['code']).exclude(osm_id=r['osm_id']).first()
                if existing and existing.source == 'osm':
                    r['code'] = f"{r['code'][:6]}-{r['osm_id'] % 10000}"   # keep codes unique
                elif existing:
                    existing.delete()  # an OSM route replaces a sample route with the same code
                route, _ = Route.objects.update_or_create(
                    osm_id=r['osm_id'],
                    defaults=dict(code=r['code'], start=r['start'], end=r['end'], via=r['via'],
                                  color=r['color'], network=r['network'], geometry=r['segments'], source='osm'))
                route.stops.all().delete()
                Stop.objects.bulk_create([Stop(route=route, name=s['name'], order=i, lat=s['lat'], lon=s['lon'])
                                          for i, s in enumerate(r['stops'], 1)])
            if o['replace_sample']:
                n, _ = Route.objects.filter(source='sample').delete()
                self.stdout.write(f'Removed sample routes ({n} rows incl. stops).')
        self.stdout.write(self.style.SUCCESS(
            f'Imported {len(routes)} routes. Map data (c) OpenStreetMap contributors.'))
