from celery import shared_task
from django.core.management import call_command


@shared_task
def reset_demo_stand() -> None:
    """Ночной сброс демо-стенда: сценарии заново, всё созданное посетителями — прочь.

    Каталог не трогаем (--skip-catalog): его фото и тексты правят в админке.
    Задача стоит в CELERY_BEAT_SCHEDULE только при DEMO_MODE, а seed_demo сам
    отказывается работать без флага.
    """
    call_command("seed_demo", "--skip-catalog")
