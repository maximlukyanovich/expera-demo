'use client'

import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'

import {
  confirmPartnerBooking,
  declinePartnerBooking,
  getPartnerActivation,
  getPartnerNoShowReasons,
  noShowPartnerActivation,
  partnerLookupRedemption,
  redeemPartnerActivation,
  reschedulePartnerBooking,
} from '@/lib/api/gifts-api'

export const partnerKeys = {
  all: ['partner'] as const,
  activation: (activationId: string, token: string) => [
    ...partnerKeys.all,
    'activation',
    activationId,
    token,
  ] as const,
  noShowReasons: () => [
    ...partnerKeys.all,
    'no-show-reasons',
  ] as const,
}

export function usePartnerLookup() {
  return useMutation({
    mutationFn: (redemptionCode: string) => partnerLookupRedemption(redemptionCode),
  })
}

export function usePartnerActivation(
  activationId: string,
  token: string,
  options?: { enabled?: boolean }
) {
  return useQuery({
    queryKey: partnerKeys.activation(activationId, token),
    queryFn: () => getPartnerActivation(activationId, token),
    enabled: options?.enabled !== false,
  })
}

export function usePartnerNoShowReasons(options?: { enabled?: boolean }) {
  return useQuery({
    queryKey: partnerKeys.noShowReasons(),
    queryFn: getPartnerNoShowReasons,
    enabled: options?.enabled !== false,
  })
}

export function usePartnerConfirmBooking(activationId: string, token: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (bookingDate?: string | null) => confirmPartnerBooking(activationId, token, bookingDate),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: partnerKeys.activation(activationId, token) })
    },
  })
}

export function usePartnerDeclineBooking(activationId: string, token: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (reason?: string) => declinePartnerBooking(activationId, token, reason),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: partnerKeys.activation(activationId, token) })
    },
  })
}

export function usePartnerRedeem(activationId: string, token: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: () => redeemPartnerActivation(activationId, token),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: partnerKeys.activation(activationId, token) })
    },
  })
}

export function usePartnerRescheduleBooking(activationId: string, token: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (bookingDate: string) => reschedulePartnerBooking(activationId, token, bookingDate),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: partnerKeys.activation(activationId, token) })
    },
  })
}

export function usePartnerNoShow(activationId: string, token: string) {
  const queryClient = useQueryClient()

  return useMutation({
    mutationFn: (payload: { reasonId: number; comment?: string }) =>
      noShowPartnerActivation(activationId, token, payload),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: partnerKeys.activation(activationId, token) })
    },
  })
}
