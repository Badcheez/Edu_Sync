# attendance/views.py
from rest_framework import viewsets, permissions
from .models import AttendanceRecord
from .serializers import AttendanceSerializer

# Create your views here.

class AttendanceViewSet(viewsets.ModelViewSet):
    queryset = AttendanceRecord.objects.select_related("student","classroom","noted_by").all()
    serializer_class = AttendanceSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
