# apps/web — локальные настройки

Этот документ фиксирует, где и как настраиваются «системные» вещи фронтенда (SEO/микроразметка, env-переменные, i18n данных), чтобы не искать их по коду.

## Environment variables

Где задаём переменные:
- Локально: файл `apps/web/.env.local` (создаётся по шаблону [env/web.example.env](../../../env/web.example.env): `cp env/web.example.env apps/web/.env.local`).
- Vercel: Project Settings → Environment Variables (Production / Preview / Staging). Шаблоны значений для стендов лежат в [env/web.staging.env](../../../env/web.staging.env) и [env/web.production.env](../../../env/web.production.env) в корне монорепо.

### NEXT_PUBLIC_SITE_URL

**Назначение:** базовый URL сайта для построения абсолютных URL в SEO (canonical/OG/Twitter/JSON-LD).

**Где используется:**
- [src/app/[locale]/layout.tsx](../src/app/%5Blocale%5D/layout.tsx) — `metadataBase`, `alternates`.
- [src/app/[locale]/catalog/[slug]/page.tsx](../src/app/%5Blocale%5D/catalog/%5Bslug%5D/page.tsx) — `generateMetadata`.
- [src/app/[locale]/catalog/[slug]/head.tsx](../src/app/%5Blocale%5D/catalog/%5Bslug%5D/head.tsx) — JSON-LD `url`.
- [src/app/[locale]/catalog/categories/[slug]/page.tsx](../src/app/%5Blocale%5D/catalog/categories/%5Bslug%5D/page.tsx) — `generateMetadata`.

**Значение по умолчанию в коде:** `http://localhost:3000`.

**Рекомендация:** в продакшене всегда задавать реальный домен (например, `https://gifts.example`).

### API_BASE_URL

**Назначение:** базовый URL Django API для server-side запросов и прокси.

**Где используется:**
- [src/app/api/[...path]/route.ts](../src/app/api/%5B...path%5D/route.ts) — same-origin прокси `/api/*` → Django.
- [src/lib/api/api-base-url.ts](../src/lib/api/api-base-url.ts) — серверные fetch‑запросы (SSR).

**Значение по умолчанию в коде:** `http://127.0.0.1:8000`.

**Важно:**
- Клиентские запросы идут на same-origin `/api/*`.
- Django принимает URL **с** и **без** trailing slash (см. urls.py в apps/api).
- На фронте используем URL **без** trailing slash, чтобы избежать редирект‑петли между Next и Django.

### NEXT_PUBLIC_ALLOW_INDEXING

**Назначение:** включение индексации (prod). По умолчанию индексация отключена.

**Где используется:**
- [src/app/robots.ts](../src/app/robots.ts) — robots.txt.
- [src/app/sitemap.ts](../src/app/sitemap.ts) — sitemap.xml.
- [src/app/[locale]/layout.tsx](../src/app/%5Blocale%5D/layout.tsx) — глобальный meta robots.
- [src/app/[locale]/catalog/page.tsx](../src/app/%5Blocale%5D/catalog/page.tsx) — noindex для фильтров.

**Значение:**
- `true` → индексация разрешена;
- любое другое значение/отсутствие → индексация запрещена (noindex, nofollow + robots Disallow).

### EXPOSE_SITEMAP

**Назначение:** опционально включить `sitemap.xml`, даже если `NEXT_PUBLIC_ALLOW_INDEXING` выключен.

**Когда нужно:**
- staging / pre-prod, чтобы проверить полноту sitemap, не открывая индексацию.

**Поведение:**
- `true` → sitemap отдаётся;
- по умолчанию sitemap отдаётся в `next dev` (NODE_ENV != production);
- в production (build/start) без этой переменной sitemap включается только при `NEXT_PUBLIC_ALLOW_INDEXING=true`.

### BASIC_AUTH_USER / BASIC_AUTH_PASSWORD

**Назначение:** базовая авторизация для закрытия всего сайта на pre‑prod/preview.

**Где используется:**
- [src/proxy.ts](../src/proxy.ts) — middleware (next-intl + Basic Auth) на всех запросах.

**Поведение:**
- если обе переменные заданы → весь сайт закрыт Basic Auth;
- если переменные не заданы → авторизация отключена.

### Контакты и чат поддержки

Переменные этой группы используются на странице контактов и в форме обратной связи:
- [src/app/[locale]/contacts/page.tsx](../src/app/%5Blocale%5D/contacts/page.tsx)
- [src/components/contacts/contact-form.tsx](../src/components/contacts/contact-form.tsx)

**Email каналы**

#### NEXT_PUBLIC_CONTACT_HELLO_EMAIL

**Назначение:** email для общих вопросов.

