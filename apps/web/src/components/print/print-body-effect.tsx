'use client'

import { useEffect } from 'react'

/**
 * Устанавливает data-print-page на body, чтобы CSS скрыл AppHeader/AppFooter.
 * Используется всеми print-страницами через (print)/layout.tsx.
 * Сбрасывается при размонтировании (уход со страницы).
 */
export function PrintBodyEffect() {
  useEffect(() => {
    document.body.dataset.printPage = 'true'

    return () => {
      delete document.body.dataset.printPage
    }
  }, [])

  return null
}
