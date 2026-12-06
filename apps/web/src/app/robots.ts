import type { MetadataRoute } from 'next'

import { isDemoSite } from '@/lib/demo-site'

export default function robots(): MetadataRoute.Robots {
  const siteUrl = process.env.NEXT_PUBLIC_SITE_URL ?? 'http://localhost:3000'
  const allowIndexing = process.env.NEXT_PUBLIC_ALLOW_INDEXING === 'true'

  if (!allowIndexing && isDemoSite) {
    // Демо-стенд: обход разрешён, а индексацию запрещают meta noindex и X-Robots-Tag.
    // Disallow здесь мешал бы дважды: краулеры превью (LinkedIn и др.) не собрали бы
    // карточку ссылки из поста, а Google, не видя noindex, мог бы проиндексировать
    // адрес по одним внешним ссылкам.
    return {
      rules: [
        {
          userAgent: '*',
          allow: '/',
        },
      ],
    }
  }

  if (!allowIndexing) {
    return {
      rules: [
        {
          userAgent: '*',
          disallow: '/',
        },
      ],
    }
  }

  return {
    rules: [
      {
        userAgent: '*',
        allow: '/',
        disallow: ['/api/'],
      },
    ],
    sitemap: `${siteUrl}/sitemap.xml`,
  }
}
