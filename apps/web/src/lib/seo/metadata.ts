import type { Metadata } from 'next'

import type { Locale } from '@/i18n/routing'
import {
  RU_CATEGORY_GENITIVE_BY_NAME,
  RU_CATEGORY_GENITIVE_BY_SLUG
} from '@/content/seo/ru-category-genitives'
import { pickI18nString } from '@/lib/i18n/pick-i18n'
import { isCityAlreadyInTitle } from '@/lib/experience/title-with-city'

const DEFAULT_SITE_URL = 'http://localhost:3000'
const MAX_TITLE_LENGTH = 65
const MAX_DESCRIPTION_LENGTH = 160
const TITLE_BRAND_SUFFIX = '| Expera'

type StaticSeoPageKey =
  | 'home'
  | 'catalog'
  | 'about'
  | 'how-it-works'
  | 'faq'
  | 'partners'
  | 'contacts'
  | 'terms'
  | 'offer'
  | 'privacy'
  | 'refund'
  | 'delivery'
  | 'acceptable-use'
  | 'suggestions'

type SeoText = {
  title: string
  description: string
}

type SeoByLocale = Record<Locale, SeoText>

type BuildSeoMetadataInput = {
  locale: Locale
  title: string
  description: string
  canonical: string
  languagePaths: Record<Locale, string>
  ogImagePath?: string
  robots?: Metadata['robots']
  twitterCard?: 'summary' | 'summary_large_image'
}

