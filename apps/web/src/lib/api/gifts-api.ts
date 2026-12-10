import type { paths } from '@gifts/types'

import { buildApiUrl } from '@/lib/api/api-base-url'
import { experienceCacheTag } from '@/lib/api/cache-tags'
import { fetchJson } from '@/lib/api/fetch-json'

export type ExperienceListResponse =
  paths['/api/catalog/experiences/']['get']['responses']['200']['content']['application/json']

export type ExperienceListItem = ExperienceListResponse['results'][number]

export type ExperienceDetailResponse =
  paths['/api/catalog/experiences/{slug}/']['get']['responses']['200']['content']['application/json']

export type CategoryListResponse =
  paths['/api/catalog/categories/']['get']['responses']['200']['content']['application/json']

export type CategoryDetailResponse =
  paths['/api/catalog/categories/{slug}/']['get']['responses']['200']['content']['application/json']

export type CityListItem = {
  id: string
  slug: string
  title: string
  /** Форма «где» с предлогом: «в Батуми», «in Batumi», «ბათუმში». */
  title_locative_i18n?: Record<string, unknown>
}

export type CityListResponse = {
  count: number
  next: string | null
  previous: string | null
  results: CityListItem[]
}

export type TagListItem = {
  slug: string
  title_ru: string
  title_en: string
  title_ka?: string
  title_i18n?: Record<string, string>
  icon?: string
  is_active?: boolean
  sort_order?: number
}

export type TagListResponse = {
  count: number
  next: string | null
  previous: string | null
  results: TagListItem[]
}

export type CertificateResponse =
  paths['/api/certificates/{public_id}/']['get']['responses']['200']['content']['application/json']

export type CertificateSelectExperienceResponse =
  paths['/api/certificates/{public_id}/select-experience/']['post']['responses']['200']['content']['application/json']

export type CertificateActivateResponse =
  paths['/api/certificates/{public_id}/activate/']['post']['responses']['201']['content']['application/json']

type PartnerActivationRaw =
  paths['/api/partner/activations/{activation_id}/']['get']['responses']['200']['content']['application/json']

export type PartnerActivationResponse = Omit<PartnerActivationRaw, 'status'> & {
  status: Exclude<PartnerActivationRaw['status'], undefined>
}

type PartnerLookupRaw =
  paths['/api/partner/redemptions/lookup/']['post']['responses']['200']['content']['application/json']

export type PartnerLookupResponse = Omit<PartnerLookupRaw, 'status'> & {
  status: Exclude<PartnerLookupRaw['status'], undefined>
}

type PartnerNoShowReasonListResponse =
  paths['/api/partner/no-show-reasons/']['get']['responses']['200']['content']['application/json']

type PartnerNoShowReasonRaw = PartnerNoShowReasonListResponse['results'][number]

export type PartnerNoShowReason = Omit<PartnerNoShowReasonRaw, 'title_i18n'> & {
  title_i18n: Record<string, string | null>
}

export type PartnerActivationStatus = PartnerActivationResponse['status']
export type PartnerActionName = PartnerActivationResponse['allowed_actions'][number]

export type SuggestionInterestLevel = 'NEW' | 'LOW' | 'MEDIUM' | 'HIGH'
export type SuggestionStatus = 'new' | 'review' | 'planned' | 'added' | 'rejected'

export type SuggestionCityRef = {
  id: string
  slug: string
  title: string
}

export type SuggestionCategoryRef = {
  slug: string
  title: string
  title_i18n?: Record<string, string | null>
  image_url?: string
}

export type SuggestionListItem = {
  id: string
  title: string
  title_i18n?: Record<string, string | null>
  short_description: string
  short_description_i18n?: Record<string, string>
  city?: SuggestionCityRef | null
  category?: SuggestionCategoryRef | null
  experience_slug?: string | null
  experience_title?: string | null
  experience_card?: ExperienceListItem | null
  status: SuggestionStatus
  interest_level: SuggestionInterestLevel
}

