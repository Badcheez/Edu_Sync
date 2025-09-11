# attendance/serializers.py
from rest_framework import serializers
from .models import AttendanceSession, AttendanceRecord
from users.serializers import UserSerializer, UserProfileSerializer
from school.serializers import ClassRoomSerializer
from django.contrib.auth.models import User

class AttendanceSessionSerializer(serializers.ModelSerializer):
    classroom = ClassRoomSerializer(read_only=True)
    classroom_id = serializers.PrimaryKeyRelatedField(source="classroom", queryset=None, write_only=True)
    created_by = UserProfileSerializer(read_only=True)

    class Meta:
        model = AttendanceSession
        fields = ["id","classroom","classroom_id","created_by","created_at","starts_at","expires_at","qr_payload"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # avoid queryset at import time; set it here
        from school.models import ClassRoom
        self.fields["classroom_id"].queryset = ClassRoom.objects.all()

class AttendanceRecordSerializer(serializers.ModelSerializer):
    student = UserSerializer(read_only=True)
    student_id = serializers.PrimaryKeyRelatedField(source="student", queryset=User.objects.all(), write_only=True)
    classroom = ClassRoomSerializer(read_only=True)
    classroom_id = serializers.PrimaryKeyRelatedField(source="classroom", queryset=None, write_only=True)

    class Meta:
        model = AttendanceRecord
        fields = ["id","session","student","student_id","classroom","classroom_id","date","status","noted_by","created_at"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # avoid queryset at import time; set it here
        from school.models import ClassRoom
        self.fields["classroom_id"].queryset = ClassRoom.objects.all()
