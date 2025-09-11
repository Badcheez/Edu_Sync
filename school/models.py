# school/models.py
from django.db import models
from django.contrib.auth.models import User
from django.utils import timezone

# Create your models here.

class Timetable(models.Model):
    # day_of_week: 0=Monday .. 6=Sunday
    WEEK_DAYS = [(i, day) for i, day in enumerate(["Mon","Tue","Wed","Thu","Fri","Sat","Sun"])]
    school = models.ForeignKey("school.School", on_delete=models.CASCADE, related_name="timetables")
    classroom = models.ForeignKey("school.ClassRoom", on_delete=models.CASCADE, related_name="timetables")
    subject = models.ForeignKey("school.Subject", on_delete=models.CASCADE, related_name="timetables")
    teacher = models.ForeignKey("users.UserProfile", on_delete=models.SET_NULL, null=True, blank=True, related_name="timetables")
    day_of_week = models.IntegerField(choices=WEEK_DAYS)
    period = models.PositiveSmallIntegerField()   # e.g., 1,2,3...
    start_time = models.TimeField()
    end_time = models.TimeField()
    class Meta:
        unique_together = ("classroom","day_of_week","period")
        ordering = ("classroom","day_of_week","period")

    def __str__(self):
        return f"{self.classroom.name} - {self.subject.name} - {self.day_of_week}/{self.period}"

class School(models.Model):
    name = models.CharField(max_length=200)
    address = models.TextField(blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.name

class ClassRoom(models.Model):
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="classrooms")
    name = models.CharField(max_length=50)     # e.g. "10-A"
    capacity = models.PositiveIntegerField(null=True, blank=True)
    teacher = models.ForeignKey("users.UserProfile", on_delete=models.SET_NULL, null=True, blank=True, related_name="classes")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("school","name")

    def __str__(self):
        return f"{self.school.name} - {self.name}"

class Subject(models.Model):
    name = models.CharField(max_length=100)
    code = models.CharField(max_length=20, blank=True)
    school = models.ForeignKey(School, on_delete=models.CASCADE, related_name="subjects")
    teachers = models.ManyToManyField("users.UserProfile", blank=True, related_name="subjects")

    def __str__(self):
        return f"{self.name} ({self.code})" if self.code else self.name
