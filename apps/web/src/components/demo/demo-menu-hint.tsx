'use client'

import { useTranslations } from 'next-intl'
import {
  useEffect, useId, useState
} from 'react'
import { createPortal } from 'react-dom'

import { Button } from '@/components/ui/button'

// Расстояние от кнопки меню до карточки: на нём рисуется пунктир.
const CONNECTOR_GAP = 40

type Props = {
  /** Кнопка демо-меню — цель подсказки. */
  target: HTMLElement | null
  onClose: () => void
}

/**
 * Подсказка первого визита к демо-меню — тот же приём, что в подсказках My Tale
 * («затемнение»): страница уходит под тёмный слой, кнопка меню остаётся в вырезе
 * ровно по своим границам и живой (нажатие открывает меню и закрывает подсказку),
 * от неё к карточке — пунктир с точкой у цели. Пока подсказка открыта, страница
 * не прокручивается и остальное не кликается; Esc и «Понятно» закрывают.
 */
export function DemoMenuHint({
  target, onClose
}: Props) {
  const t = useTranslations('demo.hint')
  const titleId = useId()
  const textId = useId()
  const [
    layout,
    setLayout
  ] = useState<{ rect: DOMRect, width: number, height: number } | null>(null)

  useEffect(() => {
    if (!target) return

    const update = () => setLayout({
      rect: target.getBoundingClientRect(),
      width: window.innerWidth,
      height: window.innerHeight,
    })
    update()
    window.addEventListener('resize', update)
    const resizeObserver = new ResizeObserver(update)
    resizeObserver.observe(target)

    // Цель — fixed-кнопка, и её место не должно уезжать из выреза.
    const root = document.documentElement
    const previousOverflow = root.style.overflow
    const previousGutter = root.style.scrollbarGutter
    // Без полосы прокрутки страница стала бы шире, и всё по центру съехало бы
    // на половину её ширины. Место под полосу оставляем, только если она есть:
    // на коротких страницах и с оверлейными полосами резервировать нечего.
    if (window.innerWidth > root.clientWidth) {
      root.style.scrollbarGutter = 'stable'
    }
    root.style.overflow = 'hidden'

    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)

    return () => {
      window.removeEventListener('resize', update)
      window.removeEventListener('keydown', onKeyDown)
      resizeObserver.disconnect()
      root.style.overflow = previousOverflow
      root.style.scrollbarGutter = previousGutter
    }
  }, [
    target,
    onClose
  ])

  if (!layout) return null

  const {
    rect, width, height
  } = layout
  const radius = rect.width / 2
  // Внешний прямоугольник + круг кнопки; evenodd оставляет круг вырезом, и клики
  // в нём проходят к самой кнопке.
  const overlayPath = `M0 0H${width}V${height}H0Z`
    + `M${rect.left} ${rect.top + radius}`
    + `a${radius} ${radius} 0 1 0 ${radius * 2} 0`
    + `a${radius} ${radius} 0 1 0 ${-radius * 2} 0Z`
  const centerX = rect.left + radius

  return createPortal(
    <div
      role="dialog"
      aria-modal="true"
      aria-labelledby={titleId}
      aria-describedby={textId}
      className="pointer-events-none fixed inset-0 z-50 print:hidden"
    >
      <div
        aria-hidden="true"
        className="pointer-events-auto absolute inset-0 bg-black/55 motion-safe:animate-in motion-safe:fade-in-0"
        style={{ clipPath: `path(evenodd, '${overlayPath}')` }}
      />
      <span
        aria-hidden="true"
        className="absolute border-l-2 border-dashed border-white/80"
        style={{
          left: centerX - 1,
          top: rect.top - CONNECTOR_GAP,
          height: CONNECTOR_GAP - 8,
        }}
      />
      <span
        aria-hidden="true"
        className="absolute size-2 rounded-full bg-white"
        style={{
          left: centerX - 4,
          top: rect.top - 10,
        }}
      />
      <div
        className="pointer-events-auto absolute right-4 rounded-[var(--radius-lg)] border border-border bg-card p-4 text-card-foreground shadow-lg motion-safe:animate-in motion-safe:fade-in-0 sm:right-auto sm:w-80"
        style={{
          left: rect.left,
          bottom: height - rect.top + CONNECTOR_GAP,
        }}
      >
        <p id={titleId} className="text-sm font-semibold">{t('title')}</p>
        <p id={textId} className="mt-1 text-sm text-muted-foreground">{t('text')}</p>
        <div className="mt-3 flex justify-end">
          { }
          <Button type="button" size="sm" autoFocus onClick={onClose}>{t('accept')}</Button>
        </div>
      </div>
    </div>,
    document.body
  )
}
