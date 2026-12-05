import logging

from .constants import GROUP_PERMISSIONS

logger = logging.getLogger(__name__)


def ensure_role_groups_and_permissions(sender, **kwargs):
    """Create role groups and sync their model permissions idempotently."""
    from django.contrib.auth.models import Group, Permission

    for group_name, model_rules in GROUP_PERMISSIONS.items():
        group, _ = Group.objects.get_or_create(name=group_name)
        permissions_to_set = []

        for (app_label, model_name), actions in model_rules.items():
            expected_codenames = [f"{action}_{model_name}" for action in actions]
            matched_permissions = list(
                Permission.objects.filter(
                    content_type__app_label=app_label,
                    codename__in=expected_codenames,
                )
            )
            found_codenames = {perm.codename for perm in matched_permissions}
            for codename in expected_codenames:
                if codename not in found_codenames:
                    logger.debug(
                        "Permission '%s' (%s.%s) not yet available for group '%s'",
                        codename,
                        app_label,
                        model_name,
                        group_name,
                    )
            permissions_to_set.extend(matched_permissions)

        group.permissions.set(permissions_to_set)