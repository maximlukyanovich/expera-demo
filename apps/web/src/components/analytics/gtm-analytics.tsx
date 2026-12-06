'use client'

import Script from 'next/script'
import {
  usePathname,
  useSearchParams,
} from 'next/navigation'
import {
  useEffect,
  useMemo,
} from 'react'

declare global {
  interface Window {
    dataLayer?: Array<Record<string, unknown>>
  }
}

type Props = {
  gtmId: string
}

export function GtmAnalytics({ gtmId }: Props) {
  const pathname = usePathname()
  const searchParams = useSearchParams()
  const queryString = searchParams?.toString() ?? ''

  const pagePath = useMemo(() => {
    return `${pathname}${queryString ? `?${queryString}` : ''}`
  }, [
    pathname,
    queryString,
  ])

  useEffect(() => {
    // Отдельно шлём page_view на client-side навигацию.
    // Сами теги/триггеры для GA4/Метрики настраиваются в GTM.
    window.dataLayer = window.dataLayer ?? []
    window.dataLayer.push({
      event: 'page_view',
      page_location: window.location.href,
      page_path: pagePath,
      page_title: document.title,
    })
  }, [pagePath])

  return (
    <>
      <Script
        id="gtm-init"
        strategy="afterInteractive"
      >
        {`(function(w,d,s,l,i){w[l]=w[l]||[];w[l].push({'gtm.start':
new Date().getTime(),event:'gtm.js'});var f=d.getElementsByTagName(s)[0],
j=d.createElement(s),dl=l!='dataLayer'?'&l='+l:'';j.async=true;j.src=
'https://www.googletagmanager.com/gtm.js?id='+i+dl;f.parentNode.insertBefore(j,f);
})(window,document,'script','dataLayer','${gtmId}');`}
      </Script>

      {/* GTM noscript iframe: для работы без JS */}
      <noscript>
        <iframe
          src={`https://www.googletagmanager.com/ns.html?id=${gtmId}`}
          height="0"
          width="0"
          style={{
            display: 'none',
            visibility: 'hidden',
          }}
        />
      </noscript>
    </>
  )
}
