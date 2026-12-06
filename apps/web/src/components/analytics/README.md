# Analytics (GTM) — инструкции

Этот модуль отвечает за безопасное подключение аналитики через Google Tag Manager (GTM) в `apps/web`.

Важно:
- Аналитика включается **только** под флагом `NEXT_PUBLIC_ENABLE_ANALYTICS`.
- Индексация включается/выключается **отдельно** через `NEXT_PUBLIC_ALLOW_INDEXING`.
- Эти флаги намеренно не связаны между собой.


### Аналитика
- `NEXT_PUBLIC_ENABLE_ANALYTICS` — `true|false`.
  - `false` (по умолчанию): не подключаем никаких внешних аналитических скриптов.
  - `true`: подключаем GTM, если указан `NEXT_PUBLIC_GTM_ID`.
- `NEXT_PUBLIC_GTM_ID` — идентификатор контейнера GTM, например `GTM-XXXXXXX`.

### Индексация
- `NEXT_PUBLIC_ALLOW_INDEXING` — `true|false`.
  - `false` (по умолчанию для staging/preview):
    - `robots.txt` возвращает `Disallow: /` (см. `apps/web/src/app/robots.ts`).
    - на страницах также выставляется `meta robots: noindex, nofollow` (см. `apps/web/src/app/[locale]/layout.tsx`).
    - `sitemap.xml` не должен быть публично полезным для поисковиков (см. `apps/web/src/app/sitemap.ts`).
  - `true` (только для продакшна после открытия):
    - `robots.txt` разрешает индексацию и публикует ссылку на `sitemap.xml`.

## Как включить аналитику (GTM)

1. В `.env` (или в переменных окружения окружения деплоя) задайте:
   - `NEXT_PUBLIC_ENABLE_ANALYTICS=true`
   - `NEXT_PUBLIC_GTM_ID=GTM-XXXXXXX`
2. Перезапустите `web`.
3. Проверьте в DevTools:
   - Network: есть запросы к `www.googletagmanager.com/gtm.js?id=...`
   - Console: `window.dataLayer` существует и пополняется событиями.

### SPA page_view

Компонент `GtmAnalytics` пушит событие `page_view` в `dataLayer` при client-side навигации (App Router):
- `event: 'page_view'`
- `page_location`, `page_path`, `page_title`

Дальше в GTM можно настроить триггеры/теги (GA4, Yandex Metrica, Webvisor) на это событие.

## Пользовательские события (dataLayer)

События отправляются через helper `trackEvent()`:
- `apps/web/src/components/analytics/track-event.ts`

Важно:
- Не отправляем PII: email, имя получателя, сообщение, redemption_code, partner/contact данные.
- Отправляем только продуктовые параметры (slug услуги, цена, количество людей, id сертификата после покупки).

### Список событий

- `select_item` — клик по карточке услуги в каталоге (переход на detail).
  - `experience_slug`, `item_name`, `item_list_name`
- `view_item` — просмотр страницы услуги.
  - `experience_slug`, `currency`, `value`, `items[]`
- `buy_as_gift_click` — клик по CTA «Купить в подарок» (в каталоге).
  - `experience_slug`, `has_multiple_options`
- `begin_checkout`
  - источник: `catalog` / `catalog_dialog` / `experience_detail` / `checkout_page`
  - `experience_slug`, `experience_option_id`, `person_count`, `currency`, `value`, `items[]`
- `checkout_option_change` — изменение количества людей на checkout.
  - `experience_slug`, `experience_option_id`, `person_count`, `currency`, `value`
- `checkout_preview_open` — открыт предпросмотр сертификата на checkout.
  - `experience_slug`, `experience_option_id`, `person_count`, `currency`, `value`
- `checkout_submit` — форма валидна, открыт диалог подтверждения оплаты.
  - `experience_slug`, `experience_option_id`, `person_count`, `currency`, `value`
- `purchase_attempt` — пользователь подтвердил оплату (перед API вызовом).
  - `experience_slug`, `experience_option_id`, `person_count`, `currency`, `value`
