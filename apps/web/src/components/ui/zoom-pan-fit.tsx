'use client'

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import {
  Minus,
  Plus,
} from 'lucide-react'
import {
  TransformComponent,
  TransformWrapper,
  type ReactZoomPanPinchRef,
} from 'react-zoom-pan-pinch'

import { Button } from '@/components/ui/button'
import { cn } from '@/lib/utils'

type Props = {
  enabled: boolean
  children: React.ReactNode
  className?: string
  maxScale?: number
  controls?: boolean
}

function computeFitScale(args: {
  wrapperEl: HTMLDivElement
  contentEl: HTMLDivElement
}) {
  const wrapperWidth = args.wrapperEl.clientWidth
  const wrapperHeight = args.wrapperEl.clientHeight
  const contentWidth = args.contentEl.offsetWidth
  const contentHeight = args.contentEl.offsetHeight

  if (wrapperWidth <= 0 || wrapperHeight <= 0) {
    return 1
  }
  if (contentWidth <= 0 || contentHeight <= 0) {
    return 1
  }

  const scale = Math.min(
    wrapperWidth / contentWidth,
    wrapperHeight / contentHeight,
    1
  )

  return Number.isFinite(scale) && scale > 0 ? scale : 1
}

function applyFitTransform(args: {
  zoomRef: ReactZoomPanPinchRef
  scale: number
}) {
  const wrapperEl = args.zoomRef.instance.wrapperComponent
  const contentEl = args.zoomRef.instance.contentComponent
  if (!wrapperEl || !contentEl) {
    return
  }

  const wrapperWidth = wrapperEl.clientWidth
  const wrapperHeight = wrapperEl.clientHeight
  const contentWidth = contentEl.offsetWidth
  const contentHeight = contentEl.offsetHeight

  const x = (wrapperWidth - contentWidth * args.scale) / 2
  const y = (wrapperHeight - contentHeight * args.scale) / 2

  args.zoomRef.setTransform(x, y, args.scale, 0)
}

export function ZoomPanFit({
  enabled,
  children,
  className,
  maxScale = 3,
  controls = true,
}: Props) {
  const zoomRef = useRef<ReactZoomPanPinchRef | null>(null)
  const [
    minScale,
    setMinScale,
  ] = useState(1)
  const [
    currentScale,
    setCurrentScale,
  ] = useState(1)

  const fit = useCallback(() => {
    const ref = zoomRef.current
    if (!ref) {
      return
    }

    const wrapperEl = ref.instance.wrapperComponent
    const contentEl = ref.instance.contentComponent
    if (!wrapperEl || !contentEl) {
      return
    }

    const nextMinScale = computeFitScale({
      wrapperEl,
      contentEl,
    })

    setMinScale(nextMinScale)

    // Сначала сброс — затем фит, чтобы не накапливать ошибку.
    ref.setTransform(0, 0, 1, 0)

    window.requestAnimationFrame(() => {
      applyFitTransform({
        zoomRef: ref,
        scale: nextMinScale,
      })
    })
  }, [])

  useEffect(() => {
    if (!enabled) {
      return
    }

    // Дождаться layout и инициализации TransformWrapper.
    window.requestAnimationFrame(() => {
      fit()
    })
  }, [
    enabled,
    fit,
  ])

  useEffect(() => {
    if (!enabled) {
      return
    }

    const ref = zoomRef.current
    if (!ref) {
      return
    }

    const wrapperEl = ref.instance.wrapperComponent
    const contentEl = ref.instance.contentComponent
    if (!wrapperEl || !contentEl) {
      return
    }

    const ro = new ResizeObserver(() => {
      fit()
    })
    ro.observe(wrapperEl)
    ro.observe(contentEl)

    return () => {
      ro.disconnect()
    }
  }, [
    enabled,
    fit,
  ])

  const controlsUi = useMemo(() => {
    if (!controls) {
      return null
    }

    const zoomOutDisabled = currentScale <= minScale + 0.001

    return (
      <div className="absolute right-2 top-2 z-10 flex flex-col gap-2">
        <Button
          type="button"
          variant="outline"
          size="icon-sm"
          aria-label="Zoom in"
          className="certificate-card-light border-foreground/20 bg-background/95 text-foreground hover:bg-muted/40"
          onClick={() => zoomRef.current?.zoomIn()}
        >
          <Plus className="size-4" />
        </Button>
        <Button
          type="button"
          variant="outline"
          size="icon-sm"
          aria-label="Zoom out"
          disabled={zoomOutDisabled}
          className="certificate-card-light border-foreground/20 bg-background/95 text-foreground hover:bg-muted/40"
          onClick={() => zoomRef.current?.zoomOut()}
        >
          <Minus className="size-4" />
        </Button>
      </div>
    )
  }, [
    controls,
    currentScale,
    minScale,
  ])

  return (
    <div className={cn('relative touch-none', className)}>
      {controlsUi}
      <TransformWrapper
        ref={zoomRef}
        minScale={minScale}
        maxScale={maxScale}
        centerOnInit={false}
        centerZoomedOut
        limitToBounds
        disablePadding
        onTransformed={(_, state) => {
          setCurrentScale(state.scale)
        }}
        panning={{
          allowLeftClickPan: true,
          velocityDisabled: true,
        }}
        doubleClick={{ disabled: true }}
      >
        <TransformComponent
          wrapperClass="!w-full !h-full cursor-grab active:cursor-grabbing"
          contentClass="!w-fit !h-fit"
        >
          {children}
        </TransformComponent>
      </TransformWrapper>
    </div>
  )
}
