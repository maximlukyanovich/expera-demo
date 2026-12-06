"""Сброс содержимого демо-стенда: всё, что создали сценарии и посетители.

Каталог (услуги, партнёры, медиа, сид-отзывы) не трогаем: его наполняют
один раз и правят через админку. Удаляем сертификаты с заказами и активациями,
партнёрские соглашения, отзывы посетителей, обращения и предложения — и файлы,
которые они породили в `default_storage` (PDF сертификатов и инвойсов,
подписи и PDF договоров, квитанции). Без этого хранилище (на демо — Cloudinary)
копило бы файлы от каждого ночного сброса.
"""

from __future__ import annotations

import logging

from django.core.files.storage import default_storage
from django.db import transaction
from django.db.models import Model, QuerySet

from agreements.models import PartnerAgreement
from catalog.models import Review
from certificates.models import Certificate, CertificateActivation
from certificates.tasks import EMAIL_LOCALES, _build_email_pdf_storage_key
from demo.models import DemoLink
from payments.models import Order, Refund
from suggestions.models import ContactRequest, Suggestion

logger = logging.getLogger(__name__)

# Назначения PDF-артефактов сертификата (см. certificates/tasks.py):
# вложение получателю, копия покупателю, инвойс.
PDF_ARTIFACT_PURPOSES = ("recipient_email_attachment", "buyer_email_attachment", "buyer_invoice")


def _file_names(queryset: QuerySet[Model], field: str) -> list[str]:
    return [name for name in queryset.values_list(field, flat=True) if name]


def _certificate_artifact_keys() -> list[str]:
    keys = []
    for certificate in Certificate.objects.only("id"):
        for purpose in PDF_ARTIFACT_PURPOSES:
            for locale in sorted(EMAIL_LOCALES):
                keys.append(_build_email_pdf_storage_key(certificate, locale, purpose))
    return keys


def reset_demo_content() -> int:
    """Удаляет содержимое стенда и его файлы. Возвращает число путей, отправленных на удаление."""
    visitor_reviews = Review.objects.filter(activation__isnull=False)

    # Имена файлов собираем до удаления строк: после delete() их уже не прочитать.
    storage_keys = [
        *_certificate_artifact_keys(),
        *_file_names(PartnerAgreement.objects.all(), "signature_image"),
        *_file_names(PartnerAgreement.objects.all(), "signed_pdf"),
        *_file_names(CertificateActivation.objects.all(), "partner_payout_receipt"),
        *_file_names(Refund.objects.all(), "receipt"),
        *_file_names(visitor_reviews, "photo"),
    ]

    with transaction.atomic():
        DemoLink.objects.all().delete()
        # Отзывы посетителей привязаны к активациям; отзывы из seed_catalog — нет,
        # они часть каталога и остаются.
        visitor_reviews.delete()
        # Порядок важен: активации и заказы ссылаются на сертификаты (PROTECT/SET_NULL),
        # токены и журналы партнёра удаляются каскадом вместе с активациями.
        CertificateActivation.objects.all().delete()
        Order.objects.all().delete()
        Certificate.objects.all().delete()
        PartnerAgreement.objects.all().delete()
        ContactRequest.objects.all().delete()
        Suggestion.objects.all().delete()

    # Файлы удаляем после коммита: если транзакция откатится, строки останутся
    # и будут ссылаться на существующие файлы. Отсутствующий файл — не ошибка:
    # PDF-артефакт создаётся только при отправке письма или печати.
    for key in storage_keys:
        try:
            default_storage.delete(key)
        except Exception:
            logger.warning("demo_reset: не удалось удалить файл %s", key, exc_info=True)
    return len(storage_keys)
