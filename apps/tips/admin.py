from django.contrib import admin
from .models import Tip, TipCategory

admin.site.register(TipCategory)
admin.site.register(Tip)
