'use client'

import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import { useDismissible } from '@/lib/hooks/use-dismissible'

/**
 * Баннер согласия на использование cookies.
 * Фиксирован снизу по центру экрана.
 * Скрывается навсегда после нажатия кнопки (localStorage).
 */
export function CookieBanner() {
  const t = useTranslations('cookieBanner')
  const {
    isVisible, dismiss
  } = useDismissible({
    storageKey: 'expera_cookie_consent',
    storage: 'local',
  })

  if (!isVisible) {
    return null
  }

  return (
    <div
      role="dialog"
      aria-label={t('ariaLabel')}
      className="fixed bottom-4 left-1/2 z-50 flex w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 items-center gap-4 rounded-lg border border-border bg-surface-muted px-5 py-4 shadow-lg"
    >
      <p className="flex-1 text-sm text-surface-muted-foreground">{t('text')}</p>
      <Button
        size="sm"
        onClick={dismiss}
        className="shrink-0"
      >
        {t('accept')}
      </Button>
    </div>
  )
}