#### NEXT_PUBLIC_CONTACT_SUPPORT_EMAIL

**Назначение:** email поддержки пользователей.

#### NEXT_PUBLIC_CONTACT_PARTNERS_EMAIL

**Назначение:** email для партнёрских запросов.

**Время ответа**

#### NEXT_PUBLIC_CONTACT_RESPONSE_TIME

**Назначение:** строка про ожидание ответа по email (например, «По email отвечаем в течение 24 часов»).

**Фолбэк:** если не задано — используется локализованный текст из переводов.

**Чат (legacy, не используется)**

Переменные ниже были нужны для Crisp-чата. Сейчас в UI работает `SupportFab`
(`apps/web/src/components/support/support-fab.tsx`) — он не показывает часы
работы и время ответа в чате. Переменные оставлены в шаблоне env
закомментированными на случай возврата интеграции.

- `NEXT_PUBLIC_CONTACT_CHAT_HOURS`
- `NEXT_PUBLIC_CONTACT_CHAT_RESPONSE_TIME`

**Форма обратной связи**

#### NEXT_PUBLIC_CONTACT_FORM_ENDPOINT

**Назначение:** URL, куда отправляется форма обратной связи (POST JSON).

**Рекомендуемое значение:** `/api/contact/submit` (same-origin через Next proxy на Django API).

**Фолбэк в коде:** если переменная не задана, фронт использует `/api/contact/submit`.

**Когда переопределять:** только если хотите отправлять форму во внешний endpoint (например, automation/webhook).


### Что добавляем на «SEO-страницах»

Под «SEO-страницами» в проекте понимаются страницы с устойчивым URL под сущность (например, услуга или категория), которые:
- рендерятся на сервере (Server Components),
- имеют `generateMetadata` (title/description/canonical/alternates + OG/Twitter),
- по возможности содержат JSON-LD (schema.org) для поисковиков.

### Где настраивается meta

- Глобальные базовые meta/alternates: [src/app/[locale]/layout.tsx](../src/app/%5Blocale%5D/layout.tsx)
- Страница услуги (experience): [src/app/[locale]/catalog/[slug]/page.tsx](../src/app/%5Blocale%5D/catalog/%5Bslug%5D/page.tsx)
- Страница категории: [src/app/[locale]/catalog/categories/[slug]/page.tsx](../src/app/%5Blocale%5D/catalog/categories/%5Bslug%5D/page.tsx)

**Принцип:**
- `canonical` должен указывать на «чистый» URL сущности.
- Для i18n используем `alternates.languages` (ru/en/ka).

### Где хранится микроразметка (JSON-LD)

- Для страницы услуги JSON-LD сейчас реализован в [src/app/[locale]/catalog/[slug]/head.tsx](../src/app/%5Blocale%5D/catalog/%5Bslug%5D/head.tsx).
- Для страницы категории JSON-LD (списковая микроразметка) реализован в [src/app/[locale]/catalog/categories/[slug]/head.tsx](../src/app/%5Blocale%5D/catalog/categories/%5Bslug%5D/head.tsx).
- Рендер скрипта делаем через компонент [src/components/seo/json-ld.tsx](../src/components/seo/json-ld.tsx).

**Почему JSON-LD:** проще сопровождать, не смешивается с версткой, лучше поддерживается поисковиками, чем microdata в HTML.

### Текущая схема в experience head

Сейчас мы отдаём schema.org объект типа `Product` с `Offer`:
- `name`, `description`, `image`
- `offers.priceCurrency = GEL`, `offers.price`, `offers.url`

Это MVP. При необходимости можно уточнить тип (например, `Service`) и расширить поля (город/длительность/рейтинг/медиа).

### Текущая схема в category head

Для страниц категорий сейчас отдаём schema.org объект типа `ItemList`:
- `name`/`description` берём из категории
- `itemListElement` — массив `ListItem` с `position`, `name`, `url` (ссылки на страницы услуг)

### Безопасность JSON-LD

Компонент [src/components/seo/json-ld.tsx](../src/components/seo/json-ld.tsx) экранирует символ `<` (`\u003c`), чтобы избежать преждевременного закрытия `<script>`.

## i18n данных (контент с API)

Если API отдаёт поля вида `*_i18n` (map `locale -> string`), то на фронте используем:
- [src/lib/i18n/pick-i18n.ts](../src/lib/i18n/pick-i18n.ts)

**Принцип:**
- всегда показываем локализованное значение, если оно есть,
- иначе fallback на «базовое» поле (`title`, `short_description`, ...).

## Переводы интерфейса (messages)

UI-тексты лежат в:
- [messages/ru.json](../messages/ru.json)
- [messages/en.json](../messages/en.json)
- [messages/ka.json](../messages/ka.json)