- `purchase` — успешная покупка (после `POST /api/certificates/purchase/`).
  - `transaction_id` (public_id сертификата), `experience_slug`, `currency`, `value`, `items[]`
- `purchase_error` — ошибка покупки.
  - `experience_slug`

### Формат `items[]`

Мы кладём один item (так как покупка всегда под конкретную услугу):
- `item_id` (experience slug)
- `item_name`
- `price`
- `person_count`

### Маппинг в GA4 (через GTM)

Мы используем имена GA4 recommended events там, где они подходят. Для вспомогательных шагов funnel используем custom events.

| dataLayer `event` | GA4 event name | Тип | Когда | Основные параметры |
|---|---|---|---|---|
| `page_view` | `page_view` | recommended | SPA-навигация | `page_location`, `page_path`, `page_title` |
| `select_item` | `select_item` | recommended | клик по карточке в каталоге | `item_list_name`, `items` (опционально), `experience_slug` |
| `view_item` | `view_item` | recommended | показ страницы услуги | `currency`, `value`, `items` |
| `begin_checkout` | `begin_checkout` | recommended | переход в checkout / прямой заход на checkout | `currency`, `value`, `items`, `experience_slug`, `person_count` |
| `purchase` | `purchase` | recommended | успешный `POST /api/certificates/purchase/` | `transaction_id`, `currency`, `value`, `items` |
| `buy_as_gift_click` | `buy_as_gift_click` | custom | клик по CTA «Купить в подарок» в каталоге | `experience_slug`, `has_multiple_options` |
| `checkout_option_change` | `checkout_option_change` | custom | смена количества людей на checkout | `experience_slug`, `person_count`, `value` |
| `checkout_preview_open` | `checkout_preview_open` | custom | открыт предпросмотр сертификата | `experience_slug`, `person_count`, `value` |
| `checkout_submit` | `checkout_submit` | custom | форма валидна, открыт confirm dialog | `experience_slug`, `person_count`, `value` |
| `purchase_attempt` | `purchase_attempt` | custom | клик «Оплатить», перед API вызовом | `experience_slug`, `person_count`, `value` |
| `purchase_error` | `purchase_error` | custom | покупка упала | `experience_slug` |

#### Как настроить в GTM (минимальный рабочий вариант)

1. **GA4 Configuration tag**
  - Создайте/используйте существующий GA4 Configuration tag.

2. **Triggers**
  - Для каждого события создайте Trigger типа **Custom Event**.
  - Event name = ровно имя события из `dataLayer` (например, `begin_checkout`).

3. **Data Layer Variables (DLV)**
  Создайте переменные типа **Data Layer Variable** для ключей (по мере необходимости):
  - `currency`, `value`, `transaction_id`, `items`
  - `experience_slug`, `experience_option_id`, `person_count`, `source`

4. **GA4 Event tags**
  - Создайте GA4 Event tag на каждый нужный event.
  - Event Name:
    - либо **тот же**, что в `dataLayer` (проще)
    - либо маппинг на recommended имя (например, `begin_checkout`, `purchase`).
  - В **Event Parameters** добавьте параметры через DLV:
    - `currency` → `{{DLV - currency}}`
    - `value` → `{{DLV - value}}`
    - `transaction_id` → `{{DLV - transaction_id}}` (только для `purchase`)
    - `items` → `{{DLV - items}}` (для `view_item` / `begin_checkout` / `purchase`)

Примечание: параметры вроде `experience_slug`, `person_count`, `source` можно отправлять как custom params и затем (при необходимости) зарегистрировать как Custom definitions в GA4.

## GA4 через GTM (как подключать)

GA4 мы подключаем **внутри GTM**. В коде достаточно того, что:
- GTM подключён под флагом
- `dataLayer` получает `page_view` (и позже будет получать пользовательские события)

Базовый сценарий:
1. В GTM создайте Tag для GA4 (конфигурация/ивенты — как принято в вашей настройке).
2. Создайте Trigger:
  - либо `All Pages` (просто для первой проверки)
  - либо `Custom Event` с именем `page_view` (предпочтительно для SPA).
3. При использовании `Custom Event` можно прокинуть параметры из dataLayer:
  - `page_location`, `page_path`, `page_title`