const STATIC_PAGE_SEO: Record<StaticSeoPageKey, SeoByLocale> = {
  home: {
    ru: {
      title: 'Expera — подарочные сертификаты на впечатления в Грузии',
      description: 'Платформа для покупки подарочных сертификатов на впечатления в Тбилиси и Батуми. Море, SPA, экскурсии и активные эмоции в подарок.',
    },
    en: {
      title: 'Expera — Gift Certificates for Experiences in Georgia',
      description: 'Platform for purchasing gift certificates for experiences in Tbilisi and Batumi. Sea, SPA, tours, and active emotions as a gift.',
    },
    ka: {
      title: 'Expera — სასაჩუქრე სერტიფიკატები შთაბეჭდილებებზე საქართველოში',
      description: 'პლატფორმა სასაჩუქრე სერტიფიკატების შესაძენად თბილისსა და ბათუმში: ზღვა, SPA, ექსკურსიები და აქტიური ემოციები საჩუქრად.',
    },
  },
  // Каталог общий для всех городов — в выдаче соседствуют Батуми и Тбилиси,
  // и фильтр по городу этот текст не меняет. Поэтому здесь страна, а не город.
  catalog: {
    ru: {
      title: 'Каталог впечатлений в Грузии — подарочные сертификаты | Expera',
      description: 'Подарочные сертификаты на впечатления в Грузии. Выберите оригинальный подарок онлайн на Expera.',
    },
    en: {
      title: 'Experience Catalog in Georgia — Gift Certificates | Expera',
      description: 'Gift certificates for experiences in Georgia. Choose an original gift online at Expera.',
    },
    ka: {
      title: 'შთაბეჭდილებების კატალოგი საქართველოში — სასაჩუქრე სერტიფიკატები | Expera',
      description: 'სასაჩუქრე სერტიფიკატები შთაბეჭდილებებზე საქართველოში. აირჩიეთ ორიგინალური საჩუქარი ონლაინ Expera-ზე.',
    },
  },
  about: {
    ru: {
      title: 'О Expera — платформа подарочных впечатлений',
      description: 'Узнайте, как работает Expera и почему мы делаем подарки простыми, прозрачными и удобными для покупателей и партнёров.',
    },
    en: {
      title: 'About Expera — Platform for Gift Experiences',
      description: 'Learn how Expera works and why we make gifts simple, transparent, and convenient for customers and partners.',
    },
    ka: {
      title: 'Expera-ს შესახებ — სასაჩუქრე შთაბეჭდილებების პლატფორმა',
      description: 'გაიგეთ როგორ მუშაობს Expera და რატომ ვაკეთებთ საჩუქრებს მარტივს, გამჭვირვალეს და მოსახერხებელს.',
    },
  },
  'how-it-works': {
    ru: {
      title: 'Как работает Expera — покупка и использование сертификата',
      description: 'Пошагово о том, как купить подарочный сертификат, выбрать впечатление и использовать его без скрытых условий.',
    },
    en: {
      title: 'How Expera Works — Buying and Using a Certificate',
      description: 'Step by step on how to buy a gift certificate, choose an experience, and use it without hidden conditions.',
    },
    ka: {
      title: 'როგორ მუშაობს Expera — სერტიფიკატის ყიდვა და გამოყენება',
      description: 'ეტაპობრივად: როგორ შეიძინოთ სასაჩუქრე სერტიფიკატი, აირჩიოთ შთაბეჭდილება და გამოიყენოთ ფარული პირობების გარეშე.',
    },
  },
  faq: {
    ru: {
      title: 'Вопросы и ответы — Expera',
      description: 'Ответы на частые вопросы о покупке, сроках действия, замене впечатлений и использовании сертификатов.',
    },
    en: {
      title: 'FAQ — Expera',
      description: 'Answers to frequent questions about purchase, validity period, experience replacement, and certificate usage.',
    },
    ka: {
      title: 'ხშირად დასმული კითხვები — Expera',
      description: 'პასუხები ხშირ კითხვებზე: ყიდვა, მოქმედების ვადა, შთაბეჭდილების ჩანაცვლება და სერტიფიკატის გამოყენება.',
    },
  },
  partners: {
    ru: {
      title: 'Партнёрам — сотрудничество с Expera',
      description: 'Разместите свои впечатления на Expera. Комиссия только после оказания услуги, без абонентской платы и скрытых условий.',
    },
    en: {
      title: 'For Partners — Cooperation with Expera',
      description: 'List your experiences on Expera. Commission only after service delivery, with no subscription fee or hidden terms.',
    },
    ka: {
      title: 'პარტნიორებისთვის — თანამშრომლობა Expera-სთან',
      description: 'განათავსეთ თქვენი შთაბეჭდილებები Expera-ზე. საკომისიო მხოლოდ მომსახურების გაწევის შემდეგ, აბონენტურის გარეშე.',
    },
  },
  contacts: {
    ru: {
      title: 'Контакты Expera',
      description: 'Свяжитесь с командой Expera по вопросам сертификатов, сотрудничества и предложений.',
    },
    en: {
      title: 'Expera Contacts',
      description: 'Contact the Expera team regarding certificates, partnership, and new suggestions.',
    },
    ka: {
      title: 'Expera-ს კონტაქტები',
      description: 'დაუკავშირდით Expera-ს გუნდს სერტიფიკატების, პარტნიორობისა და შეთავაზებების საკითხებზე.',
    },
  },
  terms: {
    ru: {
      title: 'Условия использования Expera',
      description: 'Правила использования сайта, порядок покупки и использования подарочных сертификатов Expera.',
    },
    en: {
      title: 'Expera Terms of Use',
      description: 'Website usage rules and the procedure for purchasing and using Expera gift certificates.',
    },
    ka: {
      title: 'Expera-ს გამოყენების პირობები',
      description: 'საიტის გამოყენების წესები და Expera-ს სასაჩუქრე სერტიფიკატების ყიდვა-გამოყენების პროცედურა.',
    },
  },
  offer: {
    ru: {
      title: 'Публичная оферта Expera',
      description: 'Официальная публичная оферта и условия заключения договора при покупке сертификатов на платформе Expera.',
    },
    en: {
      title: 'Expera Public Offer',
      description: 'Official public offer and contract terms when purchasing certificates on the Expera platform.',
    },
    ka: {
      title: 'Expera-ს საჯარო ოფერტა',
      description: 'ოფიციალური საჯარო ოფერტა და ხელშეკრულების პირობები Expera პლატფორმაზე სერტიფიკატის შეძენისას.',
    },
  },
  privacy: {
    ru: {
      title: 'Политика конфиденциальности Expera',
      description: 'Информация о том, какие данные мы собираем, как их обрабатываем и защищаем.',
    },
    en: {
      title: 'Expera Privacy Policy',
      description: 'Information about what data we collect, how we process it, and how we keep it protected.',
    },
    ka: {
      title: 'Expera-ს კონფიდენციალურობის პოლიტიკა',
      description: 'ინფორმაცია იმაზე, რა მონაცემებს ვაგროვებთ, როგორ ვამუშავებთ და როგორ ვიცავთ მათ.',
    },
  },
  refund: {
    ru: {
      title: 'Политика возврата средств Expera',
      description: 'Условия, сроки и порядок возврата средств за подарочные сертификаты Expera. Рассмотрение до 14 дней, возврат на карту 5–10 рабочих дней.',
    },
    en: {
      title: 'Expera Refund Policy',
      description: 'Conditions, timelines, and procedure for refunding payments for Expera gift certificates. Review within 14 days, refund to card in 5–10 business days.',
    },
    ka: {
      title: 'Expera-ს თანხის დაბრუნების პოლიტიკა',
      description: 'პირობები, ვადები და თანხის დაბრუნების პროცედურა Expera-ს სასაჩუქრე სერტიფიკატებისთვის. განხილვა 14 დღემდე, ბარათზე დაბრუნება 5–10 სამუშაო დღეში.',
    },
  },
  delivery: {
    ru: {
      title: 'Политика доставки Expera',
      description: 'Как и когда получатель получает подарочный сертификат Expera, срок действия ссылки и что делать, если письмо не пришло.',
    },
    en: {
      title: 'Expera Delivery Policy',
      description: 'How and when the recipient receives the Expera gift certificate, how long the link stays valid, and what to do if the email has not arrived.',
    },
    ka: {
      title: 'Expera-ს მიწოდების პოლიტიკა',
      description: 'როგორ და როდის იღებს მიმღები Expera-ს სასაჩუქრე სერტიფიკატს, რამდენ ხანს მოქმედებს ბმული და რა ვქნათ, თუ წერილი არ მოვიდა.',
    },
  },
  'acceptable-use': {
    ru: {
      title: 'Правила допустимого использования — Expera',
      description: 'Какие товары, услуги и действия запрещены на платформе Expera. Требования к партнёрам и покупателям.',
    },
    en: {
      title: 'Acceptable Use Policy — Expera',
      description: 'Which goods, services and activities are prohibited on the Expera platform. Requirements for partners and buyers.',
    },
    ka: {
      title: 'დასაშვები გამოყენების პოლიტიკა — Expera',
      description: 'რომელი საქონელი, მომსახურება და ქმედებაა აკრძალული Expera-ს პლატფორმაზე. მოთხოვნები პარტნიორებისა და მყიდველებისთვის.',
    },
  },
  suggestions: {
    ru: {
      title: 'Предложить впечатление — Expera',
      description: 'Не нашли подходящий подарок? Предложите новое впечатление, и мы добавим его в каталог Expera.',
    },
    en: {
      title: 'Suggest an Experience — Expera',
      description: 'Didn’t find a suitable gift? Suggest a new experience and we will add it to the Expera catalog.',
    },
    ka: {
      title: 'შთაბეჭდილების შემოთავაზება — Expera',
      description: 'ვერ იპოვეთ შესაფერისი საჩუქარი? შემოგვთავაზეთ ახალი შთაბეჭდილება და დავამატებთ Expera-ს კატალოგში.',
    },
  },
}

