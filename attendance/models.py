# attendance/models.py
from school.models import Subject as SchoolSubject  # at top
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone
from users.models import UserProfile
from school.models import ClassRoom

# Create your models here.

class AttendanceSession(models.Model):
    classroom = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="attendance_sessions")
    created_by = models.ForeignKey(UserProfile, on_delete=models.SET_NULL, null=True, related_name="created_sessions")
    created_at = models.DateTimeField(auto_now_add=True)
    starts_at = models.DateTimeField(default=timezone.now)
    expires_at = models.DateTimeField()
    # qr_payload stored for debugging; we will sign tokens separately
    qr_payload = models.CharField(max_length=1000, blank=True)

    def __str__(self):
        return f"Session {self.id} @ {self.classroom} by {self.created_by}"

class AttendanceRecord(models.Model):
    STATUS_CHOICES = (
        ("present","Present"),
        ("absent","Absent"),
        ("late","Late"),
    )
    session = models.ForeignKey(AttendanceSession, on_delete=models.CASCADE, related_name="records", null=True, blank=True)
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="attendance_records")
    classroom = models.ForeignKey(ClassRoom, on_delete=models.CASCADE, related_name="attendance_records")
    date = models.DateField(default=timezone.now)
    status = models.CharField(max_length=10, choices=STATUS_CHOICES, default="present")
    noted_by = models.ForeignKey(UserProfile, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    subject = models.ForeignKey("school.Subject", on_delete=models.SET_NULL, null=True, blank=True, related_name="attendance_records")

    class Meta:
        unique_together = ("student","date")

    def __str__(self):
        return f"{self.student.username} - {self.date} - {self.status}"