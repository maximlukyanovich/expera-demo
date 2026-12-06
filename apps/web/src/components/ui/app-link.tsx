import { cva } from 'class-variance-authority'
import { ExternalLink } from 'lucide-react'
import type { ReactNode } from 'react'

import { Link } from '@/i18n/navigation'
import { cn } from '@/lib/utils'

// Внутренние маршруты — абсолютные пути без схемы (рендерим через next-intl
// `Link` ради клиентской навигации без полной перезагрузки).
function isInternalHref(href: string): boolean {
  return href.startsWith('/') && !href.startsWith('//')
}

// http(s) — «настоящие» внешние ссылки (новая вкладка + иконка ↗).
// mailto:/tel: — служебные схемы: внешние, но без новой вкладки и без иконки.
function isHttpHref(href: string): boolean {
  return /^https?:\/\//i.test(href)
}

// Контейнер ссылки: цвет + раскладка. `group` нужен, чтобы при наведении
// на всю ссылку усиливалось подчёркивание у текстового span (group-hover).
const containerVariants = cva('group cursor-pointer transition-colors', {
  variants: {
    variant: {
      neutral: 'text-primary',
      brand: 'text-brand'
    },
    layout: {
      // Обычная текстовая ссылка — inline (корректно переносится в тексте).
      inline: '',
      // Ссылка с иконкой(ами) — выстраиваем иконку и текст в ряд.
      flex: 'inline-flex items-center gap-1.5'
    }
  },
  defaultVariants: {
    variant: 'neutral',
    layout: 'inline'
  }
})

// Подчёркивание вешаем на текст, а не на контейнер: иначе линия проходит и
// под иконками. По умолчанию полупрозрачное, при наведении на ссылку — ярче.
const labelVariants = cva('underline underline-offset-4', {
  variants: {
    variant: {
      neutral: 'decoration-primary/50 group-hover:decoration-primary',
      brand: 'decoration-brand/50 group-hover:decoration-brand'
    }
  },
  defaultVariants: {
    variant: 'neutral'
  }
})

export type AppLinkVariant = 'neutral' | 'brand'

// Готовый набор классов для простой текстовой ссылки в нейтральном стиле
// AppLink — для случаев, где сам компонент применить нельзя (например,
// SmoothHashLink со своим обработчиком клика и якорем #...).
export const neutralLinkClassName =
  'text-primary underline underline-offset-4 decoration-primary/50 transition-colors cursor-pointer hover:decoration-primary'

type AppLinkProps = {
  href: string
  // Внешняя ли ссылка. По умолчанию определяется по href (всё, кроме `/путь`).
  external?: boolean
  // Открывать в новой вкладке. По умолчанию — для внешних http(s)-ссылок.
  newTab?: boolean
  // Иконка «внешняя ссылка» (↗) справа. По умолчанию = newTab.
  showExternalIcon?: boolean
  // Иконка слева (например, бренд соцсети). Опционально.
  icon?: ReactNode
  variant?: AppLinkVariant
  title?: string
  className?: string
  children: ReactNode
}

/**
 * Единый примитив ссылки для всего сайта.
 *
 * - внутренние маршруты (`/...`) рендерятся через next-intl `Link`;
 * - внешние http(s) — `<a target="_blank">` с иконкой ↗ (отключаемо);
 * - `mailto:` / `tel:` — внешние, но без новой вкладки и без иконки.
 *
 * Стиль: нейтральный (как FAQ) по умолчанию, `variant="brand"` — для
 * акцентных (CTA) ссылок. `font-medium`, `text-sm`, `break-all` и т.п.
 * передаются через `className` (наследуются текстом).
 */
export function AppLink({
  href,
  external,
  newTab,
  showExternalIcon,
  icon,
  variant = 'neutral',
  title,
  className,
  children
}: AppLinkProps) {
  const internal = isInternalHref(href)
  const isExternal = external ?? !internal
  const opensNewTab = newTab ?? (isExternal && isHttpHref(href))
  const withExternalIcon = showExternalIcon ?? opensNewTab
  const hasIcons = Boolean(icon) || withExternalIcon

  const classes = cn(
    containerVariants({
      variant,
      layout: hasIcons ? 'flex' : 'inline'
    }),
    className
  )

  const body = (
    <>
      {icon ? (
        <span className="inline-flex shrink-0 items-center">{icon}</span>
      ) : null}
      <span className={labelVariants({ variant })}>{children}</span>
      {withExternalIcon ? (
        <ExternalLink className="size-3.5 shrink-0 opacity-70" aria-hidden="true" />
      ) : null}
    </>
  )

  if (internal) {
    return (
      <Link
        href={href}
        className={classes}
        title={title}
        target={opensNewTab ? '_blank' : undefined}
        rel={opensNewTab ? 'noopener noreferrer' : undefined}
      >
        {body}
      </Link>
    )
  }

  return (
    <a
      href={href}
      target={opensNewTab ? '_blank' : undefined}
      rel={opensNewTab ? 'noopener noreferrer' : undefined}
      className={classes}
      title={title}
    >
      {body}
    </a>
  )
}
