# assignments/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.


class Assignment(models.Model):
    title = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    school = models.ForeignKey("school.School", on_delete=models.CASCADE)
    classroom = models.ForeignKey("school.ClassRoom", on_delete=models.CASCADE, related_name="assignments")
    posted_by = models.ForeignKey("users.UserProfile", on_delete=models.SET_NULL, null=True)
    posted_at = models.DateTimeField(auto_now_add=True)
    due_date = models.DateTimeField(null=True, blank=True)
    attachments = models.JSONField(null=True, blank=True)  # store S3 urls / filenames if needed

    def __str__(self):
        return f"{self.title} - {self.classroom.name}"

class Submission(models.Model):
    assignment = models.ForeignKey(Assignment, on_delete=models.CASCADE, related_name="submissions")
    student = models.ForeignKey(User, on_delete=models.CASCADE)
    submitted_at = models.DateTimeField(auto_now_add=True)
    content = models.TextField(blank=True)
    attachments = models.JSONField(null=True, blank=True)
    grade = models.CharField(max_length=20, blank=True, null=True)
    feedback = models.TextField(blank=True, null=True)

    class Meta:
        unique_together = ("assignment","student")
