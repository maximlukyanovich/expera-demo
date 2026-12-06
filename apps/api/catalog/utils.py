from dataclasses import dataclass

from .constants import IMAGE_POSITION_Y_CENTER


@dataclass(frozen=True)
class ExperienceCover:
    """Обложка услуги: URL и вертикальное выравнивание кадрирования (0…100)."""

    url: str
    position_y: int


def get_experience_cover(experience) -> ExperienceCover:
    """Обложка впечатления вместе с её выравниванием.

    Приоритет: файл (`cover_image`, FileField → Cloudinary/S3) над legacy
    URL-полем (`cover_image_url`), а если не заполнено ни то ни другое —
    первое фото из галереи (`media`). Используется при создании сертификатов
    (snapshot), при рендере PDF (fallback на live-данные) и в API каталога,
    чтобы все пути одинаково находили картинку независимо от того, какое поле
    заполнено.

    Фолбэк на галерею избавляет от заглушки в каталоге: у услуги с загруженными
    фото, но незаданной обложкой, карточка показывала плейсхолдер, хотя картинка
    была. Порядок фото задаётся `ExperienceMedia.Meta.ordering` (`order`,
    затем `created_at`), поэтому «первое фото» — то же самое, что первый слайд
    галереи.

    Выравнивание берётся у того же источника, что и URL: подставили фото из
    галереи — берём выравнивание этого фото, иначе редактор настроил бы кадр
    у фотографии, а карточка каталога кадрировала бы его по-своему.
    """

    own_position = _position_of(experience, "cover_image_position_y")

    cover_image = getattr(experience, "cover_image", None)
    if cover_image:
        try:
            url = cover_image.url or ""
        except Exception:
            url = ""
        if url:
            return ExperienceCover(url=url, position_y=own_position)

    legacy_url = getattr(experience, "cover_image_url", "") or ""
    if legacy_url:
        return ExperienceCover(url=legacy_url, position_y=own_position)

    first_photo = get_first_photo(experience)
    if first_photo is not None:
        return first_photo

    return ExperienceCover(url="", position_y=IMAGE_POSITION_Y_CENTER)


def get_experience_cover_url(experience) -> str:
    """URL обложки впечатления.

    Тонкая обёртка над `get_experience_cover` — оставлена ради вызовов, которым
    выравнивание не нужно (снапшот сертификата, админка, платежи).
    """

    return get_experience_cover(experience).url


def get_first_photo(experience) -> ExperienceCover | None:
    """Первое фото галереи услуги вместе с его выравниванием.

    Итерируется по `media.all()` в Python, а не фильтрует запросом: в списке
    каталога `media` идёт через `prefetch_related`, и `.filter()` на менеджере
    сбросил бы префетч, вернув N+1 — по запросу на карточку.

    Импорт моделей локальный: модуль намеренно остаётся свободным от них на
    уровне импорта, чтобы его можно было дёргать откуда угодно, включая миграции.
    """

    from .models import MediaType

    media_manager = getattr(experience, "media", None)
    if media_manager is None:
        return None

    for item in media_manager.all():
        if item.media_type != MediaType.PHOTO or not item.file:
            continue
        try:
            url = item.file.url
        except Exception:
            continue
        if url:
            return ExperienceCover(
                url=url,
                position_y=_position_of(item, "image_position_y"),
            )

    return None


def get_first_photo_url(experience) -> str:
    """URL первого фото галереи (без учёта обложки)."""

    first_photo = get_first_photo(experience)
    return first_photo.url if first_photo is not None else ""


def _position_of(source, field_name: str) -> int:
    """Выравнивание с защитой от пустого значения и мусора в данных."""

    try:
        return int(getattr(source, field_name, IMAGE_POSITION_Y_CENTER))
    except (TypeError, ValueError):
        return IMAGE_POSITION_Y_CENTER


_CITY_STEM_MIN_LENGTH = 5


def _city_stem(phrase: str) -> str:
    """Основа названия города из формы «где»: «в Батуми» → «Бату», «ბათუმში» → «ბათუმ».

    Предлог там, где он есть, — всегда первое слово; в грузинском форма состоит
    из одного слова с послелогом внутри. Хвост отрезаем, чтобы основа пережила
    падежное окончание («по Тбилиси») и послелог.
    """
    words = phrase.strip().split()
    if not words:
        return ""

    core = " ".join(words[1:]) if len(words) > 1 else words[0]
    return core[:-2] if len(core) > _CITY_STEM_MIN_LENGTH else core


def experience_title_with_city(title: str, city_phrase: str) -> str:
    """«Свадебная фотосессия» + «в Батуми» → «Свадебная фотосессия в Батуми».

    Город, уже названный в самом заголовке («Городская экскурсия по Тбилиси»),
    вторично не приписывается: сравниваем основы, а не словоформы, потому что
    название склоняет город как ему удобно. Ошибка в любую сторону недорога —
    либо приписка к названию, которое и так упоминает город, либо заголовок без
    приписки.
    """
    title = (title or "").strip()
    phrase = (city_phrase or "").strip()
    if not phrase:
        return title

    stem = _city_stem(phrase).lower()
    if stem and stem in title.lower():
        return title

    return f"{title} {phrase}".strip()


