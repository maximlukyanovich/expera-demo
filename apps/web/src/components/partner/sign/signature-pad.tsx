'use client'

import {
  useCallback, useEffect, useImperativeHandle, useRef
} from 'react'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

type SignaturePadProps = {
  onChange: (dataUrl: string | null) => void
  className?: string
  /** CSS-классы, применяемые только к рамке вокруг canvas (для подсветки ошибки). */
  canvasFrameClassName?: string
  height?: number
  ariaLabel?: string
  clearLabel: string
  /** Если true — обрезает прозрачные поля до bbox нарисованной подписи + padding. */
  trimBounds?: boolean
}

export type SignaturePadHandle = {
  clear: () => void
}

type Bounds = {
  minX: number
  minY: number
  maxX: number
  maxY: number
}

const EMPTY_BOUNDS: Bounds = {
  minX: Number.POSITIVE_INFINITY,
  minY: Number.POSITIVE_INFINITY,
  maxX: Number.NEGATIVE_INFINITY,
  maxY: Number.NEGATIVE_INFINITY,
}

export function SignaturePad({
  onChange,
  className,
  canvasFrameClassName,
  height = 180,
  ariaLabel,
  clearLabel,
  trimBounds = true,
  ref,
}: SignaturePadProps & { ref?: React.Ref<SignaturePadHandle> }) {
  const canvasRef = useRef<HTMLCanvasElement | null>(null)
  const isDrawingRef = useRef(false)
  const isEmptyRef = useRef(true)
  const lastPointRef = useRef<{ x: number; y: number } | null>(null)
  const boundsRef = useRef<Bounds>({ ...EMPTY_BOUNDS })
  const lineWidthRef = useRef(2)
  // CSS-размеры холста на момент последней настройки — по ним переносится
  // нарисованное, когда размер действительно меняется.
  const cssSizeRef = useRef<{ width: number; height: number } | null>(null)

  const setupCanvas = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const dpr = window.devicePixelRatio || 1
    const rect = canvas.getBoundingClientRect()
    const nextWidth = Math.max(1, Math.floor(rect.width * dpr))
    const nextHeight = Math.max(1, Math.floor(rect.height * dpr))

    // Присвоение width/height очищает canvas, поэтому на неизменившемся размере
    // не трогаем его вовсе. Мобильные браузеры шлют resize на каждое скрытие
    // адресной строки — свайп страницы стирал уже поставленную подпись.
    if (canvas.width === nextWidth && canvas.height === nextHeight) return

    // Размер всё же изменился (поворот экрана, смена dpr) — переносим штрихи на
    // новый холст: подпись переживает и это.
    const drawn = !isEmptyRef.current && canvas.width > 0 && canvas.height > 0
      ? (() => {
        const copy = document.createElement('canvas')
        copy.width = canvas.width
        copy.height = canvas.height
        copy.getContext('2d')?.drawImage(canvas, 0, 0)
        return copy
      })()
      : null
    const previousCssSize = cssSizeRef.current

    canvas.width = nextWidth
    canvas.height = nextHeight

    const ctx = canvas.getContext('2d')
    if (!ctx) return
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0)
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, rect.width, rect.height)
    if (drawn && previousCssSize) {
      // В прежних CSS-координатах, без растяжения: масштабирование исказило бы
      // почерк, а bbox подписи (boundsRef) считается именно в них.
      ctx.drawImage(drawn, 0, 0, previousCssSize.width, previousCssSize.height)
    }
    ctx.lineCap = 'round'
    ctx.lineJoin = 'round'
    ctx.strokeStyle = '#111111'
    ctx.lineWidth = lineWidthRef.current

    cssSizeRef.current = {
      width: rect.width,
      height: rect.height,
    }
  }, [])

  useEffect(() => {
    setupCanvas()
    const handleResize = () => setupCanvas()
    window.addEventListener('resize', handleResize)
    return () => window.removeEventListener('resize', handleResize)
  }, [setupCanvas])

  // Telegram-овский in-app браузер на Android оборачивает WebView в свой
  // gesture-detector, который перехватывает горизонтальные свайпы (back/close)
  // даже посередине экрана — `touch-action: none` через React-овые passive
  // pointer-events его не останавливает. Решает проблему ровно один приём:
  // повесить native non-passive touchmove на canvas и звать preventDefault.
  // Тогда WebView вызывает requestDisallowInterceptTouchEvent(true) и
  // обёртка Telegram перестаёт получать жест.
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const block = (event: TouchEvent) => {
      if (event.cancelable) event.preventDefault()
    }
    canvas.addEventListener('touchstart', block, { passive: false })
    canvas.addEventListener('touchmove', block, { passive: false })
    return () => {
      canvas.removeEventListener('touchstart', block)
      canvas.removeEventListener('touchmove', block)
    }
  }, [])

  const clear = useCallback(() => {
    const canvas = canvasRef.current
    if (!canvas) return
    const ctx = canvas.getContext('2d')
    if (!ctx) return
    const rect = canvas.getBoundingClientRect()
    ctx.save()
    ctx.setTransform(1, 0, 0, 1, 0, 0)
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    ctx.restore()
    ctx.fillStyle = '#ffffff'
    ctx.fillRect(0, 0, rect.width, rect.height)
    isEmptyRef.current = true
    boundsRef.current = { ...EMPTY_BOUNDS }
    onChange(null)
  }, [onChange])

  useImperativeHandle(ref, () => ({ clear }), [clear])

  const getPoint = (event: React.PointerEvent<HTMLCanvasElement>) => {
    const canvas = canvasRef.current
    if (!canvas) return {
      x: 0,
      y: 0
    }
    const rect = canvas.getBoundingClientRect()
    return {
      x: event.clientX - rect.left,
      y: event.clientY - rect.top,
    }
  }

  const updateBounds = (x: number, y: number) => {
    const b = boundsRef.current
    if (x < b.minX) b.minX = x
    if (y < b.minY) b.minY = y
    if (x > b.maxX) b.maxX = x
    if (y > b.maxY) b.maxY = y
  }

  const startDraw = (event: React.PointerEvent<HTMLCanvasElement>) => {
    event.preventDefault()
    // Снимаем фокус с активного input — иначе при клике на canvas
    // браузер не теряет фокус (canvas не focusable) и Chrome продолжает
    // показывать autofill-подсказки на инпуте имени/компании.
    if (typeof document !== 'undefined' && document.activeElement instanceof HTMLElement) {
      document.activeElement.blur()
    }
    canvasRef.current?.setPointerCapture(event.pointerId)
    isDrawingRef.current = true
    lastPointRef.current = getPoint(event)

    const ctx = canvasRef.current?.getContext('2d')
    if (!ctx || !lastPointRef.current) return
    ctx.beginPath()
    ctx.arc(lastPointRef.current.x, lastPointRef.current.y, 0.75, 0, Math.PI * 2)
    ctx.fillStyle = '#111111'
    ctx.fill()
    updateBounds(lastPointRef.current.x, lastPointRef.current.y)
    isEmptyRef.current = false
  }

  const drawMove = (event: React.PointerEvent<HTMLCanvasElement>) => {
    if (!isDrawingRef.current) return
    event.preventDefault()
    const ctx = canvasRef.current?.getContext('2d')
    if (!ctx) return
    const next = getPoint(event)
    const last = lastPointRef.current
    if (!last) {
      lastPointRef.current = next
      return
    }
    ctx.beginPath()
    ctx.moveTo(last.x, last.y)
    ctx.lineTo(next.x, next.y)
    ctx.stroke()
    updateBounds(next.x, next.y)
    lastPointRef.current = next
    isEmptyRef.current = false
  }

  const exportTrimmedDataUrl = (): string | null => {
    const canvas = canvasRef.current
    if (!canvas) return null
    if (!trimBounds) return canvas.toDataURL('image/png')

    const b = boundsRef.current
    if (!Number.isFinite(b.minX) || !Number.isFinite(b.maxX)) {
      return canvas.toDataURL('image/png')
    }

    const dpr = window.devicePixelRatio || 1
    const rect = canvas.getBoundingClientRect()
    // Padding в CSS-пикселях (≈ половина толщины пера + воздух).
    const pad = Math.max(8, Math.round(lineWidthRef.current * 4))
    const x = Math.max(0, Math.floor(b.minX - pad))
    const y = Math.max(0, Math.floor(b.minY - pad))
    const w = Math.min(rect.width, Math.ceil(b.maxX + pad)) - x
    const h = Math.min(rect.height, Math.ceil(b.maxY + pad)) - y
    if (w <= 0 || h <= 0) {
      return canvas.toDataURL('image/png')
    }

    const out = document.createElement('canvas')
    out.width = Math.floor(w * dpr)
    out.height = Math.floor(h * dpr)
    const outCtx = out.getContext('2d')
    if (!outCtx) return canvas.toDataURL('image/png')
    outCtx.drawImage(
      canvas,
      Math.floor(x * dpr),
      Math.floor(y * dpr),
      Math.floor(w * dpr),
      Math.floor(h * dpr),
      0,
      0,
      Math.floor(w * dpr),
      Math.floor(h * dpr),
    )
    return out.toDataURL('image/png')
  }

  const endDraw = (event: React.PointerEvent<HTMLCanvasElement>) => {
    if (!isDrawingRef.current) return
    isDrawingRef.current = false
    lastPointRef.current = null
    try {
      canvasRef.current?.releasePointerCapture(event.pointerId)
    } catch {
      // ignore
    }
    if (!isEmptyRef.current) {
      const dataUrl = exportTrimmedDataUrl()
      onChange(dataUrl)
    }
  }

  return (
    <div className={className}>
      <div
        className={cn(
          'overflow-hidden rounded-[var(--radius-md)] border border-[#d4d4d8] bg-white',
          canvasFrameClassName,
        )}
        style={{ height }}
      >
        <canvas
          ref={canvasRef}
          className="block h-full w-full touch-none"
          aria-label={ariaLabel}
          onPointerDown={startDraw}
          onPointerMove={drawMove}
          onPointerUp={endDraw}
          onPointerLeave={endDraw}
          onPointerCancel={endDraw}
        />
      </div>
      <div className="mt-2 flex justify-end">
        <Button
          type="button"
          variant="ghost"
          size="sm"
          onClick={clear}
          className="cursor-pointer"
        >
          {clearLabel}
        </Button>
      </div>
    </div>
  )
}
