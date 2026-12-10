# CLAUDE.md — apps/api

Правила для работы с Django/DRF частью приложения Expera.

## Стек

- Django 4.2 + DRF
- WeasyPrint (HTML → PDF), `qrcode` для QR
- Celery + Redis (асинхронные задачи)
- `drf-spectacular` (OpenAPI схема — единственный источник правды для контракта API)
- `django-anymail[sendgrid]` для отправки email

## Запуск

```bash
docker compose up -d                 # Postgres + Redis
docker compose up -d --build api     # Django API
pnpm api:migrate                     # применить миграции (через docker compose run)
pnpm api:pytest                      # тесты
```

`pnpm api:pytest` наследует корневой `.env`. Если он настроен под демо-стенд или прод-подобный
режим (`DEMO_MODE=1`, `PAYMENTS_MODE=provider`, `CAPTCHA_ENABLED=1`, `DJANGO_MEDIA_STORAGE=cloudinary`),
десятки тестов падают не из-за кода. Нейтральный прогон:
`docker compose run --rm -e DEMO_MODE=0 -e PAYMENTS_MODE=stub -e CAPTCHA_ENABLED=0 -e DJANGO_MEDIA_STORAGE=local --entrypoint pytest api -q`.

API запускается через `gunicorn --workers 3` **без `--reload`**. Любые изменения в Python-коде или HTML-шаблонах **не подхватятся автоматически** — после правок нужен `docker compose restart api`.

## OpenAPI и типы

Контракт API задаётся сериализаторами + `@extend_schema`. После любых изменений API:

```bash
pnpm types:generate
# или вручную:
docker compose run --rm --entrypoint python api manage.py spectacular --file openapi/schema.json
pnpm -C packages/types generate
```

Никогда не дублировать TypeScript-типы вручную в `apps/web` — импортировать из `@gifts/types`.

## Миграции

- **Schema-миграции**: `makemigrations` обычно генерирует автоматически.
- **Data-миграции**: пишутся вручную (`RunPython`) с `reverse_code` для отката.
- **Идемпотентность**: для `RunPython` использовать `update_or_create`/`get_or_create`, чтобы повторный прогон не дублировал данные.
- **Сидинг при старте**: контейнер api автоматически применяет миграции при старте (`DJANGO_RUN_MIGRATIONS: "1"` в docker-compose.yml). После `docker compose up -d --build api` проверять `showmigrations` — все ли применились.

## PDF (WeasyPrint) — известные ограничения

WeasyPrint покрывает большинство современного CSS, но есть зоны, где поведение отличается от браузера:

