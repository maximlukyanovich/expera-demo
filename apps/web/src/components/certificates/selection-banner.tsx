'use client'

import {
  useEffect,
  useRef,
} from 'react'
import { useTranslations } from 'next-intl'
import {
  X,
  ArrowLeft,
} from 'lucide-react'

import { Button } from '@/components/ui/button'

type Props = {
  certificateBalance: number
  selectedServicePrice?: number
  selectedServiceName?: string
  onCancel: () => void
  onBackToCertificate: () => void
  className?: string
}

/**
 * Липкий баннер для режима выбора услуги
 * Показывает баланс сертификата, цену услуги и остаток
 */
export function SelectionBanner({
  certificateBalance,
  selectedServicePrice,
  selectedServiceName,
  onCancel,
  onBackToCertificate,
  className = '',
}: Props) {
  const t = useTranslations('selection.banner')
  const bannerRef = useRef<HTMLDivElement | null>(null)

  useEffect(() => {
    const element = bannerRef.current
    if (!element) {
      return
    }

    const updateHeight = () => {
      const height = element.offsetHeight
      document.documentElement.style.setProperty('--selection-banner-height', `${height}px`)
    }

    updateHeight()

    let observer: ResizeObserver | null = null
    if (typeof ResizeObserver !== 'undefined') {
      observer = new ResizeObserver(updateHeight)
      observer.observe(element)
    }

    window.addEventListener('resize', updateHeight)

    return () => {
      observer?.disconnect()
      window.removeEventListener('resize', updateHeight)
      document.documentElement.style.setProperty('--selection-banner-height', '0px')
    }
  }, [])

  const remainder =
    selectedServicePrice !== undefined
      ? certificateBalance - selectedServicePrice
      : certificateBalance

  const isInsufficient = remainder < 0

  return (
    <div
      ref={bannerRef}
      className={`sticky top-(--app-header-height) z-40 border-b border-border bg-background/95 shadow-(--elevation-2) backdrop-blur supports-backdrop-filter:bg-background/80 ${className}`}
    >
      <div className="container mx-auto max-w-7xl px-4 py-4">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          {/* Левая часть: информация о балансе */}
          <div className="flex flex-col gap-2">
            <h2 className="text-sm font-semibold text-foreground md:text-base">
              {t('title')}
            </h2>

            <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
              {/* Баланс сертификата */}
              <div className="flex items-center gap-2">
                <span className="text-muted-foreground">{t('balance')}</span>
                <span className="font-semibold text-foreground">
                  ₾{certificateBalance}
                </span>
              </div>

              {/* Цена выбранной услуги */}
              {selectedServicePrice !== undefined && selectedServiceName && (
                <>
                  <span className="text-muted-foreground">−</span>
                  <div className="flex items-center gap-2">
                    <span className="text-muted-foreground">{t('price')}</span>
                    <span className="font-semibold text-foreground">
                      ₾{selectedServicePrice}
                    </span>
                  </div>
                </>
              )}

              {/* Остаток */}
              {selectedServicePrice !== undefined && (
                <>
                  <span className="text-muted-foreground">=</span>
                  <div className="flex items-center gap-2">
                    <span className="text-muted-foreground">
                      {t('remainder')}
                    </span>
                    <span
                      className={`font-semibold ${
                        isInsufficient
                          ? 'text-destructive'
                          : 'text-green-600 dark:text-green-400'
                      }`}
                    >
                      ₾{remainder}
                    </span>
                  </div>
                </>
              )}

              {/* Предупреждение о недостаточных средствах */}
              {isInsufficient && (
                <div className="w-full text-sm font-medium text-destructive md:w-auto">
                  {t('insufficient')}
                </div>
              )}
            </div>
          </div>

          {/* Правая часть: кнопки действий */}
          <div className="flex items-center gap-2">
            {/* Кнопка "Вернуться к сертификату" */}
            <Button
              variant="outline"
              size="sm"
              onClick={onBackToCertificate}
              className="gap-2"
            >
              <ArrowLeft className="h-4 w-4" />
              <span className="hidden sm:inline">{t('backToCertificate')}</span>
              <span className="sm:hidden">
                <ArrowLeft className="h-4 w-4" />
              </span>
            </Button>

            {/* Кнопка "Отменить" (крестик) */}
            <Button
              variant="ghost"
              size="sm"
              onClick={onCancel}
              className="gap-2"
              aria-label={t('cancel')}
            >
              <X className="h-4 w-4" />
              <span className="hidden sm:inline">{t('cancel')}</span>
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}

export function SelectionBannerSkeleton() {
  return (
    <div className="sticky top-(--app-header-height) z-40 border-b border-border bg-background/95 shadow-(--elevation-2) backdrop-blur supports-backdrop-filter:bg-background/80">
      <div className="container mx-auto max-w-7xl px-4 py-4">
        <div className="flex flex-col gap-4 md:flex-row md:items-center md:justify-between">
          <div className="flex flex-col gap-2">
            <div className="h-4 w-40 animate-pulse rounded bg-muted" />
            <div className="flex flex-wrap items-center gap-x-4 gap-y-2">
              <div className="h-4 w-32 animate-pulse rounded bg-muted" />
              <div className="h-4 w-28 animate-pulse rounded bg-muted" />
              <div className="h-4 w-24 animate-pulse rounded bg-muted" />
            </div>
          </div>
          <div className="flex items-center gap-2">
            <div className="h-8 w-40 animate-pulse rounded-md bg-muted" />
            <div className="h-8 w-10 animate-pulse rounded-md bg-muted" />
          </div>
        </div>
      </div>
    </div>
  )
}
