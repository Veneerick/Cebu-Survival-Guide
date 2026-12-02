from apps.transportation.nearby import WALK_RADIUS_M, bbox, haversine_m

from .models import Facility


def facilities_near_route(route, radius_m=WALK_RADIUS_M):
    """
    Places (hospitals, police, ...) within walking distance of any stop on the route, nearest first:
    [{'facility': Facility, 'stop': 'Stop name', 'distance': 120}, ...]
    """
    found = {}
    for stop in route.stops.all():
        if stop.lat is None or stop.lon is None:
            continue
        la0, la1, lo0, lo1 = bbox(stop.lat, stop.lon, radius_m)
        for f in Facility.objects.filter(lat__gte=la0, lat__lte=la1, lon__gte=lo0, lon__lte=lo1):
            d = haversine_m(stop.lat, stop.lon, f.lat, f.lon)
            if d <= radius_m and (f.pk not in found or d < found[f.pk]['distance']):
                found[f.pk] = {'facility': f, 'stop': stop.name, 'distance': round(d)}
    return sorted(found.values(), key=lambda x: x['distance'])


def matching_places(query, limit=6):
    """Places whose name, address or category matches a search word (used by the route search)."""
    from django.db.models import Q
    q = query.strip()
    if not q:
        return Facility.objects.none()
    cats = [k for k, label in Facility.CATEGORIES if q.lower() in (k, label.lower(), label.lower() + 's')]
    cond = Q(name__icontains=q) | Q(address__icontains=q)
    if cats:
        cond |= Q(category__in=cats)
    return Facility.objects.filter(cond)[:limit]
