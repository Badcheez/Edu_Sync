# users/apps.py
# users/apps.py
from django.apps import AppConfig

class UsersConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "users"

    def ready(self):
        # ensure signals are imported so profile auto-creation works
        import users.signals  # noqa
