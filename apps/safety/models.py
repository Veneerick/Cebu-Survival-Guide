from django.db import models

PERIODS = [('morning', 'Morning (5 AM - 11 AM)'), ('midday', 'Daytime (11 AM - 4 PM)'),
           ('evening', 'Evening (4 PM - 9 PM)'), ('night', 'Late night (9 PM - 5 AM)')]
PERIOD_RANGES = {'morning': (5, 11), 'midday': (11, 16), 'evening': (16, 21)}


def period_for_hour(hour):
    for key, (lo, hi) in PERIOD_RANGES.items():
        if lo <= hour < hi:
            return key
    return 'night'


class SafetyTip(models.Model):
    LEVELS = [('info', 'Good to know'), ('caution', 'Be careful'), ('warning', 'High alert')]
    period = models.CharField(max_length=10, choices=PERIODS)
    title = models.CharField(max_length=120)
    body = models.TextField()
    level = models.CharField(max_length=10, choices=LEVELS, default='info')
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['period', 'order']

    def __str__(self):
        return f'[{self.period}] {self.title}'


class AreaSafety(models.Model):
    """General guidance per area and time of day. Not official crime statistics."""
    LEVELS = [('low', 'Lower risk'), ('moderate', 'Stay alert'), ('high', 'Extra care')]
    area = models.CharField(max_length=100)
    period = models.CharField(max_length=10, choices=PERIODS)
    level = models.CharField(max_length=10, choices=LEVELS)
    note = models.CharField(max_length=255)

    class Meta:
        ordering = ['area', 'period']
        unique_together = [('area', 'period')]
        verbose_name_plural = 'area safety'

    def __str__(self):
        return f'{self.area} - {self.period}'


class CommonScam(models.Model):
    title = models.CharField(max_length=120)
    what_happens = models.TextField()
    how_to_avoid = models.TextField()

    class Meta:
        ordering = ['id']

    def __str__(self):
        return self.title
