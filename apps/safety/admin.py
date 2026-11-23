from django.contrib import admin
from .models import AreaSafety, CommonScam, SafetyTip

admin.site.register(SafetyTip)
admin.site.register(AreaSafety)
admin.site.register(CommonScam)
