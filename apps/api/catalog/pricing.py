"""Расчёт цены комбинации.

Живёт в catalog, а не в payments: цену читают и каталожные сериализаторы, и
сертификаты, а payments.services.pricing импортирует catalog.models — обратная
зависимость дала бы цикл. payments реэкспортирует эти функции, чтобы его
публичный интерфейс не менялся.
"""

from decimal import Decimal

from django.utils import timezone

from .models import Experience, ExperienceOption


def compute_promo_factor(experience: Experience) -> Decimal | None:
    """Множитель действующей акции услуги или None, если акции нет."""
    if not experience.discount_percent or not experience.promo_valid_until:
        return None
    if experience.promo_valid_until < timezone.now():
        return None
    return (Decimal(100) - Decimal(experience.discount_percent)) / Decimal(100)


def compute_amount_gel(experience: Experience, option: ExperienceOption | None) -> Decimal:
    """Цена к оплате за выбранную комбинацию с учётом акции.

    Строка комбинации несёт абсолютную цену, поэтому оси на расчёт не влияют —
    надбавки на чипах фронт считает сам как разницу между комбинациями.
    """
    factor = compute_promo_factor(experience)

    if option is not None:
        price = option.price_gel
        if factor is not None:
            return (price * factor).quantize(Decimal("0.01"))
        return price

    if experience.promo_price_gel and factor is not None:
        return experience.promo_price_gel

    if factor is not None:
        return (experience.price_gel * factor).quantize(Decimal("0.01"))
    return experience.price_gel
