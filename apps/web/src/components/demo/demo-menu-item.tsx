'use client'

import {
  ChevronDown, ChevronRight
} from 'lucide-react'
import {
  useId, useState
} from 'react'

import { Link } from '@/i18n/navigation'
import { Button } from '@/components/ui/button'
import { CollapseSection } from '@/components/ui/collapse-section'
import { cn } from '@/lib/utils'

/**
 * Карточка пункта меню: белая на сером фоне меню, с рамкой и шевроном — чтобы
 * пункт читался как переход. Общая для ссылок и кнопок-действий
 * (DemoPartnerShortcut).
 */
export const demoMenuCardClassName =
  'group relative block w-full cursor-pointer rounded-[var(--radius-md)] border border-border bg-background px-3 py-2 text-left transition-colors hover:border-brand/50 hover:bg-brand/5 has-[a:focus-visible]:ring-2 has-[a:focus-visible]:ring-ring dark:bg-input/30 dark:hover:bg-brand/10'

type TextProps = {
  title: string
  description?: string
}

/** Заголовок, описание и шеврон перехода внутри карточки пункта. */
export function DemoMenuCardText({
  title, description
}: TextProps) {
  return (
    <span className="flex items-start gap-2">
      <span className="min-w-0 flex-1">
        <span className="block text-sm font-medium leading-snug text-foreground">{title}</span>
        {description ? (
          <span className="mt-0.5 block text-xs leading-snug text-muted-foreground">{description}</span>
        ) : null}
      </span>
      <ChevronRight
        aria-hidden="true"
        className="mt-0.5 size-4 shrink-0 text-muted-foreground transition-transform group-hover:translate-x-0.5 group-hover:text-brand"
      />
    </span>
  )
}

type Props = TextProps & {
  href: string
  /** Пошаговая подсказка, раскрывается кнопкой внутри карточки. */
  hint?: string
  hintLabel: string
  onNavigate: () => void
}

/** Пункт демо-меню: карточка-ссылка и, при необходимости, раскрываемая подсказка. */
export function DemoMenuItem({
  href, title, description, hint, hintLabel, onNavigate
}: Props) {
  const hintId = useId()
  const [
    isHintOpen,
    setIsHintOpen
  ] = useState(false)

  return (
    <li className={demoMenuCardClassName}>
      {/* Ссылка растянута на всю карточку (after:inset-0); кнопка подсказки лежит поверх (z-10). */}
      <Link
        href={href}
        onClick={onNavigate}
        className="block focus:outline-none after:absolute after:inset-0 after:rounded-[inherit]"
      >
        <DemoMenuCardText title={title} description={description} />
      </Link>
      {hint ? (
        <>
          <Button
            type="button"
            variant="ghost"
            size="xs"
            className="relative z-10 -ml-2 mt-1 text-muted-foreground"
            aria-expanded={isHintOpen}
            aria-controls={hintId}
            onClick={() => setIsHintOpen((open) => !open)}
          >
            {hintLabel}
            <ChevronDown
              aria-hidden="true"
              className={cn('size-3.5 transition-transform', isHintOpen && 'rotate-180')}
            />
          </Button>
          <CollapseSection open={isHintOpen} className="relative z-10">
            <p id={hintId} className="mt-1 rounded-[var(--radius-sm)] bg-muted/60 px-3 py-2 text-xs text-foreground">
              {hint}
            </p>
          </CollapseSection>
        </>
      ) : null}
    </li>
  )
}
