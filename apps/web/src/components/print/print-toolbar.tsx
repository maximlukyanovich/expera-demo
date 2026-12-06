'use client'

import { Printer } from 'lucide-react'
import { useTranslations } from 'next-intl'
import { usePathname } from 'next/navigation'

import { Button } from '@/components/ui/button'
import { locales } from '@/i18n/routing'

/**
 * Тулбар для print-страниц: переключатель языка + кнопка печати.
 * Скрыт при печати (print:hidden).
 *
 * `sticky`, а не `fixed`: страницы локали обёрнуты в PageTransition, а он
 * ставит `filter`/`will-change: transform` — такой предок создаёт containing
 * block, и `fixed` начинает считаться от него, а не от вьюпорта (панель
 * съезжала вниз и ложилась на заголовок документа). Sticky к этому нечувствителен
 * и вдобавок занимает место в потоке, так что компенсировать её отступом не нужно.
 */
export function PrintToolbar() {
  const t = useTranslations('print.toolbar')
  const pathname = usePathname()

  // Заменяем текущую локаль в пути для формирования ссылок переключения языка.
  // Путь имеет вид /ru/print/... → берём сегменты после первого
  const segments = pathname.split('/')
  const pathWithoutLocale = segments.slice(2).join('/')

  return (
    <div className="print:hidden sticky top-0 z-50 flex items-center justify-between gap-3 border-b border-[#e4e4e7] bg-white px-4 py-2 shadow-sm">
      <div className="flex items-center gap-1">
        {locales.map((locale) => {
          const href = `/${locale}/${pathWithoutLocale}`
          const isCurrent = segments[1] === locale

          return (
            <a
              key={locale}
              href={href}
              className={[
                'rounded px-2.5 py-1 text-xs font-medium uppercase transition-colors',
                isCurrent
                  ? 'bg-[#0a0a0b] text-white'
                  : 'text-[#48484e] hover:bg-[#f4f4f5]',
              ].join(' ')}
            >
              {locale}
            </a>
          )
        })}
      </div>

      <Button
        size="sm"
        onClick={() => window.print()}
        className="gap-1.5"
      >
        <Printer className="size-3.5" />
        {t('printButton')}
      </Button>
    </div>
  )
}
