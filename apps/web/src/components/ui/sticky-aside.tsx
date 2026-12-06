'use client'

import type { ReactNode } from 'react'
import {
  useEffect, useRef, useState
} from 'react'

import { cn } from '@/lib/utils'

/** Фолбэк, если переменная темы недоступна (см. `--app-header-height` в layout). */
const FALLBACK_HEADER_HEIGHT = 64
/** Зазор до шапки сверху и до края экрана снизу. */
const GAP = 16

type Props = {
  children: ReactNode
  className?: string
  /** Ширина вьюпорта, с которой залипание вообще включается (по умолчанию `lg`). */
  minViewportWidth?: number
}

/**
 * Боковая колонка, которая залипает под шапкой — но только пока помещается
 * во вьюпорт целиком.
 *
 * Обычный `position: sticky` на высокой колонке прячет её нижнюю часть: верх
 * прилипает к шапке, а до низа уже не доскроллить. Вариант с собственным
 * `overflow-y` эту беду лечит, но даёт вложенный скроллбар. Поэтому меряем
 * контент и включаем залипание, только когда оно безопасно; иначе колонка
 * едет вместе со страницей.
 *
 * `self-start` стоит всегда: в grid-раскладке колонка иначе растягивается на
 * высоту строки, и измерять было бы нечего.
 */
export function StickyAside({
  children,
  className,
  minViewportWidth = 1024,
}: Props) {
  const ref = useRef<HTMLDivElement>(null)
  const [
    isSticky,
    setIsSticky
  ] = useState(false)

  useEffect(() => {
    const element = ref.current
    if (!element) {
      return
    }

    const update = () => {
      if (window.innerWidth < minViewportWidth) {
        setIsSticky(false)
        return
      }

      const rawHeaderHeight = getComputedStyle(element).getPropertyValue('--app-header-height')
      const headerHeight = Number.parseFloat(rawHeaderHeight) || FALLBACK_HEADER_HEIGHT

      setIsSticky(element.offsetHeight + headerHeight + GAP * 2 <= window.innerHeight)
    }

    // Контент меняется по ходу (ошибки валидации, смена состояния формы) —
    // пересчитываем, а не меряем один раз при монтировании.
    const observer = new ResizeObserver(update)
    observer.observe(element)
    window.addEventListener('resize', update)
    update()

    return () => {
      observer.disconnect()
      window.removeEventListener('resize', update)
    }
  }, [minViewportWidth])

  return (
    <div
      ref={ref}
      className={cn(
        'self-start',
        isSticky && 'sticky top-[calc(var(--app-header-height)+1rem)]',
        className
      )}
    >
      {children}
    </div>
  )
}