export type SuggestionListResponse = {
  count: number
  next: string | null
  previous: string | null
  results: SuggestionListItem[]
}

export type SuggestionVoteResponse = {
  success: boolean
  interest_level: SuggestionInterestLevel
}

export type SuggestionSubmitResponse = {
  success: boolean
  created: boolean
  id?: string
  existing_id?: string
}

export type ReviewSubmitResponse = {
  success: boolean
  created: boolean
  review_id?: string
  /** Только на демо-стенде: отзыв принят, но не сохранён. */
  demo_not_persisted?: boolean
}

export type ExperienceListFilters = {
  categories?: string[]
  tags?: string[]
  search?: string
  priceMin?: string | number
  priceMax?: string | number
  cities?: string[]
  languages?: string[]
  personCounts?: string[]
  availability?: string
  seasons?: string[]
  ordering?: string
  page?: number
  pageSize?: number
}

export type SuggestionListFilters = {
  q?: string
  cities?: string[]
  categories?: string[]
  sort?: 'trending' | 'new'
  status?: string
  page?: number
  pageSize?: number
}

export type PaymentStartMode = 'stub' | 'provider'

export type PaymentsModeResponse = {
  mode: PaymentStartMode
}

export async function getPaymentsMode(): Promise<PaymentsModeResponse> {
  return fetchJson<PaymentsModeResponse>(buildApiUrl('/api/payments/mode'), {
    cache: 'no-store',
  })
}

export type PaymentMethod = 'card' | 'apple_pay' | 'google_pay'

export type PaymentStartRequest = {
  experience_slug: string
  experience_option_id?: string | null
  buyer_email: string
  recipient_same_as_buyer?: boolean
  recipient_email?: string
  recipient_name?: string
  sender_message?: string
  locale?: 'ru' | 'en' | 'ka'
  valid_from?: string
  early_performance_consent?: boolean
  payment_method?: PaymentMethod | null
  captcha_token?: string
}

export type PaymentStartStubResponse = {
  mode: 'stub'
  status: 'succeeded'
  certificate_public_id: string
}

export type PaymentStartProviderResponse = {
  mode: 'provider'
  status: 'redirect'
  order_id: string
  payment_id: string
  redirect_url: string
}

export type PaymentStartResponse = PaymentStartStubResponse | PaymentStartProviderResponse

export async function startPayment(
  body: PaymentStartRequest
): Promise<PaymentStartResponse> {
  return fetchJson(buildApiUrl('/api/payments/start'), {
    method: 'POST',
    body,
  })
}

// Backward-compatible/checkout-specific alias
export const startCheckoutPayment = startPayment

export type OrderStatus = 'created' | 'pending' | 'paid' | 'failed' | 'cancelled'

export type OrderStatusResponse =
  paths['/api/payments/orders/{order_id}/']['get']['responses']['200']['content']['application/json']

export async function getOrderStatus(orderId: string): Promise<OrderStatusResponse> {
  return fetchJson(buildApiUrl(`/api/payments/orders/${orderId}`), {
    cache: 'no-store',
  })
}

// Dev/e2e sandbox: симулирует исход оплаты (заменяет реальный webhook банка).
// Доступно только при PAYMENTS_PROVIDER=sandbox; вне sandbox бэкенд отвечает 404.
export type SandboxOutcome = 'success' | 'failure' | 'cancel'

export async function resolveSandboxPayment(
  orderId: string,
  outcome: SandboxOutcome
): Promise<OrderStatusResponse> {
  return fetchJson(buildApiUrl('/api/payments/sandbox/resolve'), {
    method: 'POST',
    body: {
      order_id: orderId,
      outcome
    },
  })
}

