'use client'

import {
  useMutation, useQuery
} from '@tanstack/react-query'
import type { components } from '@gifts/types'

import { buildApiUrl } from '@/lib/api/api-base-url'
import { fetchJson } from '@/lib/api/fetch-json'
import { isDemoSite } from '@/lib/demo-site'

export type DemoLink = components['schemas']['DemoLink']
export type DemoLinkGroup = components['schemas']['GroupEnum']
type DemoPartnerLink = components['schemas']['DemoPartnerLink']

export const demoKeys = {
  links: [
    'demo',
    'links'
  ] as const,
}

/** Ссылки демо-меню на сценарии, созданные seed_demo (сертификаты, соглашения). */
export function useDemoLinks(options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: demoKeys.links,
    queryFn: () => fetchJson<DemoLink[]>(buildApiUrl('/api/demo/links/')),
    enabled: isDemoSite && options?.enabled !== false,
    // Ссылки меняются только при ночном сбросе стенда.
    staleTime: 10 * 60 * 1000,
  })
}

/** Выпускает ссылку в кабинет партнёра для последней активации сертификата. */
export function useDemoPartnerLink() {
  return useMutation({
    mutationFn: (publicId: string) =>
      fetchJson<DemoPartnerLink>(
        buildApiUrl(`/api/demo/certificates/${publicId}/partner-link/`),
        { method: 'POST' }
      ),
  })
}
