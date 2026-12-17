import { test, expect } from '@playwright/test';
import { scrollThrough } from './helpers';

const AFTER_LOAD_MS = 1500;
const REVEAL_SETTLE_MS = 5000;

test.describe('reduzierte Bewegung (Systemeinstellung)', () => {
  test.use({ reducedMotion: 'reduce' });

  test('kein Video, kein Pinning, alle Inhalte sofort sichtbar', async ({ page }) => {
    const videoRequests: string[] = [];
    page.on('request', r => { if (r.url().endsWith('.mp4')) videoRequests.push(r.url()); });
    await page.goto('/', { waitUntil: 'load' });
    await page.waitForTimeout(AFTER_LOAD_MS);

    expect(videoRequests).toEqual([]);
    await expect(page.locator('#heroVideo')).not.toHaveAttribute('src', /./);
    await expect(page.locator('#galerie')).not.toHaveClass(/pinned/);

    const words = page.locator('#statement .w');
    expect(await words.count()).toBeGreaterThan(5);
    expect(await page.locator('#statement .w:not(.lit)').count()).toBe(0);

    const invisible = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('.rv, .hero .lede, .hero .cta-row, .hero .eyebrow')]
      .filter(el => getComputedStyle(el).opacity !== '1')
      .map(el => el.className));
    expect(invisible).toEqual([]);
  });
});

test.describe('normale Bewegung', () => {
  test('Einblend-Animationen enden sichtbar', async ({ page }) => {
    await page.goto('/');
    await scrollThrough(page, 0.5);
    // Einblendungen dauern bis 1,3 s (inkl. Verzögerung); auf langsamen Geräten etwas länger.
    await expect.poll(() => page.locator('.rv').evaluateAll(els => els
      .filter(e => e.getClientRects().length && getComputedStyle(e).opacity !== '1')
      .map(e => e.className)), { timeout: REVEAL_SETTLE_MS }).toEqual([]);
  });
});
