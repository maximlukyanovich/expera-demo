from decimal import Decimal

import pytest
from django.test.utils import override_settings

from catalog.models import (
    City,
    Experience,
    ExperienceMedia,
    validate_image_size,
    validate_video_size,
)


@pytest.mark.django_db
@override_settings(STORAGES={"default": None})
def test_delete_experience_media_does_not_fail_with_invalid_storages_setting():
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    experience = Experience.objects.create(
        slug="signal-delete-test",
        title="Signal delete test",
        city=city,
        price_gel=Decimal("100.00"),
        is_active=True,
        is_approved=True,
    )

    media = ExperienceMedia.objects.create(
        experience=experience,
        media_type="photo",
        file="experiences/2026/02/missing-file.png",
        order=0,
    )

    media.delete()


class _DummyFile:
    def __init__(self, size):
        self.size = size


def test_validate_image_size_allows_none_size():
    validate_image_size(_DummyFile(size=None))


def test_validate_video_size_allows_none_size():
    validate_video_size(_DummyFile(size=None))
