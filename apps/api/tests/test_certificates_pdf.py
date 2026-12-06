from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from certificates.models import Certificate


@pytest.mark.django_db
def test_certificate_pdf_is_available_before_valid_from(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-future-pdf",
        title="SPA Future",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() + timedelta(days=2),
        expires_at=timezone.now() + timedelta(days=365),
        gifted_experience_title_i18n={"ru": "SPA", "en": "SPA", "ka": "SPA"},
        gifted_experience_short_description_i18n={"ru": "Desc", "en": "Desc", "ka": "Desc"},
        gifted_experience_cover_image_url="",
    )

    r = client.get(f"/api/certificates/{certificate.public_id}/pdf/")
    assert r.status_code == 200
    assert r["Content-Type"].startswith("application/pdf")
    assert r.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_certificate_pdf_returns_pdf_when_available(client):
    try:
        import weasyprint  # noqa: F401
    except Exception:
        pytest.skip("WeasyPrint is not available in this environment")

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-now-pdf",
        title="SPA Now",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() - timedelta(minutes=1),
        expires_at=timezone.now() + timedelta(days=365),
        locale="en",
        gifted_experience_title_i18n={"ru": "SPA", "en": "SPA", "ka": "SPA"},
        gifted_experience_short_description_i18n={"ru": "Desc", "en": "Desc", "ka": "Desc"},
        gifted_experience_cover_image_url="",
    )

    r = client.get(f"/api/certificates/{certificate.public_id}/pdf/?locale=en")
    assert r.status_code == 200
    assert r["Content-Type"].startswith("application/pdf")
    assert r.content[:4] == b"%PDF"


@pytest.mark.django_db
def test_certificate_pdf_context_prefers_selected_snapshot():
    from certificates.pdf import build_certificate_pdf_context

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    gifted = Experience.objects.create(
        slug="gifted-exp",
        title="Gifted",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )
    selected = Experience.objects.create(
        slug="selected-exp",
        title="Selected",
        city=city,
        price_gel=Decimal("120.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=gifted.price_gel,
        balance_gel=gifted.price_gel,
        gifted_experience=gifted,
        selected_experience=selected,
        valid_from=timezone.now() - timedelta(minutes=1),
        expires_at=timezone.now() + timedelta(days=365),
        locale="en",
        gifted_experience_title_i18n={"ru": "GiftedRU", "en": "GiftedEN", "ka": "GiftedKA"},
        gifted_experience_short_description_i18n={"ru": "GDesc", "en": "GDesc", "ka": "GDesc"},
        gifted_experience_cover_image_url="",
        selected_experience_title_i18n={"ru": "SelectedRU", "en": "SelectedEN", "ka": "SelectedKA"},
        selected_experience_short_description_i18n={"ru": "SDesc", "en": "SDesc", "ka": "SDesc"},
        selected_experience_cover_image_url="",
        selected_experience_person_count=3,
    )

    ctx = build_certificate_pdf_context(certificate, "en")
    assert ctx.experience_title == "SelectedEN"
    assert ctx.person_count == 3
    assert ctx.show_person_count is True


@pytest.mark.django_db
def test_certificate_pdf_ui_cache_reuses_render(monkeypatch):
    from certificates.pdf import render_certificate_pdf_for_ui

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="spa-ui-cache",
        title="SPA UI Cache",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
    )

    certificate = Certificate.objects.create(
        initial_amount_gel=experience.price_gel,
        balance_gel=experience.price_gel,
        gifted_experience=experience,
        selected_experience=experience,
        valid_from=timezone.now() - timedelta(minutes=1),
        expires_at=timezone.now() + timedelta(days=365),
        locale="ru",
        gifted_experience_title_i18n={"ru": "SPA", "en": "SPA", "ka": "SPA"},
        gifted_experience_short_description_i18n={"ru": "Desc", "en": "Desc", "ka": "Desc"},
        gifted_experience_cover_image_url="",
    )

    calls = {"count": 0}

    def fake_render_certificate_pdf(*, certificate, locale, base_url=None):
        calls["count"] += 1
        return b"%PDF-fake-ui-cache"

    monkeypatch.setattr("certificates.pdf.render_certificate_pdf", fake_render_certificate_pdf)

    first = render_certificate_pdf_for_ui(certificate=certificate, locale="ru")
    second = render_certificate_pdf_for_ui(certificate=certificate, locale="ru")

    assert first == b"%PDF-fake-ui-cache"
    assert second == b"%PDF-fake-ui-cache"
    assert calls["count"] == 1


@pytest.mark.django_db
def test_pdf_context_takes_position_from_the_experience_behind_the_cover():
    """Выравнивание в PDF — живое, но обязано совпадать с выбранной картинкой.

    Снапшот фиксирует URL, а выравнивание снапшот-полей не имеет (осознанный
    компромисс, см. TECHDEBT). Значит брать его надо у той услуги, чей URL
    победил в цепочке, иначе кадр разъедется с картинкой.
    """
    from certificates.pdf import build_certificate_pdf_context

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    gifted = Experience.objects.create(
        slug="pdf-gifted",
        title="Gifted",
        city=city,
        price_gel=Decimal("100.00"),
        cover_image_url="https://example.com/gifted.jpg",
        cover_image_position_y=15,
        is_active=True,
    )
    selected = Experience.objects.create(
        slug="pdf-selected",
        title="Selected",
        city=city,
        price_gel=Decimal("100.00"),
        cover_image_url="https://example.com/selected.jpg",
        cover_image_position_y=85,
        is_active=True,
    )

    now = timezone.now()
    certificate = Certificate.objects.create(
        gifted_experience=gifted,
        selected_experience=selected,
        initial_amount_gel=Decimal("100.00"),
        balance_gel=Decimal("100.00"),
        buyer_email="buyer@example.com",
        recipient_email="recipient@example.com",
        valid_from=now,
        expires_at=now + timedelta(days=30),
        gifted_experience_cover_image_url="https://example.com/gifted.jpg",
        selected_experience_cover_image_url="https://example.com/selected.jpg",
    )

    ctx = build_certificate_pdf_context(certificate, "ru")

    assert ctx.cover_image_url == "https://example.com/selected.jpg"
    assert ctx.cover_image_position_y == 85


@pytest.mark.django_db
def test_pdf_context_falls_back_to_gifted_when_selected_snapshot_is_empty():
    from certificates.pdf import build_certificate_pdf_context

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    gifted = Experience.objects.create(
        slug="pdf-gifted-only",
        title="Gifted",
        city=city,
        price_gel=Decimal("100.00"),
        cover_image_url="https://example.com/gifted.jpg",
        cover_image_position_y=15,
        is_active=True,
    )
    selected = Experience.objects.create(
        slug="pdf-selected-no-snapshot",
        title="Selected",
        city=city,
        price_gel=Decimal("100.00"),
        cover_image_position_y=85,
        is_active=True,
    )

    now = timezone.now()
    certificate = Certificate.objects.create(
        gifted_experience=gifted,
        selected_experience=selected,
        initial_amount_gel=Decimal("100.00"),
        balance_gel=Decimal("100.00"),
        buyer_email="buyer@example.com",
        recipient_email="recipient@example.com",
        valid_from=now,
        expires_at=now + timedelta(days=30),
        gifted_experience_cover_image_url="https://example.com/gifted.jpg",
        selected_experience_cover_image_url="",
    )

    ctx = build_certificate_pdf_context(certificate, "ru")

    # URL уехал на подаренную услугу — выравнивание обязано уехать вместе с ним.
    assert ctx.cover_image_url == "https://example.com/gifted.jpg"
    assert ctx.cover_image_position_y == 15
