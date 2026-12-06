'use client'

/**
 * Скролл к элементу — единый источник правды.
 *
 * Раньше эта логика была скопирована в четырёх местах (якорные ссылки,
 * подсказки-тултипы, deep-link на форму контактов, скролл к невалидному полю),
 * и они разъезжались: где-то учитывался `prefers-reduced-motion`, где-то нет.
 */

const FOCUSABLE_SELECTOR = 'input, textarea, select, button, [tabindex]:not([tabindex="-1"])'

export function prefersReducedMotion(): boolean {
  if (typeof window === 'undefined' || typeof window.matchMedia !== 'function') {
    return false
  }

  return window.matchMedia('(prefers-reduced-motion: reduce)').matches
}

/** Первый фокусируемый элемент внутри контейнера (или он сам). */
export function findFocusableIn(element: HTMLElement): HTMLElement | null {
  if (element.matches(FOCUSABLE_SELECTOR)) {
    return element
  }

  return element.querySelector(FOCUSABLE_SELECTOR)
}

/** Виден ли элемент сейчас: `offsetParent === null` у `display: none`
 *  (в том числе у responsive-плашек с `md:hidden`). */
export function isElementVisible(element: HTMLElement): boolean {
  return element.offsetParent !== null || element.getClientRects().length > 0
}

type ScrollOptions = {
  /** `center` — для полей и плашек ошибок, `start` — для якорей с `scroll-mt`. */
  block?: ScrollLogicalPosition
}

export function scrollElementIntoView(
  element: HTMLElement,
  { block = 'center' }: ScrollOptions = {},
) {
  element.scrollIntoView({
    behavior: prefersReducedMotion() ? 'auto' : 'smooth',
    block,
    inline: 'nearest',
  })
}

/**
 * Скроллит к элементу и ставит фокус на первый фокусируемый элемент внутри.
 *
 * Фокус — через `preventScroll`, иначе браузер доскроллит сам поверх плавной
 * анимации и цель прыгнет. `requestAnimationFrame` даёт скроллу стартовать
 * до перевода фокуса.
 */
export function scrollAndFocus(element: HTMLElement, options: ScrollOptions = {}) {
  scrollElementIntoView(element, options)

  window.requestAnimationFrame(() => {
    const target = findFocusableIn(element)
    if (!target) {
      return
    }
    target.focus({ preventScroll: true })
  })
}
