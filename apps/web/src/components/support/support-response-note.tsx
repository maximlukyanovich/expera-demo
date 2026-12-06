import { useTranslations } from 'next-intl'

import { cn } from '@/lib/utils'

// Часы работы поддержки — единый источник для всех мест, где показываем
// доступность поддержки (страница контактов, плавающая кнопка поддержки).
const SUPPORT_HOURS = {
  from: '10:00',
  to: '18:00',
  timezone: 'GET'
} as const

type Props = {
  className?: string
}

/**
 * Блок доступности поддержки: время ответа + часы работы.
 * Используется на странице контактов и в плавающей кнопке поддержки (FAB).
 *
 * В строке часов работы перенос идёт между лейблом и значением: значение
 * («Monday–Friday, 10:00–18:00 (GET)») держится цельным (`whitespace-nowrap`),
 * поэтому в узких контейнерах оно переносится на новую строку целиком,
 * а не рвётся посередине.
 */
export function SupportResponseNote({ className }: Props) {
  const t = useTranslations('contacts.channels')

  return (
    <div className={cn('space-y-1 text-xs text-muted-foreground', className)}>
      <p>
        <span>{t('supportHoursLabel')}</span>{' '}
        <span className="whitespace-nowrap">
          {t('supportHoursValue', SUPPORT_HOURS)}
        </span>
      </p>
      <p>{t('respondWithin')}</p>
    </div>
  )
}
