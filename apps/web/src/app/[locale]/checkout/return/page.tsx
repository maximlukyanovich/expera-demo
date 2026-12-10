'use client'

import {
  useEffect,
  useMemo,
  useState
} from 'react'
import {
  useParams,
  useRouter,
  useSearchParams
} from 'next/navigation'
import { useTranslations } from 'next-intl'
import {
  AlertCircle,
  Loader2,
} from 'lucide-react'

import { Button } from '@/components/ui/button'
import { getOrderStatus } from '@/lib/api/gifts-api'
import {
  clearCheckoutRetry,
  readCheckoutRetry,
} from '@/lib/checkout-retry'

const TIMEOUT_MS = 60_000
const POLL_INTERVAL_MS = 2_000

export default function CheckoutReturnPage() {
  const t = useTranslations('checkoutReturn')
  const router = useRouter()
  const params = useParams()
  const searchParams = useSearchParams()

  const locale = params.locale as string
  const orderId = useMemo(() => (searchParams.get('order') || '').trim(), [searchParams])
  const experienceSlug = useMemo(() => (searchParams.get('experience') || '').trim(), [searchParams])

  const [
    remoteStatus,
    setRemoteStatus
  ] = useState<'paid' | 'failed' | 'cancelled' | 'error' | null>(null)
  const [
    elapsed,
    setElapsed
  ] = useState(0)

  const viewStatus: 'pending' | 'paid' | 'failed' | 'cancelled' | 'error' = !orderId
    ? 'error'
    : (remoteStatus ?? 'pending')

  useEffect(() => {
    if (!orderId) {
      return undefined
    }

    let cancelled = false

    const startedAt = Date.now()

    // Прогресс-таймер — обновляем каждые 500 мс для плавной анимации полосы
    const progressTimer = window.setInterval(() => {
      if (!cancelled) {
        setElapsed(Date.now() - startedAt)
      }
    }, 500)

    async function poll() {
      try {
        const response = await getOrderStatus(orderId)
        if (cancelled) return

        if (response.status === 'paid' && response.certificate_public_id) {
          // Оплачено — повторять нечего, данные формы больше не нужны.
          clearCheckoutRetry()
          setRemoteStatus('paid')
          router.replace(`/${locale}/certificates/${response.certificate_public_id}?from=payment`)
          return
        }

        if (response.status === 'failed') {
          setRemoteStatus('failed')
          return
        }

        if (response.status === 'cancelled') {
          setRemoteStatus('cancelled')
          return
        }

        if (Date.now() - startedAt >= TIMEOUT_MS) {
          setRemoteStatus('error')
          return
        }

        window.setTimeout(poll, POLL_INTERVAL_MS)
      } catch {
        if (cancelled) return
        setRemoteStatus('error')
      }
    }

    poll()

    return () => {
      cancelled = true
      window.clearInterval(progressTimer)
    }
  }, [
    orderId,
    locale,
    router,
  ])

  const progressPercent = Math.min((elapsed / TIMEOUT_MS) * 100, 100)

  const isError = viewStatus === 'failed' || viewStatus === 'cancelled' || viewStatus === 'error'

  // Заголовок называет итог: «Проверяем оплату» над отказом читался как незавершённая проверка.
  const title = viewStatus === 'failed'
    ? t('titleFailed')
    : viewStatus === 'cancelled'
      ? t('titleCancelled')
      : viewStatus === 'error'
        ? t('titleError')
        : t('title')

  const retryCheckout = () => {
    // Вернуть тот же вариант услуги и заполненную форму; без снапшота — чекаут услуги с нуля.
    const snapshot = readCheckoutRetry(experienceSlug)
    const query = snapshot?.query || `experience=${encodeURIComponent(experienceSlug)}`
    router.push(`/${locale}/checkout?${query}`)
  }

  return (
    <div className="mx-auto max-w-xl px-4 py-10">
      <h1 className="text-2xl font-bold mb-4">{title}</h1>

      {viewStatus === 'pending' && (
        <div
          className="flex flex-col gap-3 rounded-lg border border-border bg-card p-4 text-sm text-muted-foreground"
          data-testid="return-pending"
        >
          <div className="flex items-center gap-3">
            <Loader2 className="h-4 w-4 animate-spin shrink-0" />
            {t('pending')}
          </div>
          <div className="h-1.5 rounded-full bg-muted overflow-hidden">
            <div
              className="h-full bg-primary/40 transition-all duration-500"
              style={{ width: `${progressPercent}%` }}
            />
          </div>
        </div>
      )}

      {viewStatus === 'paid' && (
        <div
          className="rounded-lg border border-border bg-card p-4 text-sm text-muted-foreground"
          data-testid="return-paid"
        >
          {t('paid')}
        </div>
      )}

      {isError && (
        <div className="rounded-lg border border-border bg-card p-4" data-testid={`return-${viewStatus}`}>
          <div className="flex items-center gap-2 text-sm text-foreground">
            <AlertCircle className="h-4 w-4 shrink-0" />
            {viewStatus === 'failed' ? t('failed') : viewStatus === 'cancelled' ? t('cancelled') : t('error')}
          </div>

          <div className="mt-4 flex gap-2 flex-wrap">
            {experienceSlug && (
              <Button
                type="button"
                onClick={retryCheckout}
              >
                {t('tryAgain')}
              </Button>
            )}
            <Button
              type="button"
              variant={experienceSlug ? 'secondary' : 'default'}
              onClick={() => router.push(`/${locale}/catalog`)}
            >
              {t('backToCatalog')}
            </Button>
          </div>
        </div>
      )}
    </div>
  )
}
