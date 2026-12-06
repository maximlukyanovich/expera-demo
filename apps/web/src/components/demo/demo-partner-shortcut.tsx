'use client'

import { Loader2 } from 'lucide-react'
import { useTranslations } from 'next-intl'

import {
  usePathname, useRouter
} from '@/i18n/navigation'
import { Button } from '@/components/ui/button'
import {
  DemoMenuCardText, demoMenuCardClassName
} from '@/components/demo/demo-menu-item'
import { ApiError } from '@/lib/api/api-error'
import { useDemoPartnerLink } from '@/lib/api/use-demo'
import { cn } from '@/lib/utils'

// Страница сертификата и её подстраницы (печать, отзыв) — путь без локали.
const CERTIFICATE_PATH = /^\/certificates\/([0-9a-fA-F-]{36})(?:\/|$)/

type Props = {
  onNavigate: () => void
}

/**
 * Контекстный пункт «Партнёр»: на странице сертификата открывает кабинет
 * партнёра по его активации. Ссылку с токеном партнёр получает по email, а на
 * демо письма не уходят — поэтому токен выпускает демо-эндпоинт.
 */
export function DemoPartnerShortcut({ onNavigate }: Props) {
  const t = useTranslations('demo.menu.items.partnerShortcut')
  const pathname = usePathname()
  const router = useRouter()
  const partnerLink = useDemoPartnerLink()
  const publicId = CERTIFICATE_PATH.exec(pathname)?.[1]

  if (!publicId) {
    // Недоступный пункт — пунктирная рамка и без шеврона, чтобы не читался как переход.
    return (
      <li className="rounded-[var(--radius-md)] border border-dashed border-border px-3 py-2">
        <span className="block text-sm font-medium leading-snug text-muted-foreground">{t('title')}</span>
        <span className="mt-0.5 block text-xs leading-snug text-muted-foreground">{t('unavailable')}</span>
      </li>
    )
  }

  const errorText = partnerLink.error
    ? (partnerLink.error instanceof ApiError && partnerLink.error.status === 409 ? t('notActivated') : t('error'))
    : null

  const openDashboard = () => {
    partnerLink.mutate(publicId, {
      onSuccess: ({ path }) => {
        onNavigate()
        router.push(path)
      },
    })
  }

  return (
    <li>
      <Button
        type="button"
        variant="ghost"
        disabled={partnerLink.isPending}
        onClick={openDashboard}
        className={cn(demoMenuCardClassName, 'h-auto whitespace-normal font-normal hover:text-foreground')}
      >
        <span className="block w-full">
          <DemoMenuCardText title={t('title')} description={t('description')} />
        </span>
        {partnerLink.isPending ? (
          <Loader2 aria-hidden="true" className="absolute right-3 bottom-2 size-3.5 animate-spin" />
        ) : null}
      </Button>
      {errorText ? (
        <p role="alert" className="px-1 pt-1 text-xs text-destructive">{errorText}</p>
      ) : null}
    </li>
  )
}
