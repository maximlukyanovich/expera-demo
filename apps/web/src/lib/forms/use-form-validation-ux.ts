'use client'

import {
  useCallback,
  useEffect,
  useRef,
  useState,
} from 'react'

import {
  isElementVisible, scrollAndFocus, scrollElementIntoView
} from '@/lib/scroll'

type FieldErrors = Record<string, string | undefined>

type FocusFirstInvalidOptions = {
  fieldOrder: string[]
  fieldIdByName: Record<string, string>
}

/**
 * Унифицированный UX при неуспешном сабмите:
 * - показывает summary-плашку (обычно только на мобилке);
 * - скроллит и фокусит первое невалидное поле;
 * - если фокусить нечего (серверная ошибка либо ошибка без своего поля) —
 *   скроллит к самой плашке, чтобы она попала во вьюпорт.
 *
 * Блок(и) с ошибкой регистрируются через `registerErrorNode` — это
 * callback-ref, его можно повесить сразу на несколько плашек (например,
 * мобильный summary и общий блок серверной ошибки): скроллим к первой видимой.
 */
export function useFormValidationUX() {
  const [
    submitValidationError,
    setSubmitValidationError
  ] = useState<string | null>(null)
  const [
    submitError,
    setSubmitError
  ] = useState<string | null>(null)

  const errorNodesRef = useRef<Set<HTMLElement>>(new Set())
  // Ставится, когда мы уже увели пользователя к невалидному полю: скроллить
  // после этого ещё и к summary-плашке не нужно.
  const skipNextErrorScrollRef = useRef(false)

  // Cleanup-функция из ref-колбэка (React 19) снимает узел с учёта, когда
  // плашка размонтируется, — иначе в наборе копились бы мёртвые узлы.
  const registerErrorNode = useCallback((node: HTMLElement | null) => {
    if (!node) {
      return
    }
    const nodes = errorNodesRef.current
    nodes.add(node)
    return () => {
      nodes.delete(node)
    }
  }, [])

  const clearSubmitValidationError = useCallback(() => {
    setSubmitValidationError(null)
  }, [])

  const clearSubmitError = useCallback(() => {
    setSubmitError(null)
  }, [])

  const scrollToVisibleError = useCallback(() => {
    for (const node of errorNodesRef.current) {
      if (!node.isConnected || !isElementVisible(node)) {
        continue
      }
      scrollElementIntoView(node)
      return true
    }
    return false
  }, [])

  /** Возвращает true, если удалось увести фокус на невалидное поле. */
  const focusFirstInvalidField = useCallback((
    fieldErrors: FieldErrors,
    options: FocusFirstInvalidOptions,
  ): boolean => {
    for (const fieldName of options.fieldOrder) {
      if (!fieldErrors[fieldName]) {
        continue
      }

      const elementId = options.fieldIdByName[fieldName]
      if (!elementId) {
        continue
      }

      const element = document.getElementById(elementId)
      if (!element) {
        continue
      }

      scrollAndFocus(element)
      return true
    }

    return false
  }, [])

  const onInvalidSubmit = useCallback((args: {
    fieldErrors: FieldErrors
    summaryMessage: string
    fieldOrder: string[]
    fieldIdByName: Record<string, string>
  }) => {
    setSubmitValidationError(args.summaryMessage)
    const focused = focusFirstInvalidField(args.fieldErrors, {
      fieldOrder: args.fieldOrder,
      fieldIdByName: args.fieldIdByName,
    })
    // Поле нашли — эффект ниже не должен перебивать фокус скроллом к плашке.
    skipNextErrorScrollRef.current = focused
  }, [focusFirstInvalidField])

  // Плашка с ошибкой появляется после setState — скроллим из эффекта, когда
  // узел уже в DOM, а не гадаем с requestAnimationFrame на месте вызова.
  useEffect(() => {
    if (!submitValidationError && !submitError) {
      return
    }
    if (skipNextErrorScrollRef.current) {
      skipNextErrorScrollRef.current = false
      return
    }
    scrollToVisibleError()
  }, [
    submitValidationError,
    submitError,
    scrollToVisibleError,
  ])

  return {
    submitValidationError,
    setSubmitValidationError,
    clearSubmitValidationError,
    submitError,
    setSubmitError,
    clearSubmitError,
    registerErrorNode,
    scrollToVisibleError,
    focusFirstInvalidField,
    onInvalidSubmit,
  }
}
