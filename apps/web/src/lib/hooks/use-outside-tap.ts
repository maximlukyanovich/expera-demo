import {
  useEffect,
  useRef,
} from 'react'
import type { RefObject } from 'react'

type Point = {
  x: number
  y: number
}

type Options = {
  enabled: boolean
  ignoreRefs: Array<RefObject<HTMLElement | null>>
  onOutsideTap: () => void
  moveThreshold?: number
}

function isInIgnoredArea(
  target: Node | null,
  ignoreRefs: Array<RefObject<HTMLElement | null>>,
) {
  if (!target) {
    return false
  }

  return ignoreRefs.some((ref) => ref.current?.contains(target))
}

export function useOutsideTap({
  enabled,
  ignoreRefs,
  onOutsideTap,
  moveThreshold = 10,
}: Options) {
  const startPointRef = useRef<Point | null>(null)
  const startedOutsideRef = useRef(false)
  const movedRef = useRef(false)

  useEffect(() => {
    if (!enabled) {
      return
    }

    const resetGesture = () => {
      startPointRef.current = null
      startedOutsideRef.current = false
      movedRef.current = false
    }

    const handlePointerDown = (event: PointerEvent) => {
      if (event.pointerType === 'mouse' && event.button !== 0) {
        return
      }

      const target = event.target as Node | null
      startedOutsideRef.current = !isInIgnoredArea(target, ignoreRefs)
      startPointRef.current = {
        x: event.clientX,
        y: event.clientY,
      }
      movedRef.current = false
    }

    const handlePointerMove = (event: PointerEvent) => {
      if (!startPointRef.current || movedRef.current) {
        return
      }

      const deltaX = event.clientX - startPointRef.current.x
      const deltaY = event.clientY - startPointRef.current.y
      if (Math.hypot(deltaX, deltaY) > moveThreshold) {
        movedRef.current = true
      }
    }

    const handlePointerUp = (event: PointerEvent) => {
      if (!startedOutsideRef.current || movedRef.current) {
        resetGesture()
        return
      }

      const target = event.target as Node | null
      if (!isInIgnoredArea(target, ignoreRefs)) {
        onOutsideTap()
      }

      resetGesture()
    }

    const handlePointerCancel = () => {
      resetGesture()
    }

    window.addEventListener('pointerdown', handlePointerDown)
    window.addEventListener('pointermove', handlePointerMove)
    window.addEventListener('pointerup', handlePointerUp)
    window.addEventListener('pointercancel', handlePointerCancel)

    return () => {
      window.removeEventListener('pointerdown', handlePointerDown)
      window.removeEventListener('pointermove', handlePointerMove)
      window.removeEventListener('pointerup', handlePointerUp)
      window.removeEventListener('pointercancel', handlePointerCancel)
    }
  }, [
    enabled,
    ignoreRefs,
    moveThreshold,
    onOutsideTap,
  ])
}