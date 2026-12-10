'use client'

import { useTranslations } from 'next-intl'

import { DemoMenuItem } from '@/components/demo/demo-menu-item'
import { DemoPartnerShortcut } from '@/components/demo/demo-partner-shortcut'
import { buildDemoMenuGroups } from '@/components/demo/demo-menu-config'
import { InfoNotice } from '@/components/ui/info-notice'
import { Skeleton } from '@/components/ui/skeleton'
import { useDemoLinks } from '@/lib/api/use-demo'

type Props = {
  onNavigate: () => void
}

/** Группы демо-меню: постоянные страницы + сценарии стенда из /api/demo/links/. */
export function DemoMenuContent({ onNavigate }: Props) {
  const t = useTranslations('demo.menu')
  const links = useDemoLinks()
  const groups = buildDemoMenuGroups(links.data)

  return (
    <div className="space-y-4">
      {links.isError ? (
        <InfoNotice variant="warning">{t('loadError')}</InfoNotice>
      ) : null}
      {groups.map((group) => (
        <section key={group.key} aria-labelledby={`demo-menu-${group.key}`}>
          <h3
            id={`demo-menu-${group.key}`}
            className="px-1 text-xs font-semibold uppercase tracking-wide text-muted-foreground"
          >
            {t(`groups.${group.key}`)}
          </h3>
          {group.key === 'recipient' ? (
            <p className="px-1 pt-1 text-xs text-muted-foreground">{t('recipientNote')}</p>
          ) : null}
          <ul className="mt-1.5 space-y-1.5">
            {group.key === 'partner' ? <DemoPartnerShortcut onNavigate={onNavigate} /> : null}
            {group.key === 'recipient' && links.isLoading ? (
              <li className="space-y-2 px-1 py-1.5">
                <Skeleton className="h-4 w-3/4" />
                <Skeleton className="h-4 w-2/3" />
              </li>
            ) : null}
            {group.entries.map((entry) => (
              <DemoMenuItem
                key={entry.key}
                href={entry.href}
                title={t(`items.${entry.key}.title`)}
                description={entry.hasDescription ? t(`items.${entry.key}.description`) : undefined}
                newTabLabel={entry.newTab ? t('newTab') : undefined}
                hint={entry.hasHint ? t(`items.${entry.key}.hint`) : undefined}
                hintLabel={t('hint')}
                onNavigate={onNavigate}
              />
            ))}
          </ul>
        </section>
      ))}
    </div>
  )
}
