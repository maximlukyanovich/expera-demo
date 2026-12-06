from datetime import timedelta
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from catalog.models import (
    Category,
    City,
    Experience,
    ExperienceOption,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    OptionGroupKind,
    Partner,
    PersonCount,
    Review,
    Subcategory,
    Tag,
)


class Command(BaseCommand):
    help = "Создаёт тестовые услуги (впечатления) для каталога"

    @transaction.atomic
    def handle(self, *args, **options):
        cities_seed = [
            {
                "slug": "tbilisi",
                "title": "Tbilisi",
            },
            {
                "slug": "batumi",
                "title": "Batumi",
            },
        ]

        cities_by_slug: dict[str, City] = {}
        for item in cities_seed:
            city, _ = City.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"],
                    "is_active": True,
                },
            )
            cities_by_slug[city.slug] = city

        city_coords = {
            cities_by_slug["tbilisi"]: (41.7151, 44.8271),
            cities_by_slug["batumi"]: (41.6461, 41.6356),
        }

        # Создаём партнёров. Контакты вымышленные: домен example.com зарезервирован,
        # номера с кодом 000 не существуют — сид крутится на публичном демо-стенде.
        partners_seed = [
            {
                "name": "Spa Center Tbilisi",
                "email": "spacenter@example.com",
                "phone": "+995 000 000 001",
                "contact_info": "Работаем ежедневно 10:00-22:00",
            },
            {
                "name": "Tbilisi Spa Retreat",
                "email": "sparetreat@example.com",
                "phone": "+995 000 000 002",
                "contact_info": "SPA-программы и хаммам 09:00-23:00",
            },
            {
                "name": "Horse Adventures Georgia",
                "email": "horseadventures@example.com",
                "phone": "+995 000 000 003",
                "contact_info": "Конные прогулки с 1995 года",
            },
            {
                "name": "Active Georgia Club",
                "email": "activegeorgia@example.com",
                "phone": "+995 000 000 004",
                "contact_info": "Туры и активный отдых круглый год",
            },
            {
                "name": "Rope Park Adventures",
                "email": "ropepark@example.com",
                "phone": "+995 000 000 005",
                "contact_info": "Верёвочный парк и зиплайн в пригороде",
            },
            {
                "name": "Batumi Sea Tours",
                "email": "batumiseatours@example.com",
                "phone": "+995 000 000 006",
                "contact_info": "Морские прогулки круглый год",
            },
            {
                "name": "City Photo Stories",
                "email": "cityphoto@example.com",
                "phone": "+995 000 000 007",
                "contact_info": "Фотосессии в Тбилиси и Батуми",
            },
            {
                "name": "Georgia Tours Co",
                "email": "georgia@example.com",
                "phone": "+995 000 000 008",
                "contact_info": "Экскурсии по Тбилиси и окрестностям",
            },
        ]

        partners_by_name = {}
        for item in partners_seed:
            partner, _ = Partner.objects.update_or_create(
                email=item["email"],
                defaults={
                    "name": item["name"],
                    "phone": item["phone"],
                    "contact_info": item["contact_info"],
                    "is_active": True,
                },
            )
            partners_by_name[partner.name] = partner

        categories_seed = [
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

        categories_by_slug: dict[str, Category] = {}
        for item in categories_seed:
            category, _ = Category.objects.update_or_create(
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
                    "image_url": item["image_url"],
                    "icon": item.get("icon", ""),
                    "is_active": True,
                },
            )
            categories_by_slug[category.slug] = category

        Category.objects.exclude(slug__in=categories_by_slug.keys()).update(is_active=False)

        subcategories_seed = [
            {
                "category": "spa_relax",
                "slug": "massage",
                "title": "Массаж",
                "title_ru": "Массаж",
                "title_en": "Massage",
                "title_ka": "მასაჟი",
                "icon": "💆",
            },
            {
                "category": "spa_relax",
                "slug": "hammam",
                "title": "Хаммам",
                "title_ru": "Хаммам",
                "title_en": "Hammam",
                "title_ka": "ჰამამი",
                "icon": "🛁",
            },
            {
                "category": "active",
                "slug": "hiking",
                "title": "Хайкинг",
                "title_ru": "Хайкинг",
                "title_en": "Hiking",
                "title_ka": "ჰაიკინგი",
                "icon": "🥾",
            },
            {
                "category": "active",
                "slug": "adventure",
                "title": "Приключения",
                "title_ru": "Приключения",
                "title_en": "Adventures",
                "title_ka": "თავგადასავლები",
                "icon": "⚡",
            },
            {
                "category": "active",
                "slug": "beginner",
                "title": "Для новичков",
                "title_ru": "Для новичков",
                "title_en": "Beginner",
                "title_ka": "დამწყებთათვის",
                "icon": "🐎",
            },
            {
                "category": "active",
                "slug": "sunset",
                "title": "На закате",
                "title_ru": "На закате",
                "title_en": "Sunset",
                "title_ka": "მზის ჩასვლა",
                "icon": "🌅",
            },
            {
                "category": "photo_sessions",
                "slug": "city",
                "title": "Городская",
                "title_ru": "Городская",
                "title_en": "City",
                "title_ka": "ქალაქური",
                "icon": "🏙️",
            },
            {
                "category": "photo_sessions",
                "slug": "couple",
                "title": "Для пары",
                "title_ru": "Для пары",
                "title_en": "Couple",
                "title_ka": "წყვილი",
                "icon": "💑",
            },
            {
                "category": "excursions",
                "slug": "city-tour",
                "title": "Городские",
                "title_ru": "Городские",
                "title_en": "City tours",
                "title_ka": "ქალაქის ტურები",
                "icon": "🏛️",
            },
            {
                "category": "excursions",
                "slug": "sea-tour",
                "title": "Морские",
                "title_ru": "Морские",
                "title_en": "Sea tours",
                "title_ka": "ზღვის ტურები",
                "icon": "🚤",
            },
            {
                "category": "gastro",
                "slug": "wine",
                "title": "Вино",
                "title_ru": "Вино",
                "title_en": "Wine",
                "title_ka": "ღვინო",
                "icon": "🍷",
            },
        ]

        subcategories_by_slug: dict[str, Subcategory] = {}
        for item in subcategories_seed:
            category = categories_by_slug.get(item["category"])
            if not category:
                continue

            subcategory, _ = Subcategory.objects.update_or_create(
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

        tags_seed = [
            {
                "slug": "romantic",
                "title_ru": "Романтика",
                "title_en": "Romantic",
                "title_ka": "რომანტიკა",
                "icon": "💕",
                "sort_order": 10,
            },
            {
                "slug": "for_two",
                "title_ru": "Для двоих",
                "title_en": "For Two",
                "title_ka": "ორისთვის",
                "icon": "👩‍❤️‍👨",
                "sort_order": 20,
            },
            {
                "slug": "for_company",
                "title_ru": "Для компании",
                "title_en": "For Company",
                "title_ka": "კომპანიისთვის",
                "icon": "👥",
                "sort_order": 30,
            },
            {
                "slug": "premium",
                "title_ru": "Премиум",
                "title_en": "Premium",
                "title_ka": "პრემიუმ",
                "icon": "✨",
                "sort_order": 40,
            },
            {
                "slug": "extreme",
                "title_ru": "Экстрим",
                "title_en": "Extreme",
                "title_ka": "ექსტრიმი",
                "icon": "🔥",
                "sort_order": 50,
            },
            {
                "slug": "family",
                "title_ru": "Семейное",
                "title_en": "Family",
                "title_ka": "ოჯახური",
                "icon": "👨‍👩‍👧",
                "sort_order": 60,
            },
            {
                "slug": "kids",
                "title_ru": "Детям",
                "title_en": "For Kids",
                "title_ka": "ბავშვებისთვის",
                "icon": "🧒",
                "sort_order": 70,
            },
            {
                "slug": "gift_for_him",
                "title_ru": "Подарок ему",
                "title_en": "Gift for Him",
                "title_ka": "საჩუქარი მისთვის",
                "icon": "🎁",
                "sort_order": 80,
            },
            {
                "slug": "gift_for_her",
                "title_ru": "Подарок ей",
                "title_en": "Gift for Her",
                "title_ka": "საჩუქარი მისთვის",
                "icon": "🎀",
                "sort_order": 90,
            },
        ]

        tags_by_slug: dict[str, Tag] = {}
        for item in tags_seed:
            tag, _ = Tag.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title_ru": item["title_ru"],
                    "title_en": item["title_en"],
                    "title_ka": item["title_ka"],
                    "icon": item.get("icon", ""),
                    "sort_order": item.get("sort_order", 0),
                    "is_active": True,
                },
            )
            tags_by_slug[tag.slug] = tag

        Tag.objects.exclude(slug__in=tags_by_slug.keys()).update(is_active=False)

        seed = [
            {
                "slug": "spa-massage-tbilisi",
                "primary_category_slug": "spa_relax",
                "subcategory_slugs": ["massage"],
                "tag_slugs": ["premium", "for_two", "gift_for_her"],
                "category_slugs": ["spa_relax"],
                "partner_name": "Spa Center Tbilisi",
                "title": "SPA-массаж",
                "title_ru": "SPA-массаж",
                "title_en": "SPA massage",
                "title_ka": "SPA მასაჟი",
                "short_description": "Расслабляющий массаж в центре города.",
                "short_description_ru": "Расслабляющий массаж в центре города.",
                "short_description_en": "A relaxing massage in the city center.",
                "short_description_ka": "დამამშვიდებელი მასაჟი ქალაქის ცენტრში.",
                "detailed_description": "Профессиональный массаж с использованием ароматических масел. Наши мастера имеют многолетний опыт работы.",
                "detailed_description_ru": "Профессиональный массаж с использованием ароматических масел. Наши мастера имеют многолетний опыт работы.",
                "detailed_description_en": "Professional massage using aromatic oils. Our masters have years of experience.",
                "detailed_description_ka": "პროფესიონალური მასაჟი არომატული ზეთების გამოყენებით. ჩვენს ოსტატებს აქვთ მრავალწლიანი გამოცდილება.",
                "meeting_point_address_ru": "ул. Руставели 14, Тбилиси",
                "meeting_point_address_en": "14 Rustaveli Ave, Tbilisi",
                "meeting_point_address_ka": "რუსთაველის გამზ. 14, თბილისი",
                "meeting_point_ru": "Вход со двора, вывеска «SPA Center»",
                "meeting_point_en": "Entrance from the yard, «SPA Center» sign",
                "meeting_point_ka": "შესასვლელი ეზოდან, «SPA Center»-ის ნიშანი",
                "activity_area_ru": "Центр Тбилиси",
                "activity_area_en": "Tbilisi city center",
                "activity_area_ka": "თბილისის ცენტრი",
                "location_description_ru": "Центр Тбилиси, рядом с метро Руставели. Удобная парковка.",
                "location_description_en": "Tbilisi city center, near Rustaveli metro. Convenient parking.",
                "location_description_ka": "თბილისის ცენტრი, რუსთაველის მეტროს მახლობლად. მოსახერხებელი პარკინგი.",
                "meeting_point_lat": "41.694500",
                "meeting_point_lng": "44.800800",
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 60,
                "price_gel": Decimal("180.00"),
                "languages": ["ru", "en", "ka"],
                "includes_i18n": {
                    "ru": ["Ароматические масла", "Полотенце", "Халат"],
                    "en": ["Aromatic oils", "Towel", "Bathrobe"],
                    "ka": ["არომატული ზეთები", "პირსახოცი", "ხალათი"],
                },
                "cover_image_url": "https://picsum.photos/seed/spa/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("180.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("320.00")},
                ],
            },
            {
                "slug": "hammam-ritual-tbilisi",
                "primary_category_slug": "spa_relax",
                "subcategory_slugs": ["hammam"],
                "tag_slugs": ["premium", "romantic", "for_two"],
                "category_slugs": ["spa_relax"],
                "partner_name": "Tbilisi Spa Retreat",
                "title": "Хаммам-ритуал",
                "title_ru": "Хаммам-ритуал",
                "title_en": "Hammam ritual",
                "title_ka": "ჰამამი-რიტუალი",
                "short_description": "Паровой ритуал с уходом за кожей и массажем.",
                "short_description_ru": "Паровой ритуал с уходом за кожей и массажем.",
                "short_description_en": "Steam ritual with skin care and massage.",
                "short_description_ka": "ორთქლის რიტუალი კანის მოვლით და მასაჟით.",
                "detailed_description": "Комбинация пара, скраба и расслабляющего массажа. Идеально для восстановления после путешествий.",
                "detailed_description_ru": "Комбинация пара, скраба и расслабляющего массажа. Идеально для восстановления после путешествий.",
                "detailed_description_en": "Steam, scrub and relaxing massage combination. Perfect for travel recovery.",
                "detailed_description_ka": "ორთქლის, სკრაბისა და დამამშვიდებელი მასაჟის კომბინაცია.",
                "meeting_point_address_ru": "ул. Абанотубани 5, Тбилиси",
                "meeting_point_address_en": "5 Abanotubani St, Tbilisi",
                "meeting_point_address_ka": "აბანოთუბანი 5, თბილისი",
                "activity_area_ru": "Район серных бань",
                "activity_area_en": "Sulfur baths district",
                "activity_area_ka": "გოგირდის აბანოების რაიონი",
                "location_description_ru": "Исторический центр Тбилиси, уютный хаммам.",
                "location_description_en": "Historic center of Tbilisi, cozy hammam.",
                "location_description_ka": "თბილისის ისტორიული ცენტრი, მყუდრო ჰამამი.",
                "meeting_point_lat": "41.687500",
                "meeting_point_lng": "44.811900",
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 90,
                "price_gel": Decimal("260.00"),
                "languages": ["ru", "en"],
                "includes_i18n": {
                    "ru": ["Хаммам", "Скраб", "Массаж"],
                    "en": ["Hammam", "Scrub", "Massage"],
                    "ka": ["ჰამამი", "სკრაბი", "მასაჟი"],
                },
                "cover_image_url": "https://picsum.photos/seed/hammam/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("260.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("480.00")},
                ],
            },
            {
                "slug": "horse-ride-tbilisi",
                "primary_category_slug": "active",
                "subcategory_slugs": ["beginner"],
                "tag_slugs": ["extreme", "for_company", "gift_for_him"],
                "category_slugs": ["active"],
                "partner_name": "Horse Adventures Georgia",
                "title": "Конная прогулка",
                "title_ru": "Конная прогулка",
                "title_en": "Horse ride",
                "title_ka": "ცხენით გასეირნება",
                "short_description": "Маршрут с красивыми видами и инструктажем.",
                "short_description_ru": "Маршрут с красивыми видами и инструктажем.",
                "short_description_en": "A scenic route with briefing and guidance.",
                "short_description_ka": "მშვენიერი ხედები და ინსტრუქტაჟი.",
                "detailed_description": "Живописный маршрут по окрестностям Тбилиси. Подходит для начинающих. Инструктор сопровождает всю прогулку.",
                "detailed_description_ru": "Живописный маршрут по окрестностям Тбилиси. Подходит для начинающих. Инструктор сопровождает всю прогулку.",
                "detailed_description_en": "Scenic route around Tbilisi. Suitable for beginners. Instructor accompanies the whole ride.",
                "detailed_description_ka": "მშვენიერი მარშრუტი თბილისის შემოგარენში. შესაფერისია დამწყებთათვის. ინსტრუქტორი თან ახლავს მთელ გასეირნებას.",
                "meeting_point_address_ru": "Конная база «Иверия», пос. Шиндиси, Тбилиси",
                "meeting_point_address_en": "Iveria Horse Ranch, Shindisi village, Tbilisi",
                "meeting_point_address_ka": "ცხენის ბაზა «იბერია», სოფ. შინდისი, თბილისი",
                "meeting_point_ru": "Встреча у ворот базы, позвоните за 15 мин до приезда",
                "meeting_point_en": "Meet at the ranch gates, call 15 min before arrival",
                "meeting_point_ka": "შეხვედრა ბაზის კარიბჭესთან, დარეკეთ 15 წუთით ადრე",
                "activity_area_ru": "Пригород Тбилиси, 20 мин от центра",
                "activity_area_en": "Tbilisi suburbs, 20 min from center",
                "activity_area_ka": "თბილისის გარეუბანი, ცენტრიდან 20 წუთი",
                "location_description_ru": "Конная база в пригороде Тбилиси, 20 минут от центра.",
                "location_description_en": "Horse stable in Tbilisi suburbs, 20 minutes from the center.",
                "location_description_ka": "ცხენების ბაზა თბილისის გარეუბანში, 20 წუთის მანძილზე ცენტრიდან.",
                "meeting_point_lat": None,
                "meeting_point_lng": None,
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 90,
                "price_gel": Decimal("220.00"),
                "discount_percent": 10,
                "promo_price_gel": Decimal("198.00"),
                "promo_valid_until": timezone.now() + timedelta(days=30),
                "languages": ["ru", "en"],
                "includes_i18n": {
                    "ru": ["Экипировка", "Инструктор", "Фотосессия"],
                    "en": ["Equipment", "Instructor", "Photo session"],
                    "ka": ["აღჭურვილობა", "ინსტრუქტორი", "ფოტოსესია"],
                },
                "cover_image_url": "https://picsum.photos/seed/horse/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("220.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("400.00")},
                    {"person_count": PersonCount.THREE, "price_gel": Decimal("570.00")},
                    {"person_count": PersonCount.FOUR, "price_gel": Decimal("720.00")},
                ],
            },
            {
                "slug": "sunset-ride-tbilisi",
                "primary_category_slug": "active",
                "subcategory_slugs": ["sunset"],
                "tag_slugs": ["romantic", "for_two", "premium"],
                "category_slugs": ["active"],
                "partner_name": "Horse Adventures Georgia",
                "title": "Конная прогулка на закате",
                "title_ru": "Конная прогулка на закате",
                "title_en": "Sunset horse ride",
                "title_ka": "ცხენით გასეირნება მზის ჩასვლისას",
                "short_description": "Мягкий маршрут и красивые виды на закат.",
                "short_description_ru": "Мягкий маршрут и красивые виды на закат.",
                "short_description_en": "Easy route with sunset views.",
                "short_description_ka": "მშვიდი მარშრუტი და მზის ჩასვლის ხედები.",
                "detailed_description": "Идеально для первого знакомства с верховой ездой и красивых фото.",
                "detailed_description_ru": "Идеально для первого знакомства с верховой ездой и красивых фото.",
                "detailed_description_en": "Perfect for first ride experience and photos.",
                "detailed_description_ka": "შესანიშნავია პირველადი გამოცდილებისთვის და ფოტოებისთვის.",
                "meeting_point_address_ru": "Конная база «Иверия», пос. Шиндиси, Тбилиси",
                "meeting_point_address_en": "Iveria Horse Ranch, Shindisi village, Tbilisi",
                "meeting_point_address_ka": "ცხენის ბაზა «იბერია», სოფ. შინდისი, თბილისი",
                "activity_area_ru": "Пригород Тбилиси, панорамный маршрут",
                "activity_area_en": "Tbilisi suburbs, panoramic route",
                "activity_area_ka": "თბილისის გარეუბანი, პანორამული მარშრუტი",
                "meeting_point_lat": None,
                "meeting_point_lng": None,
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 60,
                "price_gel": Decimal("180.00"),
                "languages": ["ru", "en"],
                "includes_i18n": {
                    "ru": ["Шлем", "Инструктор"],
                    "en": ["Helmet", "Instructor"],
                    "ka": ["ჩაფხუტი", "ინსტრუქტორი"],
                },
                "cover_image_url": "https://picsum.photos/seed/sunset-horse/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("180.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("340.00")},
                ],
            },
            {
                "slug": "city-hike-tbilisi",
                "primary_category_slug": "active",
                "subcategory_slugs": ["hiking"],
                "tag_slugs": ["for_company", "family"],
                "category_slugs": ["active"],
                "partner_name": "Active Georgia Club",
                "title": "Городской хайкинг",
                "title_ru": "Городской хайкинг",
                "title_en": "City hike",
                "title_ka": "ქალაქური ჰაიკინგი",
                "short_description": "Пеший маршрут по видовым точкам Тбилиси.",
                "short_description_ru": "Пеший маршрут по видовым точкам Тбилиси.",
                "short_description_en": "Walking route across scenic points of Tbilisi.",
                "short_description_ka": "სასეირნო მარშრუტი თბილისის ხედებით.",
                "detailed_description": "Подходит для всех уровней. Увидим старый город и панорамные точки.",
                "detailed_description_ru": "Подходит для всех уровней. Увидим старый город и панорамные точки.",
                "detailed_description_en": "Suitable for all levels. Old town and panoramic spots.",
                "detailed_description_ka": "ყველა დონისთვის. ძველი ქალაქი და პანორამები.",
                "meeting_point_address_ru": "Площадь Свободы, у фонтана, Тбилиси",
                "meeting_point_address_en": "Freedom Square, near the fountain, Tbilisi",
                "meeting_point_address_ka": "თავისუფლების მოედანი, ფონტანთან, თბილისი",
                "meeting_point_ru": "Гид будет держать табличку с названием тура",
                "meeting_point_en": "Guide will hold a sign with the tour name",
                "meeting_point_ka": "გიდი დაიჭერს დაფას ტურის სახელით",
                "activity_area_ru": "Исторический центр Тбилиси",
                "activity_area_en": "Historic center of Tbilisi",
                "activity_area_ka": "თბილისის ისტორიული ცენტრი",
                "meeting_point_lat": "41.693300",
                "meeting_point_lng": "44.801500",
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 120,
                "price_gel": Decimal("150.00"),
                "languages": ["ru", "en", "ka"],
                "includes_i18n": {
                    "ru": ["Гид", "Бутылка воды"],
                    "en": ["Guide", "Bottle of water"],
                    "ka": ["გიდი", "წყალი"],
                },
                "cover_image_url": "https://picsum.photos/seed/hike/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("150.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("270.00")},
                    {"person_count": PersonCount.FOUR, "price_gel": Decimal("520.00")},
                ],
            },
            {
                "slug": "zipline-park",
                "primary_category_slug": "active",
                "subcategory_slugs": ["adventure"],
                "tag_slugs": ["extreme", "for_company", "kids"],
                "category_slugs": ["active"],
                "partner_name": "Rope Park Adventures",
                "title": "Зиплайн и верёвочный парк",
                "title_ru": "Зиплайн и верёвочный парк",
                "title_en": "Zipline & rope park",
                "title_ka": "ზიპლაინი და ველური პარკი",
                "short_description": "Адреналин и активность для всей компании.",
                "short_description_ru": "Адреналин и активность для всей компании.",
                "short_description_en": "Adrenaline and fun for the whole group.",
                "short_description_ka": "ადრენალინი და გართობა ყველასთვის.",
                "detailed_description": "Маршруты разной сложности, инструктаж и страховка включены.",
                "detailed_description_ru": "Маршруты разной сложности, инструктаж и страховка включены.",
                "detailed_description_en": "Routes of different difficulty, briefing and safety gear included.",
                "detailed_description_ka": "სხვადასხვა სირთულის მარშრუტები, ინსტრუქტაჟი და უსაფრთხოება.",
                "meeting_point_address_ru": "ул. Митрополита Гамрекели 2, Тбилиси (трансфер к парку включён)",
                "meeting_point_address_en": "2 Metropoliten Gamrekeli St, Tbilisi (transfer to park included)",
                "meeting_point_address_ka": "მიტროპოლიტ გამრეკელის ქ. 2, თბილისი (ტრანსფერი ჩართულია)",
                "activity_area_ru": "Лесной парк, 30 мин от Тбилиси",
                "activity_area_en": "Forest park, 30 min from Tbilisi",
                "activity_area_ka": "ტყის პარკი, თბილისიდან 30 წუთი",
                "location_description_ru": "Зона отдыха в 30 минутах от Тбилиси.",
                "location_description_en": "Recreation area 30 minutes from Tbilisi.",
                "location_description_ka": "დასასვენებელი ზონა თბილისიდან 30 წუთში.",
                "meeting_point_lat": None,
                "meeting_point_lng": None,
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 90,
                "price_gel": Decimal("190.00"),
                "languages": ["ru", "en"],
                "includes_i18n": {
                    "ru": ["Инструктор", "Страховка"],
                    "en": ["Instructor", "Safety gear"],
                    "ka": ["ინსტრუქტორი", "უსაფრთხოება"],
                },
                "cover_image_url": "https://picsum.photos/seed/zipline/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("190.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("360.00")},
                    {"person_count": PersonCount.THREE, "price_gel": Decimal("520.00")},
                ],
            },
            {
                "slug": "old-town-photo",
                "primary_category_slug": "photo_sessions",
                "subcategory_slugs": ["city"],
                "tag_slugs": ["premium", "gift_for_her"],
                "category_slugs": ["photo_sessions"],
                "partner_name": "City Photo Stories",
                "title": "Фотосессия в старом городе",
                "title_ru": "Фотосессия в старом городе",
                "title_en": "Old town photo session",
                "title_ka": "ფოტოსესია ძველ ქალაქში",
                "short_description": "Прогулка и съёмка в лучших локациях Тбилиси.",
                "short_description_ru": "Прогулка и съёмка в лучших локациях Тбилиси.",
                "short_description_en": "Walk and shoot in the best Tbilisi spots.",
                "short_description_ka": "სეირნობა და გადაღება საუკეთესო ლოკაციებზე.",
                "detailed_description": "Фотограф сопровождает в течение часа, помогает с позированием.",
                "detailed_description_ru": "Фотограф сопровождает в течение часа, помогает с позированием.",
                "detailed_description_en": "Photographer guides for one hour and helps with posing.",
                "detailed_description_ka": "ფოტოგრაფი ერთ საათს გაგყვებათ და პოზირებაში დაგეხმარებათ.",
                "meeting_point_address_ru": "Мост Мира, Тбилиси (вход со стороны ул. Эрекле II)",
                "meeting_point_address_en": "Bridge of Peace, Tbilisi (entrance from Erekle II St)",
                "meeting_point_address_ka": "მშვიდობის ხიდი, თბილისი (შესასვლელი ერეკლე II-ის ქ.-დან)",
                "meeting_point_ru": "Фотограф встретит у входа на мост",
                "meeting_point_en": "Photographer will meet you at the bridge entrance",
                "meeting_point_ka": "ფოტოგრაფი შეგხვდებათ ხიდის შესასვლელთან",
                "activity_area_ru": "Старый город Тбилиси",
                "activity_area_en": "Tbilisi Old Town",
                "activity_area_ka": "თბილისის ძველი ქალაქი",
                "location_description_ru": "Старый город и серные бани.",
                "location_description_en": "Old town and sulfur baths area.",
                "location_description_ka": "ძველი ქალაქი და გოგირდის აბანოები.",
                "meeting_point_lat": "41.693400",
                "meeting_point_lng": "44.802700",
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 60,
                "price_gel": Decimal("160.00"),
                "languages": ["ru", "en"],
                "includes_i18n": {
                    "ru": ["Фотограф", "20 обработанных фото"],
                    "en": ["Photographer", "20 edited photos"],
                    "ka": ["ფოტოგრაფი", "20 დამუშავებული ფოტო"],
                },
                "cover_image_url": "https://picsum.photos/seed/oldtown/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("160.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("260.00")},
                ],
            },
            {
                "slug": "couple-photo-batumi",
                "primary_category_slug": "photo_sessions",
                "subcategory_slugs": ["couple"],
                "tag_slugs": ["romantic", "for_two", "gift_for_her"],
                "category_slugs": ["photo_sessions"],
                "partner_name": "City Photo Stories",
                "title": "Пара у моря",
                "title_ru": "Пара у моря",
                "title_en": "Couple by the sea",
                "title_ka": "წყვილი ზღვის პირას",
                "short_description": "Романтичная фотосессия на побережье Батуми.",
                "short_description_ru": "Романтичная фотосессия на побережье Батуми.",
                "short_description_en": "Romantic photo session on Batumi coast.",
                "short_description_ka": "რომანტიკული ფოტოსესია ბათუმის სანაპიროზე.",
                "detailed_description": "Выбор 2-3 локаций, помощь со стилем и позированием.",
                "detailed_description_ru": "Выбор 2-3 локаций, помощь со стилем и позированием.",
                "detailed_description_en": "2-3 locations, styling and posing guidance.",
                "detailed_description_ka": "2-3 ლოკაცია, სტილის და პოზირების რჩევები.",
                "meeting_point_address_ru": "Батумский бульвар, у Музыкального фонтана, Батуми",
                "meeting_point_address_en": "Batumi Boulevard, near the Musical Fountain, Batumi",
                "meeting_point_address_ka": "ბათუმის ბულვარი, მუსიკალური შადრევნის მახლობლად, ბათუმი",
                "activity_area_ru": "Батумская набережная",
                "activity_area_en": "Batumi promenade",
                "activity_area_ka": "ბათუმის ბულვარი",
                "location_description_ru": "Набережная Батуми и прилегающие улицы.",
                "location_description_en": "Batumi promenade and nearby streets.",
                "location_description_ka": "ბათუმის ბულვარი და მიმდებარე ქუჩები.",
                "meeting_point_lat": "41.645000",
                "meeting_point_lng": "41.636100",
                "city": cities_by_slug["batumi"],
                "duration_minutes": 90,
                "price_gel": Decimal("210.00"),
                "languages": ["ru", "en", "ka"],
                "includes_i18n": {
                    "ru": ["Фотограф", "30 обработанных фото"],
                    "en": ["Photographer", "30 edited photos"],
                    "ka": ["ფოტოგრაფი", "30 დამუშავებული ფოტო"],
                },
                "cover_image_url": "https://picsum.photos/seed/batumi-photo/1200/800",
                "options": [
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("210.00")},
                    {"person_count": PersonCount.THREE, "price_gel": Decimal("320.00")},
                ],
            },
            {
                "slug": "boat-trip-batumi",
                "primary_category_slug": "sea",
                "subcategory_slugs": ["sea-tour"],
                "tag_slugs": ["romantic", "for_company", "premium"],
                "category_slugs": ["sea"],
                "partner_name": "Batumi Sea Tours",
                "title": "Прогулка на катере",
                "title_ru": "Прогулка на катере",
                "title_en": "Boat trip",
                "title_ka": "ნავით გასეირნება",
                "short_description": "Закат над морем и панорама Батуми.",
                "short_description_ru": "Закат над морем и панорама Батуми.",
                "short_description_en": "Sunset over the sea and a Batumi skyline view.",
                "short_description_ka": "ზღვის მზის ჩასვლა და ბათუმის პანორამა.",
                "detailed_description": "Романтическая прогулка на катере с видом на город и горы. Напитки включены.",
                "detailed_description_ru": "Романтическая прогулка на катере с видом на город и горы. Напитки включены.",
                "detailed_description_en": "Romantic boat ride with city and mountain views. Drinks included.",
                "detailed_description_ka": "რომანტიული ნავით გასეირნება ქალაქისა და მთების ხედებით. სასმელები შედის ფასში.",
                "meeting_point_address_ru": "Морской порт Батуми, причал прогулочных катеров",
                "meeting_point_address_en": "Batumi Sea Port, pleasure boat pier",
                "meeting_point_address_ka": "ბათუმის საზღვაო პორტი, სასეირნო კატარღების პირსი",
                "meeting_point_ru": "Причал у входа в порт, синие ворота",
                "meeting_point_en": "Pier at the port entrance, blue gates",
                "meeting_point_ka": "პირსი პორტის შესასვლელთან, ლურჯი კარიბჭე",
                "activity_area_ru": "Черноморское побережье, Батуми",
                "activity_area_en": "Black Sea coast, Batumi",
                "activity_area_ka": "შავი ზღვის სანაპირო, ბათუმი",
                "location_description_ru": "Причал в центре Батуми, набережная.",
                "location_description_en": "Pier in Batumi center, promenade.",
                "location_description_ka": "ბრჯენი ბათუმის ცენტრში, ბულვარი.",
                "meeting_point_lat": "41.638400",
                "meeting_point_lng": "41.640400",
                "city": cities_by_slug["batumi"],
                "duration_minutes": 60,
                "price_gel": Decimal("250.00"),
                "languages": ["ru", "en", "ka"],
                "includes_i18n": {
                    "ru": ["Напитки", "Спасательные жилеты", "Фотограф"],
                    "en": ["Drinks", "Life jackets", "Photographer"],
                    "ka": ["სასმელები", "სიცოცხლის ჟილეტები", "ფოტოგრაფი"],
                },
                "cover_image_url": "https://picsum.photos/seed/boat/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("250.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("450.00")},
                    {"person_count": PersonCount.THREE, "price_gel": Decimal("630.00")},
                    {"person_count": PersonCount.FOUR, "price_gel": Decimal("800.00")},
                    {"person_count": PersonCount.FIVE_PLUS, "price_gel": Decimal("950.00")},
                ],
            },
            {
                "slug": "tbilisi-city-tour",
                "primary_category_slug": "excursions",
                "subcategory_slugs": ["city-tour"],
                "tag_slugs": ["family", "for_company"],
                "category_slugs": ["excursions"],
                "partner_name": "Georgia Tours Co",
                "title": "Городская экскурсия по Тбилиси",
                "title_ru": "Городская экскурсия по Тбилиси",
                "title_en": "Tbilisi city tour",
                "title_ka": "თბილისის ქალაქის ტური",
                "short_description": "История, архитектура и лучшие виды города.",
                "short_description_ru": "История, архитектура и лучшие виды города.",
                "short_description_en": "History, architecture and best viewpoints.",
                "short_description_ka": "ისტორია, არქიტექტურა და საუკეთესო ხედები.",
                "detailed_description": "Маршрут включает старый город, крепость и панорамные площадки.",
                "detailed_description_ru": "Маршрут включает старый город, крепость и панорамные площадки.",
                "detailed_description_en": "Route includes old town, fortress and panoramic spots.",
                "detailed_description_ka": "მარშრუტი მოიცავს ძველ ქალაქს, ციხეს და პანორამებს.",
                "meeting_point_address_ru": "Площадь Свободы, у памятника Святому Георгию, Тбилиси",
                "meeting_point_address_en": "Freedom Square, near Saint George monument, Tbilisi",
                "meeting_point_address_ka": "თავისუფლების მოედანი, წმინდა გიორგის ძეგლთან, თბილისი",
                "activity_area_ru": "Исторический центр Тбилиси",
                "activity_area_en": "Historic center of Tbilisi",
                "activity_area_ka": "თბილისის ისტორიული ცენტრი",
                "location_description_ru": "Старт у площади Свободы. Маршрут: Метехи — Нарикала — серные бани.",
                "location_description_en": "Start at Freedom Square. Route: Metekhi — Narikala — sulfur baths.",
                "location_description_ka": "დასაწყისი თავისუფლების მოედანზე. მარშრუტი: მეტეხი — ნარიყალა — გოგირდის აბანოები.",
                "meeting_point_lat": "41.693300",
                "meeting_point_lng": "44.801500",
                "city": cities_by_slug["tbilisi"],
                "duration_minutes": 180,
                "price_gel": Decimal("200.00"),
                "languages": ["ru", "en", "ka"],
                "includes_i18n": {
                    "ru": ["Гид", "Входные билеты"],
                    "en": ["Guide", "Entrance tickets"],
                    "ka": ["გიდი", "ბილეთები"],
                },
                "cover_image_url": "https://picsum.photos/seed/tour/1200/800",
                "options": [
                    {"person_count": PersonCount.ONE, "price_gel": Decimal("200.00")},
                    {"person_count": PersonCount.TWO, "price_gel": Decimal("360.00")},
                    {"person_count": PersonCount.FOUR, "price_gel": Decimal("650.00")},
                ],
            },
        ]

        created = 0
        updated = 0

        for item in seed:
            partner = partners_by_name.get(item.get("partner_name"))

            experience, was_created = Experience.objects.update_or_create(
                slug=item["slug"],
                defaults={
                    "title": item["title"],
                    "title_ru": item["title_ru"],
                    "title_en": item["title_en"],
                    "title_ka": item["title_ka"],
                    "short_description": item["short_description"],
                    "short_description_ru": item["short_description_ru"],
                    "short_description_en": item["short_description_en"],
                    "short_description_ka": item["short_description_ka"],
                    "detailed_description": item.get("detailed_description", ""),
                    "detailed_description_ru": item.get("detailed_description_ru", ""),
                    "detailed_description_en": item.get("detailed_description_en", ""),
                    "detailed_description_ka": item.get("detailed_description_ka", ""),
                    "location_description": item.get("location_description_ru", ""),
                    "location_description_ru": item.get("location_description_ru", ""),
                    "location_description_en": item.get("location_description_en", ""),
                    "location_description_ka": item.get("location_description_ka", ""),
                    "city": item["city"],
                    "meeting_point_address": item.get("meeting_point_address_ru", ""),
                    "meeting_point_address_ru": item.get("meeting_point_address_ru", ""),
                    "meeting_point_address_en": item.get("meeting_point_address_en", ""),
                    "meeting_point_address_ka": item.get("meeting_point_address_ka", ""),
                    "meeting_point": item.get("meeting_point_ru", ""),
                    "meeting_point_ru": item.get("meeting_point_ru", ""),
                    "meeting_point_en": item.get("meeting_point_en", ""),
                    "meeting_point_ka": item.get("meeting_point_ka", ""),
                    "activity_area": item.get("activity_area_ru", ""),
                    "activity_area_ru": item.get("activity_area_ru", ""),
                    "activity_area_en": item.get("activity_area_en", ""),
                    "activity_area_ka": item.get("activity_area_ka", ""),
                    "meeting_point_lat": item["meeting_point_lat"] if "meeting_point_lat" in item else city_coords.get(item["city"], (None, None))[0],
                    "meeting_point_lng": item["meeting_point_lng"] if "meeting_point_lng" in item else city_coords.get(item["city"], (None, None))[1],
                    "price_gel": item["price_gel"],
                    "discount_percent": item.get("discount_percent"),
                    "promo_price_gel": item.get("promo_price_gel"),
                    "promo_valid_until": item.get("promo_valid_until"),
                    "languages": item.get("languages", []),
                    "available_months": item.get("available_months", []),
                    "includes_i18n": item.get("includes_i18n", {}),
                    "cover_image_url": item["cover_image_url"],
                    "partner": partner,
                    "primary_category": categories_by_slug.get(item.get("primary_category_slug")),
                    "is_active": True,
                    "is_approved": True,  # Автоматически одобрено для тестовых данных
                },
            )

            subcategory_slugs = item.get("subcategory_slugs", [])
            experience.subcategories.set(
                [subcategories_by_slug[slug] for slug in subcategory_slugs if slug in subcategories_by_slug]
            )

            tag_slugs = item.get("tag_slugs", [])
            experience.tags.set(
                [tags_by_slug[slug] for slug in tag_slugs if slug in tags_by_slug]
            )

            # Создаём комбинации. Продолжительность живёт на комбинации, а не на
            # услуге, поэтому плоское значение из фикстуры кладём в каждую строку.
            # Ищем по полной комбинации, а не по количеству человек: с появлением
            # осей person_count перестал быть уникальным ключом, и повторный
            # прогон сида падал на MultipleObjectsReturned.
            if "options" in item:
                for opt in item["options"]:
                    ExperienceOption.objects.update_or_create(
                        experience=experience,
                        person_count=opt["person_count"],
                        duration_minutes=opt.get("duration_minutes", item.get("duration_minutes")),
                        group_value=None,
                        defaults={
                            "price_gel": opt["price_gel"],
                            "is_available": True,
                        },
                    )

            # Создаём тестовые отзывы
            reviews_data = [
                {
                    "author_name": "Анна",
                    "rating": 5,
                    "comment": "Отличное впечатление! Всё прошло замечательно.",
                },
                {
                    "author_name": "Георгий",
                    "rating": 4,
                    "comment": "Очень понравилось, но можно улучшить сервис.",
                },
            ]

            for review_data in reviews_data:
                Review.objects.get_or_create(
                    experience=experience,
                    author_name=review_data["author_name"],
                    defaults={
                        "rating": review_data["rating"],
                        "comment": review_data["comment"],
                        "is_approved": True,
                    },
                )

            if was_created:
                created += 1
            else:
                updated += 1

        variants = self._seed_variability()

        self.stdout.write(
            self.style.SUCCESS(
                f"Каталог сидирован: создано {created}, обновлено {updated} услуг. "
                f"Также созданы партнёры, опции, месяцы доступности и отзывы. "
                f"Комбинаций с вариативностью: {variants}."
            )
        )

    def _seed_variability(self) -> int:
        """Даёт двум услугам полный каскад выбора — витрина для UI и e2e.

        SPA-массаж получает свой раздел «Вид массажа»: это тот случай, ради
        которого вариативность и делалась — раньше каждый вид приходилось
        заводить отдельной услугой. Хаммам получает пресетный «Формат», у
        которого подпись берёт фронт из своих i18n-ключей.
        """
        specs = [
            {
                "experience_slug": "spa-massage-tbilisi",
                "group": {
                    "kind": OptionGroupKind.CUSTOM,
                    "slug": "massage-kind",
                    "title_ru": "Вид массажа",
                    "title_en": "Massage type",
                    "title_ka": "მასაჟის სახე",
                },
                "values": [
                    ("classic", "Классический", "Classic", "კლასიკური", 0),
                    ("sport", "Спортивный", "Sports", "სპორტული", 20),
                    ("aroma", "Ароматерапия", "Aromatherapy", "არომათერაპია", 30),
                ],
                "durations": [(60, 0), (90, 60)],
                "person_counts": [(PersonCount.ONE, 1), (PersonCount.TWO, 1.8)],
                "base_price": 180,
                # Ароматерапия на двоих 90 минут — распродана: проверяем неактивный чип.
                "unavailable": {(PersonCount.TWO, 90, "aroma")},
            },
            {
                "experience_slug": "hammam-ritual-tbilisi",
                "group": {
                    "kind": OptionGroupKind.FORMAT,
                    "slug": "format",
                    "title_ru": "",
                    "title_en": "",
                    "title_ka": "",
                },
                "values": [
                    ("group", "Общий зал", "Shared hall", "საერთო დარბაზი", 0),
                    ("private", "Приватный зал", "Private hall", "კერძო დარბაზი", 45),
                ],
                "durations": [(90, 0)],
                "person_counts": [(PersonCount.ONE, 1), (PersonCount.TWO, 1.7)],
                "base_price": 220,
                "unavailable": set(),
            },
        ]

        total = 0
        for spec in specs:
            experience = Experience.objects.filter(slug=spec["experience_slug"]).first()
            if experience is None:
                continue

            group, _ = ExperienceOptionGroup.objects.update_or_create(
                experience=experience,
                slug=spec["group"]["slug"],
                defaults={
                    "kind": spec["group"]["kind"],
                    "title": spec["group"]["title_ru"],
                    **{f"title_{code}": spec["group"][f"title_{code}"] for code in ("ru", "en", "ka")},
                },
            )

            values = {}
            for order, (slug, title_ru, title_en, title_ka, surcharge) in enumerate(spec["values"]):
                value, _ = ExperienceOptionGroupValue.objects.update_or_create(
                    group=group,
                    slug=slug,
                    defaults={
                        "title": title_ru,
                        "title_ru": title_ru,
                        "title_en": title_en,
                        "title_ka": title_ka,
                        "sort_order": order,
                    },
                )
                values[slug] = (value, surcharge)

            # Строки без значения раздела заменяем: основной цикл сида завёл их
            # по количеству человек, и рядом с полным каскадом они оставили бы
            # ось заполненной не у всех комбинаций — то есть каскад с дырой.
            experience.options.filter(group_value__isnull=True).delete()

            for person_count, factor in spec["person_counts"]:
                for duration, duration_surcharge in spec["durations"]:
                    for slug, (value, surcharge) in values.items():
                        price = round((spec["base_price"] + duration_surcharge + surcharge) * factor)
                        ExperienceOption.objects.update_or_create(
                            experience=experience,
                            person_count=person_count,
                            duration_minutes=duration,
                            group_value=value,
                            defaults={
                                "price_gel": Decimal(price),
                                "is_available": (person_count, duration, slug) not in spec["unavailable"],
                            },
                        )
                        total += 1

        return total
