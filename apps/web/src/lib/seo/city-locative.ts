import { getCities } from '@/lib/api/gifts-api'

/**
 * Форма «где» по слагу города — для страниц, где город приходит фильтром
 * (`?city=batumi`), а карточки услуги под рукой нет.
 *
 * Справочник городов кешируется на час, поэтому запрос здесь почти всегда
 * бесплатный. Ошибку глотаем намеренно: метаданные не должны падать из-за
 * недоступного справочника — без формы заголовок просто скажет «в Грузии».
 */
export async function getCityLocativeBySlug(
  citySlug?: string
): Promise<Record<string, unknown> | undefined> {
  const normalized = citySlug?.trim().toLowerCase()
  if (!normalized) {
    return undefined
  }

  try {
    const cities = await getCities()
    return cities.results.find((city) => city.slug === normalized)?.title_locative_i18n
  } catch {
    return undefined
  }
}
