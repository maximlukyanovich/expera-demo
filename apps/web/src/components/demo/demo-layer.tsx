'use client'

import { useState } from 'react'

import { DemoIntroDialog } from '@/components/demo/demo-intro-dialog'
import { DemoMenu } from '@/components/demo/demo-menu'
import { isDemoSite } from '@/lib/demo-site'
import { useDismissible } from '@/lib/hooks/use-dismissible'

/**
 * Слой демо-стенда (NEXT_PUBLIC_DEMO_MODE=true): поп-ап о проекте и демо-меню.
 * Поп-ап показывается один раз за сессию вкладки (sessionStorage) и снова
 * открывается из меню. После его закрытия — подсказка к кнопке меню, тоже раз
 * за сессию: закрывается сама при первом открытии меню.
 */
export function DemoLayer() {
  if (!isDemoSite) {
    return null
  }
  return <DemoLayerContent />
}

function DemoLayerContent() {
  const {
    isVisible: isFirstVisit, dismiss
  } = useDismissible({
    storageKey: 'expera_demo_intro',
    storage: 'session',
  })
  const {
    isVisible: isHintPending, dismiss: dismissHint
  } = useDismissible({
    storageKey: 'expera_demo_menu_hint',
    storage: 'session',
  })
  const [
    isReopened,
    setIsReopened
  ] = useState(false)

  const closeIntro = () => {
    dismiss()
    setIsReopened(false)
  }

  const isIntroOpen = isFirstVisit || isReopened

  return (
    <>
      <DemoIntroDialog open={isIntroOpen} onClose={closeIntro} />
      <DemoMenu
        onShowIntro={() => setIsReopened(true)}
        showHint={isHintPending && !isIntroOpen}
        onHintClose={dismissHint}
      />
    </>
  )
}
