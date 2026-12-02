from django.contrib import admin

from .models import EmergencyContact, Facility, FacilityRoute, Hotline, OtherService


class FacilityRouteInline(admin.TabularInline):
    model = FacilityRoute
    extra = 1


@admin.register(Facility)
class FacilityAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'city', 'phone', 'source', 'verified_on')
    list_filter = ('category', 'source')
    search_fields = ('name', 'address')
    inlines = [FacilityRouteInline]


@admin.register(Hotline)
class HotlineAdmin(admin.ModelAdmin):
    list_display = ('name', 'number', 'scope', 'category', 'reliability', 'verified_on')
    list_filter = ('scope', 'category', 'reliability')


admin.site.register(EmergencyContact)
admin.site.register(OtherService)
