"""Переводы полей профиля оператора (ru/en/ka).

Юридическое имя и адрес нужны сразу на трёх языках: договор рендерится во всех
трёх, инвойс — в локали покупателя. До этого локализованные значения жили в
env (`LEGAL_ENTITY_NAME_*` / `LEGAL_ADDRESS_*`) и дублировали профиль.
"""

from modeltranslation.translator import TranslationOptions, translator

from .models import OperatorProfile


class OperatorProfileTranslationOptions(TranslationOptions):
    fields = ('legal_name', 'address')


translator.register(OperatorProfile, OperatorProfileTranslationOptions)
