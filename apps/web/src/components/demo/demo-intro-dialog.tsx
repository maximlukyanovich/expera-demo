'use client'

import { useTranslations } from 'next-intl'

import { DemoAuthorLink } from '@/components/demo/demo-author-link'
import { Button } from '@/components/ui/button'
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from '@/components/ui/dialog'

type Props = {
  open: boolean
  onClose: () => void
}

/** Поп-ап при входе на демо-стенд: что за проект, его статус и как устроено демо. */
export function DemoIntroDialog({
  open, onClose
}: Props) {
  const t = useTranslations('demo.intro')

  return (
    <Dialog open={open} onOpenChange={(nextOpen) => !nextOpen && onClose()}>
      {/* На мобильном примитив растягивает окно во всю ширину, а шапку центрирует,
          тогда как тело — по левому краю: здесь отступы от краёв и одно выравнивание. */}
      <DialogContent className="max-h-[calc(100svh-2rem)] w-[calc(100%-2rem)] overflow-y-auto rounded-lg sm:max-w-lg">
        <DialogHeader className="pr-6 text-left">
          <DialogTitle>{t('title')}</DialogTitle>
          <DialogDescription>{t('lead')}</DialogDescription>
        </DialogHeader>
        <div className="space-y-3 text-sm text-foreground">
          <p>{t('status')}</p>
          <p>{t('safety')}</p>
          <p>{t('menuHint')}</p>
        </div>
        <DialogFooter className="gap-2">
          <DemoAuthorLink />
          <Button type="button" onClick={onClose}>{t('confirm')}</Button>
        </DialogFooter>
      </DialogContent>
    </Dialog>
  )
}
