/**
 * Повторная попытка оплаты. Перед уходом на страницу банка чекаут запоминает
 * свою ссылку (в ней выбранный вариант услуги) и введённые данные. Если оплата
 * не прошла или отменена, «Попробовать снова» возвращает покупателя к тому же
 * варианту и заполненной форме — иначе он получал бы вариант по умолчанию
 * (другую цену) и пустые поля.
 *
 * Хранилище — sessionStorage: данные живут только в этой вкладке и пропадают
 * с её закрытием. Согласие на раннее оказание услуги не сохраняется: его
 * покупатель даёт заново при каждой оплате.
 */

const STORAGE_KEY = 'expera_checkout_retry'

export type CheckoutRetryForm = {
  buyerEmail: string
  sameRecipient: boolean
  recipientEmail: string
  recipientName: string
  senderMessage: string
  certificateLocale: string
  /** ISO-строка; null — сертификат начинает действовать сразу. */
  validFrom: string | null
}

type CheckoutRetrySnapshot = {
  experienceSlug: string
  /** Query чекаута без «?», например `experience=spa&option=1&duration=60`. */
  query: string
  form: CheckoutRetryForm
}

function getStorage(): Storage | null {
  try {
    return typeof window === 'undefined' ? null : window.sessionStorage
  } catch {
    // Хранилище бывает недоступно (приватный режим, запрет cookies).
    return null
  }
}

export function saveCheckoutRetry(snapshot: CheckoutRetrySnapshot): void {
  try {
    getStorage()?.setItem(STORAGE_KEY, JSON.stringify(snapshot))
  } catch {
    // Без снапшота повтор просто откроет чекаут с нуля.
  }
}

/** Снапшот этой услуги или null, если его нет или он от другой услуги. */
export function readCheckoutRetry(experienceSlug: string): CheckoutRetrySnapshot | null {
  try {
    const raw = getStorage()?.getItem(STORAGE_KEY)
    if (!raw) return null
    const snapshot = JSON.parse(raw) as CheckoutRetrySnapshot
    if (snapshot?.experienceSlug !== experienceSlug || typeof snapshot.query !== 'string' || !snapshot.form) {
      return null
    }
    return snapshot
  } catch {
    return null
  }
}

export function clearCheckoutRetry(): void {
  try {
    getStorage()?.removeItem(STORAGE_KEY)
  } catch {
    // Нечего чистить.
  }
}
