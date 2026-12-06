"""AML/антифрод-контроли на POST /api/payments/start/ (Фаза 0.1).

Покрывает: границы суммы, velocity-лимиты по email и по IP, исключение
брошенных CREATED-заказов и окна времени, а также per-IP burst-троттл.
"""
from datetime import timedelta
from decimal import Decimal

import pytest
from django.utils import timezone

from catalog.models import City, Experience
from payments.models import Order, OrderStatus
from payments.services.rate_limiter import PaymentVelocityLimiter, RateLimitError
from payments.throttles import PaymentStartRateThrottle


def _make_experience(slug: str, price: str = "180.00") -> Experience:
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    return Experience.objects.create(
        slug=slug,
        title=slug,
        city=city,
        price_gel=Decimal(price),
        is_active=True,
        is_approved=True,
    )


def _start_payload(slug: str, email: str = "buyer@example.com") -> dict:
    return {
        "experience_slug": slug,
        "buyer_email": email,
        "recipient_same_as_buyer": True,
        "locale": "ru",
        "valid_from": timezone.now().isoformat(),
    }


# --- Границы суммы -----------------------------------------------------------


@pytest.mark.django_db
def test_amount_above_max_rejected(client, settings):
    settings.PAYMENTS_MAX_AMOUNT_GEL = Decimal("10")
    _make_experience("too-expensive", price="180.00")

    response = client.post(
        "/api/payments/start/",
        data=_start_payload("too-expensive"),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "amount_out_of_bounds"
    assert Order.objects.count() == 0


@pytest.mark.django_db
def test_amount_below_min_rejected(client, settings):
    settings.PAYMENTS_MIN_AMOUNT_GEL = Decimal("500")
    _make_experience("too-cheap", price="180.00")

    response = client.post(
        "/api/payments/start/",
        data=_start_payload("too-cheap"),
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "amount_out_of_bounds"
    assert Order.objects.count() == 0


# --- Velocity: email ---------------------------------------------------------


@pytest.mark.django_db
def test_email_velocity_hourly_blocks_second_order(client, settings):
    settings.PAYMENTS_EMAIL_RATE_LIMIT_HOURLY = 1
    settings.PAYMENTS_EMAIL_RATE_LIMIT_DAILY = 100
    settings.PAYMENTS_IP_RATE_LIMIT_HOURLY = 100
    settings.PAYMENTS_IP_RATE_LIMIT_DAILY = 100
    _make_experience("spa")

    first = client.post(
        "/api/payments/start/",
        data=_start_payload("spa", email="repeat@example.com"),
        content_type="application/json",
    )
    assert first.status_code == 200  # stub → PAID, засчитывается в velocity

    second = client.post(
        "/api/payments/start/",
        data=_start_payload("spa", email="repeat@example.com"),
        content_type="application/json",
    )
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "email_rate_limit_hourly"


# --- Velocity: IP ------------------------------------------------------------


@pytest.mark.django_db
def test_ip_velocity_hourly_blocks_second_order(client, settings):
    settings.PAYMENTS_EMAIL_RATE_LIMIT_HOURLY = 100
    settings.PAYMENTS_EMAIL_RATE_LIMIT_DAILY = 100
    settings.PAYMENTS_IP_RATE_LIMIT_HOURLY = 1
    settings.PAYMENTS_IP_RATE_LIMIT_DAILY = 100
    _make_experience("karting")

    first = client.post(
        "/api/payments/start/",
        data=_start_payload("karting", email="one@example.com"),
        content_type="application/json",
    )
    assert first.status_code == 200

    # Другой email, тот же IP (тестовый клиент → REMOTE_ADDR 127.0.0.1).
    second = client.post(
        "/api/payments/start/",
        data=_start_payload("karting", email="two@example.com"),
        content_type="application/json",
    )
    assert second.status_code == 429
    assert second.json()["error"]["code"] == "ip_rate_limit_hourly"


# --- Юнит: окно времени и брошенные заказы -----------------------------------


def _seed_order(exp, *, email, ip_hash, created_at, status=OrderStatus.PAID):
    order = Order.objects.create(
        status=status,
        currency="GEL",
        amount_gel=Decimal("50.00"),
        experience=exp,
        buyer_email=email,
        recipient_email=email,
        ip_hash=ip_hash,
        locale="ru",
        valid_from=created_at,
    )
    # created_at = auto_now_add → выставляем явно через update.
    Order.objects.filter(id=order.id).update(created_at=created_at)
    return order


@pytest.mark.django_db
def test_velocity_limiter_excludes_orders_outside_window():
    exp = _make_experience("window")
    now = timezone.now()
    _seed_order(exp, email="a@b.com", ip_hash="h", created_at=now - timedelta(hours=25))  # вне суток
    _seed_order(exp, email="a@b.com", ip_hash="h", created_at=now - timedelta(minutes=30))  # внутри

    limiter = PaymentVelocityLimiter(email_hourly=9, email_daily=2, ip_hourly=9, ip_daily=9)
    # В окне суток только один заказ (25ч исключён) → count 1 < 2 → не бросает.
    limiter.check(buyer_email="a@b.com", ip_hash="zzz", now=now)


@pytest.mark.django_db
def test_velocity_limiter_ignores_abandoned_created_orders():
    exp = _make_experience("abandoned")
    now = timezone.now()
    for _ in range(5):
        _seed_order(
            exp, email="a@b.com", ip_hash="h",
            created_at=now - timedelta(minutes=1), status=OrderStatus.CREATED,
        )

    limiter = PaymentVelocityLimiter(email_hourly=1, email_daily=1, ip_hourly=1, ip_daily=1)
    # Брошенные CREATED не считаются → лимит не срабатывает.
    limiter.check(buyer_email="a@b.com", ip_hash="h", now=now)


@pytest.mark.django_db
def test_velocity_limiter_raises_on_daily_breach():
    exp = _make_experience("daily")
    now = timezone.now()
    _seed_order(exp, email="a@b.com", ip_hash="h", created_at=now - timedelta(minutes=30))

    limiter = PaymentVelocityLimiter(email_hourly=9, email_daily=1, ip_hourly=9, ip_daily=9)
    with pytest.raises(RateLimitError) as exc:
        limiter.check(buyer_email="a@b.com", ip_hash="zzz", now=now)
    assert exc.value.code == "email_rate_limit_daily"


# --- Per-IP burst-троттл (DRF) ----------------------------------------------


@pytest.mark.django_db
def test_payment_start_burst_throttle(client, monkeypatch):
    # Прямо задаём rate на класс — SimpleRateThrottle возьмёт его вместо scope-lookup.
    # raising=False: атрибут появляется только при инстанцировании троттла.
    monkeypatch.setattr(PaymentStartRateThrottle, "rate", "1/min", raising=False)
    _make_experience("burst")

    first = client.post(
        "/api/payments/start/",
        data=_start_payload("burst", email="a@example.com"),
        content_type="application/json",
    )
    assert first.status_code == 200

    second = client.post(
        "/api/payments/start/",
        data=_start_payload("burst", email="b@example.com"),
        content_type="application/json",
    )
    assert second.status_code == 429
    assert "detail" in second.json()  # DRF-троттл использует ключ detail
