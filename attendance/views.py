# attendance/views.py
import base64
import io
from datetime import timedelta
from django.utils import timezone
from django.conf import settings
from django.db.models import Count
from django.shortcuts import get_object_or_404
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from .models import AttendanceSession, AttendanceRecord
from .serializers import AttendanceSessionSerializer, AttendanceRecordSerializer
from users.models import UserProfile
from django.contrib.auth.models import User
import jwt
import qrcode

# --- Simple permission helpers ---
class IsTeacher(permissions.BasePermission):
    def has_permission(self, request, view):
        profile = getattr(request.user, "profile", None)
        return profile and profile.role == "teacher"

# --- Helper: check if teacher actually has class now (basic) ---
def teacher_has_class_now(profile, classroom):
    """
    Basic check whether the teacher (UserProfile) has a timetable entry for
    the given classroom at the current weekday/time.
    This assumes you have Timetable model linked as profile.timetables
    or UserProfile.timetables relationship. Adjust queries if different.
    """
    # if no profile or no timetables attribute — be permissive (or change to strict)
    if profile is None:
        return False
    now = timezone.now()
    weekday = now.weekday()  # 0 = Monday
    current_time = now.time()
    # Safely attempt to query timetable; avoid hard crash if model absent
    try:
        # Timetable model expected to have classroom, day_of_week, start_time, end_time
        return profile.timetables.filter(
            classroom=classroom,
            day_of_week=weekday,
            start_time__lte=current_time,
            end_time__gte=current_time
        ).exists()
    except Exception:
        # If timetable isn't implemented yet, fall back to True so dev flow works.
        # Change to 'return False' to enforce strictness
        return True


# --- Attendance session viewset (teacher creates QR) ---
class AttendanceSessionViewSet(viewsets.ModelViewSet):
    queryset = AttendanceSession.objects.select_related("classroom","created_by").all()
    serializer_class = AttendanceSessionSerializer
    permission_classes = [IsAuthenticated]

    def create(self, request, *args, **kwargs):
        """
        Override create so we can:
         - enforce teacher-only creation
         - enforce timetable (teacher has class now)
         - generate signed JWT token and QR image (data URL) and return them in response
        """
        profile = getattr(request.user, "profile", None)
        if not profile or profile.role != "teacher":
            return Response({"detail":"Only teachers can create sessions"}, status=status.HTTP_403_FORBIDDEN)

        # deserialize input
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        # classroom must be provided via classroom_id write-only PK field in serializer
        classroom = serializer.validated_data.get("classroom")
        if classroom is None:
            return Response({"detail":"classroom_id required"}, status=status.HTTP_400_BAD_REQUEST)

        # check timetable: teacher must have class now for that classroom
        if not teacher_has_class_now(profile, classroom):
            return Response({"detail":"You are not scheduled to teach this classroom at this time"}, status=status.HTTP_403_FORBIDDEN)

        expires_at = serializer.validated_data.get("expires_at") or (timezone.now() + timedelta(minutes=15))
        starts_at = serializer.validated_data.get("starts_at") or timezone.now()

        # create session
        session = AttendanceSession.objects.create(
            classroom=classroom,
            created_by=profile,
            starts_at=starts_at,
            expires_at=expires_at
        )

        # sign token (JWT)
        payload = {"session_id": session.id, "iss": "sih", "exp": int(session.expires_at.timestamp())}
        token = jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
        token_str = token if isinstance(token,str) else token.decode()
        session.qr_payload = token_str
        session.save()

        # Generate QR image (PNG) for the token string
        qr_text = token_str  # frontend can accept "token" string or a short URL containing it
        qr_img = qrcode.make(qr_text)
        buffered = io.BytesIO()
        qr_img.save(buffered, format="PNG")
        img_b64 = base64.b64encode(buffered.getvalue()).decode()
        data_url = f"data:image/png;base64,{img_b64}"

        out = AttendanceSessionSerializer(session, context={"request":request}).data
        out["qr_image"] = data_url

        return Response(out, status=status.HTTP_201_CREATED)

    @action(detail=True, methods=["get"], permission_classes=[IsAuthenticated])
    def feed(self, request, pk=None):
        """
        Teacher can fetch marks for this session.
        """
        session = self.get_object()
        recs = session.records.select_related("student").all().order_by("-created_at")
        data = AttendanceRecordSerializer(recs, many=True, context={"request":request}).data
        return Response(data)


