'use client'

import {
  useEffect,
  useState,
} from 'react'

/**
 * На сколько пикселей футер вошёл в viewport. Плавающие кнопки (fixed у нижнего
 * края) сдвигаются вверх на эту величину, чтобы не наезжать на футер при
 * прокрутке до конца страницы.
 */
export function useFooterOverlap(): number {
  const [
    footerOverlap,
    setFooterOverlap
  ] = useState(0)

  useEffect(() => {
    const footer = document.querySelector('footer')
    if (!footer) return

    let rafId: number | null = null
    const update = () => {
      rafId = null
      // Футер скрыт (`display: none` на print-страницах): его rect нулевой, и
      // `innerHeight - 0` уводил кнопки за верхний край экрана.
      if (footer.getClientRects().length === 0) {
        setFooterOverlap(0)
        return
      }
      const rect = footer.getBoundingClientRect()
      setFooterOverlap(Math.max(0, window.innerHeight - rect.top))
    }
    const schedule = () => {
      if (rafId !== null) return
      rafId = requestAnimationFrame(update)
    }

    update()
    window.addEventListener('scroll', schedule, { passive: true })
    window.addEventListener('resize', schedule)

    // ResizeObserver отслеживает изменение размера футера и body — нужно,
    // чтобы позиция обновлялась при layout-шторах (картинки догрузились,
    // контент появился), даже если пользователь не скроллит.
    const resizeObserver = new ResizeObserver(schedule)
    resizeObserver.observe(footer)
    resizeObserver.observe(document.body)

    return () => {
      window.removeEventListener('scroll', schedule)
      window.removeEventListener('resize', schedule)
      resizeObserver.disconnect()
      if (rafId !== null) cancelAnimationFrame(rafId)
    }
  }, [])

  return footerOverlap
}
