/**
 * Сайт развёрнут как демо-стенд для портфолио (NEXT_PUBLIC_DEMO_MODE=true):
 * включает поп-ап о статусе проекта, демо-меню и подписание договора без сохранения.
 * Бэкенд-пара — DEMO_MODE в api (эндпоинты /api/demo/*).
 */
export const isDemoSite = process.env.NEXT_PUBLIC_DEMO_MODE === 'true'

/**
 * Сайт разработчика: контакты для связи с автором проекта (поп-ап и демо-меню).
 * UTM-метки — чтобы в аналитике mluk.dev было видно переходы с демо.
 */
export const DEMO_AUTHOR_URL = 'https://mluk.dev/?utm_source=expera-demo&utm_medium=referral'
