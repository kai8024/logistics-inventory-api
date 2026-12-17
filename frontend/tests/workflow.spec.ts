import { expect, test, type Page } from '@playwright/test'

type TestRole = 'ADMIN' | 'OPERATOR' | 'CLIENT'

async function login(page: Page, role: TestRole) {
  const email = process.env[`E2E_${role}_EMAIL`]
  const password = process.env[`E2E_${role}_PASSWORD`]
  if (!email || !password) throw new Error(`Missing test credentials for ${role}`)
  await page.goto('/')
  await page.getByLabel('Correo electrónico').fill(email)
  await page.locator('input[autocomplete="current-password"]').fill(password)
  await page.getByRole('button', { name: 'Iniciar sesión', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Resumen general' })).toBeVisible()
}

async function logout(page: Page) {
  await page.getByRole('button', { name: 'Cerrar sesión', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Bienvenido de nuevo' })).toBeVisible()
}

test('the three roles complete a product and shipment workflow', async ({ page }, testInfo) => {
  const suffix = Date.now().toString()
  const product = `Caja de prueba ${suffix}`
  await page.goto('/')
  await expect(page.getByRole('heading', { name: 'Bienvenido de nuevo' })).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('login.png') })
  await login(page, 'ADMIN')
  await page.getByRole('button', { name: 'Inventario', exact: true }).click()
  await page.getByRole('button', { name: 'Nuevo producto', exact: true }).click()
  const dialog = page.getByRole('dialog')
  await dialog.getByLabel('SKU', { exact: true }).fill(`TEST-${suffix}`)
  await dialog.getByLabel('Nombre', { exact: true }).fill(product)
  await dialog.getByLabel('Descripción', { exact: true }).fill('Artículo para comprobar la interfaz.')
  await dialog.getByLabel('Stock inicial').fill('10')
  await dialog.getByRole('button', { name: 'Crear producto', exact: true }).click()
  const row = page.getByRole('row').filter({ hasText: product })
  await expect(row).toBeVisible()
  await row.getByRole('button', { name: `Ajustar stock de ${product}` }).click()
  await dialog.getByLabel('Cantidad', { exact: true }).fill('2')
  await dialog.getByRole('button', { name: 'Confirmar ajuste' }).click()
  await expect(row.getByText('12 uds.', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Usuarios', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Usuarios', exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Nuevo usuario' }).click()
  await dialog.getByLabel('Correo electrónico').fill(`user-${suffix}@example.com`)
  await dialog.getByLabel('Contraseña', { exact: true }).fill(`test-password-${suffix}`)
  await dialog.getByLabel('Rol', { exact: true }).selectOption('operador')
  await dialog.getByRole('button', { name: 'Crear usuario' }).click()
  await expect(page.getByText(`user-${suffix}@example.com`, { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Resumen general', exact: true }).click()
  await expect(page.getByText('Productos en catálogo')).toBeVisible()
  await page.screenshot({ path: testInfo.outputPath('dashboard.png') })
  await logout(page)

  await login(page, 'CLIENT')
  await expect(page.getByRole('button', { name: 'Usuarios', exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: 'Catálogo', exact: true }).click()
  await row.getByRole('button', { name: 'Solicitar envío' }).click()
  await dialog.getByLabel('Cantidad', { exact: true }).fill('3')
  await dialog.getByLabel('Dirección de entrega').fill('Calle 10, Bogotá')
  await dialog.getByRole('button', { name: 'Crear orden' }).click()
  await expect(page.getByText('Orden creada correctamente.')).toBeVisible()
  await expect(row.getByText('9 uds.', { exact: true })).toBeVisible()
  await page.getByRole('button', { name: 'Mis órdenes', exact: true }).click()
  await expect(page.getByRole('row').filter({ hasText: product })).toContainText('Pendiente')
  await logout(page)

  await login(page, 'OPERATOR')
  await expect(page.getByRole('button', { name: 'Usuarios', exact: true })).toHaveCount(0)
  await page.getByRole('button', { name: 'Órdenes de envío', exact: true }).click()
  const order = page.getByRole('row').filter({ hasText: product })
  await order.getByRole('button', { name: 'Iniciar tránsito' }).click()
  await expect(order).toContainText('En tránsito')
  await order.getByRole('button', { name: 'Marcar entregado' }).click()
  await expect(order).toContainText('Entregado')
  await logout(page)

  await login(page, 'CLIENT')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByRole('button', { name: 'Abrir menú' }).click()
  await page.getByRole('button', { name: 'Mis órdenes', exact: true }).click()
  await expect(page.getByRole('row').filter({ hasText: product })).toContainText('Entregado')
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBeLessThanOrEqual(390)
  await page.screenshot({ path: testInfo.outputPath('mobile.png'), animations: 'disabled' })
})
