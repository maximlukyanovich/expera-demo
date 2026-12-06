'use client'

import { Compass } from 'lucide-react'
import { useTranslations } from 'next-intl'
import { useState } from 'react'

import { DemoAuthorLink } from '@/components/demo/demo-author-link'
import { DemoMenuContent } from '@/components/demo/demo-menu-content'
import { DemoMenuHint } from '@/components/demo/demo-menu-hint'
import { Button } from '@/components/ui/button'
import {
  Drawer,
  DrawerContent,
  DrawerDescription,
  DrawerTitle,
  DrawerTrigger,
} from '@/components/ui/drawer'
import { FloatingActionButton } from '@/components/ui/floating-action-button'
import { ScrollArea } from '@/components/ui/scroll-area'
import {
  Popover,
  PopoverContent,
  PopoverTrigger,
} from '@/components/ui/popover'
import {
  Tooltip,
  TooltipContent,
  TooltipProvider,
  TooltipTrigger,
} from '@/components/ui/tooltip'
import { useFooterOverlap } from '@/lib/hooks/use-footer-overlap'
import { useMediaQuery } from '@/lib/hooks/use-media-query'

type Props = {
  onShowIntro: () => void
  /** Показать подсказку первого визита к кнопке меню. */
  showHint: boolean
  onHintClose: () => void
}

/**
 * Демо-меню: плавающая кнопка в левом нижнем углу (правый занят SupportFab).
 * Показывается на всех страницах, включая чекаут, сертификат и кабинет
 * партнёра — именно там меню и нужно. На десктопе — поповер, на мобильном —
 * шторка снизу.
 */
export function DemoMenu({
  onShowIntro, showHint, onHintClose
}: Props) {
  const t = useTranslations('demo.menu')
  const footerOverlap = useFooterOverlap()
  const isDesktop = useMediaQuery('(min-width: 640px)')
  const [
    isOpen,
    setIsOpen
  ] = useState(false)

  const [
    triggerElement,
    setTriggerElement
  ] = useState<HTMLButtonElement | null>(null)

  const close = () => setIsOpen(false)
  const handleOpenChange = (nextOpen: boolean) => {
    setIsOpen(nextOpen)
    // Меню открыли — подсказка своё дело сделала.
    if (nextOpen) onHintClose()
  }
  const showIntro = () => {
    close()
    onShowIntro()
  }

  const trigger = (
    <FloatingActionButton
      ref={setTriggerElement}
      aria-label={t('trigger')}
      icon={<Compass aria-hidden="true" />}
    />
  )

  // Подвал меню: снова открыть поп-ап о проекте и связаться с разработчиком.
  const menuFooter = (
    <div className="grid gap-2">
      <Button type="button" variant="outline" size="sm" className="w-full" onClick={showIntro}>
        {t('about')}
      </Button>
      <DemoAuthorLink className="w-full" />
    </div>
  )

  return (
    <div
      style={{ transform: `translateY(-${footerOverlap}px)` }}
      className="fixed bottom-4 left-4 z-40 print:hidden sm:bottom-6 sm:left-6"
    >
      {isDesktop ? (
        <Popover open={isOpen} onOpenChange={handleOpenChange}>
          <TooltipProvider>
            <Tooltip>
              <TooltipTrigger asChild>
                <PopoverTrigger asChild>{trigger}</PopoverTrigger>
              </TooltipTrigger>
              <TooltipContent side="right" sideOffset={8}>
                {t('trigger')}
              </TooltipContent>
            </Tooltip>
          </TooltipProvider>
          <PopoverContent
            side="top"
            align="start"
            sideOffset={12}
            className="flex max-h-[min(78vh,680px)] w-96 flex-col gap-3 bg-surface-muted p-0"
          >
            <div className="px-4 pt-4">
              <p className="text-sm font-semibold text-foreground">{t('title')}</p>
              <p className="text-xs text-muted-foreground">{t('subtitle')}</p>
            </div>
            {/* Потолок высоты — на вьюпорте: у Radix он h-full и без заданной высоты не прокручивает. */}
            <ScrollArea className="min-h-0 flex-1 [&>[data-radix-scroll-area-viewport]]:max-h-[calc(min(78vh,680px)-11rem)]">
              <div className="px-4">
                <DemoMenuContent onNavigate={close} />
              </div>
            </ScrollArea>
            <div className="px-4 pb-4">{menuFooter}</div>
          </PopoverContent>
        </Popover>
      ) : (
        <Drawer open={isOpen} onOpenChange={handleOpenChange}>
          <DrawerTrigger asChild>{trigger}</DrawerTrigger>
          <DrawerContent className="inset-x-0 bottom-0 max-h-[85vh] gap-3 rounded-t-[var(--radius-lg)] pb-4">
            <div className="px-4 pt-4">
              <DrawerTitle>{t('title')}</DrawerTitle>
              <DrawerDescription className="not-sr-only text-xs text-muted-foreground">
                {t('subtitle')}
              </DrawerDescription>
            </div>
            <ScrollArea className="min-h-0 flex-1 [&>[data-radix-scroll-area-viewport]]:max-h-[calc(85vh-12rem)]">
              <div className="px-4">
                <DemoMenuContent onNavigate={close} />
              </div>
            </ScrollArea>
            <div className="px-4">{menuFooter}</div>
          </DrawerContent>
        </Drawer>
      )}
      {showHint && !isOpen ? <DemoMenuHint target={triggerElement} onClose={onHintClose} /> : null}
    </div>
  )
}
