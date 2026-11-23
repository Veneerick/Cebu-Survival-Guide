from django.contrib import admin
from .models import Route, Stop, Landmark, TransportType


class StopInline(admin.TabularInline):
    model = Stop
    extra = 1


@admin.register(Route)
class RouteAdmin(admin.ModelAdmin):
    list_display = ('code', 'start', 'end', 'via')
    inlines = [StopInline]


admin.site.register(Stop)
admin.site.register(Landmark)
admin.site.register(TransportType)
