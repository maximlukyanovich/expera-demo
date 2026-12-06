// Единый плейсхолдер обложки услуги — OG-картинка «руки с конвертом».
// Держим один источник, чтобы заглушка не разъезжалась между каталогом,
// страницей услуги, checkout и карточкой сертификата (у которой уже была эта же
// картинка). Раньше каждый рендер инлайнил свой fallback `/images/experience-1.svg`.
export const EXPERIENCE_PLACEHOLDER_SRC = '/images/og/certificate.webp'

/** Обложка услуги с фолбэком на общий плейсхолдер, если картинка не задана. */
export function experienceCoverSrc(url?: string | null): string {
  return url || EXPERIENCE_PLACEHOLDER_SRC
}

/**
 * Объект услуги из API в том виде, в каком его отдают все пять сериализаторов.
 *
 * Структурный тип, а не импорт сгенерированных: поля называются одинаково в
 * каталоге, чекауте, сертификате и партнёрских экранах, и тянуть сюда пять
 * разных типов ради двух ключей было бы лишним.
 */
export type ExperienceCoverSource = {
  cover_image_url?: string | null
  cover_image_position_y?: number | null
} | null | undefined

/** Пара «картинка + кадрирование» для любого объекта услуги из API. */
export function experienceCoverProps(source: ExperienceCoverSource): {
  src: string
  positionY: number | null
} {
  return {
    src: experienceCoverSrc(source?.cover_image_url),
    positionY: source?.cover_image_position_y ?? null,
  }
}
