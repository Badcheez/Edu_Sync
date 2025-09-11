# suggestions/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.
class Preference(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="preferences")
    category = models.CharField(max_length=50)
    priority = models.PositiveSmallIntegerField(default=5)
    details = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        unique_together = ("user","category")
        
    def __str__(self): 
        return f"{self.user.username}:{self.category}"

class SuggestionHistory(models.Model):
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="suggestion_history")
    suggested_at = models.DateTimeField(default=timezone.now)
    payload = models.JSONField()
    source = models.CharField(max_length=30, default="rule")
    accepted = models.BooleanField(null=True)

    def __str__(self): 
        return f"{self.user.username} @ {self.suggested_at}"