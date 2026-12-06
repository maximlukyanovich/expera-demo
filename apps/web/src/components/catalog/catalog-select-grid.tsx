'use client'
import { useMutation } from '@tanstack/react-query'
import { useTranslations } from 'next-intl'

import { useRouter } from '@/i18n/navigation'
import { EventCard } from '@/components/events'
import { selectCertificateExperience } from '@/lib/api/gifts-api'
import type {
  ExperienceListResponse
} from '@/lib/api/gifts-api'

type Props = {
  experiences: ExperienceListResponse
  certificatePublicId: string
  locale: string
}

export function CatalogSelectGrid({
  experiences,
  certificatePublicId,
  locale,
}: Props) {
  const router = useRouter()
  const t = useTranslations('catalog')

  const mutation = useMutation({
    mutationFn: (experienceSlug: string) =>
      selectCertificateExperience(certificatePublicId, experienceSlug),
    onSuccess: () => {
      router.push(`/certificates/${certificatePublicId}/activate`, {
        locale,
      })
    },
  })

  return (
    <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      {experiences.results.map((item) => {
        const isBusy = mutation.isPending

        return (
          <div key={item.id} className="space-y-3">
            <EventCard
              data={item}
              locale={locale}
            />

            <button
              type="button"
              className="w-full cursor-pointer rounded-md bg-brand px-4 py-2 text-sm font-semibold text-brand-foreground shadow-(--elevation-1) transition-all duration-200 ease-out hover:shadow-(--elevation-2) disabled:cursor-not-allowed disabled:opacity-60"
              disabled={isBusy}
              onClick={() => mutation.mutate(item.slug)}
            >
              {mutation.isPending ? t('choosing') : t('choose')}
            </button>
          </div>
        )
      })}
    </div>
  )
}
