'use client'

import {
  useMutation,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'

import {
  getSuggestions,
  submitSuggestion,
  voteSuggestion,
  type SuggestionListFilters,
  type SuggestionListResponse,
  type SuggestionSubmitResponse,
  type SuggestionVoteResponse,
} from '@/lib/api/gifts-api'

const STALE_LIST = 60 * 1000 // 1 мин — пользовательские предложения

export const suggestionsKeys = {
  all: ['suggestions'] as const,
  list: (filters: SuggestionListFilters = {}) => [
    ...suggestionsKeys.all,
    'list',
    filters,
  ] as const,
}

export function useSuggestionsList(
  filters: SuggestionListFilters,
  options?: {
    enabled?: boolean
    initialData?: SuggestionListResponse
  }
) {
  return useQuery({
    queryKey: suggestionsKeys.list(filters),
    queryFn: () => getSuggestions(filters),
    staleTime: STALE_LIST,
    enabled: options?.enabled,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

export function useVoteSuggestion() {
  const queryClient = useQueryClient()

  return useMutation<SuggestionVoteResponse, Error, string>({
    mutationFn: voteSuggestion,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: suggestionsKeys.all,
      })
    },
  })
}

export function useSubmitSuggestion() {
  const queryClient = useQueryClient()

  return useMutation<
    SuggestionSubmitResponse,
    Error,
    {
      title: string
      description: string
      submitter_email?: string
      city_id: string
      category_id?: string
      custom_category?: string
      captcha_token?: string
    }
  >({
    mutationFn: submitSuggestion,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: suggestionsKeys.all,
      })
    },
  })
}
