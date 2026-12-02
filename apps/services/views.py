from django.db.models import Q
from django.shortcuts import get_object_or_404, render

from apps.transportation.nearby import WALK_RADIUS_M, routes_near

from .models import EmergencyContact, Facility, FacilityRoute, Hotline, OtherService


def services(request):
    """Essential Services: 911 cards, places to go, and the hotline directory (with sources)."""
    groups = {}
    for h in Hotline.objects.all():
        groups.setdefault(h.get_category_display(), []).append(h)
    return render(request, 'services/services.html', {
        'emergency': [{'id': e.slug, 'name': e.name, 'number': e.number, 'icon': e.icon,
                       'description': e.description} for e in EmergencyContact.objects.all()],
        'other': OtherService.objects.all(),
        'hotline_groups': groups,
        'checked': Hotline.objects.exclude(verified_on=None).order_by('-verified_on').values_list('verified_on', flat=True).first(),
    })


def places(request):
    """Places list with category filter, search, and a map. 'Nearest to me' runs in the browser."""
    cats = dict(Facility.CATEGORIES)
    category = request.GET.get('category', 'all')
    if category not in cats:
        category = 'all'
    q = request.GET.get('q', '').strip()
    qs = Facility.objects.all()
    if category != 'all':
        qs = qs.filter(category=category)
    if q:
        qs = qs.filter(Q(name__icontains=q) | Q(address__icontains=q) | Q(city__icontains=q))
    items = list(qs)
    data = [{'name': f.name, 'slug': f.slug, 'cat': f.get_category_display(), 'lat': f.lat, 'lon': f.lon,
             'url': f.get_absolute_url_name()} for f in items if f.has_coords]
    return render(request, 'services/places.html', {
        'places': items, 'categories': Facility.CATEGORIES, 'category': category, 'q': q,
        'category_label': cats.get(category), 'map_data': {'places': data},
        'unmapped': sum(1 for f in items if not f.has_coords),
    })


def place_detail(request, slug):
    """One place: contact buttons, directions, map, and the routes that stop within walking distance."""
    f = get_object_or_404(Facility, slug=slug)
    manual = list(FacilityRoute.objects.filter(facility=f).select_related('route'))
    nearby = routes_near(f.lat, f.lon) if f.has_coords else []
    manual_ids = {m.route_id for m in manual}
    nearby = [n for n in nearby if n['route'].pk not in manual_ids]
    stops = []
    for n in nearby:
        for s in n['route'].stops.all():
            if s.name == n['stop'] and s.lat is not None:
                stops.append({'name': s.name, 'lat': s.lat, 'lon': s.lon, 'code': n['route'].code})
                break
    if f.has_coords:
        directions = f'https://www.google.com/maps/dir/?api=1&destination={f.lat},{f.lon}'
    else:
        from urllib.parse import quote_plus
        directions = 'https://www.google.com/maps/search/?api=1&query=' + quote_plus(f'{f.name} {f.address} {f.city}')
    return render(request, 'services/place_detail.html', {
        'f': f, 'manual': manual, 'nearby': nearby, 'directions': directions, 'radius': WALK_RADIUS_M,
        'map_data': {'place': {'name': f.name, 'lat': f.lat, 'lon': f.lon}, 'stops': stops},
        'tel': ''.join(c for c in f.phone.split(',')[0] if c.isdigit() or c == '+'),
    })
