from django.db.models import Q
from django.shortcuts import render

from .models import ShopPlace, ShopTip, Souvenir


def shopping(request):
    """
    Shopping Guide: where to shop (filter/search), what to buy, and tips.
    Souvenirs are loaded together with the place that sells them (JOIN).
    """
    kinds = dict(ShopPlace.KINDS)
    kind = request.GET.get('kind', 'all')
    if kind not in kinds:
        kind = 'all'
    q = request.GET.get('q', '').strip()
    haggle = request.GET.get('haggle') == '1'

    places = ShopPlace.objects.all()
    if kind != 'all':
        places = places.filter(kind=kind)
    if haggle:
        places = places.filter(haggling_ok=True)
    if q:
        places = places.filter(Q(name__icontains=q) | Q(area__icontains=q) | Q(best_for__icontains=q)
                               | Q(description__icontains=q))

    topics = dict(ShopTip.TOPICS)
    tips = {}
    for t in ShopTip.objects.all():
        tips.setdefault(topics[t.topic], []).append(t)

    return render(request, 'shopping/shopping.html', {
        'places': places, 'kinds': ShopPlace.KINDS, 'kind': kind, 'q': q, 'haggle': haggle,
        'souvenirs': Souvenir.objects.select_related('place'), 'tips': tips,
    })
