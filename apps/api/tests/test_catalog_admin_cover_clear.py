"""Очистка устаревшей обложки-ссылки из админки услуги.

Поле `cover_image_url` доступно только для чтения, чтобы новые обложки заводились
файлом. Побочный эффект: у услуги, где заполнено только оно, обложка становилась
несменяемой — штатный чекбокс «Очистить» бывает лишь у FileField, а файла там нет.
"""

from decimal import Decimal

import pytest
from django.urls import reverse

from catalog.admin import ExperienceAdminForm
from catalog.models import City, Experience


def _make_experience(slug: str, **kwargs) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=f"Experience {slug}",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        **kwargs,
    )


def _change_url(experience: Experience) -> str:
    return reverse("admin:catalog_experience_change", args=[experience.pk])


@pytest.fixture
def _plain_staticfiles(settings):
    """Отключает manifest-хранилище статики на время рендера админки.

    В тестовом контейнере `collectstatic` не прогоняется, а
    `CompressedManifestStaticFilesStorage` требует манифест и роняет страницу
    админки на первом же `{% static %}`.
    """
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


def _form_payload(experience: Experience, **overrides) -> dict:
    """Данные формы из её же initial — чтобы тест не переписывался при новых полях.

    Обязательные поля, у которых initial пуст, добиваются заглушкой: тест
    проверяет очистку обложки, а не заполнение карточки услуги.
    """
    form = ExperienceAdminForm(instance=experience)
    payload = {}
    for name, field in form.fields.items():
        value = form.initial.get(name, field.initial)
        if value in (None, ""):
            value = "—" if field.required else ""
        payload[name] = value
    payload.update(overrides)
    return payload


@pytest.mark.django_db
def test_clear_checkbox_shown_for_legacy_cover(admin_client, _plain_staticfiles):
    experience = _make_experience(
        "legacy-cover",
        cover_image_url="https://example.com/cover.jpg",
    )

    response = admin_client.get(_change_url(experience))

    assert response.status_code == 200
    assert "clear_cover_image_url" in response.content.decode()


@pytest.mark.django_db
def test_clear_checkbox_hidden_without_legacy_cover(admin_client, _plain_staticfiles):
    """Без устаревшей обложки чистить нечего — галочка была бы шумом."""
    experience = _make_experience("no-legacy-cover")

    response = admin_client.get(_change_url(experience))

    assert response.status_code == 200
    assert "clear_cover_image_url" not in response.content.decode()


@pytest.mark.django_db
def test_checked_box_clears_legacy_cover():
    experience = _make_experience(
        "clear-me",
        cover_image_url="https://example.com/cover.jpg",
    )

    form = ExperienceAdminForm(
        data=_form_payload(experience, clear_cover_image_url="on"),
        instance=experience,
    )

    assert form.is_valid(), form.errors
    form.save()
    experience.refresh_from_db()
    assert experience.cover_image_url == ""


@pytest.mark.django_db
def test_unchecked_box_keeps_legacy_cover():
    experience = _make_experience(
        "keep-me",
        cover_image_url="https://example.com/cover.jpg",
    )

    form = ExperienceAdminForm(data=_form_payload(experience), instance=experience)

    assert form.is_valid(), form.errors
    form.save()
    experience.refresh_from_db()
    assert experience.cover_image_url == "https://example.com/cover.jpg"
