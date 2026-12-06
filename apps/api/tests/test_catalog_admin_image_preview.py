"""Связь виджета кадрирования со «своим» файловым полем.

Виджет находит поле по имени внутри своей строки, а не по вычисленному id.
Прежняя схема ломалась в инлайне: Django при клонировании строки переписывает
только `for`, `id` и `name`, а `data`-атрибуты не трогает — в клоне оставался
`__prefix__`, и у добавленных строк превью не появлялось вовсе.
"""

from decimal import Decimal

import pytest
from django.contrib.admin.sites import site
from django.contrib.auth import get_user_model
from django.test import RequestFactory

from catalog.admin import ExperienceAdminForm, ExperienceMediaInline, ImagePositionYWidget
from catalog.models import City, Experience, ExperienceMedia


def _make_experience(slug: str = "preview-probe", **kwargs) -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title="Experience",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        **kwargs,
    )


def _admin_request():
    request = RequestFactory().get("/admin/")
    request.user = get_user_model().objects.create_superuser(
        "admin-preview", "admin-preview@example.com", "pass"
    )
    return request


@pytest.mark.django_db
def test_cover_widget_points_at_its_field_by_name():
    experience = _make_experience()
    admin_obj = site._registry[Experience]

    form = admin_obj.get_form(_admin_request(), experience)(instance=experience)
    html = str(form["cover_image_position_y"])

    assert 'data-source-field="cover_image"' in html
    # Гард на возврат связи по id: она не переживала клонирование строк.
    assert "data-source-input-id" not in html


@pytest.mark.django_db
def test_inline_widget_survives_cloning():
    """У пустой формы в атрибуте не должно быть индекса — иначе клон его унаследует."""
    experience = _make_experience("preview-inline")
    inline = ExperienceMediaInline(Experience, site)

    formset = inline.get_formset(_admin_request(), experience)(instance=experience)
    html = str(formset.empty_form["image_position_y"])

    assert 'data-source-field="file"' in html
    assert "__prefix__" not in html.split("data-source-field")[1][:40]


@pytest.mark.django_db
def test_server_no_longer_precomputes_the_gallery_fallback():
    """Фолбэк на первое фото считается на клиенте, где видит несохранённые правки.

    Раньше сервер подставлял сюда картинку из галереи один раз при отрисовке
    страницы, и превью обложки показывало прошлое фото до перезагрузки.
    """
    experience = _make_experience("preview-fallback")
    ExperienceMedia.objects.create(
        experience=experience,
        media_type="photo",
        file="experiences/2026/08/photo.jpg",
        order=0,
    )

    widget = ExperienceAdminForm(instance=experience).fields["cover_image_position_y"].widget

    assert isinstance(widget, ImagePositionYWidget)
    assert widget.current_url == ""


@pytest.mark.django_db
def test_legacy_cover_url_is_still_handed_to_the_widget():
    """Устаревшая обложка-ссылка не имеет файла — без подсказки превью было бы пустым."""
    experience = _make_experience(
        "preview-legacy",
        cover_image_url="https://example.com/cover.jpg",
    )

    widget = ExperienceAdminForm(instance=experience).fields["cover_image_position_y"].widget

    assert widget.current_url == "https://example.com/cover.jpg"


@pytest.mark.django_db
def test_inline_file_field_uses_the_safe_widget():
    """Ключ overrides указывал на поле формы, а Django ищет по полю модели.

    Из-за этого в инлайне применялся стоковый виджет — вместе с ним терялась
    защита от файла, у которого не читается `.url`.
    """
    inline = ExperienceMediaInline(Experience, site)

    formset = inline.get_formset(_admin_request(), _make_experience("preview-safe"))

    assert type(formset.form.base_fields["file"].widget).__name__ == "SafeAdminFileWidget"
