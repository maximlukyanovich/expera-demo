'use client'

import { useState } from 'react'
import {
  useParams, useRouter, useSearchParams
} from 'next/navigation'
import { useTranslations } from 'next-intl'

import { Button } from '@/components/ui/button'
import {
  resolveSandboxPayment, type SandboxOutcome
} from '@/lib/api/gifts-api'

// Dev/e2e fake-bank страница. Заменяет страницу банка в sandbox-режиме:
// пользователь выбирает исход → бэкенд резолвит заказ → return-страница поллит статус.
// В production сюда никто не редиректит, а resolve-endpoint всё равно закрыт (404).
export default function SandboxPayPage() {
  const t = useTranslations('checkoutSandbox')
  const router = useRouter()
  const params = useParams()
  const searchParams = useSearchParams()

  const locale = (params?.locale as string) || 'ru'
  const order = searchParams.get('order') ?? ''
  const experience = searchParams.get('experience') ?? ''
  const [
    busy,
    setBusy
  ] = useState<SandboxOutcome | null>(null)

  async function choose(outcome: SandboxOutcome) {
    if (!order || busy) return
    setBusy(outcome)
    try {
      await resolveSandboxPayment(order, outcome)
    } catch {
      // Игнорируем — return-страница покажет актуальный статус (или ошибку).
    }
    const qs = new URLSearchParams({ order })
    if (experience) qs.set('experience', experience)
    router.replace(`/${locale}/checkout/return?${qs}`)
  }

  return (
    <main className="mx-auto flex min-h-[60svh] max-w-md flex-col items-center justify-center gap-6 px-4 py-10 text-center">
      <div
        className="rounded-[var(--radius-sm)] border border-border bg-muted px-3 py-1 text-xs font-medium uppercase tracking-wide text-muted-foreground"
        data-testid="sandbox-badge"
      >
        {t('badge')}
      </div>

      <div className="space-y-2">
        <h1 className="text-2xl font-semibold">{t('title')}</h1>
        <p className="text-sm text-muted-foreground">{t('description')}</p>
      </div>

      {!order ? (
        <p className="text-sm text-destructive">{t('noOrder')}</p>
      ) : (
        <div className="flex w-full flex-col gap-3">
          <Button
            size="lg"
            className="w-full cursor-pointer"
            disabled={busy !== null}
            onClick={() => choose('success')}
            data-testid="sandbox-success"
          >
            {t('success')}
          </Button>
          <Button
            size="lg"
            variant="outline"
            className="w-full cursor-pointer"
            disabled={busy !== null}
            onClick={() => choose('failure')}
            data-testid="sandbox-failure"
          >
            {t('failure')}
          </Button>
          <Button
            size="lg"
            variant="ghost"
            className="w-full cursor-pointer"
            disabled={busy !== null}
            onClick={() => choose('cancel')}
            data-testid="sandbox-cancel"
          >
            {t('cancel')}
          </Button>
        </div>
      )}
    </main>
  )
}
