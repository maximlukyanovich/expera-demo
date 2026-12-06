'use client'

import {
  forwardRef,
  useEffect,
  useImperativeHandle,
  useRef,
} from 'react'
import {
  Turnstile,
  type TurnstileInstance,
} from '@marsidev/react-turnstile'

const SITE_KEY = process.env.NEXT_PUBLIC_TURNSTILE_SITE_KEY ?? ''

export type TurnstileWidgetProps = {
  onTokenChange: (token: string | null) => void
  className?: string
  action?: string
}

export type TurnstileWidgetHandle = {
  reset: () => void
}

export const TurnstileWidget = forwardRef<TurnstileWidgetHandle, TurnstileWidgetProps>(
  function TurnstileWidget({
    onTokenChange, className, action
  }, ref) {
    const widgetRef = useRef<TurnstileInstance | null>(null)
    const onTokenChangeRef = useRef(onTokenChange)

    useEffect(() => {
      onTokenChangeRef.current = onTokenChange
    }, [onTokenChange])

    useImperativeHandle(ref, () => ({
      reset: () => {
        widgetRef.current?.reset()
      },
    }), [])

    // Если site key не сконфигурирован (локалка/dev) — виджет не показываем
    // и сразу считаем «токен пустой». Бэк при CAPTCHA_ENABLED=0 поле игнорирует.
    useEffect(() => {
      if (!SITE_KEY) {
        onTokenChangeRef.current('')
      }
    }, [])

    if (!SITE_KEY) {
      return null
    }

    return (
      <Turnstile
        ref={widgetRef}
        siteKey={SITE_KEY}
        className={className}
        options={{
          theme: 'auto',
          action,
        }}
        onSuccess={(token) => onTokenChangeRef.current(token)}
        onError={() => onTokenChangeRef.current(null)}
        onExpire={() => onTokenChangeRef.current(null)}
      />
    )
  },
)
