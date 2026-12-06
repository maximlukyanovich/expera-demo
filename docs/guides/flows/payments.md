# Payments — онлайн-оплата сертификатов (GEL)

## Провайдеры

| Провайдер | Статус | Приоритет |
|-----------|--------|-----------|
| **BOG** (Bank of Georgia) | ⏳ в разработке | MVP — интегрируем первым |
| **TBC** | ✅ код готов, без prod-кредов | Второй провайдер / фейловер |
| Stripe | не планируется в MVP | — |

### Статус интеграции и источник контрактов

Код провайдеров (`payments/providers/tbc.py`, `bog.py`) написан по **официальной документации банков** (ссылки в разделах BOG/TBC ниже) + публичным sandbox-кредам BOG — это не reverse-engineering. Реализовано по контрактам провайдеров: OAuth-токен, создание платежа (redirect-checkout), webhook/callback (проверка подписи/IP), `fetch_details` (receipt/статус) для сверки суммы.

**Важно про статус:** интеграция **закодирована по докам, но ещё не провалидирована end-to-end против реального прод** (в dev `PAYMENTS_MODE=stub`). BOG — есть публичный sandbox для теста; TBC — код готов, но для prod-кредов нужен мерчант-аккаунт TBC. См. «Следующие шаги».

Работы Фаз 0.1/0.2 **не создавали** интеграцию провайдеров — они добавили анти-фрод на `/payments/start/` (0.1) и гигиену webhook (0.2: сверка суммы BOG через существующий `fetch_details`, fail-closed политика, удаление PII), а также исправили два латентных бага в обработчике webhook, всплывших при первом покрытии webhook тестами: чтение `request.body` после парсинга стрима и `select_for_update` на nullable-стороне outer join.

---


### Внутренние эндпоинты

- `POST /api/payments/start/` — создать `Order/Payment`:
  - `PAYMENTS_MODE=stub` → сразу создаёт сертификат, возвращает `200`
  - `PAYMENTS_MODE=provider` → создаёт платёж у провайдера, возвращает `201` с `redirect_url`
- `GET /api/payments/orders/{order_id}/` — статус заказа (для polling на return-странице)
- `POST /api/payments/webhook/bog/` — callback от BOG
- `POST /api/payments/webhook/tbc/` — callback от TBC

### Основной флоу (redirect + webhook)

1. **Checkout** — фронт отправляет данные заказа → бэкенд создаёт `Order`
2. **Redirect** — бэкенд создаёт `Payment` и запрашивает у провайдера `redirect_url` → фронт делает `window.location.assign`
3. **Return URL** — пользователь возвращается на `/[locale]/checkout/return?order=<id>&experience=<slug>`, фронт polling-ует статус заказа
4. **Webhook** — банк отправляет callback → бэкенд верифицирует, идемпотентно обновляет статус, при `PAID` создаёт сертификат
5. **Post-success** — Celery отправляет email по `valid_from`

Важно: return URL — только UX. Источник истины — **webhook**.

### Ключевые сущности

**Order** — намерение купить (до оплаты):
- `id`, `status` (`created|pending|paid|cancelled|expired`)
- `amount_gel`, `currency` (`GEL`), `locale`
- `experience` FK, `experience_option` FK
- `buyer_email`, `recipient_email`, `recipient_name`, `sender_message`, `valid_from`
- `certificate` FK (nullable, выставляется после `PAID`)

**Payment** — попытка оплаты (один Order может иметь несколько):
- `id`, `order` FK, `provider` (`bog|tbc`)
- `provider_transaction_id` (nullable до получения ответа)
- `amount_gel`, `currency`, `status` (`created|pending|success|failed|cancelled|refunded`)
- `idempotency_key`

**PaymentLog** — лог запросов/ответов к провайдеру:
- `payment` FK, `provider`, `direction` (`outbound|inbound`), `event`
- `payload` (redacted — без секретов и PII)
- `signature_valid` (bool, для inbound)

### ENV: общие переменные

```env
# Режим работы
PAYMENTS_MODE=stub          # stub | provider  (stub запрещён в production)
PAYMENTS_PROVIDER=bog       # bog | tbc
PAYMENTS_ENV=sandbox        # sandbox | prod

# Публичные URL (обязательны при PAYMENTS_MODE=provider)
PAYMENTS_PUBLIC_WEB_BASE_URL=   # https://expera.ge
PAYMENTS_PUBLIC_API_BASE_URL=   # https://api.expera.ge
```

