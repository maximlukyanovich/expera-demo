export const NAV_ROUTES = {
  home: '/',
  catalog: '/catalog',
  howItWorks: '/how-it-works',
  partners: '/partners',
  faq: '/faq',
  contacts: '/contacts',
} as const

export type NavRouteKey = keyof typeof NAV_ROUTES

export type NavItem = {
  key: NavRouteKey
  href: (typeof NAV_ROUTES)[NavRouteKey]
  labelKey: string
}

export const HEADER_NAV_ITEMS: ReadonlyArray<NavItem> = [
  {
    key: 'catalog',
    href: NAV_ROUTES.catalog,
    labelKey: 'catalog',
  },
  {
    key: 'howItWorks',
    href: NAV_ROUTES.howItWorks,
    labelKey: 'howItWorks',
  },
  {
    key: 'partners',
    href: NAV_ROUTES.partners,
    labelKey: 'partners',
  },
  {
    key: 'faq',
    href: NAV_ROUTES.faq,
    labelKey: 'faq',
  },
  {
    key: 'contacts',
    href: NAV_ROUTES.contacts,
    labelKey: 'contacts',
  },
]

export function isNavItemActive(pathname: string, href: string): boolean {
  if (href === NAV_ROUTES.home) {
    return pathname === NAV_ROUTES.home
  }

  return pathname === href || pathname.startsWith(`${href}/`)
}
