from django.apps import AppConfig


class AgreementsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "agreements"
    verbose_name = "Партнёрские соглашения"

    def ready(self):
        """Подключаем сигналы при инициализации приложения."""
        import agreements.signals  # noqa: F401
