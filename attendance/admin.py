# attendance/admin.py
from django.contrib import admin
from .models import AttendanceRecord


# Register your models here.

@admin.register(AttendanceRecord)
class AttendanceAdmin(admin.ModelAdmin):
    list_display = ("student","classroom","date","status","noted_by","created_at")
    list_filter = ("status","date")
    search_fields = ("student__username","noted_by__user__username")
