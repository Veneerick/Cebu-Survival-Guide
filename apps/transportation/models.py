from django.db import models


class Route(models.Model):
    """A jeepney route. MAIN table of the Route -> Stop one-to-many relationship."""
    code = models.CharField(max_length=10, unique=True)
    start = models.CharField(max_length=100)
    end = models.CharField(max_length=100)
    via = models.CharField(max_length=100)
    color = models.CharField(max_length=7, default='#1C90F7')
    path = models.TextField(help_text='SVG path used to draw the route on the map.')

    class Meta:
        ordering = ['code']

    def __str__(self):
        return f'{self.code} ({self.start} - {self.end})'


class Stop(models.Model):
    """A stop on a route. RELATED table: `route` is the foreign key to Route."""
    route = models.ForeignKey(Route, on_delete=models.CASCADE, related_name='stops')
    name = models.CharField(max_length=100)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['route_id', 'order']
        unique_together = [('route', 'order')]

    def __str__(self):
        return f'{self.route.code} #{self.order} {self.name}'


class Landmark(models.Model):
    name = models.CharField(max_length=100)
    x = models.PositiveIntegerField()
    y = models.PositiveIntegerField()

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
