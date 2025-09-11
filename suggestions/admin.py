# suggestions/admin.py
from django.contrib import admin
from .models import Preference, SuggestionHistory

# Register your models here.

admin.site.register(Preference)
admin.site.register(SuggestionHistory)
