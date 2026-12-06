import { test, expect, type Page } from '@playwright/test'

// Полный provider-флоу покупки через sandbox: страница услуги → чекаут → fake-bank → return → сертификат.
// Требуется backend в sandbox-режиме (PAYMENTS_MODE=provider, PAYMENTS_PROVIDER=sandbox) + сид каталога.
// Селекторы — только data-testid/роли (локале-независимо; см. docs/frontend/TESTING.md).

async function firstExperienceSlug(page: Page): Promise<string> {
  const res = await page.request.get('/api/catalog/experiences/')
  expect(res.ok(), 'catalog API должен отвечать (docker api поднят)').toBeTruthy()
  const data = await res.json()
  const slug: string | undefined = data?.results?.[0]?.slug
  expect(slug, 'нужна засеянная услуга: pnpm api:seed:catalog').toBeTruthy()
  return slug as string
}

// Доводит до fake-bank страницы (общий пролог всех сценариев).
async function reachSandbox(page: Page): Promise<void> {
  const slug = await firstExperienceSlug(page)
  await page.goto(`/ru/catalog/${slug}`)
  await page.getByTestId('buy-gift').first().click()
  await expect(page).toHaveURL(/\/checkout\?/)
  await page.locator('#buyerEmail').fill('e2e@example.com')
  await page.getByTestId('checkout-submit').click()
  await page.getByTestId('checkout-confirm-pay').click()
  await expect(page.getByTestId('sandbox-badge')).toBeVisible()
}

// Sandbox открывается полным reload'ом (window.location.assign) — клик может произойти
// до гидратации React (onClick ещё не привязан). Повторяем клик, пока не сработает переход.
async function chooseOutcome(page: Page, outcomeTestId: string, expectResult: () => Promise<void>): Promise<void> {
  await expect(async () => {
    await page.getByTestId(outcomeTestId).click({ timeout: 5000 })
    await expectResult()
  }).toPass({ timeout: 60_000 })
}

