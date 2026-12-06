import logging

from django.conf import settings
from django.db import transaction
from django.utils import timezone

from catalog.utils import (
    experience_option_variant_snapshot,
    experience_short_description_i18n,
    experience_title_i18n,
    get_experience_cover_url,
    get_partner_snapshot,
    snapshot_person_count,
)
from certificates.models import Certificate
from certificates.tasks import (
    enqueue_ops_certificate_purchased,
    send_certificate_copy_to_buyer,
    send_certificate_to_recipient,
)
from certificates.utils import compute_certificate_expires_at

logger = logging.getLogger(__name__)


def create_certificate_for_paid_order(*, order):
    experience = order.experience
    option = order.experience_option
    amount = order.amount_gel
    cover_url = get_experience_cover_url(experience)
    partner_snapshot = get_partner_snapshot(experience)
    variant_snapshot = experience_option_variant_snapshot(option)

    # Voucher-mode: партнёр обязан быть зафиксирован при покупке. Покупка partnerless-услуги
    # отклоняется до оплаты (PaymentStartAPIView), поэтому сюда попасть не должны. Если партнёр
    # всё же пуст (напр. отвязан между заказом и вебхуком) — деньги уже captured, ваучер
    # выпускаем, но логируем аномалию для оператора.
    if getattr(settings, "CERTIFICATE_VOUCHER_MODE", False) and getattr(experience, "partner_id", None) is None:
        logger.error(
            "voucher_mode_partnerless_certificate: order=%s experience=%s",
            getattr(order, "id", None),
            getattr(experience, "slug", None),
        )

    with transaction.atomic():
        certificate = Certificate.objects.create(
            initial_amount_gel=amount,
            balance_gel=amount,
            valid_from=order.valid_from,
            expires_at=compute_certificate_expires_at(order.valid_from),
            locale=order.locale,
            gifted_experience=experience,
            selected_experience=experience,
            selected_experience_option=option,
            gifted_experience_person_count=snapshot_person_count(option),
            gifted_experience_variant_snapshot=variant_snapshot,
            gifted_experience_title_i18n=experience_title_i18n(experience),
            gifted_experience_short_description_i18n=experience_short_description_i18n(experience),
            gifted_experience_cover_image_url=cover_url,
            selected_experience_person_count=snapshot_person_count(option),
            selected_experience_variant_snapshot=variant_snapshot,
            selected_experience_title_i18n=experience_title_i18n(experience),
            selected_experience_short_description_i18n=experience_short_description_i18n(experience),
            selected_experience_cover_image_url=cover_url,
            # Цена услуги фиксируется в момент выбора = покупки (см. Certificate).
            gifted_experience_price_gel=amount,
            selected_experience_price_gel=amount,
            partner_name=partner_snapshot["partner_name"],
            partner_legal_name=partner_snapshot["partner_legal_name"],
            partner_tax_id=partner_snapshot["partner_tax_id"],
            recipient_name=order.recipient_name,
            sender_message=order.sender_message,
            buyer_email=order.buyer_email,
            recipient_email=order.recipient_email,
        )

        def schedule_emails():
            valid_from = certificate.valid_from
            now = timezone.now()
            delay_seconds = int(max(0.0, (valid_from - now).total_seconds()))
            if delay_seconds == 0:
                logger.info("certificate_email_schedule: immediate public_id=%s", certificate.public_id)
                send_certificate_to_recipient.delay(str(certificate.id), certificate.locale)
            else:
                logger.info(
                    "certificate_email_schedule: countdown public_id=%s seconds=%s",
                    certificate.public_id,
                    delay_seconds,
                )
                send_certificate_to_recipient.apply_async(
                    args=[str(certificate.id), certificate.locale],
                    countdown=delay_seconds,
                )

            if getattr(settings, "CERTIFICATE_SEND_BUYER_COPY", False):
                send_certificate_copy_to_buyer.delay(str(certificate.id), certificate.locale)

            enqueue_ops_certificate_purchased(str(certificate.id), certificate.locale)

        transaction.on_commit(schedule_emails)

    return certificate

