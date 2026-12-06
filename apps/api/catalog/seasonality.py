SEASON_TO_MONTHS = {
    "winter": {12, 1, 2},
    "spring": {3, 4, 5},
    "summer": {6, 7, 8},
    "autumn": {9, 10, 11},
}

SEASON_ORDER = ["winter", "spring", "summer", "autumn"]
ALL_MONTHS = list(range(1, 13))


def normalize_months(raw_months):
    if not raw_months:
        return ALL_MONTHS.copy()

    normalized = []
    for value in raw_months:
        try:
            month = int(value)
        except (TypeError, ValueError):
            continue

        if 1 <= month <= 12 and month not in normalized:
            normalized.append(month)

    if not normalized:
        return ALL_MONTHS.copy()

    return sorted(normalized)


def active_seasons_from_months(raw_months):
    months = set(normalize_months(raw_months))
    seasons = []

    for season in SEASON_ORDER:
        if months.intersection(SEASON_TO_MONTHS[season]):
            seasons.append(season)

    return seasons


def is_year_round_from_months(raw_months):
    return len(active_seasons_from_months(raw_months)) == len(SEASON_ORDER)
