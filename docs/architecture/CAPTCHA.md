# CAPTCHA — Cloudflare Turnstile

Документ описывает интеграцию антибот-защиты публичных POST-эндпоинтов и форм проекта.

## Что используется

**Провайдер**: [Cloudflare Turnstile](https://developers.cloudflare.com/turnstile/) — бесплатная альтернатива reCAPTCHA. Без лимитов на количество запросов, без обязательных пазлов с картинками.

**Виджет на фронте**: обёртка `apps/web/src/components/ui/turnstile-widget.tsx` поверх npm-пакета `@marsidev/react-turnstile`.

**Верификация на бэке**: `apps/api/suggestions/services/captcha.py` — функция `verify_captcha_token()` ходит на siteverify Cloudflare; хелпер `enforce_captcha()` возвращает готовый DRF-Response для view-обработчиков.

## Защищённые эндпоинты

| Эндпоинт | View | Форма на фронте |
|---|---|---|
| `POST /api/contact/submit/` | `ContactSubmitAPIView` | `apps/web/src/components/contacts/contact-form.tsx` |
| `POST /api/certificates/purchase/` | `CertificatePurchaseAPIView` | `apps/web/src/components/checkout/checkout-content.tsx` (stub mode) |
| `POST /api/payments/start/` | `PaymentStartAPIView` | `apps/web/src/components/checkout/checkout-content.tsx` (provider mode) |
| `POST /api/suggestions/submit/` | `SuggestionSubmitAPIView` | `apps/web/src/components/suggestions/suggestions-content.tsx` |

## Принцип работы

```
1. Юзер открывает страницу формы
   └─ виджет Turnstile грузится из challenges.cloudflare.com и анализирует поведение

2. Виджет выдаёт фронту одноразовый token (TTL ~5 минут)

3. Юзер сабмитит форму → фронт шлёт token вместе с данными в captcha_token

4. Бэк делает server-to-server запрос на
   https://challenges.cloudflare.com/turnstile/v0/siteverify
   с (token, secret_key, remoteip)
   └─ Cloudflare возвращает {success: true/false, ...}

5. Если success=false → 400 Bad Request, форма не сохраняется
   Если success=true → обрабатываем форму как обычно
```

Token одноразовый — после siteverify становится недействительным. На фронте после **любого** failed-сабмита виджет ресетится через `turnstileRef.current?.reset()`.


### API (корневой `.env` рядом с `docker-compose.yml`)

| Переменная | Назначение | Пример |
|---|---|---|
| `CAPTCHA_ENABLED` | `1` — включить проверку, `0` — выключить (бэк не требует и не валидирует токен) | `0` |
| `CAPTCHA_VERIFY_URL` | URL Cloudflare siteverify | `https://challenges.cloudflare.com/turnstile/v0/siteverify` |
| `CAPTCHA_SECRET_KEY` | Приватный ключ из Cloudflare Dashboard. Не коммитить. | `0x4AB...` |
| `CAPTCHA_TIMEOUT_SECONDS` | Таймаут запроса к siteverify | `5` |

Поведение при `CAPTCHA_ENABLED=1` без `CAPTCHA_SECRET_KEY` — fail-fast: бэк возвращает 500 `captcha_not_configured`.

### Web (`apps/web/.env.local` локально, Vercel Env Vars в облаке)

| Переменная | Назначение |
|---|---|
| `NEXT_PUBLIC_TURNSTILE_SITE_KEY` | Публичный site key из Cloudflare Dashboard. Если пусто — виджет не рендерится (dev fallback). |

## Тестовые ключи Cloudflare (dummy)

Cloudflare предоставляет [статические тестовые ключи](https://developers.cloudflare.com/turnstile/troubleshooting/testing/), которые **не делают реальных запросов** и всегда возвращают предсказуемый результат. Удобно для CI, локалки и staging — чтобы не зависеть от настоящего сервиса.

### Always-pass (виджет всегда успешен)

```bash
# .env (корень репо):
CAPTCHA_ENABLED=1
CAPTCHA_SECRET_KEY=1x0000000000000000000000000000000AA

# apps/web/.env.local:
NEXT_PUBLIC_TURNSTILE_SITE_KEY=1x00000000000000000000AA
```

Виджет рендерится, мгновенно отдаёт фейковый токен; siteverify всегда возвращает `success: true`. Используется в `env/web.staging.env` и `env/api.staging.env`.

### Always-fail (виджет всегда отказывает)

```bash
# .env:
CAPTCHA_ENABLED=1
CAPTCHA_SECRET_KEY=2x0000000000000000000000000000000AA

# apps/web/.env.local:
NEXT_PUBLIC_TURNSTILE_SITE_KEY=2x00000000000000000000AB
```

Виджет рендерится, отдаёт токен, но siteverify всегда возвращает `success: false`. Используется для проверки UX при ошибке капчи.

### Forces interactive challenge (виджет требует клика)

```bash
# apps/web/.env.local:
NEXT_PUBLIC_TURNSTILE_SITE_KEY=3x00000000000000000000FF
```

Принудительно показывает managed-challenge с чекбоксом — удобно проверить визуальный сценарий. Secret key — любой из above (по результату прохождения).

### Полная таблица тестовых ключей

| Site key | Secret key | Поведение |
|---|---|---|
| `1x00000000000000000000AA` | `1x0000000000000000000000000000000AA` | Always passes |
| `2x00000000000000000000AB` | `2x0000000000000000000000000000000AA` | Always fails |
| `3x00000000000000000000FF` | `3x0000000000000000000000000000000AA` | Forces interactive challenge |

Подробности и обновления: [developers.cloudflare.com/turnstile/troubleshooting/testing/](https://developers.cloudflare.com/turnstile/troubleshooting/testing/).

## Поведение по окружениям

| Окружение | `CAPTCHA_ENABLED` | Site key | Что видит пользователь |
|---|---|---|---|
| **Local dev (дефолт)** | `0` | пусто | Виджет не рендерится. Сабмит работает как раньше. |
| **Local dev (сценарий always-pass)** | `1` | `1x00...AA` | Виджет рендерится, сабмит проходит. |
| **Local dev (сценарий always-fail)** | `1` | `2x00...AB` | Виджет рендерится, сабмит возвращает 400 `captcha_invalid`. |
| **Staging** | `1` | `1x00...AA` (test) | Виджет рендерится, сабмит проходит (staging уже сконфигурирован). |
| **Production** | `1` | реальный из Cloudflare | Реальный challenge: чекбокс или невидимая проверка. |

## Получение реальных production-ключей

1. [Cloudflare Dashboard](https://dash.cloudflare.com/) → раздел **Turnstile** → **Add site**
2. Заполнить:
   - **Site name**: `Expera Production`
   - **Hostnames**: `expera.ge` (плюс `www.expera.ge` если используется)
   - **Widget mode**: **Managed (recommended)**
3. Получить **Site Key** (`0x4AA...`) и **Secret Key** (`0x4AB...`).
4. Site Key → Vercel → Project Settings → Environment Variables → Production: `NEXT_PUBLIC_TURNSTILE_SITE_KEY`. Затем redeploy production.
5. Secret Key → на VPS в `.env` рядом с `docker-compose.server.yml`: `CAPTCHA_SECRET_KEY=...` + `CAPTCHA_ENABLED=1`. Затем `docker compose -f docker-compose.server.yml restart api`.

## Коды ошибок (response.error.code)

| Код | HTTP | Когда |
|---|---|---|
| `captcha_required` | 400 | На бэке `CAPTCHA_ENABLED=1`, но фронт не прислал `captcha_token` |
| `captcha_invalid` | 400 | siteverify вернул `success: false` (просрочен/неправильный/повторный токен) |
| `captcha_unavailable` | 503 | Бэк не достучался до Cloudflare за `CAPTCHA_TIMEOUT_SECONDS` |
| `captcha_not_configured` | 500 | `CAPTCHA_ENABLED=1`, но `CAPTCHA_SECRET_KEY` пустой |

## Связанные файлы

- Хелпер на бэке: [apps/api/suggestions/services/captcha.py](../../apps/api/suggestions/services/captcha.py)
- Виджет на фронте: [apps/web/src/components/ui/turnstile-widget.tsx](../../apps/web/src/components/ui/turnstile-widget.tsx)
- Шаблоны env: [env/api.example.env](../../env/api.example.env), [env/web.example.env](../../env/web.example.env)
- Документация Cloudflare: [developers.cloudflare.com/turnstile/](https://developers.cloudflare.com/turnstile/)
