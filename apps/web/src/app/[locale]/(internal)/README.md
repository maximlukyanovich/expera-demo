# (internal) — системные страницы для разработки

Роутинговая группа `(internal)` содержит страницы, доступные **только локально** (`NODE_ENV === 'development'`). В production все маршруты возвращают 404.

## Структура

```
(internal)/
  layout.tsx              ← guard: notFound() в production
  (print-pages)/
    layout.tsx            ← PrintBodyEffect + PrintToolbar
    print/
      how-expera-works/   ← /{locale}/print/how-expera-works
      partner-pitch/      ← /{locale}/print/partner-pitch
  dev/
    layout.tsx            ← только скрытие AppHeader/AppFooter
    brand-splash/         ← /{locale}/dev/brand-splash
```


### `(print-pages)` — страницы для печати / PDF-экспорта

Отображают минимальный тулбар (переключатель языка + «Распечатать»).
CSS `@page { size: A4 portrait; margin: 12mm 15mm; }` применяется глобально.

| URL | Назначение |
|-----|------------|
| `/{locale}/print/how-expera-works` | Объяснение принципа работы Expera для получателей |
| `/{locale}/print/partner-pitch` | Питч-лист для потенциальных партнёров |

Переводы под ключом `print.*` в `messages/{locale}.json`.
Исключение — `print/partner-pitch`: он читает `partners.*`, общий с публичной
страницей `/partners`, чтобы раздатка и сайт не разъезжались. Контакты обе
берут из env (`NEXT_PUBLIC_CONTACT_PARTNERS_EMAIL`, `NEXT_PUBLIC_CONTACT_PHONE`).

### `dev/` — вспомогательные dev-страницы

Страницы без toolbar, полезные для разработки, скриншотов и проверки темы.

| URL | Назначение |
|-----|------------|
| `/{locale}/dev/brand-splash` | Логотип и название Expera на весь экран с фирменным градиентом |


### Print-страница (для печати/PDF)
1. Создать `(print-pages)/print/{page-name}/page.tsx`
2. Создать компоненты в `src/components/print/{page-name}/`
3. Добавить переводы под `print.{camelCaseName}` во все три `messages/`

### Dev-страница (вспомогательная)
1. Создать `dev/{page-name}/page.tsx`
2. AppHeader/AppFooter уже скрыты через `dev/layout.tsx`
