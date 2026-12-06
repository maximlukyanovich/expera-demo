# Запуск и остановка API (Django)

## Вариант A (рекомендуется): API в Docker Compose

Запуск (из корня репозитория):

```bash
cp env/api.example.env .env
docker compose up -d --build api celery_worker celery_beat
```

Если видите ошибку вида:

`ports are not available ... /forwards/expose returned unexpected status: 500`

и она указывает на `127.0.0.1:5432`, то при Docker Desktop + WSL2 это почти всегда значит,
что **порт занят на Windows-хосте**, даже если внутри WSL `ss`/`lsof` показывают, что порт свободен.

Быстрая проверка из WSL:

```bash
cmd.exe /c "netstat -ano | findstr :5432"
```

Если там есть `LISTENING`, нужно остановить конфликтующий `postgres.exe`/службу на Windows
(или временно сменить `POSTGRES_PORT` в `.env`).

Важно:
- сервисы `celery_worker` и `celery_beat` обязательны для отложенных действий (например, отправка сертификата получателю в момент `valid_from`).
- Если `celery_worker` / `celery_beat` не запущены, сертификат будет создан, но задачи на отправку писем выполняться не будут.

Примечание по надёжности: для отложенной отправки используется периодическая проверка "просроченных" отправок (Celery Beat работает отдельным сервисом `celery_beat`).

Остановка API и Celery (Postgres/Redis останутся работать):

```bash
docker compose stop api celery_worker celery_beat
```

Остановка и удаление контейнеров API и Celery:

```bash
docker compose rm -f api celery_worker celery_beat
```

Полная остановка всей инфраструктуры (API + Postgres + Redis):

```bash
docker compose down
```

Логи:

```bash
docker compose logs -f api

# Логи воркера очереди (отложенная отправка писем и прочие фоновые задачи)
docker compose logs -f celery_worker

# Логи планировщика periodic-задач
docker compose logs -f celery_beat
```

Проверить статус контейнеров:

```bash
docker compose ps
```

Зайти в контейнер (если сервис запущен):

```bash
docker compose exec api sh
```

Создать admin-пользователя (Django Admin):

```bash
docker compose run --rm --entrypoint python api manage.py createsuperuser
```

Засидировать тестовые данные каталога:

```bash
docker compose run --rm --entrypoint python api manage.py seed_catalog
```

Прогнать тесты API:

```bash
docker compose run --rm --entrypoint pytest api -q
```

Прогнать только тесты модуля отзывов:

```bash
docker compose run --rm --entrypoint pytest api tests/test_catalog_reviews_submit.py -q
```

## ~~Вариант B: инфраструктура в Docker, Django на хосте (venv)~~ — не поддерживается

Запуск Django/Celery на хосте через `.venv` больше **не поддерживается**: toolchain намеренно Docker-only (см. корневой [CLAUDE.md](../../../CLAUDE.md)). Файла `apps/api/.env` в проекте нет — env читается из корневого `.env`. Используйте Вариант A.

## ~~Вариант C: сервер без Docker (systemd)~~ — не актуально

Продакшн и staging деплоятся через Docker Compose (Вариант D). Systemd-рецепт в [DEPLOY_SYSTEMD.md](../../../docs/infrastructure/DEPLOY_SYSTEMD.md) сохранён только как справочный «если бы деплоили на bare metal» (там уже стоит пометка «Не актуально»).

## Вариант D: удалённый сервер через Docker Compose

Если вы хотите запускать API+Celery на удалённом сервере через Docker, используйте отдельный compose-файл (Gunicorn + отдельные celery worker/beat):
- [docs/infrastructure/DEPLOY_DOCKER.md](../../../docs/infrastructure/DEPLOY_DOCKER.md)

Остановка сервера Django:
- Нажать `Ctrl+C` в терминале, где запущен `runserver`.

## Полезные URL
- Healthcheck: http://127.0.0.1:8000/health/
- Swagger UI: http://127.0.0.1:8000/api/docs/
- OpenAPI schema: http://127.0.0.1:8000/api/schema/
- Django admin: http://127.0.0.1:8000/admin/

## Проверка отправки отзыва по сертификату

Важно: отзыв принимается только для сертификата с погашенной активацией (`redeemed`) и только один раз на конкретную активацию.

