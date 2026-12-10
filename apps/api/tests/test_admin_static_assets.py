"""Статика и шаблоны, которые админка подключает к своим страницам, существуют.

При `DEBUG=False` хранилище `CompressedManifestStaticFilesStorage` роняет страницу
в 500, если файл из `Media` не попал в манифест. Так демо-стенд потерял раздел
впечатлений: широкий пин подтянул `django-admin-sortable2` 2.4, где файлы под
Django 4.2 (`actions-4.2.js`, шаблоны инлайнов `*-django-4.2.html`) убраны, а
локально с `DEBUG=True` манифест не строгий и поломка не видна. Тест сверяет
каждый путь со статикой приложений — без `collectstatic` и без `DEBUG`.
"""

import pytest
from django.contrib.admin.sites import site
from django.contrib.staticfiles import finders
from django.template import TemplateDoesNotExist
from django.template.loader import get_template
from django.test import RequestFactory


def _media_paths(media) -> list[str]:
    paths = [str(path) for path in media._js]
    for css_paths in media._css.values():
        paths.extend(str(path) for path in css_paths)
    # Абсолютные URL (CDN) к статике не относятся.
    return [path for path in paths if not path.startswith(("http://", "https://", "/"))]


@pytest.mark.django_db
def test_admin_media_and_inline_templates_exist(settings, admin_user):
    # `.min`-варианты скриптов adminsortable2 выбираются именно при DEBUG=False.
    settings.DEBUG = False
    request = RequestFactory().get("/admin/")
    request.user = admin_user

    missing: list[str] = []
    for model, model_admin in site._registry.items():
        label = f"{model._meta.label} admin"
        media = model_admin.media + model_admin.get_form(request)().media
        for path in _media_paths(media):
            if finders.find(path) is None:
                missing.append(f"{label}: static {path}")

        for inline in model_admin.get_inline_instances(request):
            inline_label = f"{label} / {type(inline).__name__}"
            for path in _media_paths(inline.media):
                if finders.find(path) is None:
                    missing.append(f"{inline_label}: static {path}")
            try:
                get_template(inline.template)
            except TemplateDoesNotExist:
                missing.append(f"{inline_label}: template {inline.template}")

    assert not missing, "\n".join(missing)
