import {
  useCallback,
  useState,
} from 'react'

type Options = {
  currentUrl: string
}

/**
 * Показывает загрузку с момента клика по фильтру и до того, как URL догонит цель.
 *
 * Дальше — зона ответственности самого запроса: состояние гасится, как только
 * навигация завершилась. Раньше хук дополнительно держал `isPending`, пока идёт
 * фетч, и получал `isFetching` из ref предыдущего рендера. Когда фоновый рефетч
 * (возврат на вкладку) завершался, не меняя данных, React Query не отдавал новой
 * ссылки на `data`, эффектам нечего было пересчитывать — и последний рендер
 * оставался с `isFetching === true` из ref. Нового рендера не наступало, и
 * каталог показывал скелетон до перезагрузки страницы.
 */
export function useImmediateNavigationPending({ currentUrl }: Options) {
  const [
    pendingUrl,
    setPendingUrl,
  ] = useState<string | null>(null)

  const markPending = useCallback((targetUrl: string) => {
    setPendingUrl(targetUrl)
  }, [])

  // Сбрасывает состояние без показа загрузки. Нужен для «Показать ещё»:
  // устаревший targetUrl иначе застрянет и сработает при следующей смене URL.
  const clearPending = useCallback(() => {
    setPendingUrl(null)
  }, [])

  // Достигнутая цель гасит состояние сама: специально сбрасывать её не нужно,
  // сравнение с текущим URL и так даёт false.
  const isPending = pendingUrl !== null && pendingUrl !== currentUrl

  return {
    isPending,
    markPending,
    clearPending,
  }
}