Пример запроса:

```bash
curl -X POST http://127.0.0.1:8000/api/catalog/reviews/submit/ \
	-H "Content-Type: application/json" \
	-d '{
		"certificate_public_id": "00000000-0000-0000-0000-000000000000",
		"author_name": "Иван",
		"rating": 5,
		"comment": "Отличный опыт"
	}'
```

Ожидаемый успешный ответ: `201 Created`.

### Чтобы письма реально приходили на почту

1. В `.env` задайте способ доставки.

Вариант 1 (SMTP): задайте SMTP-провайдера (например, Google Workspace SMTP):

```dotenv
EMAIL_BACKEND=django.core.mail.backends.smtp.EmailBackend
EMAIL_HOST=smtp.example.com
EMAIL_PORT=587
EMAIL_HOST_USER=your_user
EMAIL_HOST_PASSWORD=your_password
EMAIL_USE_TLS=1
DEFAULT_FROM_EMAIL=noreply@expera.ge
CONTACT_FORM_NOTIFY_TO=support@expera.ge
# Операционные уведомления оператору (покупка, активация, бронь, оказание, неявка).
# Пусто — не отправлять.
OPS_NOTIFY_TO=support@expera.ge
```

Вариант 2 (рекомендуется для Render): SendGrid по HTTPS API (не SMTP):

```dotenv
EMAIL_BACKEND=anymail.backends.sendgrid.EmailBackend
SENDGRID_API_KEY=your_sendgrid_api_key
DEFAULT_FROM_EMAIL=noreply@expera.ge
CONTACT_FORM_NOTIFY_TO=support@expera.ge
OPS_NOTIFY_TO=support@expera.ge
```

Важно: `DEFAULT_FROM_EMAIL` должен быть валидирован в SendGrid (Single Sender или Domain Authentication).

2. Перезапустите API-контейнер:

```bash
docker compose up -d --build api
```

3. Отправьте тест через форму или `curl` выше — письмо должно прийти на `CONTACT_FORM_NOTIFY_TO`.

Примечание: если SMTP недоступен/ошибочен, обращение всё равно сохранится в БД и админке, а ошибка отправки попадёт в логи API.

## Smoke-тест: отложенная отправка сертификата на `valid_from`

1) Убедитесь, что запущены API и Celery:

```bash
docker compose up -d --build api celery_worker celery_beat
```

2) Для теста проще всего включить console email backend (письма будут печататься в логах Celery):

```dotenv
EMAIL_BACKEND=django.core.mail.backends.console.EmailBackend
```

3) Создайте тестовую услугу (нужна для purchase endpoint):

```bash
docker compose run --rm --entrypoint python api manage.py shell -c "from decimal import Decimal; from catalog.models import City,Experience; c,_=City.objects.get_or_create(slug='tbilisi',defaults={'title':'Tbilisi'}); e,_=Experience.objects.get_or_create(slug='test-gift',defaults={'title':'Test Gift','city':c,'price_gel':Decimal('120.00'),'is_active':True}); print(e.slug)"
```

4) Купите сертификат через stub endpoint, поставив `valid_from` на 1–2 минуты вперёд:

```bash
VALID_FROM=$(date -u -d '+2 minutes' +"%Y-%m-%dT%H:%M:%SZ")

curl -X POST http://127.0.0.1:8000/api/certificates/purchase/ \
	-H "Content-Type: application/json" \
	-d "{\"experience_slug\":\"test-gift\",\"buyer_email\":\"buyer@example.com\",\"recipient_email\":\"recipient@example.com\",\"locale\":\"ru\",\"valid_from\":\"$VALID_FROM\"}"
```

5) Смотрите логи воркера — письмо получателю должно появиться примерно в `valid_from`:

```bash
docker compose logs -f celery_worker
```

## Проверка формы контактов (новый endpoint)

Пример запроса:

```bash
curl -X POST http://127.0.0.1:8000/api/contact/submit/ \
	-H "Content-Type: application/json" \
	-d '{
		"name": "Test Client",
		"email": "client@example.com",
		"type": "hello",
		"message": "Хочу уточнить детали по сертификату",
		"locale": "ru"
	}'
```

