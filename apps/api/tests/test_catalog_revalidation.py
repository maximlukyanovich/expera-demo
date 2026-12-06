"""Сброс кеша витрины после правок каталога в админке.

Страница услуги живёт на Vercel в ISR: без явного сброса правка видна только
через час, а первый заход после истечения срока всё равно получает старую версию.
"""

from decimal import Decimal
from unittest.mock import patch

import pytest
import requests
from celery.exceptions import Retry

from catalog.models import City, Experience, ExperienceMedia
from catalog.tasks import revalidate_experience


@pytest.fixture(autouse=True)
def _revalidation_enabled(settings):
    settings.WEB_REVALIDATE_SECRET = "test-secret"
    settings.PUBLIC_WEB_BASE_URL = "https://web.example.com"


def _make_experience(slug: str = "revalidated") -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=f"Experience {slug}",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )


@pytest.mark.django_db
def test_saving_experience_enqueues_revalidation():
    with patch("catalog.tasks.revalidate_experience.delay") as delay:
        experience = _make_experience("saved-experience")

    delay.assert_called_once_with("saved-experience")
    assert experience.slug == "saved-experience"


@pytest.mark.django_db
def test_saving_media_enqueues_revalidation_for_its_experience():
    experience = _make_experience("media-owner")

    with patch("catalog.tasks.revalidate_experience.delay") as delay:
        ExperienceMedia.objects.create(
            experience=experience,
            media_type="photo",
            file="experiences/2026/08/photo.jpg",
            order=0,
        )

    delay.assert_called_once_with("media-owner")


@pytest.mark.django_db
def test_broken_broker_does_not_break_saving():
    """Недоступный брокер не должен ронять сохранение в админке."""
    with patch(
        "catalog.tasks.revalidate_experience.delay",
        side_effect=OSError("broker is down"),
    ):
        experience = _make_experience("broker-down")

    assert Experience.objects.filter(pk=experience.pk).exists()


def test_task_posts_slug_to_the_web_app(settings):
    with patch("catalog.tasks.requests.post") as post:
        post.return_value.raise_for_status.return_value = None
        revalidate_experience("some-slug")

    post.assert_called_once()
    args, kwargs = post.call_args
    assert args[0] == "https://web.example.com/api/revalidate"
    assert kwargs["json"] == {"slug": "some-slug"}
    assert kwargs["headers"]["X-Revalidate-Secret"] == "test-secret"


def test_task_does_nothing_without_secret(settings):
    settings.WEB_REVALIDATE_SECRET = ""

    with patch("catalog.tasks.requests.post") as post:
        revalidate_experience("some-slug")

    post.assert_not_called()


def test_task_retries_when_web_app_is_unreachable(settings):
    """Витрина могла деплоиться — ошибку не проглатываем, а пробуем ещё раз."""
    with patch(
        "catalog.tasks.requests.post",
        side_effect=requests.ConnectionError("web is down"),
    ), patch.object(revalidate_experience, "retry", side_effect=Retry()) as retry:
        with pytest.raises(Retry):
            revalidate_experience("some-slug")

    retry.assert_called_once()


def test_task_gives_up_after_max_retries(settings):
    """Исчерпали попытки — молчим в лог: кеш всё равно истечёт сам."""
    with patch(
        "catalog.tasks.requests.post",
        side_effect=requests.ConnectionError("web is down"),
    ), patch.object(
        revalidate_experience,
        "retry",
        side_effect=revalidate_experience.MaxRetriesExceededError(),
    ):
        revalidate_experience("some-slug")
