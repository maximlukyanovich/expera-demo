/**
 * Параметры ссылки на оформление: по одному на ось выбора.
 *
 *   /ru/checkout?experience=spa-massage-tbilisi&option=2&duration=90&massage-kind=sport
 *
 * Имя третьего параметра берётся из слага раздела, поэтому `experience`,
 * `option` и `duration` зарезервированы на бэкенде.
 *
 * Читаемая форма выбрана осознанно: ссылку видит покупатель, и по ней должно
 * быть понятно, что именно он покупает. Прежний `?option=<uuid>` продолжаем
 * принимать — старые ссылки не должны ломаться.
 */

export const CHECKOUT_PARAM_EXPERIENCE = 'experience'
export const CHECKOUT_PARAM_OPTION = 'option'
export const CHECKOUT_PARAM_DURATION = 'duration'

export type CheckoutOption = {
  id: string
  /** Пусто — «по договорённости»: количество у комбинации не задано. */
  person_count?: number | null
  duration_minutes?: number | null
  group_value_id?: string | null
  price_gel?: string | null
  promo_price_gel?: string | null
  is_available?: boolean
}

export type CheckoutGroup = {
  id: string
  slug?: string
  values?: Array<{ id: string; slug?: string }>
}

export type CheckoutParams = Record<string, string | string[] | undefined>

const UUID_RE = /^[0-9a-f]{8}-[0-9a-f]{4}-[1-5][0-9a-f]{3}-[89ab][0-9a-f]{3}-[0-9a-f]{12}$/i

function first(value: string | string[] | undefined): string {
  return (Array.isArray(value) ? value[0] : value ?? '').trim()
}

function price(option: CheckoutOption): number {
  const raw = option.promo_price_gel ?? option.price_gel
  return raw ? parseFloat(raw) : Number.POSITIVE_INFINITY
}

/** Дешёвейшая доступная комбинация; если доступных нет — просто дешёвейшая. */
function cheapest<T extends CheckoutOption>(options: readonly T[]): T | null {
  if (options.length === 0) return null
  const pool = options.filter((option) => option.is_available !== false)
  const source = pool.length > 0 ? pool : options
  return source.reduce((best, option) => (price(option) < price(best) ? option : best))
}

/** Параметры ссылки для выбранной комбинации. */
export function buildCheckoutParams(
  experienceSlug: string,
  option: CheckoutOption | null | undefined,
  groups: readonly CheckoutGroup[] | null | undefined
): Record<string, string> {
  const params: Record<string, string> = { [CHECKOUT_PARAM_EXPERIENCE]: experienceSlug }
  if (!option) return params

  // Ссылки исторически указывают комбинацию количеством человек, и ломать их
  // не хочется. У комбинации без количества такого ключа нет — подставляем id,
  // разбор ниже его понимает.
  params[CHECKOUT_PARAM_OPTION] = typeof option.person_count === 'number'
    ? String(option.person_count)
    : String(option.id)

  if (option.duration_minutes) {
    params[CHECKOUT_PARAM_DURATION] = String(option.duration_minutes)
  }

  if (option.group_value_id) {
    for (const group of groups ?? []) {
      const value = (group.values ?? []).find((item) => item.id === option.group_value_id)
      if (value?.slug && group.slug) {
        params[group.slug] = value.slug
        break
      }
    }
  }

  return params
}

/** Комбинация по параметрам ссылки; недостающие оси достраиваются дешёвейшей. */
export function resolveCheckoutOption<T extends CheckoutOption>(
  options: readonly T[] | null | undefined,
  groups: readonly CheckoutGroup[] | null | undefined,
  params: CheckoutParams
): T | null {
  const all = options ?? []
  if (all.length === 0) return null

  const optionParam = first(params[CHECKOUT_PARAM_OPTION])

  // Обратная совместимость: раньше в ссылке был id комбинации.
  if (UUID_RE.test(optionParam)) {
    return all.find((option) => String(option.id) === optionParam) ?? null
  }

  let candidates = all.slice()

  if (/^\d+$/.test(optionParam)) {
    const byPeople = candidates.filter((option) => option.person_count === Number(optionParam))
    if (byPeople.length > 0) candidates = byPeople
  }

  const durationParam = first(params[CHECKOUT_PARAM_DURATION])
  if (/^\d+$/.test(durationParam)) {
    const byDuration = candidates.filter(
      (option) => option.duration_minutes === Number(durationParam)
    )
    if (byDuration.length > 0) candidates = byDuration
  }

  for (const group of groups ?? []) {
    if (!group.slug) continue
    const valueSlug = first(params[group.slug])
    if (!valueSlug) continue

    const value = (group.values ?? []).find((item) => item.slug === valueSlug)
    if (!value) continue

    const byValue = candidates.filter((option) => option.group_value_id === value.id)
    if (byValue.length > 0) candidates = byValue
  }

  // Ничего не передали — пусть решает пикер, а не ссылка.
  if (!optionParam && !durationParam) return null

  return cheapest(candidates)
}
