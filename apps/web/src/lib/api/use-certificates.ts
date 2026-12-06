'use client'

import {
  useQuery, useMutation, useQueryClient
} from '@tanstack/react-query'

import type {
  CertificateResponse,
} from '@/lib/api/gifts-api'
import {
  activateCertificate,
  getCertificate,
  selectCertificateExperience,
} from '@/lib/api/gifts-api'

const STALE_FINANCIAL = 30 * 1000 // 30 сек — финансовые данные (баланс сертификата)

// Query keys для сертификатов
export const certificateKeys = {
  all: ['certificates'] as const,
  certificate: (publicId: string) => [
    ...certificateKeys.all,
    publicId
  ] as const,
}

// Хук для получения сертификата
export function useCertificate(
  publicId: string,
  options?: {
    enabled?: boolean
    initialData?: CertificateResponse
  }
) {
  return useQuery({
    queryKey: certificateKeys.certificate(publicId),
    queryFn: () => getCertificate(publicId),
    staleTime: STALE_FINANCIAL,
    enabled: options?.enabled !== false,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

// Хук для выбора услуги для сертификата
export function useSelectCertificateExperience(publicId: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: ({
      experienceSlug,
      experienceOptionId,
    }: {
      experienceSlug: string
      experienceOptionId?: string | null
    }) => selectCertificateExperience(
      publicId,
      experienceSlug,
      experienceOptionId
    ),
    onSuccess: () => {
      // Инвалидируем кеш сертификата после успешного выбора
      queryClient.invalidateQueries({
        queryKey: certificateKeys.certificate(publicId),
      })
    },
  })
}

// Хук для активации сертификата
export function useActivateCertificate(publicId: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => activateCertificate(publicId),
    onSuccess: () => {
      // Инвалидируем кеш сертификата после успешной активации
      queryClient.invalidateQueries({
        queryKey: certificateKeys.certificate(publicId),
      })
    },
  })
}
