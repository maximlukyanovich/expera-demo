# Suggestions (запросы пользователей)

Модуль отвечает за публичный сбор запросов пользователей о "недостающих" впечатлениях и интересе к уже существующим идеям.

## Основные сценарии

1) Список предложений с поиском/фильтрами.
2) Отметка интереса к предложению ("Интересно" / "Хочу это").
3) Отправка нового предложения (название + описание + города + категория).

## Модели

- `Suggestion`
  - title / description + переводы `*_ru|*_en|*_ka`
  - title_normalized (нормализованная строка заголовка для поиска/антидублей)
  - cities (M2M к `catalog.City`)
  - category (FK к `catalog.Category`, nullable)
  - status: new/review/planned/added/rejected
  - source: user_submitted/admin_seeded
  - is_public

- `SuggestionVote`
  - suggestion (FK)
  - anon_id (UUID строкой)
  - ip_hash / ua_hash (sha256)
  - created_at

## API

- `GET /api/suggestions/`
  - query: `q`, `city` (multi), `category` (multi), `sort=trending|new`
  - возвращает `interest_level` без чисел (NEW/MEDIUM/HIGH)

- `POST /api/suggestions/{id}/vote/`
  - создаёт/читает anon_id из cookie
  - проверяет лимиты (anon_id 24h + IP 1h/24h)
  - возвращает `interest_level`

- `POST /api/suggestions/submit/`
  - валидирует длины
  - при включённой CAPTCHA проверяет токен
  - ищет дубликаты по `title_normalized`
  - создаёт `Suggestion` с `is_public=false`
  - по умолчанию заполняет все переводы (`ru/en/ka`) значениями из пользовательского ввода

## Антифрод и лимиты

- 1 голос от одного `anon_id` на предложение за 24 часа.
- IP rate limit: 5/час и 20/сутки (настраивается).
- IP/UA хешируются как sha256(value + salt).
- Проверки выполняются на сервере внутри транзакции.

## Интерес (interest_level)

Уровень интереса рассчитывается по числу голосов за последние N дней.
Пороги настраиваются в settings:
- `SUGGESTIONS_INTEREST_WINDOW_DAYS`
- `SUGGESTIONS_INTEREST_MEDIUM_THRESHOLD`
- `SUGGESTIONS_INTEREST_HIGH_THRESHOLD`

## CAPTCHA

Провайдер: Cloudflare Turnstile.

Хелпер `enforce_captcha()` (в `services/captcha.py`) используется не только в этом модуле, но и в `certificates`, `payments`, `contact_submit` — это общая защита публичных POST-эндпоинтов.

Полная документация (переменные окружения, тестовые always-pass/always-fail ключи, инструкция по production-ключам): [docs/architecture/CAPTCHA.md](../../../docs/architecture/CAPTCHA.md).

## Перспектива Redis

Текущий rate limiter использует БД. При росте нагрузки заменяем на Redis:
- atomic counters с TTL
- sliding window rate limiting
- кэширование interest_level
- антифрод-флаги

Контракт сервиса остаётся прежним, бизнес-логика в views не меняется.

## Настройки

Ключевые настройки см. в `apps/api/gifts_api/settings.py`:
- `SUGGESTIONS_*`
- `CAPTCHA_*`