`PAYMENTS_PUBLIC_WEB_BASE_URL` → return URL: `/{locale}/checkout/return?order={uuid}&experience={slug}`
`PAYMENTS_PUBLIC_API_BASE_URL` → callback URL: `/api/payments/webhook/{provider}/`

---


### Документация
- API Reference: https://api.bog.ge/docs/en/
- iPay (sandbox): https://api.bog.ge/docs/en/ipay/introduction

### Sandbox credentials (публичные тестовые — не нужна регистрация мерчанта)

```env
PAYMENTS_BOG_CLIENT_ID=1006
PAYMENTS_BOG_CLIENT_SECRET=581ba5eeadd657c8ccddc74c839bd3ad
```

### ENV: все переменные BOG

```env
# Sandbox: https://dev.ipay.ge/opay/api/v1
# Production: https://api.bog.ge/payments/v1  (или https://ipay.ge/opay/api/v1)
PAYMENTS_BOG_API_BASE_URL=https://dev.ipay.ge/opay/api/v1

PAYMENTS_BOG_CLIENT_ID=
PAYMENTS_BOG_CLIENT_SECRET=

# HMAC-SHA256 секрет для верификации подписи webhook (рекомендуется)
PAYMENTS_BOG_WEBHOOK_SECRET=
```

### Аутентификация

OAuth2 client_credentials → JWT Bearer-токен (кешировать до истечения):

```
POST /opay/api/v1/oauth2/token
Authorization: Basic base64(<client_id>:<client_secret>)
Content-Type: application/x-www-form-urlencoded

grant_type=client_credentials
```

### Создание платежа

```
POST /opay/api/v1/ecommerce/orders
Authorization: Bearer <token>
Content-Type: application/json
Idempotency-Key: <UUID>

{
  "callback_url": "https://<api>/api/payments/webhook/bog/",
  "external_order_id": "<order UUID>",
  "purchase_units": {
    "total_amount": 100,
    "currency": "GEL",
    "basket": [{
      "product_id": "certificate",
      "quantity": 1,
      "unit_price": 100,
      "product_name": "Сертификат Expera"
    }]
  },
  "redirect_urls": {
    "success_url": "https://<web>/{locale}/checkout/return?order=<id>&experience=<slug>",
    "failure_url": "https://<web>/{locale}/checkout/return?order=<id>&experience=<slug>"
  }
}
```

Ответ:
```json
{
  "id": "<bog_order_id>",
  "_links": {
    "redirect": { "href": "https://payment.bog.ge/?order_id=<bog_order_id>" }
  }
}
```

### Webhook / callback

- Метод: `POST`, Content-Type: `application/x-www-form-urlencoded`
- Поля: `status`, `order_id` (BOG internal), `shop_order_id` (наш `external_order_id`), `payment_hash`
- Подпись: заголовок `Hash` — HMAC-SHA256 от тела запроса с `PAYMENTS_BOG_WEBHOOK_SECRET`
- Retry: каждые 15 сек, до 5 попыток; нужно вернуть HTTP 200

### Статусы BOG

| BOG `status` | Внутренний статус | Описание |
|---|---|---|
| `in_progress` | `PENDING` | Ожидает оплаты (авто-отмена через 1 час) |
| `success` | `PAID` | Оплата прошла |
| `error` | `FAILED` | Отклонено или отменено |

### Как запустить BOG sandbox локально

1. Применить миграции:
   ```
   python manage.py migrate
   ```

2. Поднять туннель (webhook должен быть доступен из интернета):
   ```
   cloudflared tunnel --url http://localhost:8000   # API
   cloudflared tunnel --url http://localhost:3000   # Web
   ```

3. Задать env в `apps/api/.env`:
   ```env
   PAYMENTS_MODE=provider
   PAYMENTS_PROVIDER=bog
   PAYMENTS_ENV=sandbox
   PAYMENTS_BOG_API_BASE_URL=https://dev.ipay.ge/opay/api/v1
   PAYMENTS_BOG_CLIENT_ID=1006
   PAYMENTS_BOG_CLIENT_SECRET=581ba5eeadd657c8ccddc74c839bd3ad
   PAYMENTS_PUBLIC_WEB_BASE_URL=https://<tunnel-web>
   PAYMENTS_PUBLIC_API_BASE_URL=https://<tunnel-api>
   ```

4. Запустить и тестировать оплату на любую сумму.

---


### Документация
- https://developers.tbcbank.ge/docs/checkout-api-overview

### Статус интеграции
Код провайдера реализован (`payments/providers/tbc.py`). Для подключения нужен мерчант-аккаунт в TBC (требует юрлицо → бизнес-счёт TBC → доступ к ecom.tbcpayments.ge).

