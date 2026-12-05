from django.apps import AppConfig
from django.db.models.signals import post_migrate


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        from .signals import ensure_role_groups_and_permissions

        post_migrate.connect(ensure_role_groups_and_permissions)