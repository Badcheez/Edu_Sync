# suggestions/engine.py
import os
import re
import json
import logging
from datetime import timedelta
from django.utils import timezone
from attendance.models import AttendanceRecord
from .models import Preference

logger = logging.getLogger(__name__)

# OpenAI config via env (or set via django settings and import here)
OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY", "")
OPENAI_MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
USE_OPENAI = bool(OPENAI_API_KEY)

CATEGORY_TEMPLATES = {
    "revise": "Revise {details}. Focus first on weak topics.",
    "practice": "Practice problems for {details}: do 3 problems in 30 minutes.",
    "project": "Work on project: {details}. Focus on 1 subtask.",
    "read": "Read {details}. Take notes for 20 minutes.",
    "rest": "Short rest: walk / hydrate / quick stretch."
}

def get_free_periods_stub():
    """Fallback free-periods (used when no timetable available)."""
    return [
        {"period": 1, "time": "09:00-09:45"},
        {"period": 3, "time": "11:00-11:45"},
        {"period": 5, "time": "13:15-14:00"},
    ]

def compute_rule_based_suggestions(user, free_periods=None):
    """Deterministic suggestions from user preferences + recent absences."""
    free_periods = free_periods or get_free_periods_stub()
    # preferences: fallback object if model absent
    try:
        prefs = list(Preference.objects.filter(user=user).order_by("-priority")[:3])
    except Exception:
        # defensive: if Preference relation or model missing, create a lightweight fallback
        prefs = []
    if not prefs:
        # create ad-hoc pref-like object with attributes used below
        prefs = [type("P",(object,),{"category":"revise","details":"core topics","priority":5})()]
    since = timezone.now().date() - timedelta(days=7)
    try:
        absents = AttendanceRecord.objects.filter(student=user, date__gte=since, status="absent").count()
    except Exception:
        absents = 0

    out = []
    for i, fp in enumerate(free_periods):
        p = prefs[i % len(prefs)]
        details = getattr(p, "details", "") or "core topics"
        category = getattr(p, "category", "revise") or "revise"
        text = CATEGORY_TEMPLATES.get(category, CATEGORY_TEMPLATES["revise"]).format(details=details)
        if absents >= 3 and category == "revise":
            text = "Light: " + text
        out.append({
            "period": fp.get("period"),
            "time": fp.get("time"),
            "category": category,
            "suggestion": text,
            "reason": {"absent_count_7d": absents}
        })
    return out

# --- OpenAI helper(s) ---
def _call_openai_chat(prompt, max_tokens=300, model=OPENAI_MODEL):
    """Call OpenAI. Returns raw string content or raises."""
    if not USE_OPENAI:
        raise RuntimeError("OpenAI key not configured")
    try:
        # local import to avoid dependency at import-time if package not installed
        import openai
        openai.api_key = OPENAI_API_KEY
        # new-style (or older) clients: attempt ChatCompletion then fallback
        try:
            resp = openai.ChatCompletion.create(
                model=model,
                messages=[{"role":"system","content":"You are an educational assistant."},
                          {"role":"user","content":prompt}],
                max_tokens=max_tokens,
                temperature=0.3
            )
            # content might be in different shapes depending on client version
            if isinstance(resp, dict):
                # standard older response
                return resp["choices"][0]["message"]["content"]
            # Some new clients return an object w/ choices accessible similarly
            return resp.choices[0].message.content
        except AttributeError:
            # fallback to openai.Completion (very old) - keep defensive
            resp = openai.Completion.create(engine=model, prompt=prompt, max_tokens=max_tokens, temperature=0.3)
            return resp.choices[0].text
    except Exception as e:
        logger.exception("OpenAI call failed")
        raise

def _parse_model_json(text):
    """Extract JSON array/object from model text and return parsed data or None."""
    if not text:
        return None
    # Try find first JSON array or object in the text
    m = re.search(r"(\[.*\]|\{.*\})", text, re.S)
    candidate = m.group(1) if m else text
    try:
        return json.loads(candidate)
    except Exception:
        # last effort: attempt to clean trailing text lines and re-parse
        try:
            cleaned = candidate.strip()
            return json.loads(cleaned)
        except Exception:
            logger.warning("Failed to parse JSON from model output. Raw output: %s", text[:400])
            return None

def compute_ai_suggestions(user, free_periods=None):
    """
    Build prompt from preferences + attendance + free_periods, ask OpenAI,
    parse JSON result into normalized list of suggestions.
    """
    free_periods = free_periods or get_free_periods_stub()

    # gather preferences
    try:
        prefs_qs = Preference.objects.filter(user=user).order_by("-priority")[:5]
        prefs_text = "\n".join([f"- {p.category}: {p.details} (priority {p.priority})" for p in prefs_qs]) or "None"
    except Exception:
        prefs_text = "None"

    try:
        recent_absent = AttendanceRecord.objects.filter(student=user, date__gte=timezone.now().date()-timedelta(days=7), status="absent").count()
    except Exception:
        recent_absent = 0

    prompt = (
        "You are a helpful education assistant. Produce a JSON array of suggestions.\n"
        f"Student: {user.username}\n"
        f"Preferences:\n{prefs_text}\n"
        f"Recent_absent_last_7_days: {recent_absent}\n"
        f"Available free periods: {free_periods}\n\n"
        "Return an array of objects with keys: period (int), time (string), category (one of revise,practice,project,read,rest), "
        "suggestion (short string), reason (object). Keep response pure JSON only."
    )

    try:
        raw = _call_openai_chat(prompt, max_tokens=300)
        parsed = _parse_model_json(raw)
        if not parsed:
            logger.warning("OpenAI returned unparsable output, falling back to rules.")
            return compute_rule_based_suggestions(user, free_periods)
        # normalize parsed result into list of dicts
        results = []
        if isinstance(parsed, dict):
            # maybe model returned an object with "suggestions"
            parsed_list = parsed.get("suggestions") or parsed.get("free_periods") or []
        else:
            parsed_list = parsed
        for item in parsed_list:
            try:
                results.append({
                    "period": item.get("period"),
                    "time": item.get("time") or item.get("period_time") or "",
                    "category": item.get("category") or "revise",
                    "suggestion": item.get("suggestion") or item.get("text") or "",
                    "reason": item.get("reason") or {}
                })
            except Exception:
                logger.exception("Failed to normalize one suggestion item, skipping.")
        if results:
            return results
        return compute_rule_based_suggestions(user, free_periods)
    except Exception:
        # On any OpenAI error, fall back
        return compute_rule_based_suggestions(user, free_periods)

# --- Top-level API used by views ---
def get_free_period_suggestions(user, free_periods=None, use_ai=True):
    """
    Returns a list of suggestion dicts with keys:
    period, time, category, suggestion, reason
    """
    free_periods = free_periods or get_free_periods_stub()
    if use_ai and USE_OPENAI:
        return compute_ai_suggestions(user, free_periods)
    # even if USE_OPENAI True, consider using fallback for heavy load — view can decide
    return compute_rule_based_suggestions(user, free_periods)