### ENV: все переменные TBC

```env
# Sandbox: https://test-api.tbcbank.ge  (лимит 100 GEL, рекомендуем 1 GEL для теста)
# Production: https://api.tbcbank.ge
PAYMENTS_TBC_API_BASE_URL=https://api.tbcbank.ge

# Из myapps.tbcbank.ge (developer portal)
PAYMENTS_TBC_API_KEY=

# Из ecom.tbcpayments.ge → Website Management → Details
PAYMENTS_TBC_CLIENT_ID=
PAYMENTS_TBC_CLIENT_SECRET=

# IP allowlist для callback (опционально, рекомендуется)
PAYMENTS_TBC_CALLBACK_IP_ALLOWLIST=193.104.20.44,193.104.20.45,185.52.80.44,185.52.80.45
```

### Аутентификация

```
POST /v1/tpay/access-token
apikey: <PAYMENTS_TBC_API_KEY>
Content-Type: application/x-www-form-urlencoded

client_id=<CLIENT_ID>&client_secret=<CLIENT_SECRET>
```
Токен валиден 24 часа, кешировать.

### Создание платежа

```
POST /v1/tpay/payments
apikey: <API_KEY>
Authorization: Bearer <token>
Content-Type: application/json

{
  "amount": { "currency": "GEL", "total": 100.0 },
  "returnurl": "https://<web>/{locale}/checkout/return?order=<id>&experience=<slug>",
  "callbackUrl": "https://<api>/api/payments/webhook/tbc/",
  "merchantPaymentId": "<payment UUID>",
  "language": "EN"
}
```

### Webhook / callback

- Метод: `POST`, Content-Type: `application/json`
- Тело: `{ "PaymentId": "<tbc_pay_id>" }`
- Безопасность: IP allowlist (`PAYMENTS_TBC_CALLBACK_IP_ALLOWLIST`)
- После получения — бэкенд сам делает `GET /v1/tpay/payments/{payId}` для проверки статуса

### Статусы TBC

| TBC `status` | Внутренний статус |
|---|---|
| `Succeeded` | `PAID` |
| `Failed` | `FAILED` |
| `Expired` | `FAILED` |
| `WaitingConfirm` | `PENDING` |

### Как получить sandbox-креды TBC

1. Зарегистрировать developer-аккаунт: https://myapps.tbcbank.ge/accounts/create → получить `API_KEY`
2. Зарегистрировать мерчанта: https://tbcpayments.ge → войти в https://ecom.tbcpayments.ge (логин через интернет-банк директора компании TBC) → Website Management → Details → получить `CLIENT_ID` и `CLIENT_SECRET`

---

## Анти-фрод, лимиты и кэш (AML) — эндпоинт старта оплаты

`POST /api/payments/start/` — публичный эндпоинт (карту покупатель вводит на странице банка, PAN на бэкенд не попадает). Чтобы он не стал вектором card-testing / абьюза / отмывания и чтобы у мерчанта были видимые AML-контроли для PSP, на нём включены (Фаза 0.1, ../../business/EXECUTION_PLAN.md):

- **Границы суммы** — заказ вне `[PAYMENTS_MIN_AMOUNT_GEL, PAYMENTS_MAX_AMOUNT_GEL]` → `400 amount_out_of_bounds`. Сумма считается на сервере из каталога; границы страхуют от мисконфига цен и ограничивают разовую экспозицию.
- **Per-IP burst-троттл** (DRF `PaymentStartRateThrottle`, scope `payment_start`).
- **Velocity/суточные лимиты** по email и по IP (БД, скользящее окно час/сутки). Считаются только заказы с реальным намерением (`PENDING/PAID`), не брошенные `CREATED`. Ключ по IP — солёный `Order.ip_hash` (SHA-256, без сырого PII). Ответ `429` с кодами `email/ip_rate_limit_hourly|daily`.
- **CAPTCHA** (Cloudflare Turnstile) — гард `enforce_captcha`; на проде включена.

Реализация: `payments/throttles.py`, `payments/services/rate_limiter.py`, поле `Order.ip_hash` + индексы `(buyer_email, created_at)` / `(ip_hash, created_at)` (миграция `0002`). Продуктовый контекст — ../../business/COMPLIANCE_AML.md §3.

### ENV — анти-фрод

