"""Утилиты для автоматической очистки Cloudinary-файлов при изменении/удалении записей.

Используется сигналами разных приложений (catalog, agreements). Чтобы не плодить
дубли receiver'ов, экспортируем `register_cleanup_signals(model, field_name)`,
который вешает пару хендлеров (`pre_save` на замену + `post_delete` на удаление).

Внимание: bulk-операции (`queryset.update`, `queryset.delete` без `Collector`)
сигналы НЕ зовут — для подчистки накопленного мусора есть отдельная
management-команда `cleanup_cloudinary_orphans`.
"""

from __future__ import annotations

import logging

from django.conf import settings
from django.db.models.signals import post_delete, pre_save

logger = logging.getLogger(__name__)


def is_cloudinary_storage() -> bool:
    """Возвращает True, если default-storage сконфигурен на Cloudinary."""
    storages = getattr(settings, "STORAGES", None)
    backend = ""

    if isinstance(storages, dict):
        default_config = storages.get("default", {})
        if isinstance(default_config, dict):
            backend = str(default_config.get("BACKEND", "") or "")
    elif isinstance(storages, str):
        backend = storages

    if not backend:
        backend = str(getattr(settings, "DEFAULT_FILE_STORAGE", "") or "")

    return "cloudinary" in backend.lower()


def delete_file_from_cloudinary(file_field) -> None:
    """Удаляет файл из Cloudinary по public_id."""
    try:
        if not is_cloudinary_storage():
            return  # Локальное хранилище — Django сам удалит файл
    except Exception:
        logger.exception("Failed to detect storage backend for Cloudinary cleanup")
        return

    if not file_field:
        return

    try:
        import cloudinary.uploader

        if hasattr(file_field, "public_id"):
            cloudinary.uploader.destroy(file_field.public_id)
            logger.info("Deleted from Cloudinary: %s", file_field.public_id)
    except Exception as exc:
        logger.warning("Failed to delete from Cloudinary: %s", exc, exc_info=True)


def register_cleanup_signals(model_class, field_name: str) -> None:
    """Регистрирует pre_save (замена файла) и post_delete (удаление записи).

    Использует `weak=False`, чтобы closure-handler'ы не были собраны GC.
    `dispatch_uid` уникален по модели и полю — повторный вызов не дублирует.
    """
    label = model_class._meta.label  # "catalog.Experience"

    def on_post_delete(sender, instance, **kwargs):
        try:
            delete_file_from_cloudinary(getattr(instance, field_name))
        except Exception:
            logger.exception(
                "Cloudinary cleanup failed in post_delete for %s.%s",
                label, field_name,
            )

    def on_pre_save(sender, instance, **kwargs):
        if not instance.pk:
            return  # новая запись — старого файла нет
        try:
            old = sender.objects.only(field_name).get(pk=instance.pk)
        except sender.DoesNotExist:
            return
        except Exception:
            logger.exception(
                "Cloudinary cleanup failed in pre_save lookup for %s.%s",
                label, field_name,
            )
            return

        old_file = getattr(old, field_name)
        new_file = getattr(instance, field_name)
        if old_file and old_file != new_file:
            try:
                delete_file_from_cloudinary(old_file)
            except Exception:
                logger.exception(
                    "Cloudinary cleanup failed deleting old file for %s.%s",
                    label, field_name,
                )

    post_delete.connect(
        on_post_delete,
        sender=model_class,
        weak=False,
        dispatch_uid=f"cloudinary_cleanup__post_delete__{label}__{field_name}",
    )
    pre_save.connect(
        on_pre_save,
        sender=model_class,
        weak=False,
        dispatch_uid=f"cloudinary_cleanup__pre_save__{label}__{field_name}",
    )
