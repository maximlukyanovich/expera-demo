from django.core.management.base import BaseCommand

from certificates.models import Certificate


class Command(BaseCommand):
    help = "Показывает список всех сертификатов с ссылками для тестирования"

    def handle(self, *args, **options):
        certificates = Certificate.objects.select_related(
            'gifted_experience',
            'selected_experience'
        ).order_by('-expires_at')

        if not certificates.exists():
            self.stdout.write(
                self.style.WARNING(
                    "Сертификатов нет. Создайте их: python manage.py seed_certificates"
                )
            )
            return

        self.stdout.write(
            self.style.SUCCESS(f"\n📋 Всего сертификатов: {certificates.count()}")
        )
        self.stdout.write("\nАдминка: http://localhost:8000/admin/certificates/certificate/\n")

        for i, cert in enumerate(certificates, 1):
            status = "❌ Истёк" if cert.is_expired else "✓ Активен"
            
            self.stdout.write(f"\n{i}. {status} | {cert.balance_gel} ₾ из {cert.initial_amount_gel} ₾")
            self.stdout.write(f"   public_id: {cert.public_id}")
            
            if cert.gifted_experience:
                replaced = " (заменена)" if cert.gifted_experience_was_replaced else ""
                self.stdout.write(f"   Подарок: {cert.gifted_experience.title}{replaced}")
            
            if cert.selected_experience:
                self.stdout.write(f"   Выбрано: {cert.selected_experience.title}")
            
            if cert.sender_message:
                message_preview = cert.sender_message[:50]
                if len(cert.sender_message) > 50:
                    message_preview += "..."
                self.stdout.write(f"   Сообщение: {message_preview}")
            
            self.stdout.write(
                f"   Просмотр: http://localhost:3000/ru/certificates/{cert.public_id}"
            )
            
            if not cert.is_expired:
                self.stdout.write(
                    f"   Выбор:    http://localhost:3000/ru/catalog?selectFor={cert.public_id}"
                )
