// Подпись количества человек.
//
// Пустое количество — «По договорённости»: размер группы обсуждается отдельно.
// Отдельного значения под это в данных нет, и это осознанно: «неопределённое
// количество» и есть отсутствие числа, а два представления одного состояния
// разъезжаются — на витрине это давало два неразличимых чипа.

type Translate = (key: string, values?: Record<string, string | number>) => string

/** Значение оси, под которым живут комбинации без количества. */
export const ANY_PERSON_COUNT = 'any'

type PersonCountSource = {
  person_count?: number | null
  person_count_is_upper_bound?: boolean | null
}

/**
 * Подпись количества.
 *
 * `t` — переводчик неймспейса `experience`: ключи `peopleLabel`,
 * `peopleLabelUpTo` и `peopleLabelAny`.
 */
export function personCountLabel(
  t: Translate,
  value: number | string | null | undefined,
  isUpperBound?: boolean | null
): string {
  if (value === null || value === undefined || value === '' || value === ANY_PERSON_COUNT) {
    return t('peopleLabelAny')
  }
  return isUpperBound ? t('peopleLabelUpTo', { value }) : t('peopleLabel', { value })
}

/** Признак «до N» для значения оси: у комбинаций с одним числом он общий. */
export function resolveUpperBound(
  options: ReadonlyArray<PersonCountSource>,
  value: string
): boolean {
  if (value === ANY_PERSON_COUNT) {
    return false
  }

  const parsed = Number(value)
  const flags = new Set<boolean>()
  for (const option of options) {
    if (option.person_count === parsed) {
      flags.add(Boolean(option.person_count_is_upper_bound))
    }
  }

  // Смешанная настройка бессмысленна для покупателя; в этом случае подписываем
  // точным числом — самым узким из обещаний.
  return flags.size === 1 && flags.has(true)
}
