from django.core.management.base import BaseCommand
from django.contrib.auth.models import Group
from django.db import transaction

from apps.safety import seed as safety_seed
from apps.shopping import seed as shopping_seed

from apps.services.models import EmergencyContact, OtherService
from apps.tips.models import Tip, TipCategory
from apps.transportation.models import Landmark, Route, Stop, TransportType

# SAMPLE routes only: approximate coordinates, straight lines between stops. They are
# flagged source='sample' and can be replaced with real data: `import_osm_routes --replace-sample`.
ROUTES = [
    ('04L', 'Lahug', 'Colon', 'Mango Avenue', '#1C90F7', [
        ('Lahug', 10.3262, 123.8995), ('JY Square', 10.3283, 123.8993), ('Mango Avenue', 10.3150, 123.8985),
        ('Fuente Osmeña', 10.3110, 123.8931), ('Colon', 10.2956, 123.9020)]),
    ('17B', 'Ayala Center', 'Carbon Market', 'Osmeña Blvd', '#D61ADC', [
        ('Ayala Center', 10.3180, 123.9055), ('Cebu Business Park', 10.3170, 123.9040),
        ('Osmeña Blvd', 10.3050, 123.8950), ('Carbon Market', 10.2925, 123.9010)]),
    ('01K', 'Talamban', 'SM City', 'Escario Street', '#A6D619', [
        ('Talamban', 10.3560, 123.9120), ('Gorordo Avenue', 10.3200, 123.9010),
        ('Escario Street', 10.3140, 123.9000), ('SM City', 10.3115, 123.9180)]),
    ('12D', 'Lahug', 'Carbon Market', 'Fuente Osmeña', '#FEC310', [
        ('Lahug', 10.3262, 123.8995), ('Fuente Osmeña', 10.3110, 123.8931),
        ('Colon', 10.2956, 123.9020), ('Carbon Market', 10.2925, 123.9010)]),
]
LANDMARKS = [('Lahug', 10.3262, 123.8995), ('Colon', 10.2956, 123.9020), ('IT Park', 10.3292, 123.9060),
             ('Carbon Market', 10.2925, 123.9010), ('Ayala Center', 10.3180, 123.9055)]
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
        if not Route.objects.filter(source='osm').exists():  # never bring sample routes back over real data
            for code, start, end, via, color, stops in ROUTES:
                route, _ = Route.objects.update_or_create(
                    code=code, defaults=dict(start=start, end=end, via=via, color=color, source='sample',
                                             geometry=[[[la, lo] for _, la, lo in stops]]))
                route.stops.all().delete()
                Stop.objects.bulk_create([Stop(route=route, name=n, order=i, lat=la, lon=lo)
                                          for i, (n, la, lo) in enumerate(stops, 1)])
        Landmark.objects.exclude(name__in=[n for n, _, _ in LANDMARKS]).filter(lat__isnull=True).delete()
        for n, la, lo in LANDMARKS:
            Landmark.objects.update_or_create(name=n, defaults=dict(lat=la, lon=lo))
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
