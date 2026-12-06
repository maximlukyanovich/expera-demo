'use client'

import {
  useMutation,
  useQueryClient,
} from '@tanstack/react-query'

import {
  submitReview,
  type ReviewSubmitResponse,
} from '@/lib/api/gifts-api'
import { certificateKeys } from '@/lib/api/use-certificates'

export function useSubmitReview(certificatePublicId: string) {
  const queryClient = useQueryClient()

  return useMutation<
    ReviewSubmitResponse,
    Error,
    {
      certificate_public_id: string
      activation_id: string
      author_name: string
      reviewer_email?: string
      rating: number
      comment?: string
    }
  >({
    mutationFn: submitReview,
    onSuccess: () => {
      queryClient.invalidateQueries({
        queryKey: certificateKeys.certificate(certificatePublicId),
      })
    },
  })
}
