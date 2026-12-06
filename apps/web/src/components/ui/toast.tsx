'use client'

import type { ReactNode } from 'react'
import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useState,
} from 'react'
import { useTranslations } from 'next-intl'
import { X } from 'lucide-react'

import { cn } from '@/lib/utils'

export type ToastVariant = 'default' | 'destructive'

export type ToastPayload = {
  title: string
  description?: string
  variant?: ToastVariant
}

type ToastItem = ToastPayload & {
  id: string
}

type ToastContextValue = {
  toast: (payload: ToastPayload) => void
}

const ToastContext = createContext<ToastContextValue | null>(null)

const TOAST_TTL = 4500

function createToastId() {
  return globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`
}

export function ToastProvider({ children }: { children: ReactNode }) {
  const tActions = useTranslations('actions')
  const [
    items,
    setItems,
  ] = useState<ToastItem[]>([])

  const dismiss = useCallback((id: string) => {
    setItems((prev) => prev.filter((item) => item.id !== id))
  }, [])

  const toast = useCallback(
    (payload: ToastPayload) => {
      const id = createToastId()
      setItems((prev) => [
        ...prev,
        {
          ...payload,
          id,
        },
      ])

      window.setTimeout(() => {
        dismiss(id)
      }, TOAST_TTL)
    },
    [dismiss]
  )

  const value = useMemo<ToastContextValue>(() => ({ toast }), [toast])

  return (
    <ToastContext.Provider value={value}>
      {children}
      <div className="fixed right-4 top-20 z-40 flex w-[min(420px,calc(100vw-2rem))] flex-col gap-2">
        {items.map((item) => (
          <div
            key={item.id}
            className={cn(
              'rounded-[var(--radius-lg)] border border-border bg-card px-4 py-3 text-card-foreground shadow-[var(--elevation-2)]',
              item.variant === 'destructive' &&
                'border-destructive/60 bg-destructive/10 text-destructive'
            )}
          >
            <div className="flex items-start justify-between gap-3">
              <div className="space-y-1">
                <p className="text-sm font-semibold">{item.title}</p>
                {item.description ? (
                  <p className="text-sm text-muted-foreground">
                    {item.description}
                  </p>
                ) : null}
              </div>
              <button
                type="button"
                onClick={() => dismiss(item.id)}
                className="inline-flex cursor-pointer items-center justify-center rounded-[var(--radius-sm)] text-muted-foreground transition-colors hover:text-foreground"
                aria-label={tActions('close')}
              >
                <X className="h-4 w-4" />
              </button>
            </div>
          </div>
        ))}
      </div>
    </ToastContext.Provider>
  )
}

export function useToast() {
  const context = useContext(ToastContext)
  if (!context) {
    throw new Error('useToast должен использоваться внутри ToastProvider')
  }

  return context
}
