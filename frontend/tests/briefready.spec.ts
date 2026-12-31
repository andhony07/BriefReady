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
    await expect(page.getByText('FastAPI v3 Online')).toBeVisible();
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

  test('7. Phase 6: Clarification persistence, brief refinement & version lineage', async ({ page }) => {
    await page.goto('/analyze');
    await page.locator('#request-input').fill('Build a modern website quickly for my business.');

    const v1RespPromise = page.waitForResponse(
      (r) => r.url().includes('/api/analyze') && r.request().method() === 'POST'
    );
    await page.getByTestId('submit-analyze').click();
    const v1Json = await (await v1RespPromise).json();
    const v1Id: string = v1Json.history_id;
    expect(v1Id).toBeTruthy();

    await expect(page).toHaveURL(/\/results/);
    await expect(page.getByText('v1', { exact: true }).first()).toBeVisible();

    // Go to Client Questions, wait for load, answer first question, save
    await page.getByRole('link', { name: 'Client Questions' }).click();
    await expect(page).toHaveURL(/\/questions/);
    const firstAnswer = page.locator('[data-testid^="answer-input-"]').first();
    await firstAnswer.waitFor({ state: 'visible' });
    await expect(page.getByTestId('save-clarifications')).toBeEnabled();
    await firstAnswer.fill('Deliver it by May 20 with 5 pages and a contact form.');
    await page.getByTestId('save-clarifications').click();
    await expect(page.getByText('1 answered', { exact: true })).toBeVisible();

    // Refine brief -> capture exact v2 history_id
    const v2RespPromise = page.waitForResponse(
      (r) => r.url().includes(`/api/analyses/${v1Id}/refine`) && r.request().method() === 'POST'
    );
    await page.getByTestId('refine-brief-btn').click();
    const v2Json = await (await v2RespPromise).json();
    const v2Id: string = v2Json.history_id;
    expect(v2Id).toBeTruthy();

    await expect(page).toHaveURL(/\/results/);
    await expect(page.getByText('Refined Version')).toBeVisible();
    await expect(page.getByText('v2', { exact: true }).first()).toBeVisible();

    // History shows both Original (v1) and Refined (v2) with exact delete controls
    await page.getByRole('link', { name: 'Analysis History' }).click();
    await expect(page).toHaveURL(/\/history/);
    await expect(page.getByTestId(`delete-history-${v1Id}`)).toBeVisible();
    await expect(page.getByTestId(`delete-history-${v2Id}`)).toBeVisible();
    await expect(page.getByText('Original', { exact: true }).first()).toBeVisible();
    await expect(page.getByText('Refined', { exact: true }).first()).toBeVisible();

    // Delete ONLY the exact two records created by this test (never unrelated user data)
    await page.getByTestId(`delete-history-${v2Id}`).click();
    await expect(page.getByTestId(`delete-history-${v2Id}`)).toHaveCount(0);
    await page.getByTestId(`delete-history-${v1Id}`).click();
    await expect(page.getByTestId(`delete-history-${v1Id}`)).toHaveCount(0);
  });

  test('8. Phase 6: Clarification load failure disables inputs & Dashboard error never shows empty state', async ({
    page,
  }) => {
    // Part A: Dashboard history API error hides empty-history message, shows '—' KPIs, and Retry refetches
    let failHistory = true;
    await page.route('**/api/history*', async (route) => {
      if (failHistory) {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Simulated history failure' }),
        });
      } else {
        await route.continue();
      }
    });

    await page.goto('/dashboard');
    await expect(page.getByTestId('recent-analyses-error')).toBeVisible();
    await expect(page.getByText('Your history is empty')).toHaveCount(0);
    await expect(page.getByTestId('kpi-saved-analyses')).toContainText('—');

    failHistory = false;
    const retryReq = page.waitForRequest((req) => req.url().includes('/api/history'));
    await page.getByTestId('recent-analyses-retry').click();
    await retryReq;
    await expect(page.getByTestId('recent-analyses-error')).toHaveCount(0);
    await page.unroute('**/api/history*');

    // Part B: Clarification load failure disables all inputs, Save Answers, and Refine Brief; Retry recovers
    await page.goto('/analyze');
    await page.locator('#request-input').fill('Build a modern website quickly for my business.');
    const analyzeResp = page.waitForResponse(
      (r) => r.url().includes('/api/analyze') && r.request().method() === 'POST'
    );
    await page.getByTestId('submit-analyze').click();
    const createdId: string = (await (await analyzeResp).json()).history_id;
    await expect(page).toHaveURL(/\/results/);

    let failClar = true;
    await page.route(`**/api/analyses/${createdId}/clarifications`, async (route) => {
      if (failClar) {
        await route.fulfill({
          status: 500,
          contentType: 'application/json',
          body: JSON.stringify({ detail: 'Simulated clarification load failure' }),
        });
      } else {
        await route.continue();
      }
    });

    await page.getByRole('link', { name: 'Client Questions' }).click();
    await expect(page.getByTestId('clarifications-error')).toBeVisible();
    const firstInput = page.locator('[data-testid^="answer-input-"]').first();
    await expect(firstInput).toBeDisabled();
    await expect(page.getByTestId('save-clarifications')).toBeDisabled();
    await expect(page.getByTestId('refine-brief-btn')).toBeDisabled();

    // Retry loads real clarifications and re-enables editing & saving
    failClar = false;
    await page.getByTestId('clarifications-error').getByRole('button', { name: 'Retry' }).click();
    await expect(page.getByTestId('clarifications-error')).toHaveCount(0);
    await expect(firstInput).toBeEnabled();
    await expect(page.getByTestId('save-clarifications')).toBeEnabled();
    await page.unroute(`**/api/analyses/${createdId}/clarifications`);

    // Clean up exact record created by this test
    await page.getByRole('link', { name: 'Analysis History' }).click();
    await expect(page.getByTestId(`delete-history-${createdId}`)).toBeVisible();
    await page.getByTestId(`delete-history-${createdId}`).click();
    await expect(page.getByTestId(`delete-history-${createdId}`)).toHaveCount(0);
  });

  test('9. Phase 2: Public Demo Mode indicators & non-localhost network failure message', async ({ page }) => {
    let historyCalledInDemo = false;
    await page.route('**/api/health', async (route) => {
      await route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          status: 'ok',
          service: 'BriefReady 3.0 API',
          version: '3.0.0',
          database: 'disabled_demo_mode',
          demo_mode: true,
          persistence_enabled: false,
        }),
      });
    });
    await page.route('**/api/history*', async (route) => {
      historyCalledInDemo = true;
      await route.abort();
    });

    await page.goto('/dashboard');
    await expect(page.getByTestId('recent-analyses-demo')).toBeVisible();
    await page.getByRole('link', { name: 'Analysis History' }).click();
    await expect(page.getByTestId('demo-mode-history-banner')).toBeVisible();
    await page.getByRole('link', { name: 'Settings' }).click();
    await expect(page.getByText(/Public Demo Mode — No Shared Storage/i)).toBeVisible();
    await expect(page.getByRole('button', { name: /Clear All History/i })).toHaveCount(0);
    expect(historyCalledInDemo).toBe(false);

    // Network failure must show production-safe copy (never "port 8000")
    await page.route('**/api/analyze', async (route) => {
      await route.abort('failed');
    });
    await page.goto('/analyze');
    await page.locator('#request-input').fill('Build a modern website quickly for my business.');
    await page.getByTestId('submit-analyze').click();
    await expect(page.getByText(/waking up or temporarily unavailable/i).first()).toBeVisible();
    await expect(page.getByText(/port 8000/i)).toHaveCount(0);

    await page.unroute('**/api/analyze');
    await page.unroute('**/api/history*');
    await page.unroute('**/api/health');
  });
});
