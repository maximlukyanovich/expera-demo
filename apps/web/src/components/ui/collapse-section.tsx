'use client'

import * as React from 'react'

import { cn } from '@/lib/utils'

interface CollapseSectionProps {
  open: boolean
  children: React.ReactNode
  className?: string
  /** Вызывается, когда анимация раскрытия/схлопывания завершилась. */
  onTransitionComplete?: (open: boolean) => void
}

/**
 * Плавно раскрывает/скрывает контент по значению `open`.
 * Использует CSS-анимацию через grid-template-rows (0fr ↔ 1fr).
 *
 * - `inert` на внутреннем div исключает скрытый контент из Tab-навигации и взаимодействий
 * - `overflow-hidden` снимается после завершения анимации открытия,
 *   чтобы не обрезать выпадающие списки и пикеры внутри
 */
export function CollapseSection({
  open, children, className, onTransitionComplete
}: CollapseSectionProps) {
  const [
    isAnimating,
    setIsAnimating
  ] = React.useState(false)
  const [
    prevOpen,
    setPrevOpen
  ] = React.useState(open)

  // Состояние правим прямо в рендере, а не в эффекте: эффект отрабатывает уже
  // после пейнта, поэтому на первом кадре раскрытия `overflow-hidden` ещё не
  // стоял — контент успевал мигнуть на полную высоту и только затем
  // схлопывался в 0, откуда и шла анимация. Это официальный React-паттерн
  // «adjusting state when props change»: перерисовка происходит до пейнта.
  if (prevOpen !== open) {
    setPrevOpen(open)
    setIsAnimating(true)
  }

  const handleTransitionEnd = (e: React.TransitionEvent) => {
    if (e.propertyName === 'grid-template-rows') {
      setIsAnimating(false)
      onTransitionComplete?.(open)
    }
  }

  // overflow-hidden нужен только пока идёт анимация (или контент закрыт)
  const needsOverflow = !open || isAnimating

  return (
    <div
      className={cn(
        'grid transition-[grid-template-rows,margin-bottom] duration-300 ease-in-out',
        open ? 'grid-rows-[1fr]' : 'grid-rows-[0fr] mb-0!',
        className
      )}
      onTransitionEnd={handleTransitionEnd}
    >
      <div
        className={needsOverflow ? 'overflow-hidden' : undefined}
        inert={!open}
      >
        {children}
      </div>
    </div>
  )
}
