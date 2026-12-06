import {
  useCallback,
  useRef,
} from 'react'
import type { PointerEvent as ReactPointerEvent } from 'react'

type Point = {
  x: number
  y: number
}

type Options = {
  onTap: () => void
  moveThreshold?: number
}

export function useTapDismiss({
  onTap,
  moveThreshold = 10,
}: Options) {
  const startPointRef = useRef<Point | null>(null)
  const movedRef = useRef(false)

  const resetGesture = useCallback(() => {
    startPointRef.current = null
    movedRef.current = false
  }, [])

  const onPointerDown = useCallback((event: ReactPointerEvent<HTMLElement>) => {
    if (event.pointerType === 'mouse' && event.button !== 0) {
      return
    }

    startPointRef.current = {
      x: event.clientX,
      y: event.clientY,
    }
    movedRef.current = false
  }, [])

  const onPointerMove = useCallback((event: ReactPointerEvent<HTMLElement>) => {
    const startPoint = startPointRef.current
    if (!startPoint || movedRef.current) {
      return
    }

    const deltaX = event.clientX - startPoint.x
    const deltaY = event.clientY - startPoint.y
    if (Math.hypot(deltaX, deltaY) > moveThreshold) {
      movedRef.current = true
    }
  }, [moveThreshold])

  const onPointerUp = useCallback(() => {
    if (startPointRef.current && !movedRef.current) {
      onTap()
    }

    resetGesture()
  }, [
    onTap,
    resetGesture,
  ])

  const onPointerCancel = useCallback(() => {
    resetGesture()
  }, [resetGesture])

  return {
    onPointerDown,
    onPointerMove,
    onPointerUp,
    onPointerCancel,
  }
}