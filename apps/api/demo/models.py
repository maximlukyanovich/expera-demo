from django.db import models


class DemoLinkGroup(models.TextChoices):
    BUYER = "buyer", "Покупатель"
    RECIPIENT = "recipient", "Получатель"
    PARTNER = "partner", "Партнёр"


class DemoLink(models.Model):
    """Ссылка демо-меню на страницу, недоступную через обычную навигацию.

    Заполняется командой `seed_demo`: в ней же создаются сертификаты в конечных
    состояниях и партнёрские соглашения, поэтому сырые токены известны только
    в момент сида и сохраняются здесь. Таблица живёт только на демо-стенде
    (DEMO_MODE=1) — вне демо эндпоинт отдаёт 404.

    Подпись пункта меню фронт берёт из i18n по `key`, поэтому здесь
    хранится только путь без локали и служебные данные (`meta`).
    """

    key = models.SlugField(unique=True)
    group = models.CharField(max_length=16, choices=DemoLinkGroup.choices)
    path = models.CharField(max_length=500, help_text="Путь без локали, начинается с /")
    meta = models.JSONField(default=dict, blank=True)
    sort_order = models.PositiveSmallIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["sort_order", "id"]
        verbose_name = "Ссылка демо-меню"
        verbose_name_plural = "Ссылки демо-меню"

    def __str__(self) -> str:
        return f"{self.key} → {self.path}"
