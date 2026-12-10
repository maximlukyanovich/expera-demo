'use client'

import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import { useDismissible } from '@/lib/hooks/use-dismissible'
import { useFooterOverlap } from '@/lib/hooks/use-footer-overlap'

/**
 * Баннер согласия на использование cookies.
 * Фиксирован снизу по центру экрана.
 * Скрывается навсегда после нажатия кнопки (localStorage).
 *
 * Пока баннер шире промежутка между плавающими кнопками (поддержка справа,
 * демо-меню слева, size-12 на bottom-4 / sm:bottom-6), он стоит над ними:
 * иначе закрывает кнопки, и их нельзя нажать до согласия. С lg баннер
 * помещается между кнопками и опускается вниз. Над футером поднимается вместе
 * с кнопками (useFooterOverlap), поэтому взаимное расположение не ломается.
 */
export function CookieBanner() {
  const t = useTranslations('cookieBanner')
  const footerOverlap = useFooterOverlap()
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
      style={{ transform: `translateY(-${footerOverlap}px)` }}
      className="fixed bottom-18 left-1/2 z-50 flex w-[calc(100%-2rem)] max-w-2xl -translate-x-1/2 items-center gap-4 rounded-lg border border-border bg-surface-muted px-5 py-4 shadow-lg sm:bottom-20 lg:bottom-4"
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