Ожидаемый успешный ответ: `201 Created`.

## Генерация OpenAPI и типов (anti-drift)

Из корня репозитория:

```bash
pnpm types:generate
```

Команда:
1) обновляет `apps/api/openapi/schema.json`
2) регенерирует `packages/types/src/schema.d.ts`

## Тестовые данные для partner flow (быстрый smoke)

Команда:

```bash
docker compose run --rm --entrypoint python api manage.py shell -c "from datetime import timedelta; from decimal import Decimal; from django.utils import timezone; from catalog.models import City,Experience; from certificates.models import Certificate; c,_=City.objects.get_or_create(slug='tbilisi',defaults={'title':'Tbilisi'}); e,_=Experience.objects.get_or_create(slug='test-partner',defaults={'title':'Test Partner','city':c,'price_gel':Decimal('120.00'),'is_active':True}); cert=Certificate.objects.create(initial_amount_gel=Decimal('300.00'),balance_gel=Decimal('300.00'),expires_at=timezone.now()+timedelta(days=365),selected_experience=e); print(cert.public_id)"
```

Что создаётся:
- Город: `tbilisi` (если ещё не существует)
- Услуга: `test-partner` с ценой `120.00 GEL` (если ещё не существует)
- Новый сертификат:
	- `initial_amount_gel = 300.00`
	- `balance_gel = 300.00`
	- `selected_experience = test-partner`
	- срок действия: `+365 дней`
- В stdout печатается `public_id` сертификата для дальнейших шагов.


### Подготовка

1. Запустить API:

```bash
docker compose up -d --build api
```

2. Запустить web (из корня репозитория):

```bash
pnpm web:dev
```

3. Создать тестовый сертификат командой выше и сохранить `public_id`.

---

### 1) Создание сертификата

В рамках smoke-теста сертификат создаётся shell-командой. Это эквивалентно покупке в MVP-тестах.

Проверка:
- Открыть `http://127.0.0.1:3000/ru/certificates/<public_id>`
- На странице должен отображаться баланс `300.00` и выбранная услуга `test-partner`

---

### 2) Подарок (передача сертификата)

Передать получателю ссылку:

`http://127.0.0.1:3000/ru/certificates/<public_id>`

Это и есть «подарок» в тестовом сценарии.

---

### 3) Выбор услуги и активация получателем

Для данных из smoke-команды услуга уже выбрана (`selected_experience`), поэтому можно сразу нажать «Активировать сертификат».

После активации:
- создаётся `CertificateActivation`
- появляется `redemption_code` (6 цифр)
- баланс не списывается на этом шаге

---

### 4) Действия партнёра

1. Открыть страницу партнёра:

`http://127.0.0.1:3000/ru/partner/redeem`

2. Ввести `redemption_code` и нажать «Проверить».
3. Открыть защищённую ссылку из результата (`tokenized_url`).
4. На странице активации доступны действия по статусу:
	 - `activated` → `confirm_booking` или `decline_booking`
	 - `booking_confirmed` → `redeem` или `no_show`

---

## Когда списываются средства

Финансовая логика:

- При создании сертификата: баланс устанавливается (`initial_amount_gel` и `balance_gel`), списаний нет.
- При активации: списаний нет.
- При `confirm_booking`: списаний нет.
- При `decline_booking`: списаний нет.
- При `redeem`: списывается `locked_price_gel` один раз.
- При `no_show`: списывается `locked_price_gel` один раз.

Важно:
- Повторный вызов финального действия идемпотентен (повторно не списывает).
- Списание происходит только если `balance_consumed_at` ещё не установлен.

Пример для smoke-данных:
- Номинал/баланс до финала: `300.00`
- Цена услуги: `120.00`
- После `redeem` или `no_show`: `180.00`
- После `decline_booking`: `300.00`

## Рекомендуемые сценарии проверки

Сценарий A (happy path):
1. Активация
2. `confirm_booking`
3. `redeem`
4. Ожидание: итоговый баланс `180.00`

Сценарий B (отклонение):
1. Активация
2. `decline_booking`
3. Ожидание: баланс `300.00`

Сценарий C (no-show):
1. Активация
2. `confirm_booking`
3. `no_show`
4. Ожидание: итоговый баланс `180.00`
