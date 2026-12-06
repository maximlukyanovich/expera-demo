'use client'

import {
  type ElementType,
  type KeyboardEvent,
  type MouseEvent,
  type ReactNode,
  useCallback,
  useState,
} from 'react'
import { Check } from 'lucide-react'

import { cn } from '@/lib/utils'

type Props<T extends ElementType = 'button'> = {
  /** Иконка по умолчанию */
  icon: ReactNode
  /** aria-label и title */
  label: string
  /** Колбэк по клику */
  onClick: () => void | Promise<void>
  /**
   * Если true — перед вызовом onClick показать галочку.
   * Если false/undefined — показать галочку после успешного вызова.
   * Если не передан — галочку не показывать.
   */
  withCheck?: boolean
  /** Использовать div вместо button (для вложенных в button контейнеры) */
  as?: T
  className?: string
}

const CHECK_DURATION_MS = 1500

export function IconActionButton<T extends ElementType = 'button'>({
  icon,
  label,
  onClick,
  withCheck,
  as,
  className,
}: Props<T>) {
  const [
    checked,
    setChecked,
  ] = useState(false)

  const handleClick = useCallback(async (e: MouseEvent) => {
    e.stopPropagation()

    if (withCheck === undefined) {
      await onClick()
      return
    }

    if (withCheck) {
      // Показываем галочку до вызова
      setChecked(true)
      window.setTimeout(() => setChecked(false), CHECK_DURATION_MS)
      await onClick()
    } else {
      // Показываем галочку после вызова
      await onClick()
      setChecked(true)
      window.setTimeout(() => setChecked(false), CHECK_DURATION_MS)
    }
  }, [
    onClick,
    withCheck,
  ])

  const handleKeyDown = useCallback((e: KeyboardEvent) => {
    if (e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      void handleClick(e as unknown as MouseEvent)
    }
  }, [handleClick])

  const Tag = as ?? 'button'
  const extraProps = Tag === 'button'
    ? { type: 'button' as const }
    : {
      role: 'button',
      tabIndex: 0,
    }

  return (
    <Tag
      {...extraProps}
      onClick={(e: MouseEvent) => {
        void handleClick(e)
      }}
      onKeyDown={handleKeyDown}
      aria-label={label}
      title={label}
      className={cn(
        'inline-flex h-7 w-7 shrink-0 cursor-pointer items-center justify-center rounded-sm border border-border text-muted-foreground transition-colors hover:border-foreground/40 hover:text-foreground [&_svg]:h-[55%] [&_svg]:w-[55%]',
        className
      )}
    >
      {checked ? (
        <Check className="text-emerald-500" />
      ) : (
        icon
      )}
    </Tag>
  )
}
