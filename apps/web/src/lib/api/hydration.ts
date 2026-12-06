/**
 * Утилита для создания react-query хуков с поддержкой SSR hydration
 *
 * Стратегия:
 * - При первом рендере (reload/SSR): данные приходят с сервера как initialData
 * - При клиентской навигации: можно использовать refetch() или enabled для догрузки
 * - Skeleton показывается только при isLoading && !data (т.е. когда данных ещё нет)
 */

export type HydrationOptions<T> = {
  /** Данные с сервера (SSR) */
  initialData?: T
  /** Включить автоматический fetch (по умолчанию true если нет initialData) */
  enabled?: boolean
}

/**
 * Определяет, нужен ли skeleton loader
 *
 * Правило: показываем skeleton только если:
 * - query в состоянии loading
 * - И у нас ещё нет никаких данных (ни с сервера, ни с клиента)
 */
export function shouldShowSkeleton<T>(
  isLoading: boolean,
  data: T | undefined
): boolean {
  return isLoading && !data
}

/**
 * Определяет, нужен ли refetch при mount (например, после клиентской навигации)
 *
 * Используйте это если хотите:
 * - SSR на первом рендере (initialData передана)
 * - Client-side refetch на последующих навигациях (без блокировки перехода)
 */
export function shouldRefetchOnMount(hasInitialData: boolean): boolean {
  // Если данных нет — обычный fetch
  // Если данные есть — не рефетчим автоматически (опционально можно добавить логику по времени)
  return !hasInitialData
}
