import hashlib
import json
import time
from pathlib import Path
import urllib.error
import urllib.parse
import urllib.request

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.transportation.models import Route, Stop
from apps.transportation.osm import AREAS, build_query, parse_overpass
from apps.transportation.routing import OSRM, RoutingError, snap_route

# Public Overpass servers, tried in order. The first is often busy, so a timeout moves on to the next one.
MIRRORS = ['https://overpass-api.de/api/interpreter',
           'https://overpass.kumi.systems/api/interpreter',
           'https://overpass.private.coffee/api/interpreter']
ENDPOINT = MIRRORS[0]


class OverpassError(Exception):
    pass


def fetch_overpass(query, endpoints, timeout=360, opener=urllib.request.urlopen):
    """POST the query to each server in turn; return (json, url) from the first that answers properly."""
    errors = []
    for url in endpoints:
        req = urllib.request.Request(url, data=urllib.parse.urlencode({'data': query}).encode(),
                                     headers={'User-Agent': 'CebuSurvivalGuide/1.0 (student project)'})
        try:
            with opener(req, timeout=timeout) as resp:
                data = json.load(resp)
        except urllib.error.HTTPError as exc:
            errors.append(f'{url}: HTTP {exc.code}')
            continue
        except (OSError, ValueError) as exc:          # URLError, timeouts and bad JSON
            errors.append(f'{url}: {exc}')
            continue
        remark = str(data.get('remark', ''))
        if 'error' in remark.lower():                 # Overpass answers 200 with a partial result when it runs out of time
            errors.append(f'{url}: {remark[:90]}')
            continue
        return data, url
    raise OverpassError(' | '.join(errors))


def split_bbox(bbox, n):
    """Cut (south, west, north, east) into an n x n grid of smaller boxes."""
    s, w, nn, e = bbox
    return [(s + (nn - s) * i / n, w + (e - w) * j / n, s + (nn - s) * (i + 1) / n, w + (e - w) * (j + 1) / n)
            for i in range(n) for j in range(n)]


