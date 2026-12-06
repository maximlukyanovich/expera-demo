"""
Настройка переводов для модели Catalog с помощью django-modeltranslation.
Регистрируем поля для перевода на ru/en/ka.
"""

from modeltranslation.translator import TranslationOptions, translator

from .models import (
    Category,
    City,
    Experience,
    ExperienceOptionGroup,
    ExperienceOptionGroupValue,
    Partner,
    Subcategory,
)


class CategoryTranslationOptions(TranslationOptions):
    fields = ('title', 'description')


class CityTranslationOptions(TranslationOptions):
    """Только форма «где».

    Базовое `title` намеренно не переводим: его печатает партнёрский договор
    (`agreements/pdf.py`, «Город подписания»), и подмена значения по активному
    языку меняла бы уже выпускаемый юридический документ — а при незаполненном
    переводе могла бы и вовсе оставить город пустым. Названия городов пока живут
    во фронтовых каталогах переводов; переводить их в базе — отдельная задача,
    вместе с переводом договора.
    """
    fields = ('title_locative',)


class ExperienceTranslationOptions(TranslationOptions):
    fields = (
        'title',
        'short_description',
        'detailed_description',
        'location_description',
        'location_note',
        'meeting_point',
        'activity_area',
        'meeting_point_address',
        'exact_address',
    )


class PartnerTranslationOptions(TranslationOptions):
    fields = ('contact_info',)


translator.register(Category, CategoryTranslationOptions)
translator.register(City, CityTranslationOptions)
translator.register(Experience, ExperienceTranslationOptions)
translator.register(Partner, PartnerTranslationOptions)


class SubcategoryTranslationOptions(TranslationOptions):
    fields = ('title', 'description')


translator.register(Subcategory, SubcategoryTranslationOptions)


class ExperienceOptionGroupTranslationOptions(TranslationOptions):
    fields = ('title', 'unit')


class ExperienceOptionGroupValueTranslationOptions(TranslationOptions):
    fields = ('title',)


translator.register(ExperienceOptionGroup, ExperienceOptionGroupTranslationOptions)
translator.register(ExperienceOptionGroupValue, ExperienceOptionGroupValueTranslationOptions)