test('happy path: покупка → сертификат', async ({ page }) => {
  await reachSandbox(page)
  await chooseOutcome(page, 'sandbox-success', async () => {
    await expect(page).toHaveURL(/\/certificates\//, { timeout: 8000 })
  })
  await expect(page.getByTestId('certificate-balance')).toBeVisible()
})

test('failure: return-страница показывает ошибку', async ({ page }) => {
  await reachSandbox(page)
  await chooseOutcome(page, 'sandbox-failure', async () => {
    await expect(page.getByTestId('return-failed')).toBeVisible({ timeout: 8000 })
  })
})

test('cancel: return-страница показывает отмену', async ({ page }) => {
  await reachSandbox(page)
  await chooseOutcome(page, 'sandbox-cancel', async () => {
    await expect(page.getByTestId('return-cancelled')).toBeVisible({ timeout: 8000 })
  })
})

// ─── Каскад выбора варианта ──────────────────────────────────────────────────
// Опирается на услугу из сида с полным каскадом (см. seed_catalog::_seed_variability):
// SPA-массаж, две продолжительности × три вида массажа.

const VARIANT_SLUG = 'spa-massage-tbilisi'

// Страница услуги отдаётся с сервера уже с выбранным по умолчанию вариантом, и
// клик может прийтись на момент до гидратации — обработчик ещё не привязан, чип
// молча не переключается. Повторяем, пока выбор не отразится в aria-checked.
async function selectChip(page: Page, testId: string): Promise<void> {
  const chip = page.getByTestId(testId)
  await expect(async () => {
    await chip.click({ timeout: 2000 })
    await expect(chip).toHaveAttribute('aria-checked', 'true', { timeout: 1000 })
  }).toPass({ timeout: 15_000 })
}

test('каскад: выбор осей меняет итог, ссылку и сводку', async ({ page }) => {
  await page.goto(`/ru/catalog/${VARIANT_SLUG}`)

  const picker = page.getByTestId('detail-variant-picker')
  await expect(picker).toBeVisible()

  // Цена абсолютная у продолжительности, надбавка — у раздела.
  await selectChip(page, 'detail-variant-group-people-2')
  await expect(page.getByTestId('detail-variant-group-duration-90')).toContainText('432')

  await selectChip(page, 'detail-variant-group-duration-90')
  await expect(page.getByTestId('detail-variant-summary')).toContainText('2')

  const summaryBefore = await page.getByTestId('detail-variant-summary').innerText()
  await selectChip(page, 'detail-variant-group-massage-kind-sport')
  await expect(page.getByTestId('detail-variant-summary')).not.toHaveText(summaryBefore)

  // Ссылка на оформление несёт по параметру на ось.
  await page.getByTestId('buy-gift').first().click()
  await expect(page).toHaveURL(/option=2/)
  await expect(page).toHaveURL(/duration=90/)
  await expect(page).toHaveURL(/massage-kind=sport/)
})

test('каскад: недоступная комбинация не выбирается', async ({ page }) => {
  await page.goto(`/ru/catalog/${VARIANT_SLUG}`)

  await selectChip(page, 'detail-variant-group-people-2')
  await selectChip(page, 'detail-variant-group-duration-90')

  // В сиде «ароматерапия на двоих 90 минут» помечена недоступной.
  const soldOut = page.getByTestId('detail-variant-group-massage-kind-aroma')
  await expect(soldOut).toBeDisabled()

  const summaryBefore = await page.getByTestId('detail-variant-summary').innerText()
  await soldOut.click({ force: true })
  await expect(page.getByTestId('detail-variant-summary')).toHaveText(summaryBefore)
})

test('каскад: поп-ап каталога открывается с готовым вариантом', async ({ page }) => {
  await page.goto(`/ru/catalog?search=${encodeURIComponent('массаж')}`)

  // Кнопка лежит внутри ссылки-карточки, поверх неё — hover-градиент, который
  // перехватывает указатель. Отправляем событие прямо на элемент.
  await page.locator(`a[href$="/catalog/${VARIANT_SLUG}"] [data-testid="buy-gift"]`)
    .first()
    .dispatchEvent('click')

  const dialog = page.getByRole('dialog').filter({ has: page.getByTestId('dialog-variant-picker') })
  await expect(dialog).toBeVisible()

  // Вариант собран сразу: цена настоящая, а не прочерк, и купить можно без кликов.
  await expect(dialog.getByTestId('dialog-variant-total-price')).toContainText('180')
  await expect(dialog.getByTestId('dialog-variant-summary')).toContainText('1')
  await expect(dialog.getByRole('button', { name: 'Купить в подарок' })).toBeEnabled()

  // Все разделы доступны сразу, ничего не заперто.
  await expect(dialog.getByTestId('dialog-variant-group-duration-60')).toBeVisible()
  await expect(dialog.getByTestId('dialog-variant-group-massage-kind-sport')).toBeVisible()
})

test('каскад: смена количества человек сохраняет выбранный формат', async ({ page }) => {
  await page.goto(`/ru/catalog/${VARIANT_SLUG}`)

  await selectChip(page, 'detail-variant-group-massage-kind-sport')
  await expect(page.getByTestId('detail-variant-summary')).toContainText('Спортивный')

  // Формат доступен и для двоих — сбрасываться на дешёвейший он не должен.
  await selectChip(page, 'detail-variant-group-people-2')
  await expect(page.getByTestId('detail-variant-group-massage-kind-sport'))
    .toHaveAttribute('aria-checked', 'true')
  await expect(page.getByTestId('detail-variant-summary')).toContainText('Спортивный')
})

test('каскад: недоступный при новом выборе формат заменяется автоматически', async ({ page }) => {
  await page.goto(`/ru/catalog/${VARIANT_SLUG}`)

  await selectChip(page, 'detail-variant-group-duration-90')
  await selectChip(page, 'detail-variant-group-massage-kind-aroma')

  // У двоих ароматерапия на 90 минут распродана — выбор обязан смениться сам,
  // иначе покупатель остался бы с некупляемым вариантом.
  await selectChip(page, 'detail-variant-group-people-2')
  await expect(page.getByTestId('detail-variant-group-massage-kind-aroma')).toBeDisabled()
  await expect(page.getByTestId('detail-variant-group-massage-kind-aroma'))
    .toHaveAttribute('aria-checked', 'false')
  await expect(page.getByTestId('detail-variant-summary')).not.toContainText('Ароматерапия')
})
