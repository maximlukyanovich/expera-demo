'use client'

import { useCallback } from 'react'

import {
  formatDate,
  SERVICE_TIME_ZONE,
} from '@/lib/format-date'
import { useIsHydrated } from '@/lib/hooks/use-is-hydrated'

/**
 * Форматтер дат для клиентских компонентов с серверным рендером. Сервер не
 * знает пояс посетителя, поэтому он и рендер гидратации выводят время по
 * Тбилиси, а после гидратации — в местном времени браузера (в нём же работают
 * пикеры даты). Без этого сервер (UTC) и браузер выводили разное время, и
 * React падал с ошибкой гидратации #418. В Грузии оба варианта совпадают.
 */
export function useFormatDate(locale: string) {
  const isHydrated = useIsHydrated()
  const timeZone = isHydrated ? undefined : SERVICE_TIME_ZONE

  return useCallback(
    (value: string | Date, pattern: string) => formatDate(value, pattern, locale, timeZone),
    [
      locale,
      timeZone,
    ],
  )
}
