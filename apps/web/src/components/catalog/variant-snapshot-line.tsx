'use client'

import {
  useLocale, useTranslations
} from 'next-intl'

import { formatDuration } from '@/lib/format-duration'
import { personCountLabel } from '@/lib/experience/person-count'
import { pickI18nString } from '@/lib/i18n/pick-i18n'

type LocalizedTitle = {
  title_i18n?: Record<string, unknown>
}

type VariantSnapshot = {
  person_count?: number
  /** Отсутствует у сертификатов, выпущенных раньше — читается как «точное количество». */
  person_count_is_upper_bound?: boolean | null
  duration_minutes?: number | null
  group?: LocalizedTitle
  value?: LocalizedTitle
}

export type VariantSnapshotParts = {
  personCount: number | null
  /** Считать ли `personCount` верхней границей («до N чел.»). */
  personCountIsUpperBound: boolean
  /** Отформатированная продолжительность, например «1 ч 30 мин». */
  duration: string | null
  /** Подпись раздела: своя из снапшота, иначе встроенный «Формат». */
  groupLabel: string
  /** Название выбранного значения раздела. */
  valueTitle: string | null
}

function parse(snapshot: unknown): VariantSnapshot | null {
  if (!snapshot || typeof snapshot !== 'object') return null
  return snapshot as VariantSnapshot
}

/**
 * Разбирает `*_variant_snapshot` с сертификата или активации.
 *
 * Источник — снапшот, а не живая опция: партнёр мог с тех пор переименовать
 * формат или поднять цену, а выпущенный сертификат обязан остаться прежним.
 * Одна реализация на строку-сводку и на табличные строки печатной карточки —
 * подписи в них обязаны совпадать с backend-PDF (см. TECHDEBT T6).
 */
export function useVariantSnapshotParts(snapshot: unknown): VariantSnapshotParts | null {
  const locale = useLocale()
  const t = useTranslations('experience')

  const parsed = parse(snapshot)
  if (!parsed) return null

  const duration = parsed.duration_minutes
    ? formatDuration(parsed.duration_minutes, {
      hoursShort: t('hoursShort'),
      minutesShort: t('minutesShort'),
    })
    : null

  return {
    personCount: parsed.person_count ?? null,
    personCountIsUpperBound: Boolean(parsed.person_count_is_upper_bound),
    duration,
    // У пресетного «Формата» заголовка в снапшоте нет — берём свой.
    groupLabel: pickI18nString(parsed.group?.title_i18n, locale, '') || t('variantGroupFormat'),
    valueTitle: pickI18nString(parsed.value?.title_i18n, locale, '') || null,
  }
}

type Props = {
  /** `*_variant_snapshot` с сертификата или активации. В схеме — unknown. */
  snapshot: unknown
  /** Включить количество человек в строку (партнёрский экран показывает всё разом). */
  withPersonCount?: boolean
  className?: string
}

/** Оси варианта одной строкой: «Вариант: 1 ч 30 мин · Спортивный». */
export function VariantSnapshotLine({
  snapshot,
  withPersonCount = false,
  className,
}: Props) {
  const t = useTranslations('experience')
  const parts = useVariantSnapshotParts(snapshot)

  if (!parts) return null

  const chunks: string[] = []

  if (withPersonCount && parts.personCount) {
    chunks.push(personCountLabel(t, parts.personCount, parts.personCountIsUpperBound))
  }
  if (parts.duration) {
    chunks.push(parts.duration)
  }
  if (parts.valueTitle) {
    chunks.push(parts.valueTitle)
  }

  if (chunks.length === 0) return null

  return (
    <p className={className} data-testid="certificate-variant">
      {t('variantSummaryLabel')}: {chunks.join(' · ')}
    </p>
  )
}
