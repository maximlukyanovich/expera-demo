"""Сноски в форме услуги: как заполняется слаг и почему город не пишут в названии.

Обе объясняют оператору неочевидную механику, и обе легко потерять при
перетряхивании `fieldsets` — поэтому проверяем, что они доходят до разметки.
"""

from decimal import Decimal

import pytest
from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from catalog.models import City, Experience


@pytest.fixture
def _plain_staticfiles(settings):
    """Manifest-хранилище требует collectstatic, которого в тестах нет."""
    settings.STORAGES = {
        **settings.STORAGES,
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    }


def _rendered_form_html() -> str:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="notes-probe",
        title="Experience",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    request = RequestFactory().get("/admin/")
    request.user = get_user_model().objects.create_superuser(
        "admin-notes", "admin-notes@example.com", "pass"
    )
    form = site._registry[Experience].get_form(request, experience)(instance=experience)

    return "".join(str(field) + str(field.help_text) for field in form)


@pytest.mark.django_db
def test_slug_explains_autofill_and_the_cost_of_editing(_plain_staticfiles):
    html = _rendered_form_html()

    assert "английское название плюс город" in html
    assert "прежние ссылки перестанут открываться" in html


@pytest.mark.django_db
def test_title_warns_against_writing_the_city_by_hand(_plain_staticfiles):
    """Иначе получается «Городская экскурсия по Тбилиси в Тбилиси»."""
    html = _rendered_form_html()

    assert "Город писать в названии не нужно" in html
