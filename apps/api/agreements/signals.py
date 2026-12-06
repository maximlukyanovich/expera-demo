"""Сигналы agreements: очистка Cloudinary при удалении/замене файлов."""

from gifts_api.cloudinary_cleanup import register_cleanup_signals

from .models import OperatorProfile, PartnerAgreement


register_cleanup_signals(OperatorProfile, "signature")
register_cleanup_signals(PartnerAgreement, "signature_image")
# PartnerAgreement.signed_pdf — НЕ автоудаляем: финальный подписанный PDF
# храним как audit trail. Чистка только вручную через Cloudinary UI.
# Команда cleanup_cloudinary_orphans тоже игнорирует agreements/signed/.