// Фраза целиком, вместе с предлогом: в грузинском предлога нет, там форма
// «где» — часть самого слова (ბათუმი → ბათუმში). Города приходят из базы,
// здесь остаётся только фолбэк на страну.
const DEFAULT_CITY: Record<Locale, string> = {
  ru: 'в Грузии',
  en: 'in Georgia',
  ka: 'საქართველოში',
}

function normalizeWhitespace(value: string): string {
  return value.replace(/\s+/gu, ' ').trim()
}

function trimTrailingSeoSeparators(value: string): string {
  return value.replace(/[\s\-|—–|,:;.!?]+$/gu, '').trimEnd()
}

function truncateWithEllipsis(value: string, maxLength: number): string {
  const normalized = normalizeWhitespace(value)

  if (normalized.length <= maxLength) {
    return normalized
  }

  const hardLimit = Math.max(1, maxLength - 1)
  const base = normalized.slice(0, hardLimit).trimEnd()
  const lastSpaceIndex = base.lastIndexOf(' ')
  const minWordBoundary = Math.floor(maxLength * 0.6)
  const smartBase = lastSpaceIndex >= minWordBoundary
    ? base.slice(0, lastSpaceIndex)
    : base
  const cleanedBase = trimTrailingSeoSeparators(smartBase)
  const fallbackBase = trimTrailingSeoSeparators(base)
  const finalBase = cleanedBase.length > 0 ? cleanedBase : fallbackBase

  return `${finalBase}…`
}

