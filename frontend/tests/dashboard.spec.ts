import { expect, test } from '@playwright/test'

test('detecta una caída y registra la recuperación en el mismo incidente', async ({ page }) => {
  await page.goto('/')
  const demo = page.getByTestId('service-demo-service')
  const incident = page.locator('tr[data-service="demo-service"]').first()
  await expect(demo.getByText('En línea', { exact: true })).toBeVisible()
  await demo.click()
  await expect(page.getByRole('img', { name: 'Gráfica de latencia de Servicio de demostración' })).toBeVisible()

  try {
    await page.getByRole('button', { name: 'Simular caída' }).click()
    await expect(demo.getByText('Fuera de línea', { exact: true })).toBeVisible()
    await expect(demo.getByText('HTTP 503', { exact: true })).toBeVisible()
    await expect(incident.getByText('Activo', { exact: true })).toBeVisible()
    const openedAt = await incident.locator('time').first().getAttribute('datetime')

    await page.getByRole('button', { name: 'Restaurar servicio' }).click()
    await expect(demo.getByText('En línea', { exact: true })).toBeVisible()
    await expect(incident.getByText('Recuperado', { exact: true })).toBeVisible()
    await expect(incident.locator('time').first()).toHaveAttribute('datetime', openedAt ?? '')
    await expect(incident.locator('time')).toHaveCount(2)
  } finally {
    await page.request.post('/api/demo', { data: { online: true } })
  }
})

test('en 375 px el panel permite navegar sin desbordar la página', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 })
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Estado de tus servicios' })).toBeVisible()
  await expect(page.getByTestId('service-demo-service')).toBeVisible()
  await page.getByRole('link', { name: 'Incidentes', exact: true }).click()
  await expect(page).toHaveURL(/#incidentes$/)
  await expect(page.getByRole('heading', { name: 'Historial de incidentes' })).toBeInViewport()
  const fits = await page.evaluate(() => document.documentElement.scrollWidth === window.innerWidth)
  expect(fits).toBe(true)
})
