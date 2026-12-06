import type { ReactNode } from 'react'

import { AppLink } from '@/components/ui/app-link'

type SocialLinkProps = {
  href: string
  // Иконка бренда соцсети/мессенджера (TelegramIcon, WhatsappIcon, …).
  icon: ReactNode
  className?: string
  children: ReactNode
}

/**
 * Ссылка на соцсеть/мессенджер: иконка бренда слева + название.
 * Внешняя, открывается в новой вкладке; иконку «внешняя ссылка» (↗) не
 * показываем — бренд-иконка слева уже сигнализирует о внешней ссылке.
 */
export function SocialLink({
  href, icon, className, children
}: SocialLinkProps) {
  return (
    <AppLink
      href={href}
      external
      newTab
      showExternalIcon={false}
      icon={icon}
      className={className}
    >
      {children}
    </AppLink>
  )
}
