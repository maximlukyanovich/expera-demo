from django.urls import re_path

from .views import (
    CategoryDetailAPIView,
    CategoryListAPIView,
    CityListAPIView,
    ExperienceDetailAPIView,
    ExperienceListAPIView,
    ReviewSubmitAPIView,
    TagListAPIView,
)

urlpatterns = [
    re_path(r"^categories/?$", CategoryListAPIView.as_view(), name="category-list"),
    re_path(
        r"^categories/(?P<slug>[-\w]+)/?$",
        CategoryDetailAPIView.as_view(),
        name="category-detail",
    ),
    re_path(r"^cities/?$", CityListAPIView.as_view(), name="city-list"),
    re_path(r"^tags/?$", TagListAPIView.as_view(), name="tag-list"),
    re_path(r"^reviews/submit/?$", ReviewSubmitAPIView.as_view(), name="review-submit"),
    re_path(r"^experiences/?$", ExperienceListAPIView.as_view(), name="experience-list"),
    re_path(
        r"^experiences/(?P<slug>[-\w]+)/?$",
        ExperienceDetailAPIView.as_view(),
        name="experience-detail",
    ),
]
