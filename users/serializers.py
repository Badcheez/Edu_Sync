# users/serializers.py
# users/serializers.py
from django.contrib.auth.models import User
from rest_framework import serializers
from .models import UserProfile
# import ClassRoomSerializer lazily via string to avoid circular issues
try:
    from school.serializers import ClassRoomSerializer
except Exception:
    ClassRoomSerializer = None

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id","username","email","first_name","last_name"]

class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, required=True, style={"input_type":"password"})
    class Meta:
        model = User
        fields = ["username","password","email","first_name","last_name"]

    def create(self, validated_data):
        user = User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email",""),
            password=validated_data["password"],
            first_name=validated_data.get("first_name",""),
            last_name=validated_data.get("last_name",""),
        )
        return user

class UserProfileSerializer(serializers.ModelSerializer):
    user = UserSerializer(read_only=True)
    # if ClassRoomSerializer is available, use nested; otherwise return ID
    if ClassRoomSerializer is not None:
        classroom = ClassRoomSerializer(read_only=True)
    else:
        classroom = serializers.PrimaryKeyRelatedField(read_only=True)

    class Meta:
        model = UserProfile
        fields = ["id","user","role","phone","avatar","roll_no","classroom"]
