# attendance/models.py
from django.db import models
from django.contrib.auth.models import User
from school.models import ClassRoom

# Create your models here.

class AttendanceRecord(models.Model):
    STATUS_CHOICES = (("present","Present"),("absent","Absent"),("late","Late"))
    student = models.ForeignKey(User, on_delete=models.CASCADE, related_name="attendance_records")
    classroom = models.ForeignKey(ClassRoom, on_delete=models.SET_NULL, null=True, related_name="attendance_records")
    date = models.DateField()
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    noted_by = models.ForeignKey("users.UserProfile", on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("student","date")
