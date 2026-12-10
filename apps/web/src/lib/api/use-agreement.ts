'use client'

import {
  useMutation, useQuery, useQueryClient
} from '@tanstack/react-query'
import type {
  components, paths
} from '@gifts/types'

import { buildApiUrl } from '@/lib/api/api-base-url'
import { ApiError } from '@/lib/api/api-error'
import { fetchJson } from '@/lib/api/fetch-json'
import { isDemoSite } from '@/lib/demo-site'

export type AgreementDetailResponse =
  paths['/api/agreements/sign/{token}/']['get']['responses']['200']['content']['application/json']

export type AgreementSignResponse =
  paths['/api/agreements/sign/{token}/sign/']['post']['responses']['200']['content']['application/json']

// Контракт формы задаётся OpenAPI-схемой — руками не дублируем (anti-drift).
export type AgreementFormPayload = components['schemas']['AgreementFormPayload']

export type AgreementSignPayload = components['schemas']['AgreementSignRequest']

export const agreementKeys = {
  all: ['agreement'] as const,
  detail: (token: string) => [
    ...agreementKeys.all,
    'detail',
    token
  ] as const,
}

export function useAgreement(token: string, options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: agreementKeys.detail(token),
    queryFn: () => fetchJson<AgreementDetailResponse>(buildApiUrl(`/api/agreements/sign/${token}/`)),
    enabled: options?.enabled !== false && Boolean(token),
    // На демо подписанное состояние живёт только в кеше вкладки (applyDemoSignedState):
    // фоновый перезапрос вернул бы черновик с сервера.
    ...(isDemoSite ? { staleTime: Infinity } : {}),
    retry: (failureCount, error) => {
      if (error instanceof ApiError && (error.status === 404 || error.status === 400)) {
        return false
      }
      return failureCount < 2
    },
  })
}

export function usePreviewAgreement(token: string) {
  return useMutation({
    mutationFn: async (payload: AgreementFormPayload) => {
      const response = await fetch(buildApiUrl(`/api/agreements/sign/${token}/preview/`), {
        method: 'POST',
        headers: { 'content-type': 'application/json' },
        body: JSON.stringify(payload),
      })
      if (!response.ok) {
        let message = `Request failed with status ${response.status}`
        try {
          const data = await response.json()
          if (data?.error?.message) {
            message = data.error.message
          }
        } catch {
          // ignore
        }
        throw new ApiError(message, response.status)
      }
      return response.blob()
    },
  })
}

export function useSignAgreement(token: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: AgreementSignPayload) =>
      fetchJson<AgreementSignResponse>(
        buildApiUrl(`/api/agreements/sign/${token}/sign/`),
        {
          method: 'POST',
          body: payload,
        }
      ),
    onSuccess: (response, payload) => {
      if (response.demo_pdf_base64) {
        applyDemoSignedState(queryClient, token, response, payload)
        return
      }
      queryClient.invalidateQueries({ queryKey: agreementKeys.detail(token) })
    },
  })
}

// Имя для скачивания демо-PDF по его blob-ссылке: у blob-URL своего имени нет,
// и без атрибута download с именем браузер сохранил бы файл под UUID. Живёт
// столько же, сколько blob-ссылка, — до закрытия вкладки.
const demoPdfFilenames = new Map<string, string>()

/**
 * Демо-стенд: сервер подписание не сохраняет и присылает PDF в ответе. Подписанное
 * состояние собираем в кеше этой вкладки из отправленной формы — после рефреша
 * страницы договор снова черновик. PDF открывается и скачивается по blob-URL,
 * который подставляем в `signed_pdf_url`.
 */
function applyDemoSignedState(
  queryClient: ReturnType<typeof useQueryClient>,
  token: string,
  response: AgreementSignResponse,
  payload: AgreementSignPayload
) {
  const pdfBytes = Uint8Array.from(atob(response.demo_pdf_base64 ?? ''), (char) => char.charCodeAt(0))
  const pdfUrl = URL.createObjectURL(new Blob([pdfBytes], { type: 'application/pdf' }))
  if (response.demo_pdf_filename) {
    demoPdfFilenames.set(pdfUrl, response.demo_pdf_filename)
  }

  queryClient.setQueryData<AgreementDetailResponse>(agreementKeys.detail(token), (current) => current && {
    ...current,
    status: 'signed',
    signed_at: response.signed_at,
    signed_pdf_url: pdfUrl,
    partner_legal_name: payload.partner_legal_name,
    partner_tax_id: payload.partner_tax_id,
    partner_legal_address: payload.partner_legal_address,
    partner_name: payload.partner_name ?? '',
    company_name: payload.company_name ?? '',
    partner_position: payload.partner_position ?? '',
    email: payload.email,
    partner_signature_url: `data:image/png;base64,${payload.signature_base64}`,
  })
}

/** Имя файла для скачивания демо-PDF; для обычной ссылки имя задаёт сервер. */
export function getDemoSignedPdfFilename(pdfUrl: string | null): string | undefined {
  return pdfUrl ? demoPdfFilenames.get(pdfUrl) : undefined
}

/** blob-URL подписанного PDF на демо (см. applyDemoSignedState), иначе null. */
export function getDemoSignedPdfUrl(detail: AgreementDetailResponse): string | null {
  return detail.signed_pdf_url?.startsWith('blob:') ? detail.signed_pdf_url : null
}

export function buildAgreementViewUrl(token: string) {
  // Открыть PDF в браузере (Content-Disposition: inline).
  return buildApiUrl(`/api/agreements/sign/${token}/download/`)
}

export function buildAgreementDownloadUrl(token: string) {
  // Скачать PDF (Content-Disposition: attachment).
  return buildApiUrl(`/api/agreements/sign/${token}/download/?download=1`)
}
