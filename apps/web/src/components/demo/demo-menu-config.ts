import type {
  DemoLink, DemoLinkGroup
} from '@/lib/api/use-demo'

/** Ключ пункта меню = ключ подписи в `demo.menu.items.*`. */
export type DemoItemKey =
  | 'checkout'
  | 'catalog'
  | 'certificateScheduled'
  | 'certificateRedeemed'
  | 'certificateReview'
  | 'certificateExpired'
  | 'partnerRedeem'
  | 'agreementDraft'
  | 'agreementSigned'
  | 'partners'
  | 'offer'
  | 'terms'
  | 'refund'
  | 'delivery'
  | 'privacy'
  | 'acceptableUse'
  | 'partnerPitch'
  | 'howExperaWorks'

export type DemoMenuGroupKey = DemoLinkGroup | 'documents'

type EntrySource =
  /** Постоянная страница: путь известен заранее. */
  | { href: string }
  /** Сценарий из seed_demo: путь (с публичным id или токеном) приходит из /api/demo/links/. */
  | { linkKey: string }

type EntryConfig = EntrySource & {
  key: DemoItemKey
  hasDescription?: boolean
  hasHint?: boolean
  /** Открывать в новой вкладке: страница для печати открывается рядом, текущая остаётся. */
  newTab?: boolean
}

export type DemoMenuEntry = {
  key: DemoItemKey
  href: string
  hasDescription: boolean
  hasHint: boolean
  newTab: boolean
}

// Порядок групп и пунктов — порядок показа в меню. Кабинет партнёра по
// конкретному сертификату — контекстный пункт, он рендерится отдельно
// (DemoPartnerShortcut) в начале группы «Партнёр».
const GROUPS: { key: DemoMenuGroupKey, entries: EntryConfig[] }[] = [
  {
    key: 'buyer',
    entries: [
      {
        key: 'checkout',
        linkKey: 'checkout',
        hasDescription: true,
        hasHint: true
      },
      {
        key: 'catalog',
        href: '/catalog',
        hasDescription: true
      },
    ],
  },
  {
    key: 'recipient',
    entries: [
      {
        key: 'certificateScheduled',
        linkKey: 'certificate-scheduled',
        hasDescription: true
      },
      {
        key: 'certificateExpired',
        linkKey: 'certificate-expired',
        hasDescription: true
      },
      {
        key: 'certificateRedeemed',
        linkKey: 'certificate-redeemed',
        hasDescription: true
      },
      {
        key: 'certificateReview',
        linkKey: 'certificate-review',
        hasDescription: true
      },
    ],
  },
  {
    key: 'partner',
    entries: [
      {
        key: 'partnerRedeem',
        href: '/partner/redeem',
        hasDescription: true,
        hasHint: true
      },
      {
        key: 'agreementDraft',
        linkKey: 'agreement-draft',
        hasDescription: true,
        hasHint: true
      },
      {
        key: 'agreementSigned',
        linkKey: 'agreement-signed',
        hasDescription: true
      },
      {
        key: 'partners',
        href: '/partners',
        hasDescription: true
      },
    ],
  },
  {
    key: 'documents',
    entries: [
      {
        key: 'offer',
        href: '/offer'
      },
      {
        key: 'terms',
        href: '/terms'
      },
      {
        key: 'refund',
        href: '/refund'
      },
      {
        key: 'delivery',
        href: '/delivery'
      },
      {
        key: 'privacy',
        href: '/privacy'
      },
      {
        key: 'acceptableUse',
        href: '/acceptable-use'
      },
      {
        key: 'partnerPitch',
        href: '/print/partner-pitch',
        hasDescription: true,
        newTab: true
      },
      {
        key: 'howExperaWorks',
        href: '/print/how-expera-works',
        hasDescription: true,
        newTab: true
      },
    ],
  },
]

/**
 * Собирает группы меню: постоянные страницы + сценарии из seed_demo. Сценарий,
 * которого нет в ответе API (ещё грузится или не засеян), в меню не попадает.
 */
export function buildDemoMenuGroups(links: DemoLink[] | undefined) {
  const pathByLinkKey = new Map((links ?? []).map((link) => [
    link.key,
    link.path
  ]))

  return GROUPS.map((group) => ({
    key: group.key,
    entries: group.entries.flatMap((entry): DemoMenuEntry[] => {
      const href = 'href' in entry ? entry.href : pathByLinkKey.get(entry.linkKey)
      if (!href) return []
      return [
        {
          key: entry.key,
          href,
          hasDescription: entry.hasDescription ?? false,
          hasHint: entry.hasHint ?? false,
          newTab: entry.newTab ?? false,
        }
      ]
    }),
  }))
}
