from django.db.models import Q
from django.shortcuts import render

from .models import Word


def language(request):
    """
    Phrasebook dictionary: Cebuano word, English and Korean translation, plus what it means.
    Search works in any of the three languages (and in the meaning text); category chips narrow it down.
    With no filter the words are grouped by category.
    """
    labels = dict(Word.CATEGORIES)
    category = request.GET.get('category', 'all')
    if category not in labels:
        category = 'all'
    q = request.GET.get('q', '').strip()

    words = Word.objects.all()
    if category != 'all':
        words = words.filter(category=category)
    if q:
        words = words.filter(Q(cebuano__icontains=q) | Q(english__icontains=q) | Q(korean__icontains=q)
                             | Q(romanization__icontains=q) | Q(meaning__icontains=q))
    words = list(words)

    groups = []
    if category == 'all' and not q:
        for key, label in Word.CATEGORIES:
            items = [w for w in words if w.category == key]
            if items:
                groups.append({'key': key, 'label': label, 'words': items})
    elif words:
        groups.append({'key': category, 'label': labels.get(category, 'Results'), 'words': words})

    return render(request, 'language/language.html', {
        'groups': groups, 'count': len(words), 'q': q, 'category': category, 'categories': Word.CATEGORIES,
    })