class Command(BaseCommand):
    help = ('Import ALL jeepney/bus/van routes (lines + stops) from OpenStreetMap. Run with no options to query the '
            'Overpass API, or use --file with raw Overpass/OSM JSON. Each import is a snapshot of its area.')

    def add_arguments(self, parser):
        parser.add_argument('--area', choices=list(AREAS), default='metro', help='metro (default) or island (all of Cebu island).')
        parser.add_argument('--bbox', help='Custom box south,west,north,east (overrides --area).')
        parser.add_argument('--file', help='Read Overpass JSON from this file instead of the network.')
        parser.add_argument('--network', help='Only routes whose network tag matches this regex, e.g. "LTFRB". Default: all.')
        parser.add_argument('--endpoint', help='Use only this Overpass server (default: try several public ones).')
        parser.add_argument('--cache-dir', default=str(Path(settings.BASE_DIR) / 'overpass_cache'),
                            help='Finished parts are saved here, so a rerun only fetches the parts that failed.')
        parser.add_argument('--refresh', action='store_true', help='Ignore saved parts and download everything again.')
        parser.add_argument('--retries', type=int, default=3, help='Tries per part before giving up (waits longer each time).')
        parser.add_argument('--tiles', type=int, default=1, help='Split the area into N x N smaller queries (try 2 or 3 if Overpass times out).')
        parser.add_argument('--snap', action='store_true', help='After importing, route lines for routes that have stops but no line along roads (OSRM).')
        parser.add_argument('--osrm', default=OSRM, help='OSRM server used by --snap.')
        parser.add_argument('--replace-sample', action='store_true', help='Delete the built-in sample routes after a successful import.')
        parser.add_argument('--keep-old', action='store_true', help='Do not delete previously imported OSM routes missing from this import.')
        parser.add_argument('--dry-run', action='store_true', help='Parse and report, but do not write to the database.')
        parser.add_argument('--print-query', action='store_true', help='Print the Overpass query (for overpass-turbo.eu) and exit.')

    def handle(self, *args, **o):
        try:
            bbox = tuple(float(x) for x in (o['bbox'] or ','.join(map(str, AREAS[o['area']]))).split(','))
            assert len(bbox) == 4
        except (ValueError, AssertionError):
            raise CommandError('--bbox must be four numbers: south,west,north,east')
        query = build_query(bbox, o['network'], timeout=300 if o['area'] == 'island' else 180)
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
            endpoints = [o['endpoint']] if o['endpoint'] else MIRRORS
            tiles = split_bbox(bbox, o['tiles']) if o['tiles'] > 1 else [bbox]
            elements = {}
            self.stdout.write(f'Querying Overpass in {len(tiles)} part(s) (this can take a few minutes)...')
            cache = Path(o['cache_dir'])
            for i, tb in enumerate(tiles, 1):
                q = build_query(tb, o['network'], timeout=300 if o['area'] == 'island' else 180) if len(tiles) > 1 else query
                saved = cache / f"part_{hashlib.sha1(q.encode()).hexdigest()[:16]}.json"
                part = None
                if saved.exists() and not o['refresh']:
                    try:
                        part = json.loads(saved.read_text(encoding='utf-8'))
                        self.stdout.write(f'  part {i}/{len(tiles)}: reused saved result ({len(part.get("elements", []))} elements)')
                    except ValueError:
                        part = None
                tries = max(1, o['retries'])
                for attempt in range(1, tries + 1):
                    if part is not None:
                        break
                    try:
                        part, used = fetch_overpass(q, endpoints)
                    except OverpassError as exc:
                        if attempt == tries:
                            raise CommandError(
                                f'Could not get route data from Overpass (part {i} of {len(tiles)}): {exc}. '
                                'Parts that finished are saved, so run the same command again in a few minutes and it continues from here. '
                                'Or use --print-query, paste the query into overpass-turbo.eu, export the raw OSM JSON, then use --file.')
                        wait = 20 * attempt
                        self.stdout.write(f'  part {i}/{len(tiles)}: servers busy, retrying in {wait}s (try {attempt} of {tries})')
                        time.sleep(wait)
                        continue
                    self.stdout.write(f'  part {i}/{len(tiles)}: {len(part.get("elements", []))} elements from {used}')
                    cache.mkdir(parents=True, exist_ok=True)
                    saved.write_text(json.dumps(part), encoding='utf-8')
                for el in part.get('elements', []):
                    elements[(el.get('type'), el.get('id'))] = el      # tiles overlap, so merge by id
            data = {'elements': list(elements.values())}

        total_rel = sum(1 for e in data.get('elements', []) if e.get('type') == 'relation')
        routes = parse_overpass(data)
        if not routes:
            raise CommandError('No route relations found in the data. Nothing was changed.')
        n_line = sum(1 for r in routes if r['segments'])
        n_stop = sum(1 for r in routes if r['stops'])
        self.stdout.write(f'OpenStreetMap returned {total_rel} route relations -> {len(routes)} routes '
                          f'({n_line} with a drawn line, {n_stop} with stops).')
        bare = [r['code'] for r in routes if not r['segments'] and len(r['stops']) < 2]
        if bare:
            self.stdout.write(f'  {len(bare)} routes have neither a line nor 2+ stops yet (listed, but cannot be mapped): '
                              + ', '.join(bare[:25]) + (' ...' if len(bare) > 25 else ''))
        if o['dry_run']:
            for r in routes[:20]:
                self.stdout.write(f"  {r['code']:>10}  {r['start']} -> {r['end']}  "
                                  f"({len(r['segments'])} lines, {len(r['stops'])} stops)")
            self.stdout.write('Dry run: nothing saved.')
            return

        with transaction.atomic():
            ids = {r['osm_id'] for r in routes}
            if not o['keep_old']:
                Route.objects.filter(source='osm').exclude(osm_id__in=ids).delete()
            Route.objects.filter(source='sample', code__in=[r['code'] for r in routes]).delete()
            for r in routes:
                if Route.objects.filter(code=r['code']).exclude(osm_id=r['osm_id']).exists():   # only with --keep-old
                    r['code'] = f"{r['code'][:5]}-{r['osm_id'] % 10000}"
                route, _ = Route.objects.update_or_create(
                    osm_id=r['osm_id'],
                    defaults=dict(code=r['code'], start=r['start'], end=r['end'], via=r['via'], color=r['color'],
                                  network=r['network'], geometry=r['segments'], geometry_kind=r['kind'], source='osm'))
                route.stops.all().delete()
                Stop.objects.bulk_create([Stop(route=route, name=s['name'], order=i, lat=s['lat'], lon=s['lon'])
                                          for i, s in enumerate(r['stops'], 1)])
            if o['replace_sample']:
                n, _ = Route.objects.filter(source='sample').delete()
                self.stdout.write(f'Removed sample routes ({n} rows incl. stops).')
        self.stdout.write(self.style.SUCCESS(f'Imported {len(routes)} routes. Map data (c) OpenStreetMap contributors.'))

        if o['snap']:
            todo = Route.objects.filter(source='osm', geometry_kind='none').prefetch_related('stops')
            ok = bad = 0
            for route in todo:
                pts = [[s.lat, s.lon] for s in route.stops.all()]
                if len(pts) < 2:
                    continue
                try:
                    route.geometry, _ = snap_route(pts, endpoint=o['osrm'])
                except RoutingError as exc:
                    bad += 1
                    self.stdout.write(self.style.WARNING(f'  {route.code}: could not snap ({exc})'))
                    continue
                route.geometry_kind = 'snapped'
                route.save(update_fields=['geometry', 'geometry_kind'])
                ok += 1
            self.stdout.write(f'Snapped {ok} routes along roads ({bad} failed).')
