from django.apps import AppConfig


class EnforcementConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "enforcement"

    def ready(self):
        from .violation_detector import start_scheduler
        from .fine_config import initialize_default_penalties, load_penalties_from_db
        
        start_scheduler()
        
        # Initialize fine configurations in database
        try:
            initialize_default_penalties()
            load_penalties_from_db()
        except Exception as e:
            print(f"Warning: Could not initialize fine configurations: {str(e)}")
        
        # Auto-seed default EmailConfiguration (fake values, email disabled)
        try:
            from .models import EmailConfiguration
            if EmailConfiguration.objects.filter(id='default').count() == 0:
                config = EmailConfiguration(
                    id='default',
                    email_enabled=False,
                    smtp_host='smtp.gmail.com',
                    smtp_port=587,
                    smtp_username='noreply@airtoxx.com',
                    smtp_password='your-app-password-here',
                    from_email='noreply@airtoxx.com',
                    from_name='AirToxX System',
                    is_active=True,
                    iqair_api_key=''
                )
                config.save()
                print("[EmailConfig] Default configuration seeded (DISABLED)")
            else:
                print("[EmailConfig] Already exists — skipping seed")
        except Exception as e:
            print(f"Warning: Could not seed email configuration: {str(e)}")
