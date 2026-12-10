"""Наполняет демо-стенд: сценарии в конечных состояниях + ссылки демо-меню.

Сертификаты создаются не прямой записью в БД, а вызовом тех же API-вью,
которыми пользуются покупатель, получатель и партнёр (покупка → активация →
подтверждение брони → погашение). Так демо показывает реальное поведение
системы, а не вручную собранные состояния, и ломается вместе с кодом, если
инварианты поменяются.

В меню попадают только состояния, которые посетитель не может ни сломать, ни
быстро получить сам: отложенная доставка, погашенный и истёкший сертификаты,
соглашение в черновике и подписанное. Путь «купил → активировал → партнёр
подтвердил → погасил» посетитель проходит сам — меню подсказывает, как.

Использование (только при DEMO_MODE=1):

    python manage.py seed_demo                 # сид каталога, если пуст, + сценарии
    python manage.py seed_demo --skip-catalog  # каталог уже залит и правится в админке

Перед созданием команда удаляет всё, что создали сценарии и посетители
(`demo.reset`), поэтому её запускают по расписанию для ежедневного сброса.
"""

from __future__ import annotations

import base64
from datetime import timedelta
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.files import File
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.test import override_settings
from django.utils import timezone
from rest_framework.test import APIRequestFactory

from agreements.models import OperatorProfile, PartnerAgreement
from agreements.views import PartnerAgreementSignAPIView
from catalog.models import Experience, ExperienceOption
from certificates.models import Certificate, CertificateActivation, PartnerAccessToken
from certificates.views import (
    CertificateActivateAPIView,
    CertificatePurchaseAPIView,
    PartnerConfirmBookingAPIView,
    PartnerRedeemAPIView,
)
from demo.management.commands.export_demo_catalog import CATALOG_FIXTURE, load_demo_catalog
from demo.models import DemoLink, DemoLinkGroup
from demo.reset import reset_demo_content

# Адреса из зарезервированного домена: письма в демо не уходят (console backend),
# но и в логах не должно быть похожих на настоящие адресов.
BUYER_EMAIL = "buyer@example.com"
RECIPIENT_EMAIL = "recipient@example.com"
PARTNER_EMAIL = "partner@example.com"

# Заведомо несуществующий номер (код оператора 000) вместо телефона из профиля оператора.
DEMO_OPERATOR_PHONE = "+995 000 000 000"
# Декоративный росчерк «Expera» вместо подписи оператора: без него подписанный
# договор и его PDF выходят без подписи платформы.
DEMO_OPERATOR_SIGNATURE = Path(__file__).resolve().parents[2] / "assets" / "operator-signature.png"
# Декоративный росчерк «Partner» для заранее подписанного соглашения — в стиле подписи
# платформы, но чёрным, как перо пада подписи в интерфейсе.
DEMO_PARTNER_SIGNATURE = Path(__file__).resolve().parents[2] / "assets" / "partner-signature.png"

PARTNER_REQUISITES = {
    "partner_legal_name": "Demo Partner LLC",
    "partner_tax_id": "000000000",
    "partner_legal_address": "Georgia, Tbilisi, Demo street 1",
    "partner_name": "Demo Partner",
    "partner_position": "Director",
}


def _request_host() -> str:
    """Хост для запросов к вью: APIRequestFactory по умолчанию шлёт `testserver`,
    которого нет в ALLOWED_HOSTS рабочего окружения (вью строят абсолютные URL)."""
    for host in settings.ALLOWED_HOSTS:
        host = host.lstrip(".")
        if host and host != "*":
            return host
    return "localhost"


def _demo_signature_base64() -> str:
    """Подпись партнёра для заранее подписанного соглашения (PNG в base64)."""
    return base64.b64encode(DEMO_PARTNER_SIGNATURE.read_bytes()).decode("ascii")


