'use client'

import { X } from 'lucide-react'
import { useTranslations } from 'next-intl'

import { useDismissible } from '@/lib/hooks/use-dismissible'

/**
 * Баннер демо-среды — показывает предупреждение о тестовых данных.
 * Рендерится только если NEXT_PUBLIC_DEMO_BANNER=true.
 * Закрывается до рефреша страницы (sessionStorage).
 */
export function DemoBanner() {
  const t = useTranslations('demoBanner')
  const {
    isVisible, dismiss
  } = useDismissible({
    storageKey: 'expera_demo_banner',
    storage: 'session',
  })

  if (process.env.NEXT_PUBLIC_DEMO_BANNER !== 'true' || !isVisible) {
    return null
  }

  return (
    <div
      role="status"
      aria-live="polite"
      className="relative flex items-center justify-center bg-amber-100 px-10 py-2 text-center text-sm text-amber-900 dark:bg-amber-900/30 dark:text-amber-200"
    >
      <span>{t('text')}</span>
      <button
        type="button"
        onClick={dismiss}
        aria-label={t('close')}
        className="absolute right-3 top-1/2 -translate-y-1/2 rounded p-1 opacity-70 transition-opacity hover:opacity-100 cursor-pointer"
      >
        <X className="size-4" />
      </button>
    </div>
  )
}
