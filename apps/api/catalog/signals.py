"""Сигналы каталога: очистка Cloudinary, денормализация цен и сброс кеша витрины."""

import logging

from django.db.models.signals import post_delete, post_save
from django.dispatch import receiver

from gifts_api.cloudinary_cleanup import register_cleanup_signals

from .models import Experience, ExperienceMedia, ExperienceOption, Review

logger = logging.getLogger(__name__)


# Cloudinary cleanup при замене/удалении медиа.
register_cleanup_signals(Experience, "cover_image")
register_cleanup_signals(ExperienceMedia, "file")
register_cleanup_signals(Review, "photo")
# Partner.agreement_file — НЕ автоудаляем: legacy-документ договора храним
# как audit trail (так же как PartnerAgreement.signed_pdf в agreements).
# Команда cleanup_cloudinary_orphans тоже игнорирует partners/agreements/.


def _sync_experience_prices(experience) -> None:
    """Вызывает денормализацию price_gel на Experience по списку опций."""
    try:
        if experience.sync_prices_from_options():
            # update_fields, чтобы не триггерить лишних сигналов от AlterField.
            experience.save(update_fields=["price_gel", "promo_price_gel", "updated_at"])
    except Exception:
        logger.exception("Failed to sync Experience prices from options (exp_id=%s)", experience.pk)


@receiver(post_save, sender=ExperienceOption)
def sync_experience_prices_on_option_save(sender, instance, **kwargs):
    """При изменении опции обновляем денормализованную цену у Experience."""
    if instance.experience_id is None:
        return
    _sync_experience_prices(instance.experience)


@receiver(post_delete, sender=ExperienceOption)
def sync_experience_prices_on_option_delete(sender, instance, **kwargs):
    """При удалении опции обновляем денормализованную цену у Experience."""
    if instance.experience_id is None:
        return
    try:
        experience = instance.experience
    except Exception:
        return
    _sync_experience_prices(experience)


def _request_revalidation(slug: str) -> None:
    """Ставит фоновую задачу сброса кеша витрины.

    Ошибку постановки глушим: недоступный брокер не должен ронять сохранение
    в админке — кеш в худшем случае истечёт сам.
    """
    if not slug:
        return

    from .tasks import revalidate_experience

    try:
        revalidate_experience.delay(slug)
    except Exception:
        logger.exception("Failed to enqueue revalidation (slug=%s)", slug)


def _experience_slug(instance) -> str:
    """Слаг услуги, к которой относится медиа.

    Читаем через `experience_id`, а не `instance.experience`: при каскадном
    удалении услуги связанного объекта уже может не быть.
    """
    if instance.experience_id is None:
        return ""
    try:
        return instance.experience.slug or ""
    except Experience.DoesNotExist:
        return ""


@receiver(post_save, sender=Experience)
@receiver(post_delete, sender=Experience)
def revalidate_on_experience_change(sender, instance, **kwargs):
    """Правка услуги в админке должна быть видна на витрине сразу."""
    _request_revalidation(instance.slug or "")


@receiver(post_save, sender=ExperienceMedia)
@receiver(post_delete, sender=ExperienceMedia)
def revalidate_on_media_change(sender, instance, **kwargs):
    """Галерея и обложка живут на той же закешированной странице услуги."""
    _request_revalidation(_experience_slug(instance))
