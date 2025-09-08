# school/views.py
from rest_framework import viewsets, permissions
from .models import School, ClassRoom, Subject
from .serializers import SchoolSerializer, ClassRoomSerializer, SubjectSerializer

# Create your views here.

class SchoolViewSet(viewsets.ModelViewSet):
    queryset = School.objects.all()
    serializer_class = SchoolSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class ClassRoomViewSet(viewsets.ModelViewSet):
    queryset = ClassRoom.objects.select_related("school","teacher__user").all()
    serializer_class = ClassRoomSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]

class SubjectViewSet(viewsets.ModelViewSet):
    queryset = Subject.objects.all()
    serializer_class = SubjectSerializer
    permission_classes = [permissions.IsAuthenticatedOrReadOnly]