export async function getExperiences(
  params?: ExperienceListFilters
): Promise<ExperienceListResponse> {
  const categories = params?.categories?.length
    ? params.categories.join(',')
    : undefined
  const cities = params?.cities?.length
    ? params.cities.join(',')
    : undefined
  const languages = params?.languages?.length
    ? params.languages.join(',')
    : undefined
  const tags = params?.tags?.length
    ? params.tags.join(',')
    : undefined
  const seasons = params?.seasons?.length
    ? params.seasons.join(',')
    : undefined
  const personCount = params?.personCounts?.length
    ? params.personCounts.join(',')
    : undefined

  const url = buildApiUrl('/api/catalog/experiences', {
    categories,
    tags,
    search: params?.search || undefined,
    price_min: params?.priceMin || undefined,
    price_max: params?.priceMax || undefined,
    city: cities,
    languages,
    person_count: personCount,
    availability: params?.availability || undefined,
    seasons,
    ordering: params?.ordering || undefined,
    page: params?.page || undefined,
    page_size: params?.pageSize || undefined,
  })

  return fetchJson(url, {
    cache: 'no-store',
  })
}

export async function getExperience(slug: string): Promise<ExperienceDetailResponse> {
  return fetchJson(buildApiUrl(`/api/catalog/experiences/${slug}`), {
    // Тег позволяет сбросить именно эту услугу из админки (см. /api/revalidate),
    // не дожидаясь истечения часа.
    next: {
      revalidate: 3600,
      tags: [experienceCacheTag(slug)],
    },
  })
}

export async function getCategories(): Promise<CategoryListResponse> {
  return fetchJson(buildApiUrl('/api/catalog/categories'), {
    next: { revalidate: 3600 },
  })
}

export async function getSuggestions(
  params?: SuggestionListFilters
): Promise<SuggestionListResponse> {
  const cities = params?.cities?.length
    ? params.cities.join(',')
    : undefined
  const categories = params?.categories?.length
    ? params.categories.join(',')
    : undefined

  const url = buildApiUrl('/api/suggestions', {
    q: params?.q || undefined,
    city: cities,
    category: categories,
    sort: params?.sort || undefined,
    status: params?.status || undefined,
    page: params?.page || undefined,
    page_size: params?.pageSize || undefined,
  })

  return fetchJson(url, {
    cache: 'no-store',
  })
}

export async function voteSuggestion(suggestionId: string): Promise<SuggestionVoteResponse> {
  return fetchJson(buildApiUrl(`/api/suggestions/${suggestionId}/vote`), {
    method: 'POST',
  })
}

export async function submitSuggestion(payload: {
  title: string
  description: string
  submitter_email?: string
  city_id: string
  category_id?: string
  custom_category?: string
  captcha_token?: string
}): Promise<SuggestionSubmitResponse> {
  return fetchJson(buildApiUrl('/api/suggestions/submit'), {
    method: 'POST',
    body: payload,
  })
}

export async function submitReview(payload: {
  certificate_public_id: string
  activation_id: string
  author_name: string
  reviewer_email?: string
  rating: number
  comment?: string
}): Promise<ReviewSubmitResponse> {
  return fetchJson(buildApiUrl('/api/catalog/reviews/submit'), {
    method: 'POST',
    body: payload,
  })
}

export async function getCategory(slug: string): Promise<CategoryDetailResponse> {
  return fetchJson(buildApiUrl(`/api/catalog/categories/${slug}`), {
    next: { revalidate: 3600 },
  })
}

export async function getCities(): Promise<CityListResponse> {
  return fetchJson(buildApiUrl('/api/catalog/cities'), {
    next: { revalidate: 3600 },
  })
}

export async function getTags(isActive = true): Promise<TagListResponse> {
  return fetchJson(buildApiUrl('/api/catalog/tags', {
    is_active: isActive ? 'true' : undefined,
  }), {
    next: { revalidate: 3600 },
  })
}

export async function getCertificate(publicId: string): Promise<CertificateResponse> {
  return fetchJson(buildApiUrl(`/api/certificates/${publicId}`), {
    cache: 'no-store',
  })
}

