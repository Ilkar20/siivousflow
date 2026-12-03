import { expect, test } from '@playwright/test';

test('absence releases a shift and supervisor assigns a substitute', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Päivän työtilanne' })).toBeVisible();
  await page.getByRole('button', { name: /Poissaolot/ }).click();
  await page.getByRole('combobox', { name: 'Työntekijä', exact: true }).selectOption({ label: 'Aino Malli' });
  const absenceTimes = page.locator('input[type="datetime-local"]');
  await absenceTimes.nth(0).fill('2027-01-15T07:00');
  await absenceTimes.nth(1).fill('2027-01-15T13:00');
  await page.getByRole('button', { name: 'Kirjaa poissaolo' }).click();
  await expect(page.getByRole('alert')).toContainText('Poissaolo kirjattu');

  await page.getByRole('button', { name: /Työvuorot/ }).click();
  const row = page.getByRole('row')
    .filter({ hasText: 'Toimisto Aurora' })
    .filter({ hasText: '15.1.2027 klo 8.00' });
  await expect(row).toBeVisible();
  await row.getByRole('button', { name: 'Sijainen' }).click();

  const dialog = page.getByRole('dialog');
  await expect(dialog.getByRole('heading', { name: 'Määrää sijainen' })).toBeVisible();
  await expect(dialog.getByRole('combobox').locator('option')).not.toHaveCount(0);
  await dialog.getByRole('button', { name: 'Vahvista sijainen' }).click();
  await expect(page.getByRole('alert')).toContainText('Sijainen määrätty');
  await expect(row).toContainText('Suunniteltu');
});

test('invalid shift reports a validation error', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: /Työvuorot/ }).click();
  await page.getByRole('combobox', { name: 'Siivouskohde' }).selectOption({ label: 'Toimisto Aurora' });
  const shiftTimes = page.locator('input[type="datetime-local"]');
  await shiftTimes.nth(0).fill('2027-01-16T12:00');
  await shiftTimes.nth(1).fill('2027-01-16T08:00');
  await page.getByRole('button', { name: 'Luo työvuoro' }).click();
  await expect(page.getByRole('alert')).toContainText('HTTP 422');
});

test('dashboard controls can start and complete a shift', async ({ page }) => {
  await page.goto('/');
  const task = page.locator('.job-card').filter({ hasText: 'Päiväkoti Tähti' });
  await expect(task).toBeVisible();

  await task.getByRole('button', { name: 'Aloita työ' }).click();
  await expect(page.getByRole('alert')).toContainText('Työvuoro käynnistetty');
  await expect(task.locator('.pill')).toHaveText('Käynnissä');

  await task.getByRole('button', { name: 'Merkitse valmiiksi' }).click();
  await expect(page.getByRole('alert')).toContainText('Työvuoro merkitty valmiiksi');
  await expect(task.locator('.pill')).toHaveText('Valmis');
});

test('dashboard opens employee shift and absence details without status badges', async ({ page }) => {
  await page.goto('/');
  await expect(page.getByRole('heading', { name: 'Päivän työtilanne' })).toBeVisible();
  await expect(page.getByText('Aktiivinen', { exact: true })).toHaveCount(0);

  const dialog = page.getByRole('dialog');
  const employeeWithShift = page.locator('.person-row').filter({ hasText: 'Mikko Esimerkki' });
  await employeeWithShift.getByRole('button', { name: 'Tiedot' }).click();
  await expect(dialog.getByRole('heading', { name: 'Mikko Esimerkki' })).toBeVisible();
  await expect(dialog).toContainText('Työntekijä #');
  await expect(dialog).toContainText('Työvuorot');
  await expect(dialog).toContainText('Kauppakeskus Demo');
  await expect(dialog).toContainText('Poissaolot');
  await expect(dialog.getByRole('button', { name: 'Sulje' })).toBeVisible();
  await dialog.getByRole('button', { name: 'Sulje' }).click();

  const employeeWithAbsence = page.locator('.person-row').filter({ hasText: 'Emilia Koe' });
  await employeeWithAbsence.getByRole('button', { name: 'Tiedot' }).click();
  await expect(dialog.getByRole('heading', { name: 'Emilia Koe' })).toBeVisible();
  await expect(dialog).toContainText('Sairaus');
});

test('employee management hides employee status and has no passivation control', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Työntekijät', exact: true }).click();

  const table = page.getByRole('table');
  await expect(table.getByRole('columnheader', { name: 'Nimi' })).toBeVisible();
  await expect(table.getByRole('columnheader', { name: 'Toiminnot' })).toBeVisible();
  await expect(table.getByRole('columnheader', { name: 'Tila' })).toHaveCount(0);
  await expect(table.getByText('Aktiivinen', { exact: true })).toHaveCount(0);
  await expect(page.getByRole('button', { name: /Passivoi|Aktivoi/ })).toHaveCount(0);

  await page.getByRole('button', { name: 'Siivouskohteet', exact: true }).click();
  await expect(page.getByRole('table').getByRole('columnheader', { name: 'Tila' })).toHaveCount(0);
  await expect(page.getByRole('table').getByText('Aktiivinen', { exact: true })).toHaveCount(0);
  await expect(page.getByRole('button', { name: /Passivoi|Aktivoi/ })).toHaveCount(0);
});

test('employee and site edit buttons open forms and save changes', async ({ page }) => {
  await page.goto('/');
  await page.getByRole('button', { name: 'Työntekijät', exact: true }).click();
  const employeeRow = page.getByRole('row').filter({ hasText: 'Aino Malli' });
  await employeeRow.getByRole('button', { name: 'Muokkaa' }).click();

  const employeeDialog = page.getByRole('dialog');
  await expect(employeeDialog.getByRole('heading', { name: 'Muokkaa työntekijää' })).toBeVisible();
  await employeeDialog.getByLabel('Nimi').fill('Aino Päivitetty');
  await employeeDialog.getByRole('button', { name: 'Tallenna muutokset' }).click();
  await expect(page.getByRole('alert')).toContainText('Työntekijän tiedot päivitetty');
  await expect(page.getByRole('row').filter({ hasText: 'Aino Päivitetty' })).toBeVisible();

  await page.getByRole('button', { name: 'Siivouskohteet', exact: true }).click();
  const siteRow = page.getByRole('row').filter({ hasText: 'Toimisto Aurora' });
  await siteRow.getByRole('button', { name: 'Muokkaa' }).click();
  const siteDialog = page.getByRole('dialog');
  await expect(siteDialog.getByRole('heading', { name: 'Muokkaa siivouskohdetta' })).toBeVisible();
  await siteDialog.getByLabel('Kohteen nimi').fill('Aurora Uusi');
  await siteDialog.getByLabel('Osoite').fill('Uusikatu 12, Helsinki');
  await siteDialog.getByRole('button', { name: 'Tallenna muutokset' }).click();
  await expect(page.getByRole('alert')).toContainText('Siivouskohteen tiedot päivitetty');
  await expect(page.getByRole('row').filter({ hasText: 'Aurora Uusi' })).toContainText('Uusikatu 12, Helsinki');
});
