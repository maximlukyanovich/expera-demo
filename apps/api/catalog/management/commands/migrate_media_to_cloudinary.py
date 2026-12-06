"""
Management-команда для миграции локальных медиа-файлов в Cloudinary.
Использование: python manage.py migrate_media_to_cloudinary
"""
import os
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.files import File

from catalog.models import ExperienceMedia
from certificates.models import Certificate


class Command(BaseCommand):
    help = "Миграция локальных медиа-файлов в Cloudinary"

    def add_arguments(self, parser):
        parser.add_argument(
            '--dry-run',
            action='store_true',
            help='Показать, что будет сделано, без фактической миграции',
        )
        parser.add_argument(
            '--force',
            action='store_true',
            help='Перезаписать файлы в Cloudinary, даже если они уже загружены',
        )

    def handle(self, *args, **options):
        dry_run = options['dry_run']
        force = options['force']

        self.stdout.write(self.style.WARNING(
            f"{'[DRY RUN] ' if dry_run else ''}Начинаем миграцию медиа-файлов..."
        ))

        # Проверяем, что используется Cloudinary
        default_storage = settings.STORAGES.get('default', {}).get('BACKEND', '')
        if 'cloudinary' not in default_storage.lower():
            self.stdout.write(self.style.ERROR(
                "⚠️  Cloudinary не настроен в STORAGES['default']. "
                "Убедитесь, что DJANGO_MEDIA_STORAGE != 'local'"
            ))
            return

        # Базовый путь к медиа
        media_root = Path(settings.MEDIA_ROOT)
        if not media_root.exists():
            self.stdout.write(self.style.WARNING(
                f"Папка {media_root} не существует. Нечего мигрировать."
            ))
            return

        # Миграция ExperienceMedia
        self.stdout.write(self.style.SUCCESS("\n📸 Миграция фото и видео услуг..."))
        migrated_count, skipped_count, error_count = self._migrate_experience_media(
            dry_run, force, media_root
        )

        # Итоги
        self.stdout.write(self.style.SUCCESS(
            f"\n✅ Миграция завершена:\n"
            f"  - Загружено: {migrated_count}\n"
            f"  - Пропущено: {skipped_count}\n"
            f"  - Ошибки: {error_count}"
        ))

        if dry_run:
            self.stdout.write(self.style.WARNING(
                "\nЭто был тестовый прогон. Запустите без --dry-run для реальной миграции."
            ))

    def _migrate_experience_media(self, dry_run, force, media_root):
        """Миграция ExperienceMedia.file"""
        from catalog.models import ExperienceMedia

        migrated = 0
        skipped = 0
        errors = 0

        media_items = ExperienceMedia.objects.all()
        total = media_items.count()

        self.stdout.write(f"Найдено {total} медиа-объектов")

        for item in media_items:
            if not item.file:
                continue

            # Проверяем, существует ли файл локально
            local_path = media_root / item.file.name
            
            if not local_path.exists():
                # Файл не существует локально — возможно уже в Cloudinary
                self.stdout.write(self.style.WARNING(
                    f"⚠️  Файл не найден локально (возможно уже в Cloudinary): {item.file.name}"
                ))
                skipped += 1
                continue

            # Если файл существует локально — загружаем его
            if dry_run:
                self.stdout.write(
                    f"  [DRY RUN] Загрузка: {item.file.name} → Cloudinary"
                )
                migrated += 1
                continue

            # Фактическая загрузка
            try:
                with open(local_path, 'rb') as f:
                    # Сохраняем с тем же путем (включая год/месяц)
                    # Django-Cloudinary-Storage автоматически добавит FOLDER префикс
                    item.file.save(item.file.name, File(f), save=True)
                
                self.stdout.write(self.style.SUCCESS(
                    f"  ✓ {item.experience.title[:40]} - {item.file.name}"
                ))
                migrated += 1

            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f"  ❌ Ошибка при загрузке {local_path}: {e}"
                ))
                errors += 1

        return migrated, skipped, errors

    def _migrate_experience_covers(self, dry_run, force, media_root):
        """Миграция Experience.cover_image (если есть)"""
        from catalog.models import Experience

        migrated = 0
        skipped = 0
        errors = 0

        experiences = Experience.objects.exclude(cover_image='')
        total = experiences.count()

        if total == 0:
            self.stdout.write("Нет обложек для миграции")
            return 0, 0, 0

        self.stdout.write(f"Найдено {total} обложек")

        for exp in experiences:
            if not exp.cover_image:
                continue

            local_path = media_root / exp.cover_image.name

            if not local_path.exists():
                self.stdout.write(self.style.WARNING(
                    f"⚠️  Обложка не найдена локально: {exp.cover_image.name}"
                ))
                skipped += 1
                continue

            if dry_run:
                self.stdout.write(
                    f"  [DRY RUN] Загрузка обложки: {exp.cover_image.name}"
                )
                migrated += 1
                continue

            try:
                with open(local_path, 'rb') as f:
                    file_name = os.path.basename(exp.cover_image.name)
                    exp.cover_image.save(file_name, File(f), save=True)

                self.stdout.write(self.style.SUCCESS(
                    f"  ✓ Обложка: {exp.title[:40]}"
                ))
                migrated += 1

            except Exception as e:
                self.stdout.write(self.style.ERROR(
                    f"  ❌ Ошибка обложки {local_path}: {e}"
                ))
                errors += 1

        return migrated, skipped, errors
