import {
  clsx, type ClassValue
} from 'clsx'
import { twMerge } from 'tailwind-merge'

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs))
}

/**
 * Форматирует строку цены: убирает дробную часть, если она нулевая.
 * "200.00" → "200", "199.50" → "199.50"
 */
export function formatPriceDisplay(price: string | null | undefined): string {
  if (!price) return ''
  const num = parseFloat(price)
  if (isNaN(num)) return price
  return Number.isInteger(num) ? String(num) : price
}
