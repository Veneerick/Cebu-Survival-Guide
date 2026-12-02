import json
import urllib.error
import urllib.parse
import urllib.request

from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

from apps.services.models import Facility
from apps.services.osm_facilities import build_query, match_curated, parse_facilities
from apps.transportation.osm import AREAS

ENDPOINT = 'https://overpass-api.de/api/interpreter'


class Command(BaseCommand):
    help = ('Import hospitals, police stations, fire stations, government and tourist offices from OpenStreetMap. '
            'Curated entries (with verified phone numbers) are never overwritten: they only gain map coordinates.')

    def add_arguments(self, parser):
        parser.add_argument('--area', choices=list(AREAS), default='metro', help='metro (default) or island.')
        parser.add_argument('--bbox', help='Custom box south,west,north,east (overrides --area).')
        parser.add_argument('--file', help='Read Overpass JSON from a file instead of the network.')
        parser.add_argument('--endpoint', default=ENDPOINT)
        parser.add_argument('--keep-old', action='store_true', help='Keep previously imported places missing from this import.')
        parser.add_argument('--dry-run', action='store_true')
        parser.add_argument('--print-query', action='store_true', help='Print the Overpass query for overpass-turbo.eu and exit.')

    def handle(self, *args, **o):
        try:
            bbox = tuple(float(x) for x in (o['bbox'] or ','.join(map(str, AREAS[o['area']]))).split(','))
            assert len(bbox) == 4
        except (ValueError, AssertionError):
            raise CommandError('--bbox must be four numbers: south,west,north,east')
        query = build_query(bbox)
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
            self.stdout.write('Querying Overpass (this can take a minute)...')
            req = urllib.request.Request(o['endpoint'], data=urllib.parse.urlencode({'data': query}).encode(),
                                         headers={'User-Agent': 'CebuSurvivalGuide/1.0 (student project)'})
            try:
                with urllib.request.urlopen(req, timeout=240) as resp:
                    data = json.load(resp)
            except urllib.error.HTTPError as exc:
                raise CommandError(f'Overpass returned HTTP {exc.code}. If it is busy (429/504), wait a few minutes and retry.')
            except (urllib.error.URLError, TimeoutError, ValueError) as exc:
                raise CommandError(f'Could not reach Overpass: {exc}. Use --print-query with overpass-turbo.eu, '
                                   'export raw OSM JSON, then --file.')
        items = parse_facilities(data)
        if not items:
            raise CommandError('No named places found in the data. Nothing was changed.')

        curated = list(Facility.objects.filter(source='curated'))
        enriched, dupes, ambiguous, fresh = [], 0, [], []
        for it in items:
            match, why = match_curated(it, curated)
            if why == 'ambiguous':
                ambiguous.append(it['name'])
            elif match:
                if not match.has_coords:
                    enriched.append((match, it))
                else:
                    dupes += 1
            else:
                fresh.append(it)
        counts = {}
        for it in fresh:
            counts[it['category']] = counts.get(it['category'], 0) + 1
        self.stdout.write(f'OpenStreetMap returned {len(items)} named places: {len(fresh)} new '
                          f'({", ".join(f"{v} {k}" for k, v in sorted(counts.items())) or "none"}), '
                          f'{len(enriched)} gave coordinates to curated entries, {dupes} already known.')
        if ambiguous:
            self.stdout.write(self.style.WARNING('Skipped (matches several curated entries; set coordinates in the admin): '
                                                 + ', '.join(sorted(set(ambiguous)))))
        if o['dry_run']:
            self.stdout.write('Dry run: nothing saved.')
            return

        with transaction.atomic():
            for f, it in enriched:
                f.lat, f.lon = it['lat'], it['lon']
                f.address = f.address or it['address']
                f.save(update_fields=['lat', 'lon', 'address'])
            keep = set()
            for it in fresh:
                keep.add(it['osm_ref'])
                Facility.objects.update_or_create(osm_ref=it['osm_ref'], defaults={
                    **{k: it[k] for k in ('name', 'category', 'lat', 'lon', 'phone', 'other_phones', 'hours', 'open_24h',
                                         'has_er', 'website', 'address', 'city', 'description')},
                    'source': 'osm', 'source_url': f"https://www.openstreetmap.org/{it['osm_ref']}"})
            if not o['keep_old']:
                Facility.objects.filter(source='osm').exclude(osm_ref__in=keep).delete()
        still = [f.name for f in Facility.objects.filter(source='curated', lat__isnull=True)]
        self.stdout.write(self.style.SUCCESS(f'Imported {len(fresh)} places. Data (c) OpenStreetMap contributors.'))
        if still:
            self.stdout.write('Curated places still without a map pin (add coordinates in the admin): ' + ', '.join(still))
