from django.core.management.base import BaseCommand
from django.db import transaction

from catalog.models import Category, City, Experience
from suggestions.models import Suggestion, SuggestionSource, SuggestionStatus
from suggestions.utils import normalize_title

# Идеи посетителей на разных стадиях. Города и категории — из каталога
# (seed_taxonomy/seed_catalog): своих команда не создаёт, иначе в фильтрах
# каталога появлялись бы дубли без переводов.
IDEAS = [
    {
        "title": ("Ужин на крыше с видом на старый Тбилиси", "Rooftop dinner over Old Tbilisi", "ვახშამი სახურავზე ძველი თბილისის ხედით"),
        "description": (
            "Ужин на двоих на открытой террасе с видом на Нарикалу.",
            "Dinner for two on an open terrace facing Narikala.",
            "ვახშამი ორისთვის ღია ტერასაზე ნარიყალას ხედით.",
        ),
        "status": SuggestionStatus.NEW,
        "city": "tbilisi",
        "category": "gastro",
    },
    {
        "title": ("Вечерний SPA-сеанс в Батуми", "Evening spa session in Batumi", "საღამოს SPA-სეანსი ბათუმში"),
        "description": (
            "SPA-программа после захода солнца: бассейн, сауна, массаж.",
            "A spa program after sunset: pool, sauna, massage.",
            "SPA-პროგრამა მზის ჩასვლის შემდეგ: აუზი, საუნა, მასაჟი.",
        ),
        "status": SuggestionStatus.REVIEW,
        "city": "batumi",
        "category": "spa_relax",
    },
    {
        "title": ("Экскурсия на рассвете по старому Тбилиси", "Sunrise walk in Old Tbilisi", "ძველი თბილისი მზის ამოსვლისას"),
        "description": (
            "Прогулка для небольшой группы, пока город ещё пустой.",
            "A small-group walk while the city is still empty.",
            "გასეირნება მცირე ჯგუფისთვის, სანამ ქალაქი ჯერ კიდევ ცარიელია.",
        ),
        "status": SuggestionStatus.PLANNED,
        "city": "tbilisi",
        "category": "excursions",
    },
    {
        "title": ("Сапбординг на озере Лиси", "Stand-up paddling on Lisi Lake", "სეპბორდინგი ლისის ტბაზე"),
        "description": (
            "Прокат доски с инструктором для начинающих.",
            "Board rental with an instructor for beginners.",
            "დაფის გაქირავება ინსტრუქტორთან ერთად დამწყებთათვის.",
        ),
        "status": SuggestionStatus.REVIEW,
        "city": "tbilisi",
        "category": "active",
    },
    {
        "title": ("Яхта на закате в Батуми", "Sunset yacht in Batumi", "იახტა მზის ჩასვლისას ბათუმში"),
        "description": (
            "Вечерний выход в море для пары или небольшой компании.",
            "An evening sail for a couple or a small group.",
            "საღამოს ზღვაში გასვლა წყვილისთვის ან მცირე კომპანიისთვის.",
        ),
        "status": SuggestionStatus.PLANNED,
        "city": "batumi",
        "category": "sea",
    },
]

# Реализованные идеи ссылаются на услуги каталога: сначала эти, потом первые активные.
ADDED_SLUGS = [
    "wine-tasting-kakheti",
    "khinkali-masterclass-tbilisi",
    "paragliding-gudauri",
    "spa-massage-tbilisi",
    "boat-trip-batumi",
]
ADDED_DESCRIPTION = (
    "Идея реализована: услуга есть в каталоге.",
    "Done: the experience is in the catalog.",
    "იდეა განხორციელდა: სერვისი კატალოგშია.",
)


class Command(BaseCommand):
    help = "Создаёт 10 предложений: 5 идей посетителей и 5 реализованных, связанных с каталогом"

    @transaction.atomic
    def handle(self, *args, **options):
        cities = {city.slug: city for city in City.objects.all()}
        categories = {category.slug: category for category in Category.objects.all()}

        items = [{**idea, "experience": None} for idea in IDEAS]
        for experience in self._experiences_for_added():
            items.append({
                "title": (experience.title_ru, experience.title_en, experience.title_ka),
                "description": ADDED_DESCRIPTION,
                "status": SuggestionStatus.ADDED,
                "city": experience.city.slug if experience.city else "",
                "category": experience.primary_category.slug if experience.primary_category else "",
                "experience": experience,
            })

        # Прежние сиды (в том числе с пометками [SEED]) заменяются текущим набором.
        keep = {normalize_title(item["title"][0]) for item in items}
        Suggestion.objects.filter(source=SuggestionSource.ADMIN_SEEDED).exclude(title_normalized__in=keep).delete()

        created = 0
        for item in items:
            title_ru, title_en, title_ka = item["title"]
            description_ru, description_en, description_ka = item["description"]
            _, is_created = Suggestion.objects.update_or_create(
                title_normalized=normalize_title(title_ru),
                defaults={
                    "title": title_ru,
                    "title_ru": title_ru,
                    "title_en": title_en,
                    "title_ka": title_ka,
                    "description": description_ru,
                    "description_ru": description_ru,
                    "description_en": description_en,
                    "description_ka": description_ka,
                    "status": item["status"],
                    "source": SuggestionSource.ADMIN_SEEDED,
                    "is_public": True,
                    "experience": item["experience"],
                    "city": cities.get(item["city"]),
                    "category": categories.get(item["category"]),
                },
            )
            created += int(is_created)

        self.stdout.write(self.style.SUCCESS(
            f"Seed suggestions completed: created={created}, updated={len(items) - created}, total={len(items)}"
        ))

    def _experiences_for_added(self) -> list[Experience]:
        active = Experience.objects.filter(is_active=True).select_related("city", "primary_category")
        chosen = [e for slug in ADDED_SLUGS for e in active.filter(slug=slug)]
        if len(chosen) < 5:
            chosen += list(active.exclude(pk__in=[e.pk for e in chosen]).order_by("created_at")[: 5 - len(chosen)])
        return chosen
