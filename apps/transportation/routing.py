"""
Make route lines follow real roads. Given a route's stops, ask a routing engine
(OSRM, which uses OpenStreetMap roads) for the driving path through them in order.
The public demo server is free but for light use only: keep the delay between calls.
"""
import json
import math
import time
import urllib.error
import urllib.request

from .osm import simplify

OSRM = 'https://router.project-osrm.org'


class RoutingError(Exception):
    pass


def _fetch(url):
    req = urllib.request.Request(url, headers={'User-Agent': 'CebuSurvivalGuide/1.0 (student project)'})
    for attempt in range(2):
        try:
            with urllib.request.urlopen(req, timeout=40) as resp:
                return json.load(resp)
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt == 0:
                time.sleep(5)
                continue
            raise RoutingError(f'routing server returned HTTP {exc.code}')
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            raise RoutingError(f'could not reach routing server: {exc}')


def length_m(points):
    """Length of a [[lat, lon], ...] line in metres."""
    rad, total = math.pi / 180, 0.0
    for (a, b), (c, d) in zip(points, points[1:]):
        h = (math.sin((c - a) * rad / 2) ** 2 +
             math.cos(a * rad) * math.cos(c * rad) * math.sin((d - b) * rad / 2) ** 2)
        total += 12742000 * math.asin(math.sqrt(h))
    return total


def snap_route(stops, endpoint=OSRM, fetch=_fetch, chunk=20):
    """
    stops: [[lat, lon], ...] in travel order (at least 2).
    Returns (segments, ratio): one road-following segment, and how much longer it is than the
    straight-line distance (a big ratio can mean a one-way detour; the caller may warn).
    """
    if len(stops) < 2:
        raise RoutingError('need at least two stops')
    line, i = [], 0
    while i < len(stops) - 1:
        part = stops[i:i + chunk]                    # chunks overlap by one stop so the path is continuous
        coords = ';'.join(f'{lon:.6f},{lat:.6f}' for lat, lon in part)
        data = fetch(f'{endpoint.rstrip("/")}/route/v1/driving/{coords}'
                     '?overview=full&geometries=geojson&steps=false&continue_straight=false')
        if data.get('code') != 'Ok' or not data.get('routes'):
            raise RoutingError(f"no road path found ({data.get('code', 'unknown')})")
        pts = [[round(lat, 5), round(lon, 5)] for lon, lat in data['routes'][0]['geometry']['coordinates']]
        line += pts[1:] if line else pts
        i += chunk - 1
    line = simplify(line, tolerance=0.00003)
    straight = length_m(stops) or 1.0
    return [line], length_m(line) / straight
