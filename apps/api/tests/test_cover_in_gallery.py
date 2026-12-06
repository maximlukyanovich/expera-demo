"""Флаг «Показывать обложку в галерее».

Обложка идёт первым слайдом галереи, поэтому её не нужно загружать в медиа
второй раз. Флаг позволяет исключить её оттуда, когда в галерее она лишняя.
Механизм работал и раньше, но в форму админки поле выведено не было — выключить
его оператор не мог.
"""

from decimal import Decimal

import pytest
from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from catalog.models import City, Experience


def _make_experience(**kwargs) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=kwargs.pop("slug", "cover-in-gallery"),
        title="Experience",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
        **kwargs,
    )


@pytest.mark.django_db
def test_flag_is_on_by_default():
    assert _make_experience().cover_in_gallery is True


@pytest.mark.django_db
def test_flag_is_exposed_in_the_api(client):
    experience = _make_experience(slug="cover-flag-api", cover_in_gallery=False)

    response = client.get(f"/api/catalog/experiences/{experience.slug}/")

    assert response.status_code == 200
    assert response.json()["cover_in_gallery"] is False


@pytest.mark.django_db
def test_flag_is_editable_in_the_admin_form():
    """Регресс: поле существовало, но в fieldsets не попадало — и было недоступно."""
    experience = _make_experience(slug="cover-flag-admin")
    admin_obj = site._registry[Experience]
    request = RequestFactory().get("/admin/")
    request.user = get_user_model().objects.create_superuser(
        "admin-cover", "admin-cover@example.com", "pass"
    )

    fields = [
        field
        for name, options in admin_obj.get_fieldsets(request, experience)
        for field in options["fields"]
    ]

    assert "cover_in_gallery" in fields
