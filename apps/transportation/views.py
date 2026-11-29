from django.conf import settings
from django.db.models import Q, Subquery
from django.shortcuts import get_object_or_404, render

from .models import Landmark, Route, Stop, TransportType


def search_routes(query):
    """
    SUBQUERY : routes matching the search text, either on the
    route's own fields OR because one of their STOPS matches.

        SELECT * FROM transportation_route
        WHERE code/start/end/via LIKE %q%
           OR id IN (SELECT route_id FROM transportation_stop WHERE name LIKE %q%)

    Inner query : Stop.objects.filter(name__icontains=q).values('route_id')
    Outer query : Route.objects.filter(... id__in=Subquery(inner))
    """
    routes = Route.objects.all()
    if not query:
        return routes
    stop_route_ids = Stop.objects.filter(name__icontains=query).order_by().values('route_id')
    matches = routes.filter(
        Q(code__icontains=query) | Q(start__icontains=query) |
        Q(end__icontains=query) | Q(via__icontains=query) |
        Q(id__in=Subquery(stop_route_ids))
    )
    if settings.DEBUG:
        print('\n[SUBQUERY] inner:\n', stop_route_ids.query,
              '\n[SUBQUERY] outer:\n', matches.query, flush=True)
    return matches


def transportation(request):
    """Transportation page: route search, map, route info card, ways to get around."""
    query = request.GET.get('q', '').strip()
    routes = list(search_routes(query).prefetch_related('stops'))
    code = request.GET.get('route', '')
    selected = next((r for r in routes if r.code.lower() == code.lower()), None) \
        or (routes[0] if routes else None)
    map_data = {
        'routes': [r.map_dict() for r in routes], 'selected': selected.code if selected else None,
        'landmarks': [{'name': l.name, 'lat': l.lat, 'lon': l.lon}
                      for l in Landmark.objects.filter(lat__isnull=False, lon__isnull=False)],
    }
    return render(request, 'transportation/transportation.html', {
        'query': query, 'routes': routes, 'selected': selected, 'map_data': map_data,
        'transport_types': TransportType.objects.all(),
    })


def route_detail(request, code):
    route = get_object_or_404(Route.objects.prefetch_related('stops'), code__iexact=code)
    all_stops = list(route.stops.all())
    stops = [{'n': i + 1, 'name': s.name, 'first': i == 0, 'last': i == len(all_stops) - 1}
             for i, s in enumerate(all_stops)]
    map_data = {'routes': [route.map_dict()], 'selected': route.code, 'landmarks': []}
    return render(request, 'transportation/route_detail.html', {'route': route, 'stops': stops, 'map_data': map_data})
