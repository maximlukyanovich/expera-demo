'use client'

import { useQuery } from '@tanstack/react-query'

import type {
  CityListResponse,
  CategoryDetailResponse,
  CategoryListResponse,
  ExperienceDetailResponse,
  ExperienceListResponse,
  TagListResponse,
} from '@/lib/api/gifts-api'
import {
  getCities,
  getCategories,
  getCategory,
  getExperience,
  getExperiences,
  getTags,
} from '@/lib/api/gifts-api'

const STALE_REFERENCE = 30 * 60 * 1000 // 30 мин — справочники (категории, города, теги)
const STALE_LIST = 60 * 1000 // 1 мин  — список впечатлений с фильтрами
const STALE_DETAIL = 5 * 60 * 1000 // 5 мин  — детальная страница впечатления

// Query keys для каталога
export const catalogKeys = {
  all: ['catalog'] as const,
  categories: () => [
    ...catalogKeys.all,
    'categories'
  ] as const,
  cities: () => [
    ...catalogKeys.all,
    'cities'
  ] as const,
  tags: () => [
    ...catalogKeys.all,
    'tags',
  ] as const,
  category: (slug: string) => [
    ...catalogKeys.categories(),
    slug
  ] as const,
  experiences: () => [
    ...catalogKeys.all,
    'experiences'
  ] as const,
  experiencesList: (filters: {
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
  } = {}) =>
    [
      ...catalogKeys.experiences(),
      'list',
      filters
    ] as const,
  experience: (slug: string) => [
    ...catalogKeys.experiences(),
    slug
  ] as const,
}

// Хук для списка категорий
export function useCategories(options?: {
  enabled?: boolean
  initialData?: CategoryListResponse
}) {
  return useQuery({
    queryKey: catalogKeys.categories(),
    queryFn: getCategories,
    staleTime: STALE_REFERENCE,
    enabled: options?.enabled,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

export function useCities(options?: {
  enabled?: boolean
  initialData?: CityListResponse
}) {
  return useQuery({
    queryKey: catalogKeys.cities(),
    queryFn: getCities,
    staleTime: STALE_REFERENCE,
    enabled: options?.enabled,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

export function useTags(options?: {
  enabled?: boolean
  initialData?: TagListResponse
}) {
  return useQuery({
    queryKey: catalogKeys.tags(),
    queryFn: () => getTags(true),
    staleTime: STALE_REFERENCE,
    enabled: options?.enabled,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

// Хук для детали категории
export function useCategory(
  slug: string,
  options?: {
    enabled?: boolean
    initialData?: CategoryDetailResponse
  }
) {
  return useQuery({
    queryKey: catalogKeys.category(slug),
    queryFn: () => getCategory(slug),
    staleTime: STALE_REFERENCE,
    enabled: options?.enabled !== false,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

// Хук для списка услуг (опционально с фильтром по категории)
export function useExperiences(
  params?: {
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
  },
  options?: {
    enabled?: boolean
    initialData?: ExperienceListResponse
  }
) {
  return useQuery({
    queryKey: catalogKeys.experiencesList(params),
    queryFn: () => getExperiences(params),
    staleTime: STALE_LIST,
    enabled: options?.enabled,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}

// Хук для детали услуги
export function useExperience(
  slug: string,
  options?: {
    enabled?: boolean
    initialData?: ExperienceDetailResponse
  }
) {
  return useQuery({
    queryKey: catalogKeys.experience(slug),
    queryFn: () => getExperience(slug),
    staleTime: STALE_DETAIL,
    enabled: options?.enabled !== false,
    initialData: options?.initialData,
    initialDataUpdatedAt: options?.initialData ? () => Date.now() : undefined,
  })
}
