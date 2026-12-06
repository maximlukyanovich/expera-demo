import {
  Mail, Phone
} from 'lucide-react'

import {
  TelegramIcon, WhatsappIcon
} from '@/components/icons'
import { AppLink } from '@/components/ui/app-link'
import { SocialLink } from '@/components/ui/social-link'
import { cn } from '@/lib/utils'

type Props = {
  title: string
  emailLabel: string
  email: string
  phoneLabel: string
  phone: string
  telegramUrl: string
  telegramLabel: string
  whatsappUrl: string
  whatsappLabel: string
  className?: string
}

/**
 * Контакты для партнёров. Адрес, телефон и ссылки на мессенджеры приходят из
 * env — того же источника, что и на `/contacts`, чтобы реквизиты не расходились
 * между страницами. Каждая строка рендерится, только если значение задано.
 */
export function PartnersContactsCard({
  title,
  emailLabel,
  email,
  phoneLabel,
  phone,
  telegramUrl,
  telegramLabel,
  whatsappUrl,
  whatsappLabel,
  className
}: Props) {
  const hasMessengers = Boolean(telegramUrl || whatsappUrl)

  return (
    <div
      className={cn(
        'flex h-full flex-col rounded-lg border border-border bg-card p-5 shadow-(--elevation-1)',
        className
      )}
    >
      <p className="text-xs font-semibold uppercase tracking-wide text-muted-foreground">
        {title}
      </p>

      <ul className="mt-3 flex flex-col gap-3 text-sm">
        <li className="flex items-center gap-2">
          <Mail className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
          <span className="text-muted-foreground">{emailLabel}:</span>
          <AppLink href={`mailto:${email}`}>{email}</AppLink>
        </li>

        {phone ? (
          <li className="flex items-center gap-2">
            <Phone className="size-4 shrink-0 text-muted-foreground" aria-hidden="true" />
            <span className="text-muted-foreground">{phoneLabel}:</span>
            <AppLink href={`tel:${phone.replace(/\s+/g, '')}`}>{phone}</AppLink>
          </li>
        ) : null}
      </ul>

      {hasMessengers ? (
        <div className="mt-4 flex flex-wrap items-center gap-x-5 gap-y-2 text-sm">
          {telegramUrl ? (
            <SocialLink href={telegramUrl} icon={<TelegramIcon className="size-4" />}>
              {telegramLabel}
            </SocialLink>
          ) : null}
          {whatsappUrl ? (
            <SocialLink href={whatsappUrl} icon={<WhatsappIcon className="size-4" />}>
              {whatsappLabel}
            </SocialLink>
          ) : null}
        </div>
      ) : null}
    </div>
  )
}
