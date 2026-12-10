'use client'

import { useSyncExternalStore } from 'react'

const subscribe = () => () => {}

/**
 * false — на сервере и в рендере гидратации, true — после неё. Для значений,
 * которые сервер вычислить не может (пояс посетителя, его хранилище): сначала
 * рендерится серверный вариант, затем клиентский, без расхождения гидратации.
 */
export function useIsHydrated(): boolean {
  return useSyncExternalStore(subscribe, () => true, () => false)
}
