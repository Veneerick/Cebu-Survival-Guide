import json
import urllib.request

from django.core.management.base import BaseCommand
from django.db.models import Count

from apps.transportation.models import Route
from apps.transportation.routing import OSRM, RoutingError, _fetch

KINDS = {'osm': 'drawn on roads by OpenStreetMap', 'snapped': 'snapped to roads (OSRM)',
         'straight': 'STRAIGHT LINES between stops', 'none': 'NO LINE'}


class Command(BaseCommand):
    help = 'Show which routes follow roads and which do not, and (with --ping) whether this computer can reach the map servers.'

    def add_arguments(self, parser):
        parser.add_argument('--ping', action='store_true', help='Also test the Overpass and OSRM servers from this computer.')

    def handle(self, *args, **o):
        rows = Route.objects.values('source', 'geometry_kind').annotate(n=Count('id')).order_by('source', 'geometry_kind')
        total = sum(r['n'] for r in rows)
        self.stdout.write(f'{total} routes in the database:')
        for r in rows:
            self.stdout.write(f"  {r['n']:>5}  source={r['source']:<7} line={KINDS.get(r['geometry_kind'], r['geometry_kind'])}")
        bad = Route.objects.filter(geometry_kind__in=['straight', 'none']).order_by('source', 'code')
        n_bad = bad.count()
        if n_bad:
            codes = ', '.join(f'{r.code}({r.source})' for r in bad[:25])
            self.stdout.write(self.style.WARNING(f'{n_bad} routes are not on roads: {codes}{" ..." if n_bad > 25 else ""}'))
            if bad.filter(source='sample').exists():
                self.stdout.write('  Sample routes are demo data with straight lines. Replace them with real ones:\n'
                                  '    python manage.py import_osm_routes --replace-sample --snap')
            if bad.filter(source='osm').exists():
                self.stdout.write('  Imported routes without a line can be routed along roads with:\n'
                                  '    python manage.py snap_routes_to_roads')
        else:
            self.stdout.write(self.style.SUCCESS('Every route follows roads.'))
        if o['ping']:
            self.ping()

    def ping(self):
        self.stdout.write('Testing map servers from this computer:')
        try:
            data = _fetch(f'{OSRM}/route/v1/driving/123.8854,10.3157;123.9000,10.3000?overview=false')
            ok = data.get('code') == 'Ok'
            self.stdout.write((self.style.SUCCESS if ok else self.style.WARNING)(f"  OSRM (road snapping): {'OK' if ok else data.get('code')}"))
        except RoutingError as exc:
            self.stdout.write(self.style.ERROR(f'  OSRM (road snapping): FAILED: {exc}'))
            if 'CERTIFICATE' in str(exc).upper() or 'SSL' in str(exc).upper():
                self.stdout.write('    This looks like a certificate problem. Try: pip install --upgrade certifi')
        try:
            req = urllib.request.Request('https://overpass-api.de/api/status', headers={'User-Agent': 'CebuSurvivalGuide/1.0'})
            with urllib.request.urlopen(req, timeout=30) as resp:
                text = resp.read().decode('utf-8', 'replace').strip().splitlines()
            self.stdout.write(self.style.SUCCESS('  Overpass (route data): OK  ' + (text[2] if len(text) > 2 else '')))
        except Exception as exc:  # noqa: BLE001 - report any network problem plainly
            self.stdout.write(self.style.ERROR(f'  Overpass (route data): FAILED: {exc}'))
