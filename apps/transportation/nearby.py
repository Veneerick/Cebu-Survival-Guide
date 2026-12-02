"""Distance helpers that connect routes (via their stops) with places on the map."""
import math

WALK_RADIUS_M = 400   # about a 5-minute walk


def haversine_m(lat1, lon1, lat2, lon2):
    rad = math.pi / 180
    a = (math.sin((lat2 - lat1) * rad / 2) ** 2 +
         math.cos(lat1 * rad) * math.cos(lat2 * rad) * math.sin((lon2 - lon1) * rad / 2) ** 2)
    return 12742000 * math.asin(math.sqrt(a))


def bbox(lat, lon, radius_m):
    """Cheap (lat_min, lat_max, lon_min, lon_max) box so the database does the first filtering."""
    dlat = radius_m / 111320
    dlon = radius_m / (111320 * max(math.cos(lat * math.pi / 180), 0.01))
    return lat - dlat, lat + dlat, lon - dlon, lon + dlon


def routes_near(lat, lon, radius_m=WALK_RADIUS_M):
    """
    Routes with a stop within `radius_m` of the point. One entry per route (its closest stop), nearest first:
    [{'route': Route, 'stop': 'Stop name', 'distance': 120}, ...]
    """
    from .models import Stop
    la0, la1, lo0, lo1 = bbox(lat, lon, radius_m)
    best = {}
    for s in Stop.objects.filter(lat__gte=la0, lat__lte=la1, lon__gte=lo0, lon__lte=lo1).select_related('route'):
        d = haversine_m(lat, lon, s.lat, s.lon)
        if d <= radius_m and (s.route_id not in best or d < best[s.route_id]['distance']):
            best[s.route_id] = {'route': s.route, 'stop': s.name, 'distance': round(d)}
    return sorted(best.values(), key=lambda x: x['distance'])
