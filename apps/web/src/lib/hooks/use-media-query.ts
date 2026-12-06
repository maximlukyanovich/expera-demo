'use client'

import {
  useCallback,
  useSyncExternalStore,
} from 'react'

/**
 * Совпадает ли viewport с media query. На сервере — false (мобильный-first
 * разметка не зависит от результата до гидрации).
 */
export function useMediaQuery(query: string): boolean {
  const subscribe = useCallback((callback: () => void) => {
    const mediaQueryList = window.matchMedia(query)
    mediaQueryList.addEventListener('change', callback)
    return () => mediaQueryList.removeEventListener('change', callback)
  }, [query])

  return useSyncExternalStore(
    subscribe,
    () => window.matchMedia(query).matches,
    () => false,
  )
}
