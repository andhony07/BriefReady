import { test, expect } from '@playwright/test';
import path from 'path';
import fs from 'fs';

const SCREENSHOT_DIR = path.resolve(process.cwd(), 'test-screenshots');

test.beforeAll(() => {
  if (!fs.existsSync(SCREENSHOT_DIR)) {
    fs.mkdirSync(SCREENSHOT_DIR, { recursive: true });
  }
});

test.describe('BriefReady 2.0 Full E2E Suite', () => {
  test('1. Landing page renders and captures screenshot', async ({ page }) => {
    await page.goto('/');
    await expect(page.getByRole('heading', { name: /From Unclear Briefs to Clear/i })).toBeVisible();
    await expect(page.getByRole('button', { name: /Analyse Your Brief/i }).first()).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '01-landing-page.png'), fullPage: false });
  });

  test('2. Navigation and Dashboard health check', async ({ page }) => {
    const healthRes = await page.request.get('http://127.0.0.1:8000/api/health');
    expect(healthRes.ok()).toBeTruthy();
    const healthJson = await healthRes.json();
    expect(healthJson.status).toBe('ok');

    await page.goto('/dashboard');
    await expect(page.getByText('BriefReady Command Center')).toBeVisible();
    await expect(page.getByText('FastAPI v2 Online')).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '02-dashboard.png'), fullPage: false });
  });

  test('3. Empty input validation & example selection', async ({ page }) => {
    await page.goto('/analyze');
    await page.getByTestId('submit-analyze').click();
    await expect(page.getByTestId('analysis-error')).toBeVisible();

    await page.getByRole('button', { name: /Vague Business Website/i }).click();
    await expect(page.locator('#request-input')).toHaveValue(/modern website quickly/i);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '03-analysis-workspace.png'), fullPage: false });
  });

  test('4. Real analysis submission, results, explorer, brief edit, exports, deliverables, questions & roadmap', async ({
    page,
  }) => {
    await page.goto('/analyze');
    await expect(page.getByTestId('mode-rule_based')).toBeVisible();
    await expect(page.getByTestId('mode-hybrid')).toBeVisible();
    await expect(page.getByTestId('mode-ai')).toBeVisible();
    await page.locator('#request-input').fill('Build an e-commerce website, but do not include online payment.');
    await page.getByTestId('submit-analyze').click();

    await expect(page).toHaveURL(/\/results/);
    await expect(page.getByTestId('engine-metadata-strip')).toBeVisible();
    await expect(page.getByText('E-commerce website requested')).toBeVisible();
    await expect(page.getByText('Exclusion: Payment integration')).toBeVisible();
    await expect(page.getByText('Offline payment / order completion method needed')).toBeVisible();
    await expect(page.getByText('Detected Issues & Clarifications')).toBeVisible();
    await expect(page.getByText('Contradiction', { exact: true })).toHaveCount(0);
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '04-analysis-results.png'), fullPage: false });

    // Requirements Explorer
    await page.getByRole('link', { name: 'Requirements Explorer' }).click();
    await expect(page).toHaveURL(/\/requirements/);
    await expect(page.getByText('Audit Every Extracted Item')).toBeVisible();
    await page.getByRole('button', { name: 'Excluded' }).click();
    await expect(page.getByText('Exclusion: Payment integration')).toBeVisible();

    // Project Brief Editor + Markdown Preview + Exports
    await page.getByRole('link', { name: 'Project Brief Editor' }).click();
    await expect(page).toHaveURL(/\/brief/);
    const titleInput = page.getByTestId('brief-title-input');
    await titleInput.fill('Playwright Verified Brief');
    await page.getByRole('button', { name: 'Save Changes' }).click();
    await page.getByRole('button', { name: 'Markdown Preview' }).click();
    await expect(page.getByRole('heading', { name: 'Playwright Verified Brief' })).toBeVisible();

    const mdDownload = page.waitForEvent('download');
    await page.getByTestId('export-md').click();
    expect((await mdDownload).suggestedFilename()).toMatch(/\.md$/);

    const pdfDownload = page.waitForEvent('download');
    await page.getByTestId('export-pdf').click();
    expect((await pdfDownload).suggestedFilename()).toMatch(/\.pdf$/);

    const docxDownload = page.waitForEvent('download');
    await page.getByTestId('export-docx').click();
    expect((await docxDownload).suggestedFilename()).toMatch(/\.docx$/);

    // Deliverables Checklist
    await page.getByRole('link', { name: 'Deliverables Checklist' }).click();
    await expect(page).toHaveURL(/\/deliverables/);
    await page.getByPlaceholder(/Deliverable title/i).fill('Shipping calculator integration');
    await page.getByRole('button', { name: 'Add Item' }).click();
    await expect(page.getByText('Shipping calculator integration')).toBeVisible();

    // Client Questions + filter + copy
    await page.getByRole('link', { name: 'Client Questions' }).click();
    await expect(page).toHaveURL(/\/questions/);
    await page.getByRole('button', { name: 'high', exact: true }).click();
    await expect(page.getByTestId('copy-all-questions')).toBeVisible();

    // Project Roadmap + screenshot
    await page.getByRole('link', { name: 'Project Roadmap' }).click();
    await expect(page).toHaveURL(/\/roadmap/);
    await expect(page.getByText('Phased Execution Blueprint')).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '05-project-roadmap.png'), fullPage: false });

    // History persistence & deletion
    await page.getByRole('link', { name: 'Analysis History' }).click();
    await expect(page).toHaveURL(/\/history/);
    await expect(page.getByText('Playwright Verified Brief').first()).toBeVisible();
    const deleteButtons = page.locator('[data-testid^="delete-history-"]');
    const beforeCount = await deleteButtons.count();
    await deleteButtons.first().click();
    await expect(deleteButtons).toHaveCount(beforeCount - 1);
  });

  test('5. Document upload validation (TXT success & invalid rejection)', async ({ page }) => {
    await page.goto('/analyze');

    // Invalid extension rejected
    await page.getByTestId('file-upload-input').setInputFiles({
      name: 'bad.exe',
      mimeType: 'application/octet-stream',
      buffer: Buffer.from('not allowed'),
    });
    await expect(page.getByTestId('analysis-error')).toContainText(/Unsupported file type/i);

    // Valid TXT extracted
    await page.getByTestId('file-upload-input').setInputFiles({
      name: 'client-request.txt',
      mimeType: 'text/plain',
      buffer: Buffer.from('Create a three-page portfolio website with a contact form by March 15.'),
    });
    await expect(page.locator('#request-input')).toHaveValue(/three-page portfolio website/i);
    await expect(page.getByText(/Extracted from: client-request\.txt/i)).toBeVisible();
  });

  test('6. Theme switching & Mobile responsiveness', async ({ page }) => {
    await page.goto('/dashboard');
    await expect(page.locator('html')).not.toHaveClass(/dark/);
    const lightBodyBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    const lightCardBg = await page.evaluate(
      () => getComputedStyle(document.querySelector('.br-card')!).backgroundColor
    );
    expect(lightBodyBg).toBe('rgb(247, 248, 252)');
    expect(lightCardBg).toBe('rgb(255, 255, 255)');

    // Toggle light -> dark and verify actual computed colors change
    await page.getByTestId('theme-toggle-sidebar').click();
    await expect(page.locator('html')).toHaveClass(/dark/);
    await page.waitForTimeout(250);
    const darkBodyBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    const darkCardBg = await page.evaluate(
      () => getComputedStyle(document.querySelector('.br-card')!).backgroundColor
    );
    expect(darkBodyBg).toBe('rgb(11, 14, 29)');
    expect(darkCardBg).toBe('rgb(17, 22, 44)');
    await page.screenshot({
      path: path.join(SCREENSHOT_DIR, '07-dark-dashboard.png'),
      fullPage: false,
    });

    // Persistence across page reload
    await page.reload({ waitUntil: 'networkidle' });
    await expect(page.locator('html')).toHaveClass(/dark/);
    const reloadedBodyBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(reloadedBodyBg).toBe('rgb(11, 14, 29)');

    // Consistency across route navigation
    await page.getByRole('link', { name: 'New Analysis' }).click();
    await expect(page).toHaveURL(/\/analyze/);
    await expect(page.locator('html')).toHaveClass(/dark/);

    // Toggle dark -> light
    await page.getByTestId('theme-toggle-sidebar').click();
    await expect(page.locator('html')).not.toHaveClass(/dark/);
    await page.waitForTimeout(250);
    const backToLightBg = await page.evaluate(() => getComputedStyle(document.body).backgroundColor);
    expect(backToLightBg).toBe('rgb(247, 248, 252)');

    // Mobile viewport screenshot
    await page.setViewportSize({ width: 390, height: 844 });
    await page.goto('/dashboard');
    await expect(page.getByTestId('mobile-menu-button')).toBeVisible();
    await page.screenshot({ path: path.join(SCREENSHOT_DIR, '06-mobile-dashboard.png'), fullPage: false });
  });
});
