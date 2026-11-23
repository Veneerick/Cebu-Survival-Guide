from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from django.db import transaction

from apps.safety import seed as safety_seed
from apps.shopping import seed as shopping_seed

from apps.services.models import EmergencyContact, OtherService
from apps.tips.models import Tip, TipCategory
from apps.transportation.models import Landmark, Route, Stop, TransportType

ROUTES = [
    ('04L', 'Lahug', 'Colon', 'Mango Avenue', '#1C90F7',
     'M470 90 L400 140 L330 190 L270 240 L200 290',
     ['Lahug', 'JY Square', 'Mango Avenue', 'Fuente Osmeña', 'Colon']),
    ('17B', 'Ayala Center', 'Carbon Market', 'Osmeña Blvd', '#D61ADC',
     'M470 90 L520 190 L470 260 L350 320 L270 330',
     ['Ayala Center', 'Cebu Business Park', 'Osmeña Blvd', 'Carbon Market']),
    ('01K', 'Talamban', 'SM City', 'Escario Street', '#A6D619',
     'M120 350 L200 290 L330 250 L400 210 L560 160',
     ['Talamban', 'Gorordo Avenue', 'Escario Street', 'SM City']),
    ('12D', 'Lahug', 'Carbon Market', 'Fuente Osmeña', '#FEC310',
     'M470 90 L430 200 L350 260 L300 300 L270 330',
     ['Lahug', 'Fuente Osmeña', 'Colon', 'Carbon Market']),
]
LANDMARKS = [('Lahug', 470, 90), ('Colon', 200, 290), ('IT Park', 520, 190),
             ('Carbon', 270, 330), ('Ayala', 400, 210)]
TYPES = [
    ('Jeepney', 'Cheapest option. Flag down, pay the driver.', 'jeep', 'mag'),
    ('Bus', 'Best for longer city-to-city trips.', 'bus', 'grn'),
    ('Taxi', 'Metered. Ask the driver to use the meter.', 'taxi', 'amb'),
    ('Modern Jeepney', 'Air-conditioned, fixed stops.', 'modern', 'blu'),
]
CATEGORIES = [('Transport', 'transport', 'blu'), ('Safety', 'safety', 'grn'),
              ('Weather', 'weather', 'amb'), ('Money', 'money', 'mag')]
TIPS = [
    ('transport', 'Carry small bills', 'Jeepney drivers rarely have change for large notes. Keep coins and small bills ready.'),
    ('transport', "Say 'para' to get off", "Call out 'para' or tap the roof or rail when you want the driver to stop."),
    ('transport', 'Ask for the meter', 'In a taxi, ask the driver to use the meter before you ride.'),
    ('safety', 'Guard your phone and wallet', 'Keep valuables in front pockets or a zipped bag in crowded areas and on jeepneys.'),
    ('safety', 'Save emergency numbers offline', 'Store 911 and the Red Cross number in your phone before you need them.'),
    ('safety', 'Share your trip', 'Tell someone your route when you travel at night or to unfamiliar areas.'),
    ('weather', 'Check typhoon advisories', 'Follow official weather bulletins before long trips during typhoon season.'),
    ('weather', 'Know your evacuation spot', 'Ask your hotel or host where the nearest evacuation center is.'),
    ('weather', 'Expect flooded streets', 'Heavy rain can flood low areas quickly. Allow extra travel time.'),
]
# 'Money' has no tips on purpose: it shows the subquery filtering empty categories.
EMERGENCY = [
    ('police', 'Police', '911', 'shield', 'Crime, theft, or immediate danger. Stay on the line.'),
    ('fire', 'Fire Department', '911', 'flame', 'Fires, explosions, and rescue situations.'),
    ('medical', 'Ambulance / Medical Emergency', '911', 'medical', 'Serious injury or sudden illness needing urgent care.'),
    ('redcross', 'Philippine Red Cross', '143', 'cross', 'First aid, blood services, and disaster response.'),
]
OTHER = [
    ('Hospitals', 'Find nearby hospitals and clinics', 'hospital'),
    ('Government Offices', 'City Hall and public services', 'building'),
    ('Tourist Assistance', 'Help for visitors', 'compass'),
    ('Disaster Information', 'Typhoon and earthquake updates', 'storm'),
]


class Command(BaseCommand):
    help = 'Load (or refresh) the Cebu Survival Guide sample data. Safe to run repeatedly.'

    @transaction.atomic
    def handle(self, *args, **opts):
        for code, start, end, via, color, path, stops in ROUTES:
            route, _ = Route.objects.update_or_create(
                code=code, defaults=dict(start=start, end=end, via=via, color=color, path=path))
            route.stops.all().delete()
            Stop.objects.bulk_create([Stop(route=route, name=n, order=i) for i, n in enumerate(stops, 1)])
        for n, x, y in LANDMARKS:
            Landmark.objects.update_or_create(name=n, defaults=dict(x=x, y=y))
        for i, (n, d, ic, t) in enumerate(TYPES):
            TransportType.objects.update_or_create(name=n, defaults=dict(description=d, icon=ic, tile=t, order=i))
        for n, s, b in CATEGORIES:
            TipCategory.objects.update_or_create(slug=s, defaults=dict(name=n, badge=b))
        for slug, title, body in TIPS:
            Tip.objects.update_or_create(category=TipCategory.objects.get(slug=slug), title=title,
                                         defaults=dict(body=body))
        for i, (s, n, num, ic, d) in enumerate(EMERGENCY):
            EmergencyContact.objects.update_or_create(slug=s, defaults=dict(name=n, number=num, icon=ic, description=d, order=i))
        for i, (n, d, ic) in enumerate(OTHER):
            OtherService.objects.update_or_create(name=n, defaults=dict(description=d, icon=ic, order=i))
        shopping_seed.run()
        safety_seed.run()
        Group.objects.get_or_create(name='Moderators')  # add users here to let them moderate
        self.stdout.write(self.style.SUCCESS('Sample data loaded.'))
