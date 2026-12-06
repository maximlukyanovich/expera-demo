'use client'

import {
  useCallback, useMemo, useState
} from 'react'
import {
  useLocale, useTranslations
} from 'next-intl'

import { formatDuration } from '@/lib/format-duration'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { effectiveOptionPrice } from '@/lib/experience-variants'
import {
  ANY_PERSON_COUNT, personCountLabel, resolveUpperBound
} from '@/lib/experience/person-count'
import { formatPriceDisplay } from '@/lib/utils'

export type VariantOption = {
  id: string
  person_count?: number | null
  person_count_is_upper_bound?: boolean | null
  duration_minutes?: number | null
  group_value_id?: string | null
  price_gel: string
  promo_price_gel?: string | null
  is_available?: boolean
}

export type VariantGroupValue = {
  id: string
  slug?: string
  title?: string
  title_i18n?: Record<string, unknown>
  sort_order?: number
}

export type VariantGroup = {
  id: string
  kind?: string
  slug?: string
  title?: string
  title_i18n?: Record<string, unknown>
  unit?: string
  unit_i18n?: Record<string, unknown>
  sort_order?: number
  values?: VariantGroupValue[]
}

export type RenderChip = {
  value: string
  label: string
  annotation: string | null
  disabled: boolean
  /** Стабильный ключ для testid: у разделов это слаг, а не UUID значения. */
  testValue: string
}

export type RenderGroup = {
  id: string
  slug: string
  label: string
  /** Значение единственное: показываем его, но выбирать нечего. */
  readOnly: boolean
  items: RenderChip[]
  selected: string | null
}

type Params = {
  options: readonly VariantOption[] | null | undefined
  optionGroups?: readonly VariantGroup[] | null
  /** Потолок цены (остаток сертификата): комбинации дороже — недоступны. */
  maxAffordable?: number | null
  /** Начальная комбинация (из URL или ранее выбранная). */
  initialOptionId?: string | null
}

const PEOPLE_AXIS = 'people'
const DURATION_AXIS = 'duration'

function isSet<T>(value: T | null | undefined): value is T {
  return value !== null && value !== undefined
}

type Axis = {
  id: string
  slug: string
  label: string
  /** Достаёт координату комбинации по этой оси. */
  read: (option: VariantOption) => string | null
  /** Подпись значения. */
  labelOf: (value: string) => string
  /** Порядок значений. */
  order: (value: string) => number
  /** Читаемый ключ значения для testid. */
  testValueOf: (value: string) => string
}

function isAvailable(option: VariantOption, maxAffordable?: number | null): boolean {
  if (option.is_available === false) return false
  if (!isSet(maxAffordable)) return true
  const price = effectiveOptionPrice(option)
  return !Number.isFinite(price) || price <= maxAffordable
}

/** Дешёвейшая комбинация из набора: сначала доступные, иначе хоть какая-то. */
function cheapest(
  options: readonly VariantOption[],
  maxAffordable?: number | null
): VariantOption | null {
  if (options.length === 0) return null

  const pool = options.filter((option) => isAvailable(option, maxAffordable))
  const source = pool.length > 0 ? pool : options

  return source.reduce((best, option) => {
    const price = effectiveOptionPrice(option)
    const bestPrice = effectiveOptionPrice(best)
    if (!Number.isFinite(bestPrice)) return option
    return Number.isFinite(price) && price < bestPrice ? option : best
  })
}

function matches(
  option: VariantOption,
  axes: Axis[],
  selection: Record<string, string | null>,
  upTo: number
): boolean {
  for (let index = 0; index < upTo; index += 1) {
    const axis = axes[index]
    const chosen = selection[axis.id]
    if (isSet(chosen) && axis.read(option) !== chosen) {
      return false
    }
  }
  return true
}

