import { timingSafeEqual } from 'node:crypto'

import {
  revalidatePath, revalidateTag
} from 'next/cache'
import type { NextRequest } from 'next/server'

import { experienceCacheTag } from '@/lib/api/cache-tags'
import { locales } from '@/i18n/routing'

// Сброс кеша страницы услуги по запросу от админки.
//
// Страница кешируется на час двумя слоями — HTML в ISR и ответ API в Data Cache,
// — и обычного обновления страницы недостаточно: после истечения срока первый
// заход всё равно получает старую версию, а свежая собирается фоном. Django шлёт
// сюда запрос при сохранении услуги или её медиа, чтобы правка была видна сразу.
//
// Маршрут статический, поэтому он выигрывает у catch-all прокси `[...path]`.

const SECRET_HEADER = 'x-revalidate-secret'

function isAuthorized(request: NextRequest): boolean {
  const expected = process.env.REVALIDATE_SECRET
  if (!expected) {
    return false
  }

  const provided = request.headers.get(SECRET_HEADER)
  if (!provided) {
    return false
  }

  // Сравнение постоянного времени: иначе секрет подбирается по времени ответа.
  // Буферы разной длины timingSafeEqual не принимает, поэтому длину проверяем сами.
  const expectedBuffer = Buffer.from(expected)
  const providedBuffer = Buffer.from(provided)
  if (expectedBuffer.length !== providedBuffer.length) {
    return false
  }

  return timingSafeEqual(expectedBuffer, providedBuffer)
}

export async function POST(request: NextRequest) {
  if (!isAuthorized(request)) {
    // Без подробностей: ответ не должен подсказывать, что именно не сошлось.
    return Response.json({ error: 'unauthorized' }, { status: 401 })
  }

  let slug: unknown
  try {
    const body = await request.json()
    slug = (body as { slug?: unknown } | null)?.slug
  } catch {
    return Response.json({ error: 'invalid body' }, { status: 400 })
  }

  if (typeof slug !== 'string' || !slug.trim()) {
    return Response.json({ error: 'slug is required' }, { status: 400 })
  }

  const normalizedSlug = slug.trim()

  // Тег чистит закешированный ответ API, revalidatePath — собранный HTML.
  // Нужны оба: без тега страница пересоберётся на старых данных.
  //
  // `{ expire: 0 }`, а не профиль 'max': тот включает stale-while-revalidate, и
  // первый заход после сброса всё равно получил бы старую версию — ровно то, от
  // чего оператор здесь и уходит. Нам нужно немедленное истечение.
  revalidateTag(experienceCacheTag(normalizedSlug), { expire: 0 })
  for (const locale of locales) {
    revalidatePath(`/${locale}/catalog/${normalizedSlug}`)
  }

  return Response.json({
    revalidated: true,
    slug: normalizedSlug,
  })
}
