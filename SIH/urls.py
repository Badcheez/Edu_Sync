"""
URL configuration for SIH project.

The `urlpatterns` list routes URLs to views. For more information please see:
    https://docs.djangoproject.com/en/5.2/topics/http/urls/
Examples:
Function views
    1. Add an import:  from my_app import views
    2. Add a URL to urlpatterns:  path('', views.home, name='home')
Class-based views
    1. Add an import:  from other_app.views import Home
    2. Add a URL to urlpatterns:  path('', Home.as_view(), name='home')
Including another URLconf
    1. Import the include() function: from django.urls import include, path
    2. Add a URL to urlpatterns:  path('blog/', include('blog.urls'))
"""
# SIH/urls.py
from django.contrib import admin
from django.urls import path, include
from rest_framework import routers
from rest_framework_simplejwt.views import TokenObtainPairView, TokenRefreshView
from users.views import UserViewSet, UserProfileViewSet, me_view
from school.views import SchoolViewSet, ClassRoomViewSet, SubjectViewSet
from attendance.views import AttendanceSessionViewSet, AttendanceRecordViewSet, mark_attendance, attendance_report
from suggestions.views import FreePeriodSuggestions
from django.shortcuts import redirect
from assignments.views import AssignmentViewSet, SubmissionViewSet

# will add routers for school & attendance below when those modules exist

router = routers.DefaultRouter()
router.register(r"users", UserViewSet, basename="user")
router.register(r"profiles", UserProfileViewSet, basename="profile")
router.register(r"schools", SchoolViewSet, basename="school")
router.register(r"classrooms", ClassRoomViewSet, basename="classroom")
router.register(r"subjects", SubjectViewSet, basename="subject")
router.register("attendance-records", AttendanceRecordViewSet, basename="attendance-record")
router.register("attendance-sessions", AttendanceSessionViewSet, basename="attendance-session")
router.register("assignments", AssignmentViewSet, basename="assignment")
router.register("submissions", SubmissionViewSet, basename="submission")

urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include(router.urls)),
    path("api/me/", me_view, name="me"),
    path("api/suggestions/free-period/", FreePeriodSuggestions.as_view()),
    path("api-auth/", include("rest_framework.urls")),
    path("api/token/", TokenObtainPairView.as_view(), name="token_obtain_pair"),
    path("api/token/refresh/", TokenRefreshView.as_view(), name="token_refresh"),
    path("accounts/profile/", lambda req: redirect("/api/me/")),
    path("api/attendance/mark/", mark_attendance, name="mark-attendance"),
    path("api/attendance/report/", attendance_report, name="attendance-report"),
]