export function useVariantSelection({
  options,
  optionGroups,
  maxAffordable = null,
  initialOptionId = null,
}: Params) {
  const locale = useLocale()
  const t = useTranslations('experience')

  const all = useMemo(() => (options ?? []).slice(), [options])

  // Оси в порядке каскада: люди → продолжительность → разделы из админки.
  const axes = useMemo<Axis[]>(() => {
    if (all.length === 0) return []

    const result: Axis[] = [
      {
        id: PEOPLE_AXIS,
        slug: PEOPLE_AXIS,
        label: t('variantGroupPeople'),
        // Комбинации без количества сводятся к одному значению оси: иначе
        // «по договорённости» размножалось бы по числу таких строк.
        read: (option) => (isSet(option.person_count)
          ? String(option.person_count)
          : ANY_PERSON_COUNT),
        labelOf: (value) => personCountLabel(t, value, resolveUpperBound(all, value)),
        // «По договорённости» ставим последним: конкретные числа читаются первыми.
        order: (value) => (value === ANY_PERSON_COUNT ? Number.MAX_SAFE_INTEGER : Number(value)),
        testValueOf: (value) => value,
      },
    ]

    if (all.some((option) => isSet(option.duration_minutes))) {
      result.push({
        id: DURATION_AXIS,
        slug: DURATION_AXIS,
        label: t('variantGroupDuration'),
        read: (option) => (isSet(option.duration_minutes) ? String(option.duration_minutes) : null),
        labelOf: (value) => formatDuration(Number(value), {
          hoursShort: t('hoursShort'),
          minutesShort: t('minutesShort'),
        }),
        order: (value) => Number(value),
        testValueOf: (value) => value,
      })
    }

    const usedValueIds = new Set(
      all.map((option) => option.group_value_id).filter((id): id is string => Boolean(id))
    )

    const groups = (optionGroups ?? [])
      .slice()
      .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))

    for (const group of groups) {
      const values = (group.values ?? [])
        .filter((value) => usedValueIds.has(value.id))
        .sort((a, b) => (a.sort_order ?? 0) - (b.sort_order ?? 0))

      // Раздел существует, только если на его значения ссылаются комбинации:
      // пустой справочник рендерить нечем.
      if (values.length === 0) continue

      const byId = new Map(values.map((value) => [
        value.id,
        value
      ]))
      const positions = new Map(values.map((value, index) => [
        value.id,
        index
      ]))
      const unit = pickI18nString(group.unit_i18n, locale, group.unit ?? '')

      result.push({
        id: group.id,
        slug: group.slug ?? group.id,
        // У пресетного «Формата» подписи в админке нет — берём свою.
        label: pickI18nString(group.title_i18n, locale, group.title ?? '') || t('variantGroupFormat'),
        read: (option) => option.group_value_id ?? null,
        labelOf: (value) => {
          const found = byId.get(value)
          if (!found) return ''
          const title = pickI18nString(found.title_i18n, locale, found.title ?? '')
          return unit ? `${title} ${unit}` : title
        },
        order: (value) => positions.get(value) ?? 0,
        testValueOf: (value) => byId.get(value)?.slug ?? value,
      })
    }

    return result
  }, [
    all,
    optionGroups,
    locale,
    t
  ])

  /**
   * Достраивает выбор до полной комбинации, начиная с заданного префикса.
   *
   * `allowAuto` отличает первый рендер от реакции на клик: поп-ап открывается
   * пустым, но как только покупатель выбрал количество человек, нижние оси
   * заполняются дешёвейшими сами — иначе один выбор требовал бы трёх кликов.
   */
  const complete = useCallback((prefix: Record<string, string | null>) => {
    const next: Record<string, string | null> = {}

    for (let index = 0; index < axes.length; index += 1) {
      const axis = axes[index]
      const candidates = all.filter((option) => matches(option, axes, next, index))
      const values = new Set(
        candidates.map((option) => axis.read(option)).filter((value): value is string => isSet(value))
      )
      const availableValues = new Set(
        candidates
          .filter((option) => isAvailable(option, maxAffordable))
          .map((option) => axis.read(option))
          .filter((value): value is string => isSet(value))
      )

      // Уже выбранное значение сохраняем, если оно всё ещё есть и доступно:
      // смена количества человек не должна сбрасывать формат, который покупатель
      // выбрал сам. Если доступных значений нет вовсе — держим выбор как есть,
      // чтобы вместо распроданного варианта не подставился произвольный.
      const requested = prefix[axis.id]
      if (
        isSet(requested)
        && values.has(requested)
        && (availableValues.has(requested) || availableValues.size === 0)
      ) {
        next[axis.id] = requested
        continue
      }

      const best = cheapest(candidates, maxAffordable)
      next[axis.id] = best ? axis.read(best) : null
    }

    return next
  }, [
    axes,
    all,
    maxAffordable
  ])

  const initialSelection = useMemo(() => {
    const initial = initialOptionId
      ? all.find((option) => String(option.id) === String(initialOptionId))
      : null

    if (initial) {
      const prefix: Record<string, string | null> = {}
      for (const axis of axes) {
        prefix[axis.id] = axis.read(initial)
      }
      return complete(prefix)
    }

    return complete({})
  }, [
    all,
    axes,
    complete,
    initialOptionId
  ])

  const [
    override,
    setOverride
  ] = useState<Record<string, string | null> | null>(null)
  const selection = override ?? initialSelection

  const select = useCallback((axisId: string, value: string) => {
    setOverride((current) => {
      const base = current ?? initialSelection
      const prefix: Record<string, string | null> = {}

      // Текущий выбор переносим целиком, изменённую ось перебиваем. Нижестоящие
      // оси complete() сохранит, если значения ещё доступны, и подставит
      // дешёвейшие — только там, где прежние пропали. Пересборка одним
      // обновлением состояния: два useEffect давали бы кадр с пустой ценой.
      for (const axis of axes) {
        prefix[axis.id] = axis.id === axisId ? value : (base[axis.id] ?? null)
      }

      return complete(prefix)
    })
  }, [
    axes,
    complete,
    initialSelection
  ])

  const selectedOption = useMemo(() => {
    if (axes.length === 0) return null
    if (axes.some((axis) => !isSet(selection[axis.id]))) return null

    return all.find(
      (option) => axes.every((axis) => axis.read(option) === selection[axis.id])
    ) ?? null
  }, [
    all,
    axes,
    selection
  ])

  const groups = useMemo<RenderGroup[]>(() => {
    // Первый проход: какие разделы вообще выводим.
    //
    // Критерий глобальный — сколько значений у оси во всей услуге, а не при
    // текущем выборе. По текущему выбору считать нельзя: если у 1 чел. одна
    // продолжительность, а у 2 чел. две, раздел исчезал бы и появлялся при
    // переключении людей. Раздел с единственным значением на всю услугу не
    // выводим совсем: выбирать нечего, а значение видно в сводке.
    const visible = axes
      .map((axis, index) => {
        const candidates = all.filter((option) => matches(option, axes, selection, index))
        const values = [
          ...new Set(
            candidates
              .map((option) => axis.read(option))
              .filter((value): value is string => isSet(value))
          ),
        ].sort((a, b) => axis.order(a) - axis.order(b))

        const globalValues = new Set(
          all.map((option) => axis.read(option)).filter((value): value is string => isSet(value))
        )

        return {
          axis,
          index,
          candidates,
          values,
          globalValues
        }
      })
      // Количество человек показываем и когда значение одно: покупателю важно
      // видеть, на скольких рассчитана услуга, и раньше эта строка терялась.
      // Такой раздел рендерится нередактируемым (см. `readOnly` ниже).
      //
      // Исключение — единственное значение «по договорённости»: оно ничего не
      // сообщает, размер группы обсуждается отдельно. Тот же принцип действует
      // в PDF сертификата, где количество печатается только начиная с двух.
      .filter((entry) => {
        if (entry.globalValues.size > 1) return true
        if (entry.axis.id !== PEOPLE_AXIS) return false
        return !entry.globalValues.has(ANY_PERSON_COUNT)
      })

    // Абсолютную цену показывает первый выводимый раздел. Исключение —
    // количество человек: когда под ним есть ещё разделы, одна цифра на чипе
    // ничего не значит, поэтому цену там не пишем (так и в дизайне 1c).
    const absoluteAt = visible.length > 1 && visible[0]?.axis.id === PEOPLE_AXIS ? 1 : 0

    return visible.map((entry, position) => {
      const {
        axis, candidates, values
      } = entry
      const bestByValue = new Map<string, number>()
      for (const value of values) {
        const best = cheapest(
          candidates.filter((option) => axis.read(option) === value),
          maxAffordable
        )
        if (best) {
          bestByValue.set(value, effectiveOptionPrice(best))
        }
      }
      const groupMin = bestByValue.size > 0 ? Math.min(...bestByValue.values()) : null

      return {
        id: axis.id,
        slug: axis.slug,
        label: axis.label,
        // Выбирать не из чего — показываем значение как факт, а не как кнопку.
        readOnly: entry.globalValues.size <= 1,
        selected: selection[axis.id] ?? null,
        items: values.map((value) => {
          const available = candidates.some(
            (option) => axis.read(option) === value && isAvailable(option, maxAffordable)
          )
          const price = bestByValue.get(value)

          let annotation: string | null = null
          if (!available) {
            // Цена того, что нельзя купить, — шум.
            annotation = t('variantUnavailable')
          } else if (isSet(price)) {
            if (position === absoluteAt) {
              annotation = `${formatPriceDisplay(String(price))} ₾`
            } else if (position > absoluteAt && isSet(groupMin) && price > groupMin) {
              // Надбавка к самому дешёвому значению раздела; у него самого
              // пометки нет вовсе.
              annotation = t('variantSurcharge', {
                value: formatPriceDisplay(String(price - groupMin)),
              })
            }
          }

          return {
            value,
            label: axis.labelOf(value),
            annotation,
            disabled: !available,
            testValue: axis.testValueOf(value),
          }
        }),
      }
    })
  }, [
    all,
    axes,
    maxAffordable,
    selection,
    t
  ])

  const summaryParts = useMemo(() => {
    const parts: string[] = []
    for (const axis of axes) {
      // Количество человек теперь всегда стоит отдельным разделом (в том числе
      // нередактируемым), и в сводке оно было бы вторым таким же текстом.
      if (axis.id === PEOPLE_AXIS) continue
      const value = selection[axis.id]
      if (isSet(value)) {
        parts.push(axis.labelOf(value))
      }
    }
    return parts
  }, [
    axes,
    selection
  ])

  // Оси кроме количества человек — для карточки сертификата: там они идут
  // отдельными строками, как в backend-PDF, а не одной сводкой.
  const variantRows = useMemo(
    () => axes
      .filter((axis) => axis.id !== PEOPLE_AXIS)
      .map((axis) => {
        const value = selection[axis.id]
        return isSet(value)
          ? {
            label: axis.label,
            value: axis.labelOf(value),
          }
          : null
      })
      .filter((row): row is { label: string; value: string } => row !== null && Boolean(row.value)),
    [
      axes,
      selection
    ]
  )

  const totalPrice = selectedOption ? effectiveOptionPrice(selectedOption) : null
  const originalPrice = selectedOption?.promo_price_gel
    ? parseFloat(selectedOption.price_gel)
    : null

  return {
    groups,
    selection,
    selectedOption,
    selectedOptionId: selectedOption ? String(selectedOption.id) : null,
    summaryParts,
    summary: summaryParts.join(' · '),
    variantRows,
    totalPrice,
    originalPrice,
    isComplete: isSet(selectedOption),
    isAffordable: !isSet(totalPrice) || !isSet(maxAffordable) || totalPrice <= maxAffordable,
    select,
  }
}