function truncateSeoText(value: string, maxLength: number): string {
  return truncateWithEllipsis(value, maxLength)
}

function formatTitle(value: string): string {
  const normalized = normalizeWhitespace(value)

  if (normalized.length <= MAX_TITLE_LENGTH) {
    return normalized
  }

  const suffixChunk = ` ${TITLE_BRAND_SUFFIX}`
  if (normalized.endsWith(suffixChunk)) {
    const core = normalized.slice(0, -suffixChunk.length).trimEnd()
    const maxCoreLength = MAX_TITLE_LENGTH - suffixChunk.length

    if (maxCoreLength > 1) {
      const truncatedCore = truncateWithEllipsis(core, maxCoreLength)
      return `${truncatedCore} ${TITLE_BRAND_SUFFIX}`
    }

    return TITLE_BRAND_SUFFIX
  }

  return truncateWithEllipsis(normalized, MAX_TITLE_LENGTH)
}

function formatDescription(value: string): string {
  return truncateSeoText(value, MAX_DESCRIPTION_LENGTH)
}

function getSiteUrl(): string {
  return process.env.NEXT_PUBLIC_SITE_URL ?? DEFAULT_SITE_URL
}

function ensureLeadingSlash(path: string): string {
  return path.startsWith('/') ? path : `/${path}`
}

function resolveOgImageUrl(value: string, siteUrl: string): string {
  if (/^https?:\/\//iu.test(value)) {
    return value
  }

  return new URL(ensureLeadingSlash(value), siteUrl).toString()
}

function toRuGenitive(value: string): string {
  const source = normalizeWhitespace(value)
  const lower = source.toLowerCase()

  if (lower.endsWith('а')) {
    const stem = lower.slice(0, -1)
    const lastLetter = stem.at(-1) ?? ''
    return `${stem}${'гкхжчшщ'.includes(lastLetter) ? 'и' : 'ы'}`
  }

  if (lower.endsWith('я') || lower.endsWith('ь')) {
    return `${lower.slice(0, -1)}и`
  }

  return lower
}

function resolveRuCategoryGenitive(params: {
  categoryName: string
  categorySlug?: string
}): string {
  const normalizedName = normalizeWhitespace(params.categoryName)
  const normalizedSlug = params.categorySlug?.trim().toLowerCase()

  if (normalizedSlug && RU_CATEGORY_GENITIVE_BY_SLUG[normalizedSlug]) {
    return RU_CATEGORY_GENITIVE_BY_SLUG[normalizedSlug]
  }

  const loweredName = normalizedName.toLowerCase()
  if (RU_CATEGORY_GENITIVE_BY_NAME[loweredName]) {
    return RU_CATEGORY_GENITIVE_BY_NAME[loweredName]
  }

  return toRuGenitive(normalizedName)
}

export function buildLocalizedPaths(suffix: string): Record<Locale, string> {
  const normalizedSuffix = suffix ? ensureLeadingSlash(suffix) : ''

  return {
    ru: `/ru${normalizedSuffix}`,
    en: `/en${normalizedSuffix}`,
    ka: `/ka${normalizedSuffix}`,
  }
}

/**
 * Форма «где» для заголовка: «в Батуми», «in Batumi», «ბათუმში».
 *
 * Раньше строилась из словаря плюс правило `${label}-ში` для грузинского — оно
 * даёт `ბათუმი-ში` и для части топонимов неверно в принципе. Теперь фразу
 * задаёт оператор в карточке города, а сюда она приезжает из данных. Города без
 * заполненной формы (и запросов без фильтра) сводятся к стране.
 */
function resolveCityPhrase(
  locale: Locale,
  cityLocativeI18n?: Record<string, unknown> | null
): string {
  const phrase = pickI18nString(cityLocativeI18n, locale, '').trim()
  return phrase || DEFAULT_CITY[locale]
}

/**
 * Фраза города для шаблона — с ведущим пробелом или пустая.
 *
 * Пустой её делает уже названный в заголовке город: «Городская экскурсия по
 * Тбилиси в Тбилиси» читается как ошибка вёрстки. Пустая строка подставляется
 * вплотную, поэтому лишнего пробела перед тире или точкой не остаётся.
 */
