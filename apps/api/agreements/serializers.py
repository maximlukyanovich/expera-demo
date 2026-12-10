"""Serializers для API партнёрских соглашений."""
from __future__ import annotations

from rest_framework import serializers


class AgreementContentSerializer(serializers.Serializer):
    """Markdown-контент договора на всех поддерживаемых языках.

    EN — каноничный (юридическая версия), RU/KA — вспомогательные.
    """
    en = serializers.CharField()
    ru = serializers.CharField(allow_blank=True)
    ka = serializers.CharField(allow_blank=True)


class AgreementDetailResponseSerializer(serializers.Serializer):
    """Ответ на GET /sign/<token>/."""
    status = serializers.ChoiceField(choices=["draft", "signed"])

    partner_legal_name = serializers.CharField(allow_blank=True, required=False, default="")
    partner_tax_id = serializers.CharField(allow_blank=True, required=False, default="")
    partner_legal_address = serializers.CharField(allow_blank=True, required=False, default="")
    partner_name = serializers.CharField(allow_blank=True)
    company_name = serializers.CharField(allow_blank=True)
    partner_position = serializers.CharField(allow_blank=True, required=False, default="")
    email = serializers.CharField(allow_blank=True)
    commission_percent = serializers.CharField(allow_blank=True)

    operator_legal_name = serializers.CharField(allow_blank=True)
    platform_name = serializers.CharField(allow_blank=True)
    operator_email = serializers.CharField(allow_blank=True)
    operator_phone = serializers.CharField(allow_blank=True)
    operator_tax_id = serializers.CharField(allow_blank=True)
    operator_signature_url = serializers.CharField(allow_blank=True, allow_null=True, required=False)
    partner_signature_url = serializers.CharField(allow_blank=True, allow_null=True, required=False)

    content = AgreementContentSerializer()

    # Шапка под заголовком («город — дата»). Отдаётся отдельно от markdown,
    # потому что markdown общий для PDF и live-страницы, а шапка — это
    # презентационный слой, который и в PDF, и на frontend инжектится после
    # первого `<h1>`.
    header_city = serializers.CharField(allow_blank=True, required=False, default="")
    header_date = serializers.CharField(allow_blank=True, required=False, default="")

    signed_at = serializers.DateTimeField(allow_null=True, required=False)
    signed_pdf_url = serializers.URLField(allow_null=True, required=False, allow_blank=True)


class AgreementFormPayloadSerializer(serializers.Serializer):
    """Базовая форма (используется и для preview, и для sign).

    Сторона договора идентифицируется парой `partner_legal_name` + `partner_tax_id` —
    оба поля обязательны. `partner_name` — имя подписанта, оно нужно только когда
    договор подписывает представитель компании; у ИП подписант совпадает со стороной,
    поэтому поле опционально.

    `partner_legal_address` в текст договора не входит, но обязателен: адрес
    регистрации нужен для преддоговорного раскрытия продавца покупателям
    (блок «Данные продавца» на чекауте), и форма подписания — точка его сбора.
    """
    partner_legal_name = serializers.CharField(max_length=255)
    partner_tax_id = serializers.CharField(max_length=64)
    partner_legal_address = serializers.CharField(max_length=255)
    partner_name = serializers.CharField(max_length=200, allow_blank=True, required=False, default="")
    company_name = serializers.CharField(max_length=200, allow_blank=True, required=False, default="")
    partner_position = serializers.CharField(max_length=120, allow_blank=True, required=False, default="")
    email = serializers.EmailField(allow_blank=True, required=False, default="")
    commission_percent = serializers.CharField(max_length=20, allow_blank=True, required=False, default="")
    signature_base64 = serializers.CharField(required=True)


class AgreementSignRequestSerializer(AgreementFormPayloadSerializer):
    """Форма подписания: те же поля, но email обязателен.

    Email — рабочий канал связи с Партнёром: на него уходит копия подписанного
    договора и уведомления о бронированиях, поэтому при подписании он собирается
    обязательно (в превью — нет, там документ ещё только просматривают).
    """

    email = serializers.EmailField()
    agreed = serializers.BooleanField(required=True)

    def validate_agreed(self, value: bool) -> bool:
        if not value:
            raise serializers.ValidationError("Необходимо согласие с условиями договора.")
        return value


class AgreementSignResponseSerializer(serializers.Serializer):
    status = serializers.ChoiceField(choices=["signed"])
    signed_at = serializers.DateTimeField()
    signed_pdf_url = serializers.URLField(allow_blank=True)
    # Только на демо-стенде (DEMO_MODE): подписание не сохраняется, поэтому
    # ссылки на PDF нет — сам документ приходит в ответе.
    demo_pdf_base64 = serializers.CharField(required=False)
    # Имя для скачивания: у blob-ссылки своего имени нет, браузер подставил бы UUID.
    demo_pdf_filename = serializers.CharField(required=False)
