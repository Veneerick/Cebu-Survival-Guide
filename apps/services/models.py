from django.db import models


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
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=255)
    icon = models.CharField(max_length=30)
    order = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ['order']

    def __str__(self):
        return self.name
