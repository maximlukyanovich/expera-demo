from django.apps import AppConfig


class CatalogConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "catalog"

    def ready(self):
        """Подключаем сигналы при инициализации приложения"""
        import catalog.signals  # noqa: F401