```env
PAYMENTS_START_RATE=10/min            # per-IP burst-троттл на /payments/start/
PAYMENTS_MIN_AMOUNT_GEL=1             # нижняя граница суммы заказа (GEL)
PAYMENTS_MAX_AMOUNT_GEL=5000          # верхняя граница — проверить, что не ниже самой дорогой опции услуги!
PAYMENTS_EMAIL_RATE_LIMIT_HOURLY=5    # лимит заказов на email за час
PAYMENTS_EMAIL_RATE_LIMIT_DAILY=15    #                       за сутки
PAYMENTS_IP_RATE_LIMIT_HOURLY=8       # лимит заказов на IP за час
PAYMENTS_IP_RATE_LIMIT_DAILY=25       #                     за сутки
PAYMENTS_HASH_SALT=                   # соль для ip_hash; пусто → SECRET_KEY (в prod задать отдельный секрет)
```

Ограничение: `get_client_ip` доверяет первому хопу `X-Forwarded-For`; за Cloudflare для надёжности IP-контролей нужен `CF-Connecting-IP` (см. [../../TECHDEBT.md](../../TECHDEBT.md)). Email-velocity и CAPTCHA от доверия IP не зависят.

## Кэш (Redis)

DRF-троттлы и кэш OAuth-токенов провайдеров (TBC/BOG) используют Django cache. При `gunicorn --workers 3` без общего кэша счётчики живут пер-воркер (лимит фактически множится на число воркеров). Поэтому кэш выносим в Redis:

```env
REDIS_CACHE_URL=redis://redis:6379/1   # db 1 — отдельно от Celery (db 0). Пусто → LocMemCache (dev, пер-воркер)
```

В `docker-compose.yml` задан по умолчанию для api/celery; в prod указать в `.env`.

---

## Sandbox (dev/e2e): fake-bank флоу