# --- Attendance record viewset (read/create/update if needed) ---
class AttendanceRecordViewSet(viewsets.ModelViewSet):
    queryset = AttendanceRecord.objects.select_related("student","classroom").all()
    serializer_class = AttendanceRecordSerializer
    permission_classes = [IsAuthenticated]


# --- Mark attendance endpoint used by student after scanning QR ---
@api_view(["POST"])
@permission_classes([IsAuthenticated])
def mark_attendance(request):
    """
    Accepts: { "session_payload": "<token>" } OR { "token": "<token>" }
    Student must be authenticated (session or token).
    """
    token = request.data.get("session_payload") or request.data.get("token")
    if not token:
        return Response({"detail":"session_payload required"}, status=status.HTTP_400_BAD_REQUEST)

    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
    except Exception as e:
        return Response({"detail":"invalid or expired token","error":str(e)}, status=status.HTTP_400_BAD_REQUEST)

    session_id = payload.get("session_id")
    session = get_object_or_404(AttendanceSession, pk=session_id)

    # check expiry
    if timezone.now() > session.expires_at:
        return Response({"detail":"session expired"}, status=status.HTTP_400_BAD_REQUEST)

    # check duplicate: same student same date
    student = request.user
    today = timezone.now().date()
    if AttendanceRecord.objects.filter(student=student, date=today).exists():
        return Response({"detail":"already marked for today"}, status=status.HTTP_400_BAD_REQUEST)

    # create record
    record = AttendanceRecord.objects.create(
        session=session,
        student=student,
        classroom=session.classroom,
        date=today,
        status="present",
        noted_by=None
    )

    return Response({"status":"ok","record": AttendanceRecordSerializer(record, context={"request":request}).data})


# --- Student attendance report endpoint ---
@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attendance_report(request):
    """
    Basic attendance summary for the authenticated student.
    Optional query params:
      - subject=<subject_id>  (filter by subject)
      - from=<YYYY-MM-DD> and to=<YYYY-MM-DD>  (date range)
    Example: GET /api/attendance/report/?subject=3&from=2025-09-01&to=2025-09-10
    """
    student = request.user
    qs = AttendanceRecord.objects.filter(student=student)

    subject_id = request.query_params.get("subject")
    if subject_id:
        qs = qs.filter(subject_id=subject_id)

    date_from = request.query_params.get("from")
    date_to = request.query_params.get("to")
    if date_from:
        try:
            qs = qs.filter(date__gte=date_from)
        except Exception:
            pass
    if date_to:
        try:
            qs = qs.filter(date__lte=date_to)
        except Exception:
            pass

    total = qs.count()
    present = qs.filter(status="present").count()
    absent = qs.filter(status="absent").count()
    late = qs.filter(status="late").count()

    # group by subject (optional)
    by_subject = {}
    try:
        vals = qs.values("subject__id","subject__name").annotate(total=models.Count("id"))
        # annotate present/absent per subject can be done but keep simple here
        for v in vals:
            sid = v.get("subject__id")
            name = v.get("subject__name")
            by_subject[sid] = {"subject_name": name, "total": v.get("total",0)}
    except Exception:
        by_subject = {}

    return Response({
        "student": student.username,
        "total": total,
        "present": present,
        "absent": absent,
        "late": late,
        "by_subject": by_subject
    })

@api_view(["GET"])
@permission_classes([IsAuthenticated])
def attendance_report(request):
    student = request.user
    subject_id = request.query_params.get("subject")
    qs = AttendanceRecord.objects.filter(student=student)
    if subject_id:
        qs = qs.filter(subject_id=subject_id)
    total = qs.count()
    present = qs.filter(status="present").count()
    absent = qs.filter(status="absent").count()
    late = qs.filter(status="late").count()
    return Response({"student": student.username, "total": total, "present": present, "absent": absent, "late": late})
