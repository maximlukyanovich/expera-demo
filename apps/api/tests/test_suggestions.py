import uuid

import pytest

from catalog.models import Category, City, Experience
from suggestions.models import Suggestion, SuggestionSource, SuggestionStatus, SuggestionVote


@pytest.mark.django_db
def test_suggestion_vote_once_per_24h(client, settings):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    category = Category.objects.create(slug="spa", title="SPA", is_active=True)

    suggestion = Suggestion.objects.create(
        title="Floating spa",
        description="Relaxing floating spa in the center.",
        category=category,
        city=city,
        status=SuggestionStatus.NEW,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
    )

    anon_id = str(uuid.uuid4())
    client.cookies[settings.SUGGESTIONS_ANON_COOKIE_NAME] = anon_id

    response = client.post(f"/api/suggestions/{suggestion.id}/vote/")
    assert response.status_code == 200

    response_repeat = client.post(f"/api/suggestions/{suggestion.id}/vote/")
    assert response_repeat.status_code == 429


@pytest.mark.django_db
def test_suggestion_ip_rate_limit(client, settings):
    settings.SUGGESTIONS_IP_RATE_LIMIT_HOURLY = 1
    settings.SUGGESTIONS_IP_RATE_LIMIT_DAILY = 10

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    category = Category.objects.create(slug="spa", title="SPA", is_active=True)

    suggestion_a = Suggestion.objects.create(
        title="Sky yoga",
        description="Open air yoga with view.",
        category=category,
        city=city,
        status=SuggestionStatus.NEW,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
    )

    suggestion_b = Suggestion.objects.create(
        title="Night kayaking",
        description="Kayaking at night with lights.",
        category=category,
        city=city,
        status=SuggestionStatus.NEW,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
    )

    client.cookies[settings.SUGGESTIONS_ANON_COOKIE_NAME] = str(uuid.uuid4())
    response_first = client.post(f"/api/suggestions/{suggestion_a.id}/vote/")
    assert response_first.status_code == 200

    client.cookies[settings.SUGGESTIONS_ANON_COOKIE_NAME] = str(uuid.uuid4())
    response_second = client.post(f"/api/suggestions/{suggestion_b.id}/vote/")
    assert response_second.status_code == 429


@pytest.mark.django_db
def test_suggestion_submit_duplicate_returns_existing_id(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    category = Category.objects.create(slug="spa", title="SPA", is_active=True)

    suggestion = Suggestion.objects.create(
        title="Sky dinner",
        description="Dinner with a city view.",
        category=category,
        city=city,
        status=SuggestionStatus.NEW,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=False,
    )

    payload = {
        "title": "Sky dinner",
        "description": "Dinner with a city view.",
        "city_id": str(city.id),
        "category_id": str(category.id),
    }

    response = client.post(
        "/api/suggestions/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 200
    assert response.json()["existing_id"] == str(suggestion.id)


@pytest.mark.django_db
def test_interest_level_has_no_numbers(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    category = Category.objects.create(slug="spa", title="SPA", is_active=True)

    suggestion = Suggestion.objects.create(
        title="Sakura garden",
        description="Cherry blossom festival in the city.",
        category=category,
        city=city,
        status=SuggestionStatus.NEW,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
    )

    SuggestionVote.objects.create(
        suggestion=suggestion,
        anon_id=str(uuid.uuid4()),
        ip_hash="hash",
        ua_hash="hash",
    )

    response = client.get("/api/suggestions/")
    assert response.status_code == 200
    data = response.json()
    items = data["results"] if isinstance(data, dict) and "results" in data else data
    interest_level = items[0]["interest_level"]
    assert any(char.isdigit() for char in interest_level) is False


@pytest.mark.django_db
def test_submit_requires_captcha_when_enabled(client, settings):
    settings.CAPTCHA_ENABLED = True

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    payload = {
        "title": "New idea",
        "description": "Long enough description.",
        "city_id": str(city.id),
    }

    response = client.post(
        "/api/suggestions/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 400
    assert response.json()["error"]["code"] == "captcha_required"


@pytest.mark.django_db
def test_submit_calls_captcha_verification(client, settings, monkeypatch):
    settings.CAPTCHA_ENABLED = True

    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    payload = {
        "title": "New idea",
        "description": "Long enough description.",
        "city_id": str(city.id),
        "captcha_token": "token",
    }

    called = {"value": False}

    def fake_verify(token, remote_ip=None):
        called["value"] = True

    monkeypatch.setattr("suggestions.services.captcha.verify_captcha_token", fake_verify)

    response = client.post(
        "/api/suggestions/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201
    assert called["value"] is True


@pytest.mark.django_db
def test_submit_populates_translation_fields(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    payload = {
        "title": "Wine tasting tour",
        "description": "Guided route across local wineries.",
        "city_id": str(city.id),
    }

    response = client.post(
        "/api/suggestions/submit/",
        data=payload,
        content_type="application/json",
    )

    assert response.status_code == 201
    created_id = response.json()["id"]
    suggestion = Suggestion.objects.get(id=created_id)

    assert suggestion.title_ru == payload["title"]
    assert suggestion.title_en == payload["title"]
    assert suggestion.title_ka == payload["title"]
    assert suggestion.description_ru == payload["description"]
    assert suggestion.description_en == payload["description"]
    assert suggestion.description_ka == payload["description"]


@pytest.mark.django_db
def test_added_suggestion_uses_primary_category_in_experience_card(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})
    category = Category.objects.create(slug="activities", title="Activities", is_active=True)

    experience = Experience.objects.create(
        slug="parachute-400-tandem-test",
        title="Parachute 400 tandem",
        city=city,
        primary_category=category,
        price_gel="400.00",
        is_active=True,
        is_approved=True,
    )

    suggestion = Suggestion.objects.create(
        title="Parachute tandem",
        description="Tandem jump over the city.",
        city=city,
        status=SuggestionStatus.ADDED,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
        experience=experience,
    )

    response = client.get("/api/suggestions/?status=added")
    assert response.status_code == 200

    payload = response.json()
    items = payload["results"] if isinstance(payload, dict) and "results" in payload else payload
    matched = next(item for item in items if item["id"] == str(suggestion.id))

    experience_card = matched["experience_card"]
    category_slugs = [item["slug"] for item in experience_card["categories"]]

    assert "activities" in category_slugs


@pytest.mark.django_db
def test_suggestions_default_list_excludes_added_but_status_filter_includes(client):
    city, _ = City.objects.get_or_create(slug="tbilisi", defaults={"title": "Tbilisi"})

    visible = Suggestion.objects.create(
        title="Hot air balloon",
        description="Sunrise flight over the valley.",
        city=city,
        status=SuggestionStatus.NEW,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
    )

    hidden_by_default = Suggestion.objects.create(
        title="Wine helicopter tour",
        description="Helicopter + tasting package.",
        city=city,
        status=SuggestionStatus.ADDED,
        source=SuggestionSource.ADMIN_SEEDED,
        is_public=True,
    )

    default_response = client.get("/api/suggestions/")
    assert default_response.status_code == 200
    default_items = default_response.json()["results"]
    default_ids = {item["id"] for item in default_items}

    assert str(visible.id) in default_ids
    assert str(hidden_by_default.id) not in default_ids

    added_response = client.get("/api/suggestions/?status=added")
    assert added_response.status_code == 200
    added_items = added_response.json()["results"]
    added_ids = {item["id"] for item in added_items}

    assert str(hidden_by_default.id) in added_ids