def experience_title_i18n(experience) -> dict[str, str]:
    """i18n-снапшот названия услуги (ru/en/ka) на момент фиксации.

    Единый источник для всех путей создания/обновления снапшота сертификата
    (checkout, ручное создание в админке, замена услуги при активации), чтобы
    PDF и письма не зависели от последующих live-правок Experience. Фолбэк —
    базовое `title`.

    Название сразу включает город — так же, как его показывает каталог. Форма
    «где» приезжает из карточки города; для одноимённых услуг в разных городах
    это единственное, что отличает их в документе. Город тем самым фиксируется
    вместе с названием: переезд партнёра не переписывает выпущенный сертификат.
    """
    fallback = getattr(experience, "title", "") or ""
    city = getattr(experience, "city", None)

    def localized(language: str) -> str:
        title = getattr(experience, f"title_{language}", "") or fallback
        phrase = getattr(city, f"title_locative_{language}", "") or "" if city else ""
        return experience_title_with_city(title, phrase)

    return {
        "ru": localized("ru"),
        "en": localized("en"),
        "ka": localized("ka"),
    }


def experience_short_description_i18n(experience) -> dict[str, str]:
    """i18n-снапшот краткого описания услуги (ru/en/ka).

    Пара к `experience_title_i18n` — тот же единый источник снапшота.
    Фолбэк — базовое `short_description`.
    """
    fallback = getattr(experience, "short_description", "") or ""
    return {
        "ru": getattr(experience, "short_description_ru", "") or fallback,
        "en": getattr(experience, "short_description_en", "") or fallback,
        "ka": getattr(experience, "short_description_ka", "") or fallback,
    }


def get_partner_snapshot(experience) -> dict[str, str]:
    """Snapshot имени партнёра (поставщика услуги) для сертификата/инвойса.

    Берётся из `experience.partner` на момент покупки. Если партнёр не привязан
    (partnerless-услуга) — возвращаются пустые строки. `partner_legal_name`
    приоритетно берёт юр-наименование, иначе — обычное название.
    """
    partner = getattr(experience, "partner", None)
    if partner is None:
        return {"partner_name": "", "partner_legal_name": "", "partner_tax_id": ""}

    name = (getattr(partner, "name", "") or "").strip()
    legal_name = (getattr(partner, "legal_name", "") or "").strip() or name
    tax_id = (getattr(partner, "tax_id", "") or "").strip()
    return {"partner_name": name, "partner_legal_name": legal_name, "partner_tax_id": tax_id}


def snapshot_person_count(option) -> int:
    """Количество человек для снапшота сертификата.

    У комбинации количество может быть не задано («по договорённости»), а поле
    в `Certificate` пустого значения не допускает. Фиксируем единицу: PDF печатает
    строку с количеством только когда оно больше одного, поэтому в документе такое
    значение и не появится. Признак «до N» живёт в `*_variant_snapshot` рядом.
    """
    count = getattr(option, "person_count", None) if option is not None else None
    return int(count) if count else 1


def experience_option_variant_snapshot(option) -> dict:
    """Снапшот выбранной комбинации: количество человек, продолжительность, раздел.

    PROTECT на FK защищает строку от удаления, но не её содержимое: партнёр может
    переименовать «лепку руками» в «гончарный круг», и выпущенный сертификат
    задним числом начнёт обещать другое. Поэтому фиксируем и названия — сразу на
    трёх языках, потому что PDF и письма рендерятся не в локали процесса.

    Пустой словарь означает «комбинация не выбрана» и читается как отсутствие
    снапшота (для legacy-сертификатов до бэкфилла — то же самое).
    """
    if option is None:
        return {}

    snapshot = {
        # None означает «по договорённости»: количество не зафиксировано.
        "person_count": option.person_count,
        # Без этого признака сертификат на «до 5 чел.» задним числом пообещал бы
        # ровно пятерых. У сертификатов, выпущенных раньше, ключа нет — читается
        # как False, то есть их поведение не меняется.
        "person_count_is_upper_bound": bool(
            getattr(option, "person_count_is_upper_bound", False)
        ),
        "duration_minutes": option.duration_minutes,
        "price_gel": str(option.price_gel),
    }

    group_value = getattr(option, "group_value", None)
    if group_value is not None:
        group = group_value.group
        snapshot["group"] = {
            "kind": group.kind,
            "slug": group.slug,
            "title_i18n": {
                "ru": group.title_ru or "",
                "en": group.title_en or "",
                "ka": group.title_ka or "",
            },
        }
        fallback = group_value.title or ""
        snapshot["value"] = {
            "slug": group_value.slug,
            "title_i18n": {
                "ru": group_value.title_ru or fallback,
                "en": group_value.title_en or fallback,
                "ka": group_value.title_ka or fallback,
            },
        }

    return snapshot
