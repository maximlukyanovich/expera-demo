from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, Subcategory, Tag


CATEGORIES_SEED = [
    {
        "slug": "sea",
        "title": "Sea",
        "title_ru": "Море",
        "title_en": "Sea",
        "title_ka": "ზღვა",
        "description": "Морские впечатления и отдых у воды.",
        "description_ru": "Морские впечатления и отдых у воды.",
        "description_en": "Sea experiences and seaside relaxation.",
        "description_ka": "ზღვის შთაბეჭდილებები და დასვენება წყლის პირას.",
        "image_url": "",
        "icon": "🌊",
    },
    {
        "slug": "spa_relax",
        "title": "SPA & Relax",
        "title_ru": "SPA и релакс",
        "title_en": "SPA & Relax",
        "title_ka": "SPA და რელაქსი",
        "description": "Расслабление, восстановление и уход.",
        "description_ru": "Расслабление, восстановление и уход.",
        "description_en": "Relaxation, recovery, and self-care.",
        "description_ka": "დასვენება, აღდგენა და მოვლა.",
        "image_url": "",
        "icon": "🧘",
    },
    {
        "slug": "active",
        "title": "Active Experiences",
        "title_ru": "Активные",
        "title_en": "Active Experiences",
        "title_ka": "აქტიური გამოცდილებები",
        "description": "Прогулки, природа и активный отдых.",
        "description_ru": "Прогулки, природа и активный отдых.",
        "description_en": "Walks, nature, and outdoor adventures.",
        "description_ka": "სეირნობა, ბუნება და აქტიური დასვენება.",
        "image_url": "",
        "icon": "🏔",
    },
    {
        "slug": "gastro",
        "title": "Gastro",
        "title_ru": "Гастро",
        "title_en": "Gastro",
        "title_ka": "გასტრო",
        "description": "Гастрономические впечатления и дегустации.",
        "description_ru": "Гастрономические впечатления и дегустации.",
        "description_en": "Gastronomy experiences and tastings.",
        "description_ka": "გასტრო გამოცდილებები და დეგუსტაციები.",
        "image_url": "",
        "icon": "🍽️",
    },
    {
        "slug": "excursions",
        "title": "Excursions",
        "title_ru": "Экскурсии",
        "title_en": "Excursions",
        "title_ka": "ექსკურსიები",
        "description": "Маршруты по Грузии и городские экскурсии.",
        "description_ru": "Маршруты по Грузии и городские экскурсии.",
        "description_en": "Routes around Georgia and city tours.",
        "description_ka": "მარშრუტები საქართველოში და ქალაქის ტური.",
        "image_url": "",
        "icon": "🧭",
    },
    {
        "slug": "photo_sessions",
        "title": "Photo Sessions",
        "title_ru": "Фотосессии",
        "title_en": "Photo Sessions",
        "title_ka": "ფოტოსესიები",
        "description": "Фотосессии для особенных моментов.",
        "description_ru": "Фотосессии для особенных моментов.",
        "description_en": "Photo sessions for special moments.",
        "description_ka": "ფოტოსესიები განსაკუთრებული მომენტებისთვის.",
        "image_url": "",
        "icon": "📸",
    },
]

SUBCATEGORIES_SEED = [
    {"category": "spa_relax", "slug": "massage", "title": "Массаж", "title_ru": "Массаж", "title_en": "Massage", "title_ka": "მასაჟი", "icon": "💆"},
    {"category": "spa_relax", "slug": "hammam", "title": "Хаммам", "title_ru": "Хаммам", "title_en": "Hammam", "title_ka": "ჰამამი", "icon": "🛁"},
    {"category": "active", "slug": "hiking", "title": "Хайкинг", "title_ru": "Хайкинг", "title_en": "Hiking", "title_ka": "ჰაიკინგი", "icon": "🥾"},
    {"category": "active", "slug": "adventure", "title": "Приключения", "title_ru": "Приключения", "title_en": "Adventures", "title_ka": "თავგადასავლები", "icon": "⚡"},
    {"category": "active", "slug": "beginner", "title": "Для новичков", "title_ru": "Для новичков", "title_en": "Beginner", "title_ka": "დამწყებთათვის", "icon": "🐎"},
    {"category": "active", "slug": "sunset", "title": "На закате", "title_ru": "На закате", "title_en": "Sunset", "title_ka": "მზის ჩასვლა", "icon": "🌅"},
    {"category": "photo_sessions", "slug": "city", "title": "Городская", "title_ru": "Городская", "title_en": "City", "title_ka": "ქალაქური", "icon": "🏙️"},
    {"category": "photo_sessions", "slug": "couple", "title": "Для пары", "title_ru": "Для пары", "title_en": "Couple", "title_ka": "წყვილი", "icon": "💑"},
    {"category": "excursions", "slug": "city-tour", "title": "Городские", "title_ru": "Городские", "title_en": "City tours", "title_ka": "ქალაქის ტურები", "icon": "🏛️"},
    {"category": "excursions", "slug": "sea-tour", "title": "Морские", "title_ru": "Морские", "title_en": "Sea tours", "title_ka": "ზღვის ტურები", "icon": "🚤"},
    {"category": "gastro", "slug": "wine", "title": "Вино", "title_ru": "Вино", "title_en": "Wine", "title_ka": "ღვინო", "icon": "🍷"},
]

