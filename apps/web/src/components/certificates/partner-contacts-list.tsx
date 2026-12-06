'use client'

import {
  Link2, Mail, Phone
} from 'lucide-react'
import { useTranslations } from 'next-intl'

import {
  InstagramIcon, TelegramIcon, WhatsappIcon
} from '@/components/icons'
import { AppLink } from '@/components/ui/app-link'

export type PartnerContactType =
  | 'phone'
  | 'email'
  | 'telegram'
  | 'whatsapp'
  | 'instagram'
  | 'other'

// `type` в OpenAPI-схеме помечен опциональным (есть default на бэке),
// поэтому в payload он может приехать как undefined — нормализуем
// в `other` при отрисовке.
export type PartnerContactItem = {
  id: string
  type?: PartnerContactType
  label?: string | null
  // value опционален: для telegram/whatsapp/instagram он не хранится
  // вовсе, а для «other» допустим контакт только со ссылкой (без текста).
  value?: string | null
  link?: string | null
}

type Props = {
  contacts: readonly PartnerContactItem[]
  className?: string
}

/**
 * Список кастомных контактов партнёра, отображаемых клиенту.
 * Используется и в основной активации (`certificate-activate-panel`),
 * и в раскрывающемся блоке «Детали для активации» (`certificate-detail-content`).
 */
export function PartnerContactsList({
  contacts, className
}: Props) {
  const t = useTranslations('partner.contactType')

  if (!contacts.length) return null

  return (
    <ul className={className ?? 'mt-2 space-y-1.5'}>
      {contacts.map((contact) => {
        const type: PartnerContactType = contact.type ?? 'other'
        const label = (contact.label ?? '').trim() || t(type)
        const value = (contact.value ?? '').trim()
        const href = resolveContactHref(type, contact)
        // Если значения нет (tg/wa/ig — там его никогда нет; other — оператор
        // мог оставить только ссылку) — сам лейбл становится якорем.
        const renderAsLinkedLabel = !value && Boolean(href)
        return (
          <li key={contact.id} className="flex items-start gap-2">
            <span className="mt-0.5 inline-flex size-4 shrink-0 items-center justify-center text-muted-foreground">
              <ContactIcon type={type} />
            </span>
            <span className="min-w-0 flex-1 text-sm">
              {/* Иконка контакта уже стоит слева в строке, поэтому ↗ у внешних
                  ссылок не выводим (showExternalIcon=false). Внешняя/новая
                  вкладка определяется AppLink по href автоматически. */}
              {renderAsLinkedLabel ? (
                <AppLink href={href} showExternalIcon={false}>
                  {label}
                </AppLink>
              ) : (
                <>
                  <span className="text-muted-foreground">{label}: </span>
                  {href && value ? (
                    <AppLink href={href} showExternalIcon={false} className="break-all">
                      {value}
                    </AppLink>
                  ) : (
                    <span className="text-foreground break-all">{value}</span>
                  )}
                </>
              )}
            </span>
          </li>
        )
      })}
    </ul>
  )
}

function resolveContactHref(type: PartnerContactType, contact: PartnerContactItem): string {
  const value = (contact.value ?? '').trim()
  if (type === 'phone' && value) {
    // value уже нормализован на бэке (digits + ведущий +).
    return `tel:${value}`
  }
  if (type === 'email' && value) {
    return `mailto:${value}`
  }
  return (contact.link ?? '').trim()
}

function ContactIcon({ type }: { type: PartnerContactType }) {
  // Для брендированных контактов — фирменные иконки (узнаваемость
  // и мгновенный CTA), для phone/email/other — нейтральные lucide.
  switch (type) {
    case 'phone':
      return <Phone className="size-4" />
    case 'email':
      return <Mail className="size-4" />
    case 'telegram':
      return <TelegramIcon size={16} />
    case 'whatsapp':
      return <WhatsappIcon size={16} />
    case 'instagram':
      return <InstagramIcon size={16} />
    default:
      return <Link2 className="size-4" />
  }
}
