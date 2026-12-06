import { cn } from '@/lib/utils'

export type SuggestionStatus = 'new' | 'review' | 'planned' | 'added' | 'rejected'

const STATUS_CLASS_BY_STATUS: Record<SuggestionStatus, string> = {
  new: 'border-border bg-muted/60 text-muted-foreground bg-green-100/70 text-green-800 dark:border-green-500/40 dark:bg-green-500/15 dark:text-green-200',
  review: 'border-blue-300/60 bg-blue-100/70 text-blue-900 dark:border-blue-500/40 dark:bg-blue-500/15 dark:text-blue-200',
  planned: 'border-amber-300/60 bg-amber-100/70 text-amber-900 dark:border-amber-500/40 dark:bg-amber-500/15 dark:text-amber-200',
  added: 'border-brand/40 bg-brand/15 text-brand',
  rejected: 'border-destructive/40 bg-destructive/10 text-destructive',
}

const STATUS_LABEL_KEY_BY_STATUS: Record<SuggestionStatus, string> = {
  new: 'new',
  review: 'review',
  planned: 'planned',
  added: 'added',
  rejected: 'rejected',
}

const FALLBACK_STATUS: SuggestionStatus = 'new'

export function normalizeSuggestionStatus(status: string): SuggestionStatus {
  const normalized = (status || '').toLowerCase() as SuggestionStatus
  if (normalized in STATUS_CLASS_BY_STATUS) {
    return normalized
  }
  return FALLBACK_STATUS
}

export function suggestionStatusLabelKey(status: string): string {
  const normalized = normalizeSuggestionStatus(status)
  return STATUS_LABEL_KEY_BY_STATUS[normalized]
}

export function suggestionStatusBadgeClassName(status: string): string {
  const normalized = normalizeSuggestionStatus(status)
  return cn('border', STATUS_CLASS_BY_STATUS[normalized])
}