class Command(BaseCommand):
    help = "Сбрасывает демо-стенд и создаёт сценарии (сертификаты, соглашения) и ссылки демо-меню"

    def add_arguments(self, parser):
        parser.add_argument(
            "--skip-catalog",
            action="store_true",
            help="Не запускать seed_taxonomy/seed_catalog, даже если каталог пуст",
        )

    def handle(self, *args, **options):
        if not getattr(settings, "DEMO_MODE", False):
            raise CommandError("seed_demo удаляет сертификаты и заказы — запускается только при DEMO_MODE=1")

        if not options["skip_catalog"] and not Experience.objects.filter(is_active=True).exists():
            if CATALOG_FIXTURE.exists():
                # Каталог, настроенный в админке и выгруженный export_demo_catalog.
                self.stdout.write(f"Каталог пуст — загружаю {CATALOG_FIXTURE.name}")
                load_demo_catalog()
            else:
                self.stdout.write("Каталог пуст — запускаю seed_taxonomy, seed_catalog и seed_demo_media")
                call_command("seed_taxonomy")
                call_command("seed_catalog")
                call_command("seed_demo_media")

        self.factory = APIRequestFactory(HTTP_HOST=_request_host())
        experiences = self._pick_experiences()

        removed_files = reset_demo_content()
        self.stdout.write(f"Сброс: проверено путей к файлам в хранилище — {removed_files}")
        self._mask_operator_contacts()
        self._ensure_operator_signature()

        # Без общей транзакции: вью ставят задачи Celery сразу (не через on_commit),
        # и воркер не нашёл бы ещё не закоммиченные строки. Упавший посередине сид
        # чинится повторным запуском — он начинается со сброса.
        call_command("seed_suggestions")
        links = self._build_scenarios(experiences)
        DemoLink.objects.bulk_create(links)

        self.stdout.write(self.style.SUCCESS(f"Демо-стенд готов: {len(links)} ссылок в демо-меню"))
        for link in links:
            self.stdout.write(f"  [{link.group}] {link.key}: {link.path}")

    # --- подготовка -------------------------------------------------------

    def _mask_operator_contacts(self) -> None:
        """Телефон оператора на демо — заглушка: он печатается в договоре и его PDF.

        Профиль оператора общий с рабочими окружениями и правится в админке, поэтому
        заглушку ставит каждый сброс — ручная правка или новая база не вернут
        настоящий номер на публичный стенд.
        """
        operator = OperatorProfile.get_solo()
        if operator.phone != DEMO_OPERATOR_PHONE:
            operator.phone = DEMO_OPERATOR_PHONE
            operator.save(update_fields=["phone"])

    def _ensure_operator_signature(self) -> None:
        """Подпись платформы для договоров демо — декоративный росчерк из `demo/assets`.

        Ставится до подписания заранее подписанного соглашения, иначе в его
        сохранённый PDF подпись платформы не попадёт. Загруженную в админке подпись
        не трогает — и не перезаливает файл при каждом ночном сбросе.
        """
        operator = OperatorProfile.get_solo()
        if operator.signature:
            return
        with DEMO_OPERATOR_SIGNATURE.open("rb") as fh:
            operator.signature.save(DEMO_OPERATOR_SIGNATURE.name, File(fh), save=True)

    def _pick_experiences(self) -> list[Experience]:
        """Услуги для сценариев: активные, с партнёром, по возможности разные."""
        experiences = list(
            Experience.objects.filter(is_active=True, partner__isnull=False)
            .select_related("partner")
            .order_by("created_at")[:4]
        )
        if not experiences:
            raise CommandError("Нет активных услуг с партнёром — сначала залейте каталог")
        return experiences

    # --- вызовы API -------------------------------------------------------

    def _call(self, view_cls, method: str, path: str, data: dict[str, Any] | None = None, **kwargs) -> Any:
        request = getattr(self.factory, method)(path, data or {}, format="json")
        response = view_cls.as_view()(request, **kwargs)
        if response.status_code >= 400:
            raise CommandError(f"{view_cls.__name__} → {response.status_code}: {response.data}")
        return response.data

    def _purchase(self, experience: Experience, *, recipient_name: str, message: str, valid_from=None) -> Certificate:
        option = (
            ExperienceOption.objects.filter(experience=experience, is_available=True)
            .order_by("price_gel")
            .first()
        )
        payload: dict[str, Any] = {
            "experience_slug": experience.slug,
            "buyer_email": BUYER_EMAIL,
            "recipient_email": RECIPIENT_EMAIL,
            "recipient_name": recipient_name,
            "sender_message": message,
            "locale": "ru",
        }
        if option is not None:
            payload["experience_option_id"] = str(option.id)
        if valid_from is not None:
            payload["valid_from"] = valid_from.isoformat()
        data = self._call(CertificatePurchaseAPIView, "post", "/api/certificates/purchase/", payload)
        return Certificate.objects.get(public_id=data["public_id"])

    def _activate(self, certificate: Certificate) -> CertificateActivation:
        pid = str(certificate.public_id)
        data = self._call(CertificateActivateAPIView, "post", f"/api/certificates/{pid}/activate/", public_id=pid)
        return CertificateActivation.objects.get(pk=data["id"])

    def _partner_action(self, view_cls, activation: CertificateActivation, action: str, data=None):
        _, token = PartnerAccessToken.issue_for_activation(activation)
        aid = str(activation.id)
        return self._call(
            view_cls,
            "post",
            f"/api/partner/activations/{aid}/{action}/?token={token}",
            data or {},
            activation_id=aid,
        )

    def _issue_agreement(self, experience: Experience) -> PartnerAgreement:
        agreement, _ = PartnerAgreement.issue(
            partner=experience.partner,
            company_name=experience.partner.name,
            email=PARTNER_EMAIL,
            **PARTNER_REQUISITES,
        )
        return agreement

    def _sign_agreement(self, agreement: PartnerAgreement, experience: Experience) -> None:
        # На демо подписание посетителем не сохраняется (см. PartnerAgreementSignAPIView);
        # заранее подписанный экземпляр сохраняем, выключив демо-ветку на время вызова.
        token = agreement.token
        with override_settings(DEMO_MODE=False):
            self._call(
                PartnerAgreementSignAPIView,
                "post",
                f"/api/agreements/sign/{token}/sign/",
                {
                    **PARTNER_REQUISITES,
                    "company_name": experience.partner.name,
                    "email": PARTNER_EMAIL,
                    "signature_base64": _demo_signature_base64(),
                    "agreed": True,
                },
                token=token,
            )

    # --- сценарии ---------------------------------------------------------

    def _build_scenarios(self, experiences: list[Experience]) -> list[DemoLink]:
        def exp(i: int) -> Experience:
            return experiences[i % len(experiences)]

        now = timezone.now()
        links: list[DemoLink] = []

        def add(key: str, group: str, path: str, **meta) -> None:
            links.append(DemoLink(key=key, group=group, path=path, meta=meta, sort_order=len(links)))

        # Покупатель: оформление подарка сразу с выбранной услугой.
        add("checkout", DemoLinkGroup.BUYER, f"/checkout?experience={exp(0).slug}")

        # Отложенная доставка: сертификат начнёт действовать через неделю.
        scheduled = self._purchase(
            exp(1), recipient_name="Giorgi", message="Happy anniversary — a little early.", valid_from=now + timedelta(days=7)
        )
        add("certificate-scheduled", DemoLinkGroup.RECIPIENT, f"/certificates/{scheduled.public_id}")

        # Услуга оказана: сертификат погашен, получатель может оставить отзыв.
        redeemed = self._purchase(exp(2), recipient_name="Mariam", message="Time to finally relax!")
        activation = self._activate(redeemed)
        self._partner_action(PartnerConfirmBookingAPIView, activation, "confirm-booking")
        self._partner_action(PartnerRedeemAPIView, activation, "redeem")
        add("certificate-redeemed", DemoLinkGroup.RECIPIENT, f"/certificates/{redeemed.public_id}")
        add("certificate-review", DemoLinkGroup.RECIPIENT, f"/certificates/{redeemed.public_id}/review")

        # Истёкший сертификат: срок сдвигаем в прошлое — ждать год ради демо незачем.
        expired = self._purchase(exp(3), recipient_name="Luka", message="")
        Certificate.objects.filter(pk=expired.pk).update(
            valid_from=now - timedelta(days=400), expires_at=now - timedelta(days=10)
        )
        add("certificate-expired", DemoLinkGroup.RECIPIENT, f"/certificates/{expired.public_id}")

        # Партнёрское соглашение: черновик (подписание на демо не сохраняется) и подписанное.
        draft = self._issue_agreement(exp(0))
        add("agreement-draft", DemoLinkGroup.PARTNER, draft.sign_url_path)
        signed = self._issue_agreement(exp(1))
        self._sign_agreement(signed, exp(1))
        add("agreement-signed", DemoLinkGroup.PARTNER, signed.sign_url_path)

        return links
