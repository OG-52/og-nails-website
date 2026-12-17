import { test, expect, type Page } from '@playwright/test';
import { swipe } from './helpers';

const TOTAL_SHOTS = 53;
const LIGHTBOX_WIDTH = 1080;

const visibleShotCount = (page: Page) => page.locator('#track .shot:not([hidden])').count();

test.describe('Lookbook', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.locator('#galerie').scrollIntoViewIfNeeded();
  });

  test('Filter zeigen genau so viele Fotos, wie ihr Zähler verspricht', async ({ page }) => {
    await expect(page.locator('.chip[data-f="top"]')).toHaveAttribute('aria-pressed', 'true');
    for (const chip of await page.locator('#galerie .chip').all()) {
      await chip.click();
      await expect(chip).toHaveAttribute('aria-pressed', 'true');
      const promised = Number(await chip.locator('.n').textContent());
      expect(promised).toBeGreaterThan(0);
      expect(await visibleShotCount(page)).toBe(promised);
    }
    await page.locator('.chip[data-f="all"]').click();
    expect(await visibleShotCount(page)).toBe(TOTAL_SHOTS);
  });

  test('Lightbox lädt die große Fassung, blättert per Wischen und schließt nach unten', async ({ page }) => {
    const count = await visibleShotCount(page);
    await page.locator('#track .shot:not([hidden])').first().click();
    const lb = page.locator('#lb');
    await expect(lb).toBeVisible();
    await expect(page.locator('#lbCount')).toHaveText(`1 / ${count}`);
    await expect(page.locator('#lbImg')).toHaveAttribute('src', /-1080\.webp(\?v=\d+)?$/);
    await expect.poll(() => page.locator('#lbImg').evaluate((i: HTMLImageElement) => i.complete && i.naturalWidth)).toBe(LIGHTBOX_WIDTH);

    await swipe(page, '#lb', -120, 8);
    await expect(page.locator('#lbCount')).toHaveText(`2 / ${count}`);
    await swipe(page, '#lb', 120, -6);
    await expect(page.locator('#lbCount')).toHaveText(`1 / ${count}`);
    await swipe(page, '#lb', 120, 0);
    await expect(page.locator('#lbCount')).toHaveText(`${count} / ${count}`);

    await swipe(page, '#lb', 20, 30);
    await expect(lb, 'kurze Bewegung darf nichts auslösen').toBeVisible();
    await swipe(page, '#lb', 10, 160);
    await expect(lb).toBeHidden();
  });

  test('Lightbox per Knöpfen und Tastatur bedienbar', async ({ page }) => {
    await page.locator('#track .shot:not([hidden])').first().click();
    await page.locator('#lbNext').click();
    await expect(page.locator('#lbCount')).toHaveText(/^2 \//);
    await page.locator('#lbNext').click();
    await expect(page.locator('#lbCount')).toHaveText(/^3 \//);
    await page.keyboard.press('ArrowLeft');
    await expect(page.locator('#lbCount')).toHaveText(/^2 \//);
    await page.keyboard.press('Escape');
    await expect(page.locator('#lb')).toBeHidden();
  });

  test('alle 1080er-Fassungen sind wirklich 1080 Pixel breit', async ({ page, request }) => {
    const srcs = await page.locator('#track img').evaluateAll(imgs => imgs.map(i => i.getAttribute('src')!.replace('-640.webp', '-1080.webp')));
    for (const src of srcs) {
      const res = await request.get(src);
      expect(res.status(), src).toBe(200);
    }
    const widths = await page.evaluate(async list => Promise.all(list.map(src => new Promise<number>(resolve => {
      const img = new Image();
      img.onload = () => resolve(img.naturalWidth);
      img.onerror = () => resolve(0);
      img.src = src;
    }))), srcs);
    expect(widths.filter(w => w !== LIGHTBOX_WIDTH)).toEqual([]);
  });
});

test.describe('echte Wischgesten (Chromium-Touch)', () => {
  test.skip(({ browserName, isMobile }) => browserName !== 'chromium' || !isMobile, 'nur Chromium kann Touch-Scrollen synthetisieren');

  // Rückmeldung der Kundin: die Leisten ließen sich auch nach unten ziehen.
  for (const selector of ['#track', '.quotes']) {
    test(`${selector}: senkrechtes Wischen scrollt die Seite, nicht die Leiste`, async ({ page }) => {
      await page.goto('/');
      const el = page.locator(selector);
      await el.scrollIntoViewIfNeeded();
      const box = (await el.boundingBox())!;
      const cdp = await page.context().newCDPSession(page);
      const startY = await page.evaluate(() => scrollY);

      await cdp.send('Input.synthesizeScrollGesture', {
        x: Math.round(box.x + box.width / 2), y: Math.round(box.y + box.height / 2),
        yDistance: -220, gestureSourceType: 'touch', speed: 900,
      });
      const after = await el.evaluate(e => ({ top: e.scrollTop, left: e.scrollLeft }));
      expect(after.top).toBe(0);
      expect(await page.evaluate(() => scrollY)).toBeGreaterThan(startY + 50);

      const box2 = (await el.boundingBox())!;
      await cdp.send('Input.synthesizeScrollGesture', {
        x: Math.round(box2.x + box2.width * 0.7), y: Math.round(box2.y + Math.min(box2.height / 2, 120)),
        xDistance: -200, gestureSourceType: 'touch', speed: 900,
      });
      const sideways = await el.evaluate(e => ({ top: e.scrollTop, left: e.scrollLeft }));
      expect(sideways.left, 'seitliches Wischen muss die Leiste bewegen').toBeGreaterThan(40);
      expect(sideways.top).toBe(0);
    });
  }
});

test.describe('Desktop: gepinnte Galerie', () => {
  test.skip(({ isMobile }) => isMobile, 'Pinning gibt es erst ab 900px');

  test('senkrechtes Scrollen schiebt die Reihen seitlich', async ({ page }) => {
    await page.goto('/');
    const gal = page.locator('#galerie');
    await expect(gal).toHaveClass(/pinned/);
    const top = await gal.evaluate(g => g.getBoundingClientRect().top + scrollY);
    await page.evaluate(y => scrollTo(0, y + innerHeight * 0.8), top);
    await expect.poll(() => page.locator('#track').evaluate(t => getComputedStyle(t).transform)).not.toBe('none');
  });
});
