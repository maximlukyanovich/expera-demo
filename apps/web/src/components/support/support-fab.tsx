'use client'

import {
  ArrowRight, MessageCircleQuestionMark
} from 'lucide-react'
import { useTranslations } from 'next-intl'
import { usePathname } from 'next/navigation'
import { useState } from 'react'

import { Link } from '@/i18n/navigation'
import {
  TelegramIcon, WhatsappIcon
} from '@/components/icons'
import { SupportResponseNote } from '@/components/support/support-response-note'
import { FloatingActionButton } from '@/components/ui/floating-action-button'
import { useFooterOverlap } from '@/lib/hooks/use-footer-overlap'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'

// Пути, на которых FAB не показываем (фокусированные флоу + страница
// контактов, где кнопка дублирует блок «Способы связи»).
const HIDDEN_PATHS = [
  '/checkout',
  '/certificate/activate',
  '/partner/',
  '/certificates/',
  '/contacts',
]

// Плавающая кнопка поддержки: fixed в правом нижнем углу viewport, над футером
// поднимается вверх (useFooterOverlap).
export function SupportFab() {
  const t = useTranslations('support.fab')
  const pathname = usePathname()
  const footerOverlap = useFooterOverlap()
  const [
    isOpen,
    setIsOpen
  ] = useState(false)

  const close = () => setIsOpen(false)

  if (HIDDEN_PATHS.some((path) => pathname.includes(path))) {
    return null
  }

  const telegramUrl = process.env.NEXT_PUBLIC_CONTACT_TELEGRAM_URL ?? ''
  const whatsappUrl = process.env.NEXT_PUBLIC_CONTACT_WHATSAPP_URL ?? ''
  const hasMessengers = Boolean(telegramUrl || whatsappUrl)

  return (
    <div
      style={{ transform: `translateY(-${footerOverlap}px)` }}
      className="fixed bottom-4 right-4 z-40 sm:bottom-6 sm:right-6"
    >
      <div className="pointer-events-auto">
        <Popover open={isOpen} onOpenChange={setIsOpen}>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <PopoverTrigger asChild>
                  <FloatingActionButton
                    aria-label={t('ariaLabel')}
                    icon={<MessageCircleQuestionMark aria-hidden="true" />}
                  />
                </PopoverTrigger>
              </TooltipTrigger>
              {/* Тултип появляется слева от кнопки, чтобы не вылезать за край viewport */}
              <TooltipContent side="left" sideOffset={8}>
                {t('ariaLabel')}
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
          <PopoverContent
            align="end"
            sideOffset={12}
            className="w-72 space-y-3 bg-surface-muted"
          >
            <div>
              <p className="text-sm font-semibold text-foreground">{t('title')}</p>
              <SupportResponseNote className="mt-1" />
            </div>

            {hasMessengers ? (
              <div className="flex flex-col gap-2">
                {telegramUrl ? (
                  <a
                    href={telegramUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={close}
                    className="inline-flex items-center gap-2 rounded-md border border-border bg-surface-muted px-3 py-2 text-sm text-foreground transition-colors hover:bg-muted"
                  >
                    <TelegramIcon size={20} />
                    <span>{t('telegram')}</span>
                  </a>
                ) : null}
                {whatsappUrl ? (
                  <a
                    href={whatsappUrl}
                    target="_blank"
                    rel="noopener noreferrer"
                    onClick={close}
                    className="inline-flex items-center gap-2 rounded-md border border-border bg-surface-muted px-3 py-2 text-sm text-foreground transition-colors hover:bg-muted"
                  >
                    <WhatsappIcon size={20} />
                    <span>{t('whatsapp')}</span>
                  </a>
                ) : null}
              </div>
            ) : null}

            <Link
              href="/contacts"
              onClick={close}
              className="inline-flex w-full items-center justify-between rounded-md border border-border px-3 py-2 text-sm font-medium text-foreground transition-colors hover:bg-muted"
            >
              <span>{t('contacts')}</span>
              <ArrowRight className="size-4" aria-hidden="true" />
            </Link>
          </PopoverContent>
        </Popover>
      </div>
    </div>
  )
}
