// Вертикальное выравнивание кадрирования картинки услуги.
//
// Значение приходит из админки в тех же координатах, что у CSS `object-position`:
// 0 — верх кадра, 50 — центр, 100 — низ. Tailwind v4 не собирает классы из
// динамических значений, поэтому позиция уходит только в inline `style`.

export const DEFAULT_IMAGE_POSITION_Y = 50

/** `object-position` из значения 0…100 с клампом и защитой от мусора. */
export function objectPositionY(value?: number | null): string {
  const parsed = typeof value === 'number' ? value : Number(value)
  const safe = Number.isFinite(parsed)
    ? Math.min(100, Math.max(0, parsed))
    : DEFAULT_IMAGE_POSITION_Y

  return `50% ${safe}%`
}
