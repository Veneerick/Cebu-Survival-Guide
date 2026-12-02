from django.contrib import admin

from .models import Word


@admin.register(Word)
class WordAdmin(admin.ModelAdmin):
    list_display = ('cebuano', 'english', 'korean', 'category')
    list_filter = ('category',)
    search_fields = ('cebuano', 'english', 'korean', 'meaning')
