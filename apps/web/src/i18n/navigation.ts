import { createNavigation } from 'next-intl/navigation'

import { locales } from './routing'

type SearchParamsLike = {
  keys(): IterableIterator<string>
  getAll(key: string): string[]
}

export type QueryParams = Record<string, string | string[]>

export function searchParamsToQueryParams(searchParams: SearchParamsLike): QueryParams {
  const query: QueryParams = {}
  const uniqueKeys = Array.from(new Set(searchParams.keys()))

  for (const key of uniqueKeys) {
    const values = searchParams.getAll(key)

    if (values.length === 0) {
      continue
    }

    query[key] = values.length > 1 ? values : values[0]
  }

  return query
}

export const {
  Link, redirect, usePathname, useRouter, getPathname
} = createNavigation({
  locales
})
