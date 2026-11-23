from django.shortcuts import render

from .models import EmergencyContact, OtherService


def services(request):
    """Essential Services page: emergency contacts + non-emergency services."""
    return render(request, 'services/services.html', {
        'emergency': [{'id': e.slug, 'name': e.name, 'number': e.number, 'icon': e.icon,
                       'description': e.description} for e in EmergencyContact.objects.all()],
        'other': OtherService.objects.all(),
    })
