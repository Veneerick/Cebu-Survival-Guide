"""
Turn OpenStreetMap route data (Overpass API JSON) into plain dicts that the
import command saves as Route / Stop rows. Pure functions, no database access,
so they are easy to test.

OSM data is © OpenStreetMap contributors (ODbL). Keep the attribution on the map.
"""
import re

PALETTE = ['#1C90F7', '#D61ADC', '#A6D619', '#FEC310', '#FF0009', '#00A88F', '#7A3FF2', '#F26B1D']
ROUTE_TAGS = 'bus|share_taxi|minibus'
STOP_ROLES = ('stop', 'stop_entry_only', 'stop_exit_only', 'platform', 'platform_entry_only', 'platform_exit_only')
SEPARATORS = re.compile(r'\s*(?:=>|->|→|⇒|–|—|-|\bto\b)\s*', re.I)


def build_query(bbox, network=None, timeout=180):
    """Overpass QL: route relations in the bounding box (south,west,north,east) plus their stop nodes."""
    s, w, n, e = bbox
    net = f'["network"~"{network}"]' if network else ''
    return (
        f'[out:json][timeout:{timeout}];\n'
        f'rel["type"="route"]["route"~"^({ROUTE_TAGS})$"]{net}({s},{w},{n},{e})->.routes;\n'
        '.routes out geom;\n'
        'node(r.routes:"stop"); out;\n'
        'node(r.routes:"platform"); out;\n'
    )


def simplify(points, tolerance=0.00004):
    """Ramer-Douglas-Peucker line simplification (tolerance in degrees, about 4 m)."""
    if len(points) < 3:
        return points

    def dist(p, a, b):
        (x, y), (x1, y1), (x2, y2) = p, a, b
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return ((x - x1) ** 2 + (y - y1) ** 2) ** 0.5
        t = max(0, min(1, ((x - x1) * dx + (y - y1) * dy) / (dx * dx + dy * dy)))
        return ((x - (x1 + t * dx)) ** 2 + (y - (y1 + t * dy)) ** 2) ** 0.5

    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        i, j = stack.pop()
        idx, far = None, 0
        for k in range(i + 1, j):
            d = dist(points[k], points[i], points[j])
            if d > far:
                idx, far = k, d
        if idx is not None and far > tolerance:
            keep[idx] = True
            stack += [(i, idx), (idx, j)]
    return [p for p, k in zip(points, keep) if k]


def split_name(tags):
    """Return (start, end, via) from from/to/via tags, falling back to the route name."""
    start, end, via = tags.get('from', ''), tags.get('to', ''), tags.get('via', '')
    if not (start and end):
        name = tags.get('name', '')
        name = re.sub(r'^[^:]{1,12}:\s*', '', name)          # drop a leading "04L:" prefix
        parts = [p.strip() for p in SEPARATORS.split(name) if p.strip()]
        if len(parts) >= 2:
            start, end = start or parts[0], end or parts[-1]
    return start or 'Unknown', end or 'Unknown', via


def _color(tags, key):
    c = tags.get('colour') or tags.get('color') or ''
    if re.fullmatch(r'#[0-9a-fA-F]{6}', c):
        return c.upper()
    return PALETTE[sum(map(ord, str(key))) % len(PALETTE)]  # stable across runs


def parse_overpass(data):
    """
    Parse an Overpass JSON response (the query above, or the same query run in
    overpass-turbo and exported as raw OSM data) into a list of route dicts.
    Relations sharing a `ref` (usually the two directions of one route) are merged:
    geometry is combined and stops come from the first direction that has any.
    """
    elements = data.get('elements', [])
    nodes = {e['id']: e for e in elements if e.get('type') == 'node'}
    merged = {}
    for rel in (e for e in elements if e.get('type') == 'relation'):
        tags = rel.get('tags', {})
        code = (tags.get('ref') or '').strip() or f"OSM{rel['id']}"
        segments, stops = [], []
        for m in rel.get('members', []):
            if m.get('type') == 'way' and m.get('geometry'):
                pts = [[round(p['lat'], 5), round(p['lon'], 5)] for p in m['geometry']]
                pts = simplify(pts)
                if len(pts) >= 2:
                    segments.append(pts)
            elif m.get('type') == 'node' and m.get('role') in STOP_ROLES:
                node = nodes.get(m.get('ref'), {})
                name = (node.get('tags') or {}).get('name') or ''
                lat, lon = node.get('lat', m.get('lat')), node.get('lon', m.get('lon'))
                if lat is None or lon is None:
                    continue
                if stops and stops[-1]['name'] == name and name:
                    continue
                stops.append({'name': name or 'Unnamed stop', 'lat': round(lat, 5), 'lon': round(lon, 5)})
        start, end, via = split_name(tags)
        item = merged.get(code)
        if item is None:
            merged[code] = {'osm_id': rel['id'], 'code': code[:10], 'start': start[:100], 'end': end[:100],
                            'via': via[:100], 'color': _color(tags, code), 'network': tags.get('network', '')[:100],
                            'segments': segments, 'stops': stops}
        else:
            item['segments'] += segments
            if not item['stops']:
                item['stops'] = stops
    return [r for r in merged.values() if r['segments']]