Чтобы пройти **полный provider-флоу покупки** (checkout → оплата → return → сертификат) без реального банка, есть песочный провайдер `PAYMENTS_PROVIDER=sandbox` — **только не-prod** (в production запрещён fail-fast'ом).

**Как работает:** фронт идёт обычным provider-путём (`POST /payments/start`), но `redirect_url` ведёт на dev-страницу `/{locale}/checkout/sandbox` с кнопками Успех / Отказ / Отмена. Кнопка вызывает `POST /api/payments/sandbox/resolve` — это симуляция webhook: `success` создаёт сертификат и переводит заказ в `PAID` через общий хелпер `_finalize_paid_order` (он же используется в реальных webhook'ах TBC/BOG), `failure`/`cancel` → `FAILED`/`CANCELLED`. Затем редирект на return-страницу, которая поллит статус. Resolve-endpoint доступен **только** при `PAYMENTS_PROVIDER=sandbox` (иначе `404`).

### Запуск локально

```env
PAYMENTS_MODE=provider
PAYMENTS_PROVIDER=sandbox
PAYMENTS_PUBLIC_WEB_BASE_URL=http://localhost:3000
PAYMENTS_PUBLIC_API_BASE_URL=http://localhost:8000
```

```bash
docker compose up -d       # api в sandbox-режиме (env выше)
pnpm api:seed:catalog      # каталог для чекаута
pnpm web:dev               # фронт на :3000
```

Открыть услугу в каталоге → «Купить в подарок» → чекаут → «Оплатить» → выбрать исход на sandbox-странице.

**e2e:** `pnpm web:e2e` (Playwright, `apps/web/e2e/purchase.spec.ts`) — happy/failure/cancel против реального backend в sandbox-режиме. Подробности запуска — [../../frontend/TESTING.md](../../frontend/TESTING.md).

---

## Возвраты (Refund)

Программный возврат средств (Phase 0.3). Инициирует **оператор** из Django admin; покупатель подаёт заявку формой `/contacts?type=refund`. Бизнес-контекст и место в потоке денег — ../../business/FLOW_OF_FUNDS.md §6.

**Модель.** `Refund` ([payments/models.py](../../../apps/api/payments/models.py)): FK на `Payment`, `amount_gel`, `status` (`requested/processing/completed/failed/rejected`), `provider_refund_id`, `created_by`, `receipt`/`reference`/`notes` (ручной fallback), таймстемпы. Аудит — `PaymentLog` (events `refund_completed`/`refund_failed`/`refund_manual`). Статусы `Order`/`Payment` получили значение `REFUNDED`; у `Certificate` — поле `refunded_at` (аннулирование).

**Провайдерный вызов.** Метод `refund(provider_transaction_id, amount=None)` у каждого провайдера (отдельно от `cancel`). `build_provider(payment.provider)` ([payments/providers/__init__.py](../../../apps/api/payments/providers/__init__.py)) выбирает провайдер по сохранённому `Payment.provider` (`sandbox` → stub, без сети).

**Сервис** ([payments/services/refunds.py](../../../apps/api/payments/services/refunds.py)):
- `refund_payment(payment, *, reason, actor)` — гарды → `provider.refund()` → при успехе `Order/Payment → REFUNDED`, `Certificate.refunded_at`, `Refund.COMPLETED`; при ошибке банк-API — `Refund.FAILED` (статусы не тронуты). Идемпотентно, под блокировкой заказа.
- `complete_refund_manually(refund, *, receipt, reference, actor)` — ручной fallback: те же side-effects **без** вызова API (деньги возвращены оператором в кабинете банка).
- **Гарды**: заказ `PAID`; сертификат **не активирован** (любая активация = использован); только **полный** возврат (частичный не предусмотрен, Refund Policy §5).

**Эффект на сертификат.** `Certificate.refunded_at` блокирует активацию (гард `certificate_refunded` в `CertificateActivateAPIView` и select-experience), а `CertificateSerializer.get_status` → `refunded`; на странице сертификата — статус «Возврат оформлен», активация скрыта.

**Admin-флоу.** `PaymentAdmin` → action «Оформить возврат (программно)». При `FAILED` — в разделе «Возвраты» задать `receipt`/`reference` и применить action «Завершить возврат вручную (квитанция)».

**Sandbox vs реальные провайдеры.** Детерминированно проверяется в sandbox (`Payment.provider=sandbox`). Реальные endpoints — TBC `POST /v1/tpay/payments/{id}/refund`, BOG `POST /payment/refund/{id}` — написаны по офиц. докам, но **не провалидированы** боевыми креды (см. «Статус интеграции и источник контрактов» выше и [../../TECHDEBT.md](../../TECHDEBT.md)). Ручной fallback закрывает разрыв до валидации.

---

## Безопасность (оба провайдера)

- Return URL — только UX, не является источником истины
- Webhook должен быть идемпотентным (повторная доставка не создаёт дубль сертификата)
- Все секреты хранятся только в env, не логируются
- `PAYMENTS_MODE=stub` запрещён в production (fail-fast при старте)
- HTTPS обязателен для всех публичных URL

### Аутентификация webhook

Webhook публичен, поэтому каждый провайдер верифицируется отдельно:

- **TBC** — колбэк содержит только `PaymentId`, поэтому источник истины — server-to-server `fetch_details`. Дополнительно колбэк принимается только с задокументированных IP банка через **IP-allowlist** `PAYMENTS_TBC_CALLBACK_IP_ALLOWLIST` (дефолт — 4 IP TBC): это отсекает подделку уведомления об оплате с чужого адреса. Сверяются валюта (`GEL`) и сумма (`== order.amount_gel`) — при несовпадении заказ → `FAILED`.
- **BOG** — колбэк подписан HMAC-SHA256; проверяется заголовок `Hash` секретом `PAYMENTS_BOG_WEBHOOK_SECRET` (сырое тело читается до парсинга — для корректной подписи). На статусе `success` дополнительно сверяются валюта/сумма через server-to-server `fetch_details` (receipt), как в TBC; при несовпадении заказ → `FAILED` (введено в 0.2).

```env
PAYMENTS_TBC_CALLBACK_IP_ALLOWLIST=193.104.20.44,193.104.20.45,185.52.80.44,185.52.80.45
PAYMENTS_BOG_WEBHOOK_SECRET=          # HMAC-секрет BOG (в prod обязателен при fail-closed)
PAYMENTS_WEBHOOK_FAIL_CLOSED=         # пусто → включено только в production
```

> **Fail-closed (Фаза 0.2):** `PAYMENTS_WEBHOOK_FAIL_CLOSED` (по умолчанию включён в production) отклоняет колбэк при неполной конфигурации: BOG без `PAYMENTS_BOG_WEBHOOK_SECRET` и TBC с пустым allowlist → `403 webhook_not_configured`; в dev/sandbox — как есть. **Перед запуском оплат в prod** обязательно задать секрет BOG и/или allowlist TBC, иначе webhook начнёт отклонять валидные колбэки.

---

## Следующие шаги

- [ ] Реализовать `BOGPaymentProvider` (`payments/providers/bog.py`)
- [ ] Обновить webhook view под BOG (form-urlencoded + HMAC-SHA256)
- [ ] Прогнать sandbox end-to-end: success / failed / повторный webhook
- [ ] Настроить prod-домены и prod-креды BOG
- [ ] TBC: подключить при наличии мерчант-аккаунта TBC (второй провайдер)
- [ ] Refund: full refund endpoint + логирование
