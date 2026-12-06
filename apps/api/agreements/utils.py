"""Helper'ы для views — извлечение IP, user-agent, логирование событий."""
from __future__ import annotations

from gifts_api.net import get_client_ip  # noqa: F401  # каноничный util — реэкспорт

from .models import AgreementEventLog, PartnerAgreement


def get_user_agent(request) -> str:
    return (request.META.get("HTTP_USER_AGENT") or "")[:512]


def log_agreement_event(
    *,
    agreement: PartnerAgreement | None,
    action: str,
    result: str,
    request,
    details: dict | None = None,
) -> None:
    AgreementEventLog.objects.create(
        agreement=agreement,
        action=action,
        result=result,
        ip=get_client_ip(request),
        user_agent=get_user_agent(request),
        details=details or {},
    )
