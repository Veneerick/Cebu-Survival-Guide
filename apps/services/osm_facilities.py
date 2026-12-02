"""
Parse OpenStreetMap places (Overpass JSON) into Facility-shaped dicts, and match them to
the curated entries so verified hospitals get map coordinates. Pure functions, no database.
Data (c) OpenStreetMap contributors (ODbL).
"""
import re
import unicodedata

CATEGORY_TAGS = {'hospital': 'hospital', 'police': 'police', 'fire_station': 'fire', 'townhall': 'government',
                 'ferry_terminal': 'tickets', 'bus_station': 'tickets'}
STOPWORDS = {'the', 'of', 'and', 'inc', 'corp', 'foundation', 'incorporated'}


def build_query(bbox, timeout=180):
    s, w, n, e = bbox
    box = f'({s},{w},{n},{e})'
    return (
        f'[out:json][timeout:{timeout}];\n(\n'
        f'  nwr["amenity"~"^(hospital|police|fire_station|townhall|ferry_terminal|bus_station)$"]{box};\n'
        f'  nwr["healthcare"="hospital"]{box};\n'
        f'  nwr["tourism"="information"]["information"="office"]{box};\n'
        ');\nout center tags;\n'
    )


def tokens(name):
    """Lower-case, accent-free word set, e.g. "Cebu Doctors' University Hospital" -> {cebu, doctors, university, hospital}."""
    text = unicodedata.normalize('NFKD', name or '').encode('ascii', 'ignore').decode().lower()
    return {w for w in re.findall(r'[a-z0-9]+', text) if w not in STOPWORDS}


def _category(tags):
    if tags.get('amenity') in CATEGORY_TAGS:
        return CATEGORY_TAGS[tags['amenity']]
    if tags.get('healthcare') == 'hospital':
        return 'hospital'
    if tags.get('tourism') == 'information' and tags.get('information') == 'office':
        return 'tourist'
    return None


def parse_facilities(data):
    """Return a list of dicts for named places with coordinates. Unnamed places are skipped."""
    out = []
    for el in data.get('elements', []):
        tags = el.get('tags') or {}
        cat = _category(tags)
        name = (tags.get('name') or tags.get('name:en') or '').strip()
        lat = el.get('lat', (el.get('center') or {}).get('lat'))
        lon = el.get('lon', (el.get('center') or {}).get('lon'))
        if not (cat and name) or lat is None or lon is None:
            continue
        phones = [p.strip() for p in re.split(r'[;,]', tags.get('phone') or tags.get('contact:phone') or '') if p.strip()]
        site = tags.get('website') or tags.get('contact:website') or ''
        hours = tags.get('opening_hours', '')
        addr = ' '.join(x for x in [tags.get('addr:housenumber'), tags.get('addr:street')] if x)
        if tags.get('addr:suburb') or tags.get('addr:barangay'):
            addr = ', '.join(x for x in [addr, tags.get('addr:suburb') or tags.get('addr:barangay')] if x)
        out.append({
            'osm_ref': f"{el['type']}/{el['id']}", 'name': name[:160], 'category': cat,
            'lat': round(lat, 5), 'lon': round(lon, 5),
            'phone': phones[0][:80] if phones else '', 'other_phones': ', '.join(phones[1:])[:200],
            'hours': hours[:120], 'open_24h': hours.strip() == '24/7',
            'has_er': cat == 'hospital' and tags.get('emergency') == 'yes',
            'website': site if site.startswith('http') else '', 'address': addr[:255],
            'city': (tags.get('addr:city') or '')[:60], 'description': (tags.get('operator') or '')[:300],
        })
    return out


def match_curated(item, curated):
    """
    Find the curated Facility an OSM place corresponds to, by name words.
    Returns (facility, None) for one clear match, (None, 'ambiguous') if several curated entries fit
    (e.g. two campuses of one hospital), or (None, None) if there is no match.
    `curated` is a list of objects with .name, .city, .category.
    """
    osm = tokens(item['name'])
    city_hint = tokens(item.get('city', '') + ' ' + item['name'] + ' ' + item.get('address', ''))
    cands = []
    for f in curated:
        if f.category != item['category']:
            continue
        ct = tokens(f.name)
        if ct and osm and (ct <= osm or osm <= ct):
            cands.append((f, ct))
    if not cands:
        return None, None
    if len(cands) == 1:
        return cands[0][0], None
    exact = [f for f, ct in cands if ct == osm]
    if len(exact) == 1:
        return exact[0], None
    named = [f for f, ct in cands if f.city and tokens(f.city) & city_hint - {'city'}]
    if len(named) == 1:
        return named[0], None
    return None, 'ambiguous'
