from django.db import models


class Route(models.Model):
    """A jeepney route. MAIN table of the Route -> Stop one-to-many relationship."""
    code = models.CharField(max_length=10, unique=True)
    start = models.CharField(max_length=100)
    end = models.CharField(max_length=100)
    via = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#1C90F7')
    path = models.TextField(blank=True, help_text='Legacy SVG path (no longer used by the map).')
    # Real map data. `geometry` is a list of line segments, each a list of [lat, lon] points.
    geometry = models.JSONField(default=list, blank=True)
    source = models.CharField(max_length=10, default='sample', choices=[('sample', 'Sample'), ('osm', 'OpenStreetMap')])
    # How `geometry` was made: osm = drawn on roads by OpenStreetMap mappers, snapped = routed along
    # roads between the stops, straight = straight lines between stops (approximate), none = no line.
    geometry_kind = models.CharField(max_length=8, default='none', choices=[
        ('osm', 'OpenStreetMap'), ('snapped', 'Snapped to roads'), ('straight', 'Straight lines'), ('none', 'None')])
    osm_id = models.BigIntegerField(null=True, blank=True, unique=True)
    network = models.CharField(max_length=100, blank=True)

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code} ({self.start} - {self.end})'

    def map_dict(self):
        """Everything the Leaflet map needs for this route (uses prefetched stops)."""
        return {
            'code': self.code, 'start': self.start, 'end': self.end, 'via': self.via,
            'color': self.color, 'source': self.source, 'kind': self.geometry_kind, 'segments': self.geometry or [],
            'stops': [{'name': s.name, 'lat': s.lat, 'lon': s.lon, 'n': i + 1}
                      for i, s in enumerate(self.stops.all()) if s.lat is not None and s.lon is not None],
        }


class Stop(models.Model):
    """A stop on a route. RELATED table: `route` is the foreign key to Route."""
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='stops')
    name = models.CharField(max_length=100)
    order = models.PositiveSmallIntegerField(default=0)
    lat = models.FloatField(null=True, blank=True)
    lon = models.FloatField(null=True, blank=True)

    class Meta:
        ordering = ['route_id', 'order']
        unique_together = [('route', 'order')]

    def __str__(self):
        return f'{self.route.code} #{self.order} {self.name}'


class Landmark(models.Model):
    name = models.CharField(max_length=100)
    x = models.PositiveIntegerField(null=True, blank=True)  # legacy SVG position
    y = models.PositiveIntegerField(null=True, blank=True)  # legacy SVG position
    lat = models.FloatField(null=True, blank=True)
    lon = models.FloatField(null=True, blank=True)

    def __str__(self):
        return self.name


class TransportType(models.Model):
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    icon = models.CharField(max_length=30)
    tile = models.CharField(max_length=10, default='blu')
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name
