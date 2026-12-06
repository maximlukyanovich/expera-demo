'use client'

import { useEffect } from 'react'

/**
 * Устанавливает data-dev-page на body, чтобы CSS скрыл AppHeader/AppFooter.
 * Аналог PrintBodyEffect, но без print-специфичных стилей для main.
 * Используется dev-страницами через (internal)/dev/layout.tsx.
 */
export function DevBodyEffect() {
  useEffect(() => {
    document.body.dataset.devPage = 'true'

    return () => {
      delete document.body.dataset.devPage
    }
  }, [])

  return null
}
