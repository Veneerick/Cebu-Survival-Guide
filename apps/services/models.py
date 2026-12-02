from django.db import models
from django.utils.text import slugify


class EmergencyContact(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    number = models.CharField(max_length=20)
    icon = models.CharField(max_length=30)
    description = models.CharField(max_length=255)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return f'{self.name} ({self.number})'


class OtherService(models.Model):
    """A tile on the Services page. Links to a places list (facility_category) or a page section (anchor)."""
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    icon = models.CharField(max_length=30)
    order = models.PositiveSmallIntegerField(default=0)
    facility_category = models.CharField(max_length=12, blank=True, help_text='e.g. hospital, police, fire, government, tourist')
    anchor = models.CharField(max_length=30, blank=True, help_text='Section id on the Services page, e.g. hotlines')

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name


class Hotline(models.Model):
    """A phone number in the directory. Every entry says where it came from and when it was checked."""
    SCOPES = [('national', 'Nationwide'), ('cebu', 'Cebu')]
    CATEGORIES = [('emergency', 'Emergency'), ('disaster', 'Disasters & rescue'), ('health', 'Health & mental health'),
                  ('tourist', 'Tourist help'), ('gov', 'Government')]
    RELIABILITY = [('official', 'Official source'), ('secondary', 'Third-party listing: confirm before relying')]

    name = models.CharField(max_length=120)
    number = models.CharField(max_length=40)
    other_numbers = models.CharField(max_length=200, blank=True)
    scope = models.CharField(max_length=10, choices=SCOPES, default='national')
    category = models.CharField(max_length=10, choices=CATEGORIES, default='emergency')
    description = models.CharField(max_length=300)
    available = models.CharField(max_length=60, blank=True, help_text='e.g. 24/7')
    reliability = models.CharField(max_length=10, choices=RELIABILITY, default='secondary')
    source_url = models.URLField(blank=True)
    source_note = models.CharField(max_length=200, blank=True)
    verified_on = models.DateField(null=True, blank=True)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['category', 'order', 'name']

    def __str__(self):
        return f'{self.name}: {self.number}'

    @property
    def tel(self):
        """First phone number in dialable form, e.g. '(032) 255-8000' -> '0322558000'."""
        return ''.join(c for c in self.number if c.isdigit() or c == '+')


class Facility(models.Model):
    """A place people can go to: hospital, police station, fire station, government or tourist office, or where to buy tickets (ferry piers, bus terminals, airport)."""
    CATEGORIES = [('hospital', 'Hospital'), ('police', 'Police station'), ('fire', 'Fire station'),
                  ('government', 'Government office'), ('tourist', 'Tourist assistance'), ('rescue', 'Rescue & coast guard'),
                  ('tickets', 'Ticket outlet')]
    SOURCES = [('curated', 'Curated'), ('osm', 'OpenStreetMap')]

    name = models.CharField(max_length=160)
    slug = models.SlugField(max_length=180, unique=True, blank=True)
    category = models.CharField(max_length=12, choices=CATEGORIES)
    address = models.CharField(max_length=255, blank=True)
    city = models.CharField(max_length=60, blank=True)
    lat = models.FloatField(null=True, blank=True)
    lon = models.FloatField(null=True, blank=True)
    phone = models.CharField(max_length=80, blank=True)
    other_phones = models.CharField(max_length=200, blank=True, help_text='Extra numbers, e.g. "ER hotline (032) 232-2461"')
    hours = models.CharField(max_length=120, blank=True)
    open_24h = models.BooleanField(default=False)
    has_er = models.BooleanField(default=False, help_text='Hospital with an emergency room')
    website = models.URLField(blank=True)
    description = models.CharField(max_length=300, blank=True)
    source = models.CharField(max_length=8, choices=SOURCES, default='curated')
    source_url = models.URLField(blank=True)
    verified_on = models.DateField(null=True, blank=True)
    osm_ref = models.CharField(max_length=24, null=True, blank=True, unique=True)  # e.g. 'node/123'
    routes = models.ManyToManyField('transportation.Route', through='FacilityRoute', blank=True)

    class Meta:
        ordering = ['category', 'name']
        verbose_name_plural = 'facilities'

    def __str__(self):
        return self.name

    def get_absolute_url_name(self):
        from django.urls import reverse
        return reverse('services:place', args=[self.slug])

    get_absolute_url = get_absolute_url_name

    @property
    def has_coords(self):
        return self.lat is not None and self.lon is not None

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.name)[:150] or 'place'
            slug, n = base, 2
            while Facility.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug, n = f'{base}-{n}', n + 1
            self.slug = slug
        super().save(*args, **kwargs)


class FacilityRoute(models.Model):
    """A route an editor knows serves a place (shown first, before routes found automatically from stop coordinates)."""
    facility = models.ForeignKey(Facility, on_delete=models.CASCADE)
    route = models.ForeignKey('transportation.Route', on_delete=models.CASCADE)
    note = models.CharField(max_length=200, blank=True, help_text='e.g. "Get off at Fuente Osmeña, 3 minute walk"')

    class Meta:
        unique_together = [('facility', 'route')]
