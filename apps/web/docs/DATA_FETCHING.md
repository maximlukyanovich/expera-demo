# Data Fetching Strategy

Этот проект использует гибридную стратегию фетчинга данных: **SSR на первом рендере** + **клиентский refetch при навигации**.

## Принципы

1. **SSR по умолчанию**: при прямом заходе на страницу (reload/открытие ссылки) данные фетчатся на сервере
2. **Не блокируем навигацию**: при клиентской навигации переход происходит мгновенно, данные подгружаются после
3. **Skeleton только при необходимости**: показываем loader только когда данных ещё нет (не при каждом refetch)
4. **React Query для state management**: кеширование, инвалидация, оптимистичные обновления


### API Client (`src/lib/api/`)

- `api-base-url.ts` — получение базового URL API из env
- `api-error.ts` — типизированный класс ошибок
- `fetch-json.ts` — базовая функция для HTTP-запросов с обработкой ошибок
- `gifts-api.ts` — типизированные функции для работы с API (используют типы из `@gifts/types`)

### React Query Hooks (`src/lib/api/`)

- `use-catalog.ts` — хуки для каталога услуг и категорий
- `use-certificates.ts` — хуки для работы с сертификатами (queries + mutations)
- `hydration.ts` — утилиты для SSR hydration стратегии

### Провайдеры (`src/components/providers/`)

- `react-query-provider.tsx` — обёртка `QueryClientProvider` с настройками


### 1. Server Component (page.tsx)

Фетчим данные на сервере и передаём как `initialData`:

```tsx
import { getExperiences, getCategories } from '@/lib/api/gifts-api'
import { CatalogContent } from '@/components/catalog/catalog-content'

export default async function CatalogPage({ params, searchParams }) {
  const { locale } = await params
  const { category } = await searchParams

  // SSR: фетчим данные на сервере
  const categories = await getCategories()
  const experiences = await getExperiences({ category })

  return (
    <CatalogContent
      locale={locale}
      category={category}
      initialCategories={categories}
      initialExperiences={experiences}
    />
  )
}
```

### 2. Client Component (content.tsx)

Используем React Query хуки с `initialData` от сервера:

```tsx
'use client'

import { useCategories, useExperiences } from '@/lib/api/use-catalog'
import { shouldShowSkeleton } from '@/lib/api/hydration'

export function CatalogContent({ initialCategories, initialExperiences, category }) {
  // Хуки с SSR hydration
  const categoriesQuery = useCategories({ initialData: initialCategories })
  const experiencesQuery = useExperiences({ category }, { initialData: initialExperiences })

  const categories = categoriesQuery.data ?? []
  const experiences = experiencesQuery.data ?? []

  // Skeleton только если данных нет
  const showSkeleton = shouldShowSkeleton(
    experiencesQuery.isLoading,
    experiencesQuery.data
  )

  if (showSkeleton) {
    return <Skeleton />
  }

  return <div>{/* рендерим данные */}</div>
}
```

### 3. Mutations (создание/обновление данных)

Используем `useMutation` с автоматической инвалидацией кеша:

```tsx
import { useSelectCertificateExperience } from '@/lib/api/use-certificates'

function SelectExperienceButton({ certificateId, experienceSlug }) {
  const selectMutation = useSelectCertificateExperience(certificateId)

  const handleSelect = () => {
    selectMutation.mutate(experienceSlug, {
      onSuccess: () => {
        // Кеш сертификата автоматически инвалидируется
        console.log('Success!')
      },
    })
  }

  return (
    <button onClick={handleSelect} disabled={selectMutation.isPending}>
      {selectMutation.isPending ? 'Сохраняем...' : 'Выбрать'}
    </button>
  )
}
```

## Query Keys

Query keys используются для идентификации запросов в кеше React Query.

### Каталог (`catalogKeys` в `use-catalog.ts`)

```typescript
catalogKeys.categories()                    // ['catalog', 'categories']
catalogKeys.category('adventure')           // ['catalog', 'categories', 'adventure']
catalogKeys.experiences()                   // ['catalog', 'experiences']
catalogKeys.experiencesList({ category })   // ['catalog', 'experiences', 'list', { category }]
catalogKeys.experience('paragliding')       // ['catalog', 'experiences', 'paragliding']
```

### Сертификаты (`certificateKeys` в `use-certificates.ts`)

```typescript
certificateKeys.certificate(publicId)  // ['certificates', publicId]
```

## Настройки React Query

По умолчанию в `ReactQueryProvider`:

```typescript
{
  queries: {
    retry: 1,           // 1 попытка повтора при ошибке
    staleTime: 15_000,  // данные считаются свежими 15 секунд
  }
}
```

## Обработка ошибок

Все ошибки API оборачиваются в `ApiError` с полями:
- `status` — HTTP статус код
- `message` — текст ошибки
- `payload` — исходный response от сервера

```tsx
if (query.isError) {
  const error = query.error as ApiError
  console.error(`API Error: ${error.message} (${error.status})`)
}
```

## Типизация

Все типы генерируются из OpenAPI схемы:

```bash
pnpm types:generate
```

Типы импортируются из `@gifts/types` и используются в `gifts-api.ts`.
