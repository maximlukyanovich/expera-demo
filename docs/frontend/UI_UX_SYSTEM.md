# UI/UX система (web)

Цель: аккуратный «премиальный» интерфейс и анимации/переходы уровня Vue/Nuxt+Vuetify, но в Next.js (App Router) + shadcn/ui + Tailwind + Radix + Framer Motion.

## Принципы
- shadcn/ui используем как примитивы (Button/Card/Dialog/DropdownMenu/Tabs), внешний вид — наш.
- В UI избегаем статичных цветов Tailwind-палитры там, где должны работать семантические токены темы (см. docs/architecture/CONVENTIONS.md).
- Везде одинаковые тайминги/ easing, без «резких» скачков layout: фиксируем aspect-ratio, используем skeleton.

## Дизайн-токены
Токены задаются в apps/web/src/app/globals.css.

### Радиусы
Компактная шкала (12–16px):
- `--radius-sm`: 12px
- `--radius-md`: 14px
- `--radius-lg`: 16px

Практика:
- Базовые карточки: `rounded-[var(--radius-lg)]`
- Контейнеры/панели: `rounded-[var(--radius-md)]`
- Мелкие элементы: `rounded-[var(--radius-sm)]`

### Elevation (тени)
2–3 уровня «мягкой» глубины (используем через `shadow-[var(--elevation-*)]`):
- `--elevation-1`: карточка в покое
- `--elevation-2`: hover / active (поднятие)
- `--elevation-3`: редкие крупные слои (hero/overlay)

### Motion (тайминги и easing)
Единые параметры в apps/web/src/lib/motion.ts.

Рекомендация:
- Hover/micro: 160–220ms, `ease-out`
- Page transitions: ~220ms, cubic-bezier близкий к `easeOutQuint`

### Контейнер
- `mx-auto w-full max-w-6xl px-4 md:px-6`

### Сетка карточек
- `grid gap-4 sm:grid-cols-2 lg:grid-cols-3`

## Карточка события (EventCard)
Требования:
- Большая картинка с фиксированным aspect ratio
- Градиентный overlay поверх изображения
- Hover: elevation + лёгкий scale

Рекомендуемые классы (ориентир):
- wrapper: `group overflow-hidden rounded-lg border border-border bg-card shadow-(--elevation-1) transition-all duration-200 ease-out hover:-translate-y-0.5 hover:shadow-(--elevation-2)`
- media: `relative aspect-16/10 overflow-hidden`
- transform-wrapper: `absolute inset-0 transition-transform duration-300 ease-out group-hover:scale-[1.03]` + inline style `{ transform: 'translateZ(0)', backfaceVisibility: 'hidden', willChange: 'transform' }`
- img: `fill object-cover`
- overlay: `absolute inset-x-0 -bottom-2 top-0 bg-linear-to-t from-black/55 via-black/20 to-transparent`

**Важно для градиента**: чтобы избежать артефактов при трансформации (светлая полоска на границе), изображение и градиент должны быть обёрнуты в единый контейнер с трансформацией. GPU-оптимизация (`translateZ(0)`, `backfaceVisibility: hidden`, `willChange: transform`) обеспечивает плавный рендеринг.

## Переходы между страницами (Next App Router)
Реализация:
- app/[locale]/template.tsx → обёртка `PageTransition`
- Внутри `AnimatePresence mode="wait"` + `motion.main` с `key={pathname}`

Эффект по умолчанию:
- enter: fade + небольшое смещение вниз
- exit: fade + небольшое смещение вверх

Учитываем `prefers-reduced-motion`.

## Skeleton-loading
- Для карточек и страниц: `Skeleton` (ui-primitive) + специализированные layout-скелеты.
- Запрещаем layout jump: фиксируем высоты и aspect.

## Коммуникация точки невозврата (сертификаты)
Цель: донести преимущество «можно менять до активации» и корректно предупредить об ограничении.

Правила:
- Термин фиксирован: «Активировать сертификат».
- Подача ограничений — спокойная, без юридического тона.
- Основной месседж: «До активации вы можете свободно менять услугу».
- Предупреждение: «После активации услуга фиксируется; изменить её будет невозможно».

Где показываем:
- страница сертификата (до активации)
- текст под кнопкой «Активировать сертификат»
- модалка подтверждения активации
- при необходимости — info-tooltip рядом с ключевыми элементами