TAGS_SEED = [
    {"slug": "romantic", "title_ru": "Романтика", "title_en": "Romantic", "title_ka": "რომანტიკა", "icon": "💕", "sort_order": 10},
    {"slug": "for_two", "title_ru": "Для двоих", "title_en": "For Two", "title_ka": "ორისთვის", "icon": "👩‍❤️‍👨", "sort_order": 20},
    {"slug": "for_company", "title_ru": "Для компании", "title_en": "For Company", "title_ka": "კომპანიისთვის", "icon": "👥", "sort_order": 30},
    {"slug": "premium", "title_ru": "Премиум", "title_en": "Premium", "title_ka": "პრემიუმ", "icon": "✨", "sort_order": 40},
    {"slug": "extreme", "title_ru": "Экстрим", "title_en": "Extreme", "title_ka": "ექსტრიმი", "icon": "🔥", "sort_order": 50},
    {"slug": "family", "title_ru": "Семейное", "title_en": "Family", "title_ka": "ოჯახური", "icon": "👨‍👩‍👧", "sort_order": 60},
    {"slug": "kids", "title_ru": "Детям", "title_en": "For Kids", "title_ka": "ბავშვებისთვის", "icon": "🧒", "sort_order": 70},
    {"slug": "gift_for_him", "title_ru": "Подарок ему", "title_en": "Gift for Him", "title_ka": "საჩუქარი მისთვის", "icon": "🎁", "sort_order": 80},
    {"slug": "gift_for_her", "title_ru": "Подарок ей", "title_en": "Gift for Her", "title_ka": "საჩუქარი მისთვის", "icon": "🎀", "sort_order": 90},
]


class Command(BaseCommand):
    help = "Создаёт/обновляет согласованный справочник категорий, подкатегорий и тегов"

    def add_arguments(self, parser):
        parser.add_argument(
            "--deactivate-missing",
            action="store_true",
            help="Деактивировать категории/подкатегории/теги, которых нет в сид-списке",
        )

    @transaction.atomic
    def handle(self, *args, **options):
        deactivate_missing = options["deactivate_missing"]

        categories_by_slug: dict[str, Category] = {}
        categories_created = 0
        categories_updated = 0

        for item in CATEGORIES_SEED:
            category, created = Category.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"],
                    "title_ru": item["title_ru"],
                    "title_en": item["title_en"],
                    "title_ka": item["title_ka"],
                    "description": item["description"],
                    "description_ru": item["description_ru"],
                    "description_en": item["description_en"],
                    "description_ka": item["description_ka"],
                    "image_url": item.get("image_url", ""),
                    "icon": item.get("icon", ""),
                    "is_active": True,
                },
            )
            categories_by_slug[category.slug] = category
            if created:
                categories_created += 1
            else:
                categories_updated += 1

        subcategories_created = 0
        subcategories_updated = 0
        subcategories_by_slug: dict[str, Subcategory] = {}

        for item in SUBCATEGORIES_SEED:
            category = categories_by_slug.get(item["category"])
            if not category:
                self.stdout.write(
                    self.style.WARNING(
                        f"Пропущена подкатегория {item['slug']}: категория {item['category']} не найдена"
                    )
                )
                continue

            subcategory, created = Subcategory.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "category": category,
                    "title": item["title"],
                    "title_ru": item["title_ru"],
                    "title_en": item["title_en"],
                    "title_ka": item["title_ka"],
                    "description": "",
                    "description_ru": "",
                    "description_en": "",
                    "description_ka": "",
                    "icon": item.get("icon", ""),
                    "is_active": True,
                },
            )
            subcategories_by_slug[subcategory.slug] = subcategory
            if created:
                subcategories_created += 1
            else:
                subcategories_updated += 1

        tags_created = 0
        tags_updated = 0
        tags_by_slug: dict[str, Tag] = {}

        for item in TAGS_SEED:
            tag, created = Tag.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title_ru": item["title_ru"],
                    "title_en": item["title_en"],
                    "title_ka": item.get("title_ka", ""),
                    "icon": item.get("icon", ""),
                    "sort_order": item.get("sort_order", 0),
                    "is_active": True,
                },
            )
            tags_by_slug[tag.slug] = tag
            if created:
                tags_created += 1
            else:
                tags_updated += 1

        deactivated_categories = 0
        deactivated_subcategories = 0
        deactivated_tags = 0

        if deactivate_missing:
            deactivated_categories = Category.objects.exclude(
                slug__in=categories_by_slug.keys()
            ).exclude(is_active=False).update(is_active=False)

            deactivated_subcategories = Subcategory.objects.exclude(
                slug__in=subcategories_by_slug.keys()
            ).exclude(is_active=False).update(is_active=False)

            deactivated_tags = Tag.objects.exclude(
                slug__in=tags_by_slug.keys()
            ).exclude(is_active=False).update(is_active=False)

        self.stdout.write(self.style.SUCCESS("Готово: taxonomy синхронизирован"))
        self.stdout.write(
            f"Категории: +{categories_created} / ~{categories_updated} / активных {len(categories_by_slug)}"
        )
        self.stdout.write(
            f"Подкатегории: +{subcategories_created} / ~{subcategories_updated} / активных {len(subcategories_by_slug)}"
        )
        self.stdout.write(
            f"Теги: +{tags_created} / ~{tags_updated} / активных {len(tags_by_slug)}"
        )

        if deactivate_missing:
            self.stdout.write(
                f"Деактивировано: categories={deactivated_categories}, subcategories={deactivated_subcategories}, tags={deactivated_tags}"
            )
        else:
            self.stdout.write(
                "Подсказка: добавь --deactivate-missing, чтобы отключить записи вне сид-списка"
            )
