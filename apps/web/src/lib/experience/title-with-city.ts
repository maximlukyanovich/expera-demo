import { pickI18nString } from '@/lib/i18n/pick-i18n'

/** Ниже этой длины основу не укорачиваем — обрезать нечего. */
const MIN_STEM_LENGTH = 5

/**
 * Основа названия города из формы «где»: «в Батуми» → «Бату», «ბათუმში» → «ბათუმ».
 *
 * Предлог (там, где он есть) — всегда первое слово; в грузинском форма состоит
 * из одного слова с послелогом внутри. Хвост отрезаем, чтобы основа пережила
 * падежное окончание («по Тбилиси», «Мцхету») и грузинский послелог.
 */
function cityStem(phrase: string): string {
  const words = phrase.trim().split(/\s+/u)
  const core = words.length > 1 ? words.slice(1).join(' ') : words[0]

  return core.length > MIN_STEM_LENGTH ? core.slice(0, -2) : core
}

/**
 * Город уже назван в самом заголовке — «Городская экскурсия по Тбилиси».
 *
 * Проверка нестрогая по устройству: она сравнивает основы, а не словоформы,
 * потому что название склоняет город как ему удобно. Ошибка в любую сторону
 * недорога: не распознали — получится приписка к названию, которое и так
 * упоминает город; распознали лишнее — заголовок останется без приписки, как
 * до этой правки.
 */
export function isCityAlreadyInTitle(title: string, cityPhrase: string): boolean {
  const stem = cityStem(cityPhrase).toLowerCase()
  return stem.length > 0 && title.toLowerCase().includes(stem)
}

/**
 * Заголовок услуги с городом: «Свадебная фотосессия в Батуми».
 *
 * Город приходит из базы готовой фразой с предлогом — по одной на язык, потому
 * что правилом её не собрать: в русском часть топонимов склоняется, а в
 * грузинском послеложную форму (ბათუმი → ბათუმში) для части названий нельзя
 * вывести отбрасыванием окончания. Порядок слов при этом одинаков во всех трёх
 * языках, так что склейка одна.
 *
 * Форма не задана — возвращаем название как есть: заголовок без города лучше,
 * чем заголовок с городом на чужом языке.
 */
export function experienceTitleWithCity(
  title: string,
  cityLocativeI18n: Record<string, unknown> | null | undefined,
  locale: string
): string {
  const phrase = pickI18nString(cityLocativeI18n, locale, '').trim()
  if (!phrase || isCityAlreadyInTitle(title, phrase)) {
    return title
  }

  return `${title} ${phrase}`
}
