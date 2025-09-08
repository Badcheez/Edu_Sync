# school/serializers.py
from rest_framework import serializers
from .models import School, ClassRoom, Subject

class SchoolSerializer(serializers.ModelSerializer):
    class Meta:
        model = School
        fields = "__all__"

class ClassRoomSerializer(serializers.ModelSerializer):
    teacher = serializers.SerializerMethodField()
    class Meta:
        model = ClassRoom
        fields = ["id","school","name","capacity","teacher"]

    def get_teacher(self, obj):
        if obj.teacher:
            return {"id": obj.teacher.id, "username": obj.teacher.user.username}
        return None

class SubjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Subject
        fields = "__all__"
