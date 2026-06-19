from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        """Auto-seed default role permissions on startup if database is empty."""
        try:
            from .permission_views import seed_default_permissions
            from .permission_models import RolePermission
            # Only seed if the collection is empty
            if RolePermission.objects.count() == 0:
                seed_default_permissions()
                print("[Accounts] Auto-seeded default role permissions")
        except Exception as e:
            # Database may not be ready yet during migration commands
            print(f"[Accounts] Skipped permission seeding (DB not ready): {e}")
