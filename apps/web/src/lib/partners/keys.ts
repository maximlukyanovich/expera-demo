/**
 * Порядок пунктов в списках партнёрской страницы.
 *
 * Сами списки в `messages/*.json` — объекты с семантическими ключами, а не
 * массивы: хук `check_locale_parity` не заходит внутрь массивов, поэтому список
 * из шести пунктов в ru и пяти в ka прошёл бы проверку молча. Порядок вывода
 * при этом не должен зависеть от порядка ключей в JSON — его задают кортежи
 * ниже, и их же использует печатная раздатка `/print/partner-pitch`.
 */

export const IDEA_STEP_KEYS = [
  'catalog',
  'gift',
  'visit',
] as const

export const HOW_IT_WORKS_STEP_KEYS = [
  'list',
  'buy',
  'book',
  'serve',
  'payout',
] as const

export const BENEFIT_KEYS = [
  'clients',
  'result',
  'channel',
  'price',
] as const

export const AUDIENCE_KEYS = [
  'spa',
  'active',
  'tours',
  'photo',
  'sport',
  'other',
] as const

export const CONDITION_KEYS = [
  'payout',
  'commission',
  'noSubscription',
  'noUpfront',
  'contacts',
  'confirmation',
  'noShow',
  'pause',
] as const

/**
 * Условия для печатной раздатки — короче на два пункта.
 *
 * Питч свёрстан под один лист A4, и полный список из шести пунктов выводил
 * содержимое за его пределы. На сайте место не ограничено, поэтому там
 * показываем все условия, включая no-show и приостановку услуг.
 */
export const PITCH_CONDITION_KEYS = [
  'payout',
  'commission',
  'contacts',
  'confirmation',
] as const

export const EXAMPLE_STEP_KEYS = [
  'book',
  'serve',
  'payout',
] as const

export const QUALITY_KEYS = [
  'feedback',
  'complaints',
  'suspension',
] as const
