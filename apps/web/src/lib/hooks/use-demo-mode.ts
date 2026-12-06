'use client'

import {
  useEffect,
  useState,
} from 'react'

import { isDemoSite } from '@/lib/demo-site'

const DEMO_MODE_KEY = 'expera_demo_mode'

/**
 * Режим демо: скрывает технические/тестовые блоки UI во время показа приложения.
 *
 * Активация (любым способом):
 *   - URL-параметр ?demo=1  →  сохраняет флаг в localStorage
 *   - Напрямую в DevTools: localStorage.setItem('expera_demo_mode', '1')
 *
 * На демо-стенде (NEXT_PUBLIC_DEMO_MODE=true) режим включён всегда.
 *
 * Деактивация:
 *   - URL-параметр ?demo=0  →  удаляет флаг из localStorage
 *   - Напрямую в DevTools: localStorage.removeItem('expera_demo_mode')
 */
export function useDemoMode(): boolean {
  const [isDemoMode] = useState<boolean>(() => {
    if (isDemoSite) return true
    try {
      const url = new URL(window.location.href)
      const demoParam = url.searchParams.get('demo')

      if (demoParam === '1') {
        localStorage.setItem(DEMO_MODE_KEY, '1')
        return true
      }

      if (demoParam === '0') {
        localStorage.removeItem(DEMO_MODE_KEY)
        return false
      }

      return localStorage.getItem(DEMO_MODE_KEY) === '1'
    } catch {
      return false
    }
  })

  // Убираем ?demo из URL после обработки, не трогая историю
  useEffect(() => {
    const url = new URL(window.location.href)
    if (url.searchParams.has('demo')) {
      url.searchParams.delete('demo')
      window.history.replaceState(null, '', url.toString())
    }
  }, [])

  return isDemoMode
}
