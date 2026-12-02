from django.conf import settings
from django.db.models import Q, Subquery
from django.shortcuts import get_object_or_404, render

from apps.services.nearby import facilities_near_route, matching_places

from .models import Landmark, Route, Stop, TransportType
from .nearby import routes_near


CHIP_LIMIT = 12   # quick-pick chips; the full list is in the 'All routes' panel


def search_routes(query, extra_route_ids=()):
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
        Q(id__in=Subquery(stop_route_ids)) | Q(id__in=list(extra_route_ids))   # routes that stop near a matching place
    )
    if settings.DEBUG:
        print('\n[SUBQUERY] inner:\n', stop_route_ids.query,
              '\n[SUBQUERY] outer:\n', matches.query, flush=True)
    return matches


def transportation(request):
    """Transportation page: route search, map, route info card, ways to get around."""
    query = request.GET.get('q', '').strip()
    # Searching "Chong Hua" or "hospital" also finds routes with a stop near those places.
    place_hits = list(matching_places(query)) if query else []
    near_ids = {n['route'].pk for f in place_hits if f.has_coords for n in routes_near(f.lat, f.lon)}
    routes = list(search_routes(query, near_ids).prefetch_related('stops'))
    code = request.GET.get('route', '')
    selected = next((r for r in routes if r.code.lower() == code.lower()), None) \
        or (routes[0] if routes else None)
    map_data = {
        'routes': [r.map_dict() for r in routes], 'selected': selected.code if selected else None,
        'landmarks': [{'name': l.name, 'lat': l.lat, 'lon': l.lon}
                      for l in Landmark.objects.filter(lat__isnull=False, lon__isnull=False)],
    }
    chips = routes[:CHIP_LIMIT]
    if selected and selected not in chips:
        chips.append(selected)
    return render(request, 'transportation/transportation.html', {
        'query': query, 'place_hits': place_hits, 'routes': routes, 'chips': chips, 'selected': selected, 'map_data': map_data,
        'transport_types': TransportType.objects.all(),
    })


def route_detail(request, code):
    route = get_object_or_404(Route.objects.prefetch_related('stops'), code__iexact=code)
    all_stops = list(route.stops.all())
    stops = [{'n': i + 1, 'name': s.name, 'first': i == 0, 'last': i == len(all_stops) - 1}
             for i, s in enumerate(all_stops)]
    nearby_places = facilities_near_route(route)
    map_data = {'routes': [route.map_dict()], 'selected': route.code,
                'landmarks': [{'name': n['facility'].name, 'lat': n['facility'].lat, 'lon': n['facility'].lon,
                               'url': n['facility'].get_absolute_url()} for n in nearby_places]}
    return render(request, 'transportation/route_detail.html', {
        'route': route, 'stops': stops, 'map_data': map_data, 'nearby_places': nearby_places})
