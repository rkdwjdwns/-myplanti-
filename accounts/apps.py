from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        # 서버 시작 시 세션 테이블 정리(만료된 세션 정리)
        try:
            from django.contrib.sessions.models import Session
            from django.utils import timezone
            Session.objects.filter(expire_date__lt=timezone.now()).delete()
        except Exception:
            pass