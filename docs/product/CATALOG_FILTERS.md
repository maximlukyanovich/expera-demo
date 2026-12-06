# Фильтрация и отображение каталога услуг

Актуальная спецификация страницы каталога после перехода на теги (M2M).

## Текущее поведение

- Фильтрация работает без full page reload: URL обновляется client-side, список подгружается через React Query.
- SSR остаётся для первой загрузки каталога; дальнейшие изменения фильтров выполняются на клиенте.
- Индексируется только базовый каталог без query-параметров; фильтрованные состояния имеют canonical на базовый URL и `noindex, follow`.


### Основные
1. **Поиск** (`search`) — по названию/описанию.
2. **Категории** (`category`/`categories`) — мультиселект по slug.
3. **Теги** (`tags`) — мультиселект по slug, логика OR.
4. **Цена** (`price_min`, `price_max`) — диапазон в GEL.

### Дополнительные
5. **Город** (`city`) — мультиселект (tbilisi, batumi).
6. **Языки** (`languages`) — мультиселект (`ru`, `en`, `ka`).
7. **Количество человек** (`person_count`) — мультиселект (`1`, `2`, `3+` через значение `3`).
8. **Доступность** (`availability`) — `year_round` или `seasonal`.
9. **Сезоны** (`seasons`) — мультиселект (`winter`, `spring`, `summer`, `autumn`).

### Сортировка и загрузка
- **Сортировка** (`ordering`): `-created_at` (по умолчанию), `price`, `-price`, `-reviews_count`.
- **Пагинация** (`page`) с кнопкой «Загрузить ещё».

## Категории, подкатегории, теги

- `Category` остаётся основной структурой и SEO-скелетом каталога.
- `Subcategory` сохраняется в БД и админке, но **не используется в публичных фильтрах каталога**.
- `Tag` используется как кросс-категорийная тематика и участвует в публичной фильтрации.
- Сезонность остаётся отдельной осью фильтрации и не смешивается с тегами.

## Архитектура

1. `apps/web/src/app/[locale]/catalog/page.tsx` — SSR первой страницы и первичных данных.
2. `apps/web/src/components/catalog/catalog-content.tsx` — источник состояния фильтров, синхронизация с URL.
3. `apps/web/src/lib/api/use-catalog.ts` — React Query-хуки для категорий, тегов и списка услуг.
4. `apps/web/src/lib/api/gifts-api.ts` — клиент API-контрактов.
5. `apps/api/catalog/filters.py` — серверная фильтрация (django-filter).


### Список услуг
- `GET /api/catalog/experiences/`
- Поддерживаемые query-параметры:
  - `search`
  - `category` (legacy), `categories`
  - `tags`
  - `price_min`, `price_max`
  - `city`
  - `languages`
  - `person_count`
  - `availability`, `seasons`
  - `ordering`
  - `page`

### Список тегов
- `GET /api/catalog/tags/`
- Поддерживаемые query-параметры:
  - `is_active` (по умолчанию отдаём активные для публичного UI)

## Правила UX

- Заголовок, описание и панель фильтров остаются видимыми во время загрузки данных.
- Скелетоны показываются только в области списка результатов.
- Активные фильтры отображаются бейджами с точечным сбросом.
- Есть общий сброс всех фильтров.
- На мобильных фильтры открываются в overlay-панели.

## Канонические URL-параметры

```text
/catalog?
  search=spa
  &categories=sea,active
  &tags=romantic,for_two
  &price_min=100
  &price_max=450
  &city=tbilisi
  &languages=ru,en
  &person_count=2
  &availability=seasonal
  &seasons=summer,autumn
  &ordering=-reviews_count
  &page=2
```

## Примечания по совместимости

- Параметр `category` сохранён как backward-compatible для одиночной категории.
- Для множественного выбора категорий используется `categories`.
- Публичный UI больше не строит фильтрацию по `subcategories`.