- **`display: flex` внутри `<td>` нестабилен**, особенно с `height: 100%` и `margin-top: auto`. Для выравнивания внутри ячеек таблицы использовать **CSS Grid** (`display: grid` + `grid-template-rows: auto … 1fr … auto` для растяжного spacer'а) или **absolute positioning** в `position: relative` родителе.
- **`vertical-align: bottom` для `<td>`** работает, но прижимает весь контент целиком, не отдельную часть.
- **CSS Grid поддерживается надёжно** — это основной инструмент для сложных раскладок.
- **Не верить только preview в браузере** — финальный PDF может рендериться иначе. Проверять реальный PDF на page break, выравнивания, шрифты с эмодзи.

Пример выравнивания двух колонок подписей по низу:

```css
.signatures {
  display: grid;
  grid-template-columns: 1fr 1fr;
}
.signature-cell {
  display: grid;
  grid-template-rows: auto auto auto 1fr auto auto;
  /*                  role  name  ids  spacer  image  caption */
}
```

## Cloudinary и PDF/raw-файлы

`MediaCloudinaryStorage` (дефолт) грузит файлы через image-API. Для PDF Cloudinary **по умолчанию блокирует delivery** (HTTP 401 «Unauthorized») — это глобальная security-настройка аккаунта (Console → Settings → Security → «Allow delivery of PDF and ZIP files»). Симптом: локально с `FileSystemStorage` всё ок, на проде `signed_pdf.open()` падает на 401, Celery-таска уходит в retry-loop. Для не-image (PDF/ZIP/архивы) либо использовать `cloudinary_storage.storage.RawMediaCloudinaryStorage` (URL вида `raw/upload/...`), либо держать включённой галку PDF delivery в Cloudinary.

## Email-шаблоны

Шаблоны писем редактируемы через Django admin (модель `EmailTemplate`, уникально по `(kind, locale)`). Если запись отсутствует или поле пустое — берётся hardcoded-дефолт из `*/tasks.py::_*_DEFAULTS`. Плейсхолдеры подставляются через `format_map` с silent-fallback'ом (отсутствующий ключ = пустая строка), чтобы опечатка не ронила отправку.

Чтобы добавить новый вид письма:
1. Добавить значение в `EmailTemplateKind` (TextChoices).
2. `makemigrations certificates` для расширения choices.
3. Data-миграция с сидингом записей `EmailTemplate(kind=..., locale=...)` для всех 3 локалей.
4. Hardcoded-дефолты в `tasks.py` как fallback.

## Реквизиты оператора

Юридическое имя, адрес и идентификационный номер живут в **`agreements.OperatorProfile`**
(админка → «Профиль оператора») — это единственный источник для всех документов бэкенда:
партнёрского договора, инвойса и писем. `LEGAL_*` в api-env остались только ради миграций
`0032`/`0034`, которые при накатке переносят значения в профиль; после деплоя их можно убрать.
Реквизиты на сайте (футер, контакты, оферта) берутся из `NEXT_PUBLIC_LEGAL_*` на Vercel —
этот дубль неустраним (разные рантаймы), держим в соответствии вручную.

В профиле хранится **ФИО без организационно-правовой формы**: «ИП» / «Individual Entrepreneur»
подставляет сам документ (в §1 договора — литерал шаблона, в инвойсе — `_ENTITY_FORM_BY_LOCALE`).

`legal_name` и `address` переводимые (modeltranslation). Документ рендерится не в локали
процесса, поэтому язык выбирается явно: `operator.localized("legal_name", "en")`.

### modeltranslation: `default` копируется в языковые поля

Схема-миграция, добавляющая переводы, заполняет `field_ru/en/ka` **дефолтом поля**, а не
пустой строкой. Data-миграция, которая переносит значения, не может проверять «поле пустое?» —
она молча ничего не сделает. Сравнивать нужно с `Model._meta.get_field(name).default`.
Именно с базовым значением сравнивать тоже нельзя: modeltranslation держит базовое поле
синхронным с активным языком, и ручная правка на этом языке выглядит как нетронутая копия.

## Слаги и `prepopulated_fields`

`prepopulated_fields` — чисто клиентский помощник: скрипт Django читает `value`
полей-источников и прогоняет их через `URLify`. Для ForeignKey это **UUID**, поэтому
собрать слаг из значения связанного объекта штатным механизмом нельзя.

Слаг впечатления («название (EN) + слаг города») собирает
`catalog/static/catalog/admin/experience-slug.js`, а слаг города приезжает в разметку
через виджет `CitySlugSelect` (`data-slug` на `<option>`). Скрипт повторяет поведение
админки: заполняет слаг только у нового объекта (пустое поле при загрузке) и прекращает
автоподстановку после ручной правки. Не заменять его на `prepopulated_fields` —
и не забывать, что `admin/js/urlify.js` в этом случае подключается вручную через
`class Media`.

Слаги существующих записей менять только data-миграцией с дописыванием суффикса
(не пересборкой из названия): вручную поправленные слаги должны уцелеть. Слаг услуги
участвует в покупке (`experience_slug` в payments/certificates), но нигде не хранится
в БД вне таблицы каталога — ломаются только открытые вкладки и внешние ссылки.

## Кастомные виджеты админки: подводные камни

Виджет с превью (`ImagePositionYWidget` в `catalog/admin.py`) наступил на всё сразу.

**`data`-атрибуты при клонировании строки НЕ переиндексируются.** `admin/js/inlines.js`
в `updateElementIndex` переписывает только `for`, `id` и `name`. Поэтому вычислять на
сервере связанный id (например, «соседнее файловое поле для этого превью») и класть его
в `data`-атрибут **нельзя**: в клонированной строке он останется с `__prefix__`, и связь
у добавленных строк не найдётся. Связывать элементы нужно по положению в DOM —
`closest('tr.form-row')` плюс имя поля (`name` заканчивается на `-<field>`). Такая связь
переживает и клонирование, и переиндексацию после удаления строки, и перестановку строк
сортировкой. Ровно на этом мы уже обожглись: превью не работало у всех строк, добавленных
кнопкой «Добавить ещё».

**Флаг инициализации нельзя держать в `dataset`.** Пустая строка-шаблон клонируется
целиком (`cloneNode(true)`), и атрибут переезжает в клон — новая строка считается уже
готовой. Держать в `WeakSet` на уровне модуля.

**`formset:added` — нативное событие.** В Django 4.2 это `CustomEvent` с `bubbles: true`,
диспатчится на самой строке: `document.addEventListener('formset:added', e => init(e.target))`.
jQuery для этого не нужен. Парное `formset:removed` диспатчится на `document`.

**Серверные значения в разметке живут ровно один рендер.** Всё, что зависит от других
полей формы (например, «какая картинка сейчас первая в галерее»), нельзя считать на
сервере и класть в разметку: пользователь меняет форму, а значение остаётся прежним и
показывает прошлое состояние. Такие связи считаются на клиенте.

**Manifest-статика роняет тесты админки.** `staticfiles` — это
`CompressedManifestStaticFilesStorage`, а в `docker-compose.yml` стоит
`DJANGO_COLLECTSTATIC: "0"`, поэтому любой тест, который рендерит страницу админки,
падает на первом `{% static %}` с `Missing staticfiles manifest entry`. В тестах
подменяем хранилище фикстурой (образец — `tests/test_catalog_admin_cover_clear.py`),
а после добавления новых js/css локально нужен `docker compose restart api`.

**С `DEBUG=True` пропажа статики не видна.** При `DEBUG` хранилище отдаёт имя без хеша и не
сверяется с манифестом, поэтому локально админка открывается, а на стенде (`DEBUG=False`) та
же страница — 500. Так демо потеряло разделы впечатлений и партнёров: свежая сборка подтянула
`django-admin-sortable2` 2.4 без файлов под Django 4.2. Пакеты, чьи `Media` и шаблоны
привязаны к версии Django, пиним точно; страховка — `tests/test_admin_static_assets.py`,
воспроизведение — страница админки в контейнере с `DJANGO_DEBUG=0` после `collectstatic`.

## Партнёрский flow

Токены: `secrets.token_urlsafe(48)` — plain-text в БД (поле `token`, `unique=True`). Hashing-схема была убрана осознанно (см. `docs/TECHDEBT.md`), чтобы оператор мог увидеть ссылку повторно в админке. Trade-off задокументирован.

`PartnerAgreement` создаётся **только** через кнопку «Создать ссылку для подписания» в `catalog.PartnerAdmin` — `has_add_permission = False` в `PartnerAgreementAdmin`. Иначе создание через стандартный «+ Add» даст пустой токен и сломает unique constraint.

TTL (`PARTNER_ACCESS_TOKEN_TTL_DAYS`, 60 дней) ограничивает **окно подписания**, а не доступ к документу: `_resolve_agreement_or_404` пропускает истёкший токен, если соглашение уже подписано. Перевыпуск токена для подписанного запрещён, поэтому иначе ссылка на PDF терялась бы безвозвратно — партнёр получал бы «This link is invalid or has expired» вместо signed-state. Подписать повторно по такой ссылке нельзя: preview/sign отдают 409 `already_signed`.

## modeltranslation меняет поведение уже существующего поля

Регистрация поля в `translation.py` — не только «добавились колонки»: сам
атрибут начинает отдавать значение активного языка, а при незаполненном
переводе — фолбэк (по умолчанию на `LANGUAGE_CODE`, вплоть до пустой строки).
Поэтому переводить поле, которое читают документы, нельзя мимоходом: `City.title`
печатает партнёрский договор («Город подписания», `agreements/pdf.py`), и
регистрация тихо поменяла бы уже выпускаемый юридический документ. У `City`
переводится только форма «где» (`title_locative`), названия городов пока живут
во фронтовых переводах — см. `docs/TECHDEBT.md`.

Когда пустой перевод не должен подменяться другим языком, читайте языковые поля
напрямую (`obj.title_locative_ka`), минуя дескриптор: русская фраза внутри
грузинского заголовка хуже, чем отсутствие фразы. Образец — `city_locative_i18n`
в `catalog/serializers.py`.

## Демо-стенд (`DEMO_MODE`)

Приложение `demo`: эндпоинты демо-меню и команда `seed_demo`, которая собирает сценарии
вызовом настоящих API-вью через `APIRequestFactory`. Два подводных камня этого приёма:

- **Хост запроса.** `APIRequestFactory` по умолчанию шлёт `testserver`. В тестах он разрешён,
  в рабочем окружении — нет, а вью, строящие абсолютные URL (`build_absolute_uri` в подписании
  соглашения), падают с `DisallowedHost`. Хост берётся из `ALLOWED_HOSTS` (`_request_host`).
- **Без общей транзакции.** Часть вью ставит задачи Celery сразу через `.delay()`, а не в
  `transaction.on_commit`. Внутри внешнего `atomic()` воркер успевает взять задачу до коммита
  и не находит строку (`CertificateActivation matching query does not exist`). Сид идёт без
  транзакции: упавший посередине чинится повторным запуском, он начинается со сброса.

Подписание соглашения при `DEMO_MODE` ничего не сохраняет (статус, подпись, PDF, письмо) — PDF
уходит в ответе. Заранее подписанное соглашение для меню сид создаёт под
`override_settings(DEMO_MODE=False)`.
