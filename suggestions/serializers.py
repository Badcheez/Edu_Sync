# suggestions/serializers.py
from rest_framework import serializers
from .models import Preference, SuggestionHistory

class PreferenceSerializer(serializers.ModelSerializer):
    class Meta:
        model = Preference
        fields = ["id","category","priority","details"]

class SuggestionHistorySerializer(serializers.ModelSerializer):
    class Meta:
        model = SuggestionHistory
        fields = ["id","suggested_at","payload","source","accepted"]
