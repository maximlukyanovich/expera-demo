from django.urls import re_path

from .views import (
    ContactSubmitAPIView,
    SuggestionListAPIView,
    SuggestionSubmitAPIView,
    SuggestionVoteAPIView,
)

urlpatterns = [
    re_path(r"^contact/submit/?$", ContactSubmitAPIView.as_view(), name="contact-submit"),
    re_path(r"^suggestions/?$", SuggestionListAPIView.as_view(), name="suggestion-list"),
    re_path(r"^suggestions/submit/?$", SuggestionSubmitAPIView.as_view(), name="suggestion-submit"),
    re_path(
        r"^suggestions/(?P<pk>[0-9a-fA-F-]{36})/vote/?$",
        SuggestionVoteAPIView.as_view(),
        name="suggestion-vote",
    ),
]
