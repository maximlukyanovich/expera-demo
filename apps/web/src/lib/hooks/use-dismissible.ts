'use client'

import {
  useCallback,
  useSyncExternalStore,
} from 'react'

type StorageType = 'local' | 'session'

interface UseDismissibleOptions {
  storageKey: string
  storage: StorageType
}

interface UseDismissibleResult {
  isVisible: boolean
  dismiss: () => void
}

/**
 * Хук для управления видимостью закрываемых элементов (баннеры, подсказки и т.д.).
 *
 * storage: 'session' — скрывается до рефреша страницы
 * storage: 'local'   — скрывается навсегда (до очистки localStorage)
 *
 * Использует useSyncExternalStore для корректной работы с SSR:
 * serverSnapshot возвращает false → на сервере баннер скрыт, без hydration mismatch.
 */
export function useDismissible({
  storageKey,
  storage,
}: UseDismissibleOptions): UseDismissibleResult {
  const subscribe = useCallback((callback: () => void) => {
    // localStorage поддерживает события storage (cross-tab),
    // sessionStorage — нет, dismiss уведомляет вручную через dispatchEvent
    window.addEventListener('storage', callback)
    return () => window.removeEventListener('storage', callback)
  }, [])

  const getSnapshot = useCallback(() => {
    try {
      const store = storage === 'local' ? localStorage : sessionStorage
      return store.getItem(storageKey) !== 'dismissed'
    } catch {
      return true
    }
  }, [
    storageKey,
    storage
  ])

  const isVisible = useSyncExternalStore(
    subscribe,
    getSnapshot,
    // serverSnapshot: на сервере всегда скрыт → нет hydration mismatch
    () => false,
  )

  const dismiss = useCallback(() => {
    try {
      const store = storage === 'local' ? localStorage : sessionStorage
      store.setItem(storageKey, 'dismissed')
    } catch {
      // ничего не делаем при ошибке доступа к storage
    }
    // Уведомляем подписчиков (в т.ч. для sessionStorage, где нет нативных events)
    window.dispatchEvent(new Event('storage'))
  }, [
    storageKey,
    storage
  ])

  return {
    isVisible,
    dismiss,
  }
}