Примечание: пользовательские события (конверсии и т.п.) мы будем пушить из кода в `dataLayer`, а в GTM уже маппить на GA4 events.

## Yandex Metrica + Webvisor

Метрика — это отдельный сервис Яндекса. Webvisor — функция внутри Метрики.

Подключение можно сделать:
- **через GTM** (предпочтительно для централизованного управления тегами)
- или **напрямую** (скрипт Метрики в коде сайта)

Мы начинаем с варианта через GTM:
1. Создайте счётчик Метрики в Яндексе.
2. Включите Webvisor в настройках счётчика (если нужен).
3. В GTM добавьте tag Метрики (template или Custom HTML) и триггер:
  - `All Pages` или `Custom Event: page_view`.

## Search Console (Google) и Yandex Webmaster

Эти сервисы нужны для контроля индексации/ошибок и отправки sitemap. Они требуют **верификацию владения** доменом.

### Предпочтительный способ: DNS

Рекомендуемый путь — добавить DNS TXT запись у вашего доменного провайдера.
Плюсы:
- самый надёжный
- не зависит от деплоя и шаблонов
- не зависит от кэшей/SSR

Шаги:
1. В Search Console / Yandex Webmaster выберите способ верификации `DNS`.
2. Скопируйте TXT значение.
3. Добавьте TXT запись в DNS.
4. Дождитесь применения (обычно от минут до нескольких часов) и нажмите Verify.

### Запасной способ: meta-тег (через код)

Если DNS недоступен, можно верифицировать через meta-тег в `<head>`.
Для этого задайте переменные окружения:
- `NEXT_PUBLIC_GOOGLE_SITE_VERIFICATION` → `google-site-verification` meta
- `NEXT_PUBLIC_YANDEX_VERIFICATION` → `yandex-verification` meta

Код автоматически добавит эти значения в metadata (см. `apps/web/src/app/[locale]/layout.tsx`).

## Как приостановить аналитику

Есть два эквивалентных способа:
- Поставить `NEXT_PUBLIC_ENABLE_ANALYTICS=false`
- Или оставить `NEXT_PUBLIC_ENABLE_ANALYTICS=true`, но очистить `NEXT_PUBLIC_GTM_ID`.

В обоих случаях компонент аналитики не отрендерится, и внешние скрипты не будут загружены.

## Как запретить индексацию

1. Убедитесь, что `NEXT_PUBLIC_ALLOW_INDEXING=false`.
2. Проверьте:
   - `GET /robots.txt` возвращает `Disallow: /`
   - в HTML страниц присутствует `meta name="robots" content="noindex, nofollow"`

Примечание: запрет индексации **не должен** зависеть от аналитики.


### 1) Проверка GTM

1. Включите переменные:
  - `NEXT_PUBLIC_ENABLE_ANALYTICS=true`
  - `NEXT_PUBLIC_GTM_ID=GTM-XXXXXXX`
2. Откройте сайт и DevTools → Network:
  - должен быть запрос к `https://www.googletagmanager.com/gtm.js?id=...`
3. В DevTools → Console:
  - `window.dataLayer` существует
  - после переходов по сайту в `dataLayer` появляются события `page_view`

### 2) GTM Preview / Tag Assistant

1. В интерфейсе GTM нажмите Preview.
2. Подключитесь к локальному/стейджинг URL.
3. Убедитесь, что при загрузке страницы и при SPA-переходах:
  - срабатывают триггеры
  - отрабатывают теги (GA4/Метрика)

### 3) Проверка индексации (SEO)

Верифицируйте, что аналитика не влияет на индексацию:

- Если `NEXT_PUBLIC_ALLOW_INDEXING=false`:
  - `GET /robots.txt` → `Disallow: /`
  - HTML страниц содержит `meta robots: noindex, nofollow`
  - `sitemap.xml` не должен использоваться поисковиками (в идеале не публиковать на закрытом окружении)

- Если `NEXT_PUBLIC_ALLOW_INDEXING=true`:
  - `GET /robots.txt` → `Allow: /` + ссылка на sitemap
  - `GET /sitemap.xml` возвращает валидную sitemap
