/**
 * Деривация продолжительности и цены из комбинаций услуги.
 *
 * Продолжительность живёт только на комбинации (плоское поле у услуги удалено),
 * поэтому карточки и страница услуги считают её отсюда. Когда различных значений
 * больше одного, показываем «от» — иначе одна цифра выдаёт вариативность за факт.
 */

export type VariantPriceSource = {
  // Опционально, потому что карточки каталога описывают данные структурно и
  // рендерят в том числе предложенные услуги, где цена ещё не проставлена.
  price_gel?: string | null
  promo_price_gel?: string | null
  is_available?: boolean
}

export type VariantDurationSource = {
  duration_minutes?: number | null
  is_available?: boolean
}

export type FromValue<T> = {
  value: T
  /** Значений больше одного — показываем «от». */
  isFrom: boolean
}

/** Цена комбинации со скидкой, если она действует. */
export function effectiveOptionPrice(option: VariantPriceSource): number {
  const raw = option.promo_price_gel ?? option.price_gel
  return raw ? parseFloat(raw) : Number.NaN
}

function available<T extends { is_available?: boolean }>(options: readonly T[]): readonly T[] {
  const withFlag = options.filter((option) => option.is_available !== false)
  // Если недоступно всё, лучше показать хоть что-то, чем пустую карточку.
  return withFlag.length > 0 ? withFlag : options
}

/** Минимальная продолжительность среди доступных комбинаций. */
export function resolveDuration(
  options: readonly VariantDurationSource[] | null | undefined
): FromValue<number> | null {
  if (!options?.length) return null

  const minutes = available(options)
    .map((option) => option.duration_minutes)
    .filter((value): value is number => typeof value === 'number' && value > 0)

  if (minutes.length === 0) return null

  return {
    value: Math.min(...minutes),
    isFrom: new Set(minutes).size > 1,
  }
}

export type PriceRange = {
  min?: number | null
  max?: number | null
}

/**
 * Минимальная цена среди доступных комбинаций.
 *
 * При активном фильтре цены считаем минимум только среди подходящих под него:
 * иначе карточка под фильтром «от 400» показывала бы «от 300 ₾» — цену
 * комбинации, которую этот фильтр как раз отсекает.
 */
export function resolvePrice(
  options: readonly VariantPriceSource[] | null | undefined,
  range?: PriceRange
): FromValue<number> | null {
  if (!options?.length) return null

  const all = available(options)
    .map(effectiveOptionPrice)
    .filter((price) => Number.isFinite(price))

  if (all.length === 0) return null

  const min = range?.min ?? null
  const max = range?.max ?? null
  const matching = all.filter(
    (price) => (min === null || price >= min) && (max === null || price <= max)
  )
  // Пустой список означал бы рассинхрон фильтра и выдачи — показываем хоть что-то.
  const prices = matching.length > 0 ? matching : all

  return {
    value: Math.min(...prices),
    isFrom: new Set(prices).size > 1,
  }
}