export async function selectCertificateExperience(
  publicId: string,
  experienceSlug: string,
  experienceOptionId?: string | null
): Promise<CertificateSelectExperienceResponse> {
  return fetchJson(buildApiUrl(`/api/certificates/${publicId}/select-experience`), {
    method: 'POST',
    body: {
      experience_slug: experienceSlug,
      experience_option_id: experienceOptionId ?? null,
    },
  })
}

export async function activateCertificate(
  publicId: string
): Promise<CertificateActivateResponse> {
  return fetchJson(buildApiUrl(`/api/certificates/${publicId}/activate`), {
    method: 'POST',
  })
}

export async function partnerLookupRedemption(
  redemptionCode: string
): Promise<PartnerLookupResponse> {
  return fetchJson(buildApiUrl('/api/partner/redemptions/lookup'), {
    method: 'POST',
    body: {
      redemption_code: redemptionCode,
    },
  })
}

export async function getPartnerActivation(
  activationId: string,
  token: string
): Promise<PartnerActivationResponse> {
  return fetchJson(buildApiUrl(`/api/partner/activations/${activationId}`, {
    token,
  }))
}

export async function confirmPartnerBooking(
  activationId: string,
  token: string,
  bookingDate?: string | null
): Promise<PartnerActivationResponse> {
  return fetchJson(buildApiUrl(`/api/partner/activations/${activationId}/confirm-booking`, {
    token,
  }), {
    method: 'POST',
    body: {
      booking_date: bookingDate ?? null,
    },
  })
}

export async function reschedulePartnerBooking(
  activationId: string,
  token: string,
  bookingDate: string
): Promise<PartnerActivationResponse> {
  return fetchJson(buildApiUrl(`/api/partner/activations/${activationId}/reschedule-booking`, {
    token,
  }), {
    method: 'POST',
    body: {
      booking_date: bookingDate,
    },
  })
}

export async function declinePartnerBooking(
  activationId: string,
  token: string,
  reason?: string
): Promise<PartnerActivationResponse> {
  return fetchJson(buildApiUrl(`/api/partner/activations/${activationId}/decline-booking`, {
    token,
  }), {
    method: 'POST',
    body: {
      reason: reason ?? '',
    },
  })
}

export async function redeemPartnerActivation(
  activationId: string,
  token: string
): Promise<PartnerActivationResponse> {
  return fetchJson(buildApiUrl(`/api/partner/activations/${activationId}/redeem`, {
    token,
  }), {
    method: 'POST',
  })
}

export async function noShowPartnerActivation(
  activationId: string,
  token: string,
  payload: {
    reasonId: number
    comment?: string
  }
): Promise<PartnerActivationResponse> {
  return fetchJson(buildApiUrl(`/api/partner/activations/${activationId}/no-show`, {
    token,
  }), {
    method: 'POST',
    body: {
      reason_id: payload.reasonId,
      comment: payload.comment ?? '',
    },
  })
}

export async function getPartnerNoShowReasons(): Promise<PartnerNoShowReason[]> {
  const response = await fetchJson<PartnerNoShowReasonListResponse>(buildApiUrl('/api/partner/no-show-reasons'), {
    next: { revalidate: 3600 },
  })

  return response.results.map((reason) => ({
    ...reason,
    title_i18n: (reason.title_i18n ?? {}) as Record<string, string | null>,
  }))
}

// ─── Purchase (checkout) ──────────────────────────────────────────────────────

export type CertificatePurchaseRequest =
  paths['/api/certificates/purchase/']['post']['requestBody']['content']['application/json']

export type CertificatePurchaseResponse =
  paths['/api/certificates/purchase/']['post']['responses']['201']['content']['application/json']

export async function purchaseCertificate(
  payload: CertificatePurchaseRequest
): Promise<CertificatePurchaseResponse> {
  return fetchJson<CertificatePurchaseResponse>(buildApiUrl('/api/certificates/purchase'), {
    method: 'POST',
    body: payload,
  })
}
