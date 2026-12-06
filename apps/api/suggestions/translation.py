from modeltranslation.translator import TranslationOptions, translator

from suggestions.models import Suggestion


class SuggestionTranslationOptions(TranslationOptions):
    fields = (
        "title",
        "description",
    )


translator.register(Suggestion, SuggestionTranslationOptions)
