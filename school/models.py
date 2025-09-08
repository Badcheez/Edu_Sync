# school/models.py
from django.db import models

# Create your models here.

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
