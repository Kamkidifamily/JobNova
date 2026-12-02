from django.apps import AppConfig


class KnOpsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "kn_ops"
    verbose_name = "KaziNova operations"

    def ready(self):
        from . import signals  # noqa: F401