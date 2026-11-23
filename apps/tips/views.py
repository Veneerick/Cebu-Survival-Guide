from django.conf import settings
from django.db.models import Subquery
from django.shortcuts import render

from .models import Tip, TipCategory


def tips_with_category():
    """
    JOIN : every tip together with its category.

        SELECT tip.*, category.* FROM tips_tip
        INNER JOIN tips_tipcategory ON tip.category_id = category.id

    `select_related('category')` makes Django fetch both tables in ONE query
    using that JOIN, so reading `tip.category.name` costs no extra queries.
    """
    return Tip.objects.select_related('category')


def categories_with_tips():
    """Filter-chip categories: only those that actually have tips (subquery)."""
    return TipCategory.objects.filter(id__in=Subquery(Tip.objects.values('category_id')))


def tips(request):
    """Survival Tips page with category filter chips."""
    categories = list(categories_with_tips())
    current = request.GET.get('category', 'all')
    if current not in {c.slug for c in categories}:
        current = 'all'
    qs = tips_with_category()
    if current != 'all':
        qs = qs.filter(category__slug=current)
    if settings.DEBUG:
        print('\n[JOIN] Tips page SQL:\n', qs.query, flush=True)  # shows the INNER JOIN
    items = [{'category': t.category.name, 'title': t.title, 'body': t.body,
              'badge': t.category.badge} for t in qs]
    return render(request, 'tips/tips.html', {'categories': categories, 'current': current, 'tips': items})