/**
 * Первый вариант заголовка, который влезает в лимит целиком.
 *
 * Варианты идут от полного к укороченному: город в заголовке стоит места, и
 * без выбора хвост «— подарочный сертификат» обрезался бы посреди слова
 * («… — подарочный… | Expera»). Отбросить пояснение целиком честнее, чем
 * показать его огрызок. Если не влезает и последний вариант, `formatTitle`
 * укоротит его сам.
 */
function pickFittingTitle(variants: string[]): string {
  const fitting = variants.find((variant) => normalizeWhitespace(variant).length <= MAX_TITLE_LENGTH)
  return formatTitle(fitting ?? variants[variants.length - 1])
}

function cityPhraseFor(
  locale: Locale,
  name: string,
  cityLocativeI18n?: Record<string, unknown> | null
): string {
  const phrase = resolveCityPhrase(locale, cityLocativeI18n)
  return isCityAlreadyInTitle(name, phrase) ? '' : ` ${phrase}`
}

export function buildCategorySeoText(params: {
  locale: Locale
  categoryName: string
  categorySlug?: string
  cityLocativeI18n?: Record<string, unknown> | null
}): SeoText {
  const {
    locale,
    categoryName,
    categorySlug,
    cityLocativeI18n,
  } = params

  const city = cityPhraseFor(locale, categoryName, cityLocativeI18n)

  if (locale === 'ru') {
    const categoryGenitive = resolveRuCategoryGenitive({
      categoryName,
      categorySlug,
    })

    return {
      title: pickFittingTitle([
        `${categoryName}${city} — подарочные сертификаты на впечатления | Expera`,
        `${categoryName}${city} — подарочные сертификаты | Expera`,
        `${categoryName}${city} | Expera`,
      ]),
      description: formatDescription(`Подарочные сертификаты на ${categoryGenitive}${city}. Оригинальный подарок для пары, друзей или семьи. Онлайн-покупка, срок действия, замена впечатления.`),
    }
  }

  if (locale === 'en') {
    const categoryLower = normalizeWhitespace(categoryName).toLowerCase()

    return {
      title: pickFittingTitle([
        `${categoryName}${city} — gift certificates for experiences | Expera`,
        `${categoryName}${city} — gift certificates | Expera`,
        `${categoryName}${city} | Expera`,
      ]),
      description: formatDescription(`Gift certificates for ${categoryLower}${city}. An original gift for couples, friends, or family. Online purchase, validity period, experience replacement.`),
    }
  }

  return {
    title: pickFittingTitle([
      `${categoryName}${city} — სასაჩუქრე სერტიფიკატები შთაბეჭდილებებზე | Expera`,
      `${categoryName}${city} — სასაჩუქრე სერტიფიკატები | Expera`,
      `${categoryName}${city} | Expera`,
    ]),
    description: formatDescription(`${categoryName}${city}. ორიგინალური საჩუქარი წყვილისთვის, მეგობრებისთვის ან ოჯახისთვის. ონლაინ შეძენა, მოქმედების ვადა და შთაბეჭდილების შეცვლა.`),
  }
}

function buildGroupPhrase(
  locale: Locale,
  options: Array<{ person_count?: number | null; person_count_is_upper_bound?: boolean | null }> | undefined,
): string | undefined {
  if (!options || options.length === 0) return undefined

  // Фразы ниже строятся вокруг конкретного числа участников. Комбинации без
  // точного количества («по договорённости», «до N») такому пересказу не
  // поддаются: обещать «для двоих» там, где размер группы обсуждается, — прямая
  // неправда. Молча опускаем групповую фразу, остальной текст не страдает.
  const bounded = options
    .filter((option) => !option.person_count_is_upper_bound)
    .map((option) => option.person_count)
    .filter((count): count is number => typeof count === 'number')
  if (bounded.length === 0) return undefined

  const counts = [...new Set(bounded)].sort((a, b) => a - b)
  const max = counts[counts.length - 1]
  const has1 = counts.includes(1)
  const has2 = counts.includes(2)

  if (max === 1) {
    return locale === 'ru'
      ? 'Для одного человека.'
      : locale === 'en'
        ? 'For one person.'
        : 'ერთი ადამიანისთვის.'
  }

  if (max === 2) {
    if (has1) {
      return locale === 'ru'
        ? 'Для одного или вдвоём — подходит в том числе для свидания.'
        : locale === 'en'
          ? 'For one or two — also great as a date.'
          : 'ერთი ადამიანისთვის ან ორად — გამოდგება პაემნადაც.'
    }

    return locale === 'ru'
      ? 'Идеально вдвоём — отличный вариант для свидания.'
      : locale === 'en'
        ? 'Perfect for two — an ideal date option.'
        : 'შესანიშნავია ორად — კარგი ვარიანტი პაემნისთვის.'
  }

  // max >= 3
  if (has1 || has2) {
    return locale === 'ru'
      ? 'Можно прийти одному, вдвоём или небольшой компанией.'
      : locale === 'en'
        ? 'Works solo, as a pair, or in a small group.'
        : 'შეიძლება ერთი, ორი ან პატარა კომპანია.'
  }

  return locale === 'ru'
    ? 'Для небольшой компании или семьи.'
    : locale === 'en'
      ? 'For a small group or family.'
      : 'პატარა კომპანიისთვის ან ოჯახისთვის.'
}

