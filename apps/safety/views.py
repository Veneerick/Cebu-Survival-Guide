from django.shortcuts import render
from django.utils import timezone

from .models import PERIODS, AreaSafety, CommonScam, SafetyTip, period_for_hour


def safety(request):
    """
    Travel Safety Guide. Defaults to the time-of-day period it is right now in
    Cebu, and can be switched with ?when=morning|midday|evening|night.
    """
    keys = [k for k, _ in PERIODS]
    now_period = period_for_hour(timezone.localtime().hour)
    when = request.GET.get('when', now_period)
    if when not in keys:
        when = now_period
    labels = dict(PERIODS)
    return render(request, 'safety/safety.html', {
        'periods': PERIODS, 'when': when, 'when_label': labels[when], 'now_period': now_period,
        'tips': SafetyTip.objects.filter(period=when),
        'areas': AreaSafety.objects.filter(period=when),
        'scams': CommonScam.objects.all(),
    })
