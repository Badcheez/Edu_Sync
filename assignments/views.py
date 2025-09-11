# assignments/views.py
from rest_framework import viewsets, permissions
from .models import Assignment, Submission
from .serializers import AssignmentSerializer, SubmissionSerializer
from users.models import UserProfile

# Create your views here.

class IsTeacher(permissions.BasePermission):
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return profile and profile.role == "teacher"

class AssignmentViewSet(viewsets.ModelViewSet):
    queryset = Assignment.objects.select_related("classroom","posted_by").all()
    serializer_class = AssignmentSerializer
    permission_classes = [permissions.IsAuthenticated]

    def perform_create(self, serializer):
        profile = getattr(self.request.user, "profile", None)
        if not profile or profile.role != "teacher":
            raise permissions.PermissionDenied("only teachers can post assignments")
        serializer.save(posted_by=profile)

class SubmissionViewSet(viewsets.ModelViewSet):
    queryset = Submission.objects.select_related("student","assignment").all()
    serializer_class = SubmissionSerializer
    permission_classes = [permissions.IsAuthenticated]
