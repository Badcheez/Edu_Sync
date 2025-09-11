# suggestions/views.py
from rest_framework.views import APIView
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from django.core.cache import cache
from django.utils import timezone
from .engine import get_free_period_suggestions

try:
    from .models import SuggestionHistory
except Exception:
    SuggestionHistory = None


class FreePeriodSuggestions(APIView):
    """
    Return personalized free-period suggestions.
    Uses AI engine if available, otherwise returns a small rule-based demo payload.
    Also records the suggestion in SuggestionHistory if that model exists.
    """
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = 'suggestions'

    def get(self, request):
        user = request.user
        today = timezone.now().date()
        cache_key = f"suggestions:{user.id}:{today.isoformat()}"
        cached = cache.get(cache_key)
        if cached:
            return Response(cached)

        # compute free_periods (prefer Timetable->classroom if available)
        try:
            profile = getattr(user, "profile", None)
            free_periods = []
            if profile and getattr(profile, "classroom", None):
                from school.models import Timetable
                scheduled = Timetable.objects.filter(
                    classroom=profile.classroom, day_of_week=today.weekday()
                ).values_list("period", flat=True)
                for p in range(1, 9):
                    if p not in scheduled:
                        free_periods.append({"period": p, "start": "09:00", "end": "09:40"})
            else:
                free_periods = [{"period":3,"start":"11:00","end":"11:45"}, {"period":5,"start":"13:15","end":"14:00"}]
        except Exception:
            free_periods = [{"period":3,"start":"11:00","end":"11:45"}, {"period":5,"start":"13:15","end":"14:00"}]

        suggestions = get_free_period_suggestions(user, free_periods, use_ai=True)

        payload = {"student_id": user.id, "date": str(today), "free_periods": suggestions}
        cache.set(cache_key, payload, 60 * 60)  # cache 1 hour

        # optional: persist SuggestionHistory if model exists
        try:
            if SuggestionHistory:
                for s in suggestions:
                    SuggestionHistory.objects.create(
                        user=user,
                        payload={"suggestion": s, "metadata": {"period": s.get("period"), "time": s.get("time"), "reason": s.get("reason")}},
                        source="ai"
                    )
        except Exception:
            pass

        return Response(payload)
