# school/admin.py
from django.contrib import admin
from .models import School, ClassRoom, Subject

# Register your models here.

@admin.register(School)
class SchoolAdmin(admin.ModelAdmin):
    list_display = ("name","phone","created_at")
    search_fields = ("name","address")

@admin.register(ClassRoom)
class ClassRoomAdmin(admin.ModelAdmin):
    list_display = ("name","school","teacher","capacity")
    list_filter = ("school",)
    search_fields = ("name","teacher__user__username")

@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name","code","school")
    filter_horizontal = ("teachers",)
