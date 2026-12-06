from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import Experience
from certificates.models import Certificate


class Command(BaseCommand):
    help = "Создаёт тестовые сертификаты для разработки"

    @transaction.atomic
    def handle(self, *args, **options):
        experiences = list(Experience.objects.filter(is_active=True)[:5])

        if not experiences:
            self.stdout.write(
                self.style.ERROR(
                    "Сначала создайте услуги: python manage.py seed_catalog"
                )
            )
            return

        Certificate.objects.all().delete()

        def exp(i):
            return experiences[i] if len(experiences) > i else experiences[0]

        # 1. Свежий сертификат — selected_experience проставляется автоматически из gifted.
        #    Пользователь ещё не активировал, может сразу использовать.
        cert1 = Certificate.objects.create(
            initial_amount_gel=Decimal("300.00"),
            balance_gel=Decimal("300.00"),
            expires_at=timezone.now() + timedelta(days=365),
            gifted_experience=exp(0),
            sender_message="С днём рождения! Желаю ярких впечатлений 🎉",
        )

        # 2. Сертификат, где получатель уже сменил услугу на другую.
        #    Симулируем POST /certificates/{id}/select-experience после создания.
        cert2 = Certificate.objects.create(
            initial_amount_gel=Decimal("500.00"),
            balance_gel=Decimal("500.00"),
            expires_at=timezone.now() + timedelta(days=180),
            gifted_experience=exp(1),
            sender_message="Поздравляю с годовщиной! ❤️",
        )
        # Имитируем смену услуги пользователем
        cert2.selected_experience = exp(2)
        cert2.selected_experience_option = None
        cert2.gifted_experience_was_replaced = True
        cert2.save(update_fields=["selected_experience", "selected_experience_option", "gifted_experience_was_replaced", "updated_at"])

        # 3. Сертификат с частичным балансом — первая активация уже погашена,
        #    selected_experience очищен (пользователь должен выбрать снова).
        cert3 = Certificate.objects.create(
            initial_amount_gel=Decimal("600.00"),
            balance_gel=Decimal("350.00"),
            expires_at=timezone.now() + timedelta(days=270),
            gifted_experience=exp(2),
            sender_message="Спасибо за всё! Ты лучший 🌟",
        )
        # Имитируем состояние после первого погашения: selected очищен
        Certificate.objects.filter(pk=cert3.pk).update(selected_experience=None, selected_experience_option=None)

        # 4. Сертификат с большим номиналом, свежий.
        cert4 = Certificate.objects.create(
            initial_amount_gel=Decimal("1000.00"),
            balance_gel=Decimal("1000.00"),
            expires_at=timezone.now() + timedelta(days=30),
            gifted_experience=exp(3),
            sender_message="",
        )

        # 5. Истёкший сертификат.
        cert5 = Certificate.objects.create(
            initial_amount_gel=Decimal("150.00"),
            balance_gel=Decimal("150.00"),
            expires_at=timezone.now() - timedelta(days=10),
            gifted_experience=exp(4),
            sender_message="Приятного отдыха!",
        )

        created = [cert1, cert2, cert3, cert4, cert5]

        self.stdout.write(self.style.SUCCESS(f"\n✓ Создано {len(created)} сертификатов"))
        self.stdout.write("\nАдминка: http://localhost:8000/admin/certificates/certificate/\n")

        labels = [
            "Свежий (selected = gifted авто)",
            "Услуга заменена получателем",
            "После первого погашения (selected очищен)",
            "Большой номинал, свежий",
            "Истёкший",
        ]

        for i, cert in enumerate(created, 1):
            # Перечитываем, чтобы получить актуальные FK после update()
            cert.refresh_from_db()
            status = "❌ Истёк" if cert.is_expired else "✓ Активен"
            self.stdout.write(
                f"\n{i}. [{labels[i-1]}] {status} | Баланс: {cert.balance_gel} ₾"
            )
            self.stdout.write(
                f"   Подарено:  {cert.gifted_experience}"
            )
            self.stdout.write(
                f"   Выбрано:   {cert.selected_experience or '— (нужно выбрать)'}"
            )
            self.stdout.write(
                f"   Просмотр:  http://localhost:3000/ru/certificates/{cert.public_id}"
            )
