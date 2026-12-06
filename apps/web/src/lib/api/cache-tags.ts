// Теги кеша для данных, которые редактируются в админке.
// Страница услуги кешируется двумя слоями: HTML в ISR (`revalidate` на самой
// странице) и ответ API в Data Cache. `revalidatePath` чистит первый, тег —
// второй, поэтому сброс делает и то, и другое.
export function experienceCacheTag(slug: string): string {
  return `experience:${slug}`
}
