import time

from django.core.management.base import BaseCommand, CommandError

from apps.transportation.models import Route
from apps.transportation.routing import OSRM, RoutingError, snap_route


class Command(BaseCommand):
    help = ('Make route lines follow real roads by routing through each route\'s stops (OSRM / OpenStreetMap). '
            'By default fixes routes drawn as straight lines or with no line.')

    def add_arguments(self, parser):
        parser.add_argument('--route', action='append', help='Only this route code (repeatable).')
        parser.add_argument('--all', action='store_true', help='Also redo routes that already have an OSM or snapped line.')
        parser.add_argument('--endpoint', default=OSRM, help='OSRM server URL (default: public demo server).')
        parser.add_argument('--delay', type=float, default=1.0, help='Seconds to wait between routes (be polite).')
        parser.add_argument('--dry-run', action='store_true')

    def handle(self, *args, **o):
        routes = Route.objects.prefetch_related('stops')
        if o['route']:
            routes = routes.filter(code__in=o['route'])
        elif not o['all']:
            routes = routes.filter(geometry_kind__in=['straight', 'none'])
        done = failed = skipped = 0
        for r in routes:
            pts = [[s.lat, s.lon] for s in r.stops.all() if s.lat is not None and s.lon is not None]
            if len(pts) < 2:
                skipped += 1
                self.stdout.write(f'  {r.code}: skipped (needs at least 2 stops with coordinates)')
                continue
            try:
                segments, ratio = snap_route(pts, endpoint=o['endpoint'])
            except RoutingError as exc:
                failed += 1
                self.stdout.write(self.style.WARNING(f'  {r.code}: FAILED ({exc})'))
                if failed >= 3 and done == 0:
                    raise CommandError('The routing server is not reachable or is refusing requests. '
                                       'Nothing was changed. Try again later or pass --endpoint.')
                continue
            note = '  (long detour: one-way streets? check this route)' if ratio > 2.5 else ''
            self.stdout.write(f'  {r.code}: snapped to roads, {ratio:.1f}x the straight distance{note}')
            if not o['dry_run']:
                r.geometry, r.geometry_kind = segments, 'snapped'
                r.save(update_fields=['geometry', 'geometry_kind'])
            done += 1
            time.sleep(o['delay'])
        self.stdout.write(self.style.SUCCESS(f'Snapped {done}, failed {failed}, skipped {skipped}. Routing (c) OpenStreetMap contributors.'))