export function buildExperienceSeoText(params: {
  locale: Locale
  experienceName: string
  cityLocativeI18n?: Record<string, unknown> | null
  options?: Array<{ person_count?: number | null; person_count_is_upper_bound?: boolean | null }>
}): SeoText {
  const {
    locale,
    experienceName,
    cityLocativeI18n,
    options,
  } = params

  const city = cityPhraseFor(locale, experienceName, cityLocativeI18n)
  const groupPhrase = buildGroupPhrase(locale, options)
  const groupPart = groupPhrase ? ` ${groupPhrase}` : ''

  if (locale === 'ru') {
    return {
      title: pickFittingTitle([
        `${experienceName}${city} — подарочный сертификат | Expera`,
        `${experienceName}${city} — сертификат | Expera`,
        `${experienceName}${city} | Expera`,
      ]),
      description: formatDescription(`Сертификат на ${experienceName}${city}.${groupPart} Срок действия, возможность замены, онлайн-покупка.`),
    }
  }

  if (locale === 'en') {
    return {
      title: pickFittingTitle([
        `${experienceName}${city} — gift certificate | Expera`,
        `${experienceName}${city} — certificate | Expera`,
        `${experienceName}${city} | Expera`,
      ]),
      description: formatDescription(`Gift certificate for ${experienceName}${city}.${groupPart} Validity period, replacement option, online purchase.`),
    }
  }

  return {
    title: pickFittingTitle([
      `${experienceName}${city} — სასაჩუქრე სერტიფიკატი | Expera`,
      `${experienceName}${city} — სერტიფიკატი | Expera`,
      `${experienceName}${city} | Expera`,
    ]),
    description: formatDescription(`${experienceName}${city}.${groupPart} მოქმედების ვადა, შეცვლის შესაძლებლობა და ონლაინ შეძენა.`),
  }
}

export function getStaticSeoText(pageKey: StaticSeoPageKey, locale: Locale): SeoText {
  const localized = STATIC_PAGE_SEO[pageKey][locale]

  return {
    title: formatTitle(localized.title),
    description: formatDescription(localized.description),
  }
}

export function buildSeoMetadata(input: BuildSeoMetadataInput): Metadata {
  const {
    locale,
    canonical,
    languagePaths,
    ogImagePath,
    robots,
    twitterCard = 'summary_large_image',
  } = input

  const title = formatTitle(input.title)
  const description = formatDescription(input.description)
  const siteUrl = getSiteUrl()
  const normalizedCanonical = ensureLeadingSlash(canonical)
  const ogImage = ogImagePath
    ? resolveOgImageUrl(ogImagePath, siteUrl)
    : undefined

  return {
    metadataBase: new URL(siteUrl),
    title: {
      absolute: title,
    },
    description,
    alternates: {
      canonical: normalizedCanonical,
      languages: languagePaths,
    },
    openGraph: {
      type: 'website',
      locale,
      title,
      description,
      url: normalizedCanonical,
      ...(ogImage ? { images: [ogImage] } : {}),
    },
    twitter: {
      card: twitterCard,
      title,
      description,
      ...(ogImage ? { images: [ogImage] } : {}),
    },
    // Только если задан: ключ со значением undefined при слиянии метаданных затирает
    // robots из layout — и страница теряла meta noindex закрытого для индексации сайта.
    ...(robots ? { robots } : {}),
  }
}

export type { StaticSeoPageKey }
