import { test, expect } from '@playwright/test';
import { PAGES, horizontalOverflow } from './helpers';

// Verhalten des Hosters (Cloudflare Pages), nachgebaut in serve.mjs aus _redirects, _headers und dist/.
// Hängt nicht vom Gerät ab: das Desktop-Profil (einziges ohne isMobile) reicht, außer für die 404-Seite auf dem Handy.
test.describe('Hosting', () => {
  test.skip(({ isMobile }) => isMobile, 'Server-Verhalten ist geräteunabhängig');

  test('Weiterleitungen wie auf Cloudflare Pages', async ({ request }) => {
    const expected: Array<[string, number, string]> = [
      ['/danke.html', 301, '/'],
      ['/ru', 301, '/ru/'],
      ['/impressum.html', 308, '/impressum'],
      ['/datenschutz.html', 308, '/datenschutz'],
      ['/index.html', 308, '/'],
      ['/ru/index.html', 308, '/ru/'],
    ];
    for (const [from, status, to] of expected) {
      const res = await request.get(from, { maxRedirects: 0 });
      expect(res.status(), from).toBe(status);
      expect(res.headers().location, from).toBe(to);
    }
  });

  test('Werkzeuge, Tests und Projektnotizen gehen nicht online', async ({ request }) => {
    for (const path of ['/CLAUDE.md', '/README.md', '/vercel.json', '/tools/build-site.py', '/tools/studio-prompts.md',
      '/tests/serve.mjs', '/.gitignore', '/_headers', '/_redirects']) {
      const res = await request.get(path, { maxRedirects: 0 });
      expect(res.status(), path).toBe(404);
    }
  });

  test('Schriften und Bilder werden lange gecacht, Seiten nie', async ({ request }) => {
    const cache = async (path: string) => (await request.get(path)).headers()['cache-control'];
    expect(await cache('/assets/fonts/manrope.woff2')).toBe('public, max-age=31536000, immutable');
    expect(await cache('/assets/web/nails-01-640.webp')).toContain('max-age=2592000');
    expect(await cache('/assets/ai/silk-1080.webp')).toContain('max-age=2592000');
    expect(await cache('/')).toBe('public, max-age=0, must-revalidate');
    expect(await cache('/ru/')).toBe('public, max-age=0, must-revalidate');
  });

  test('jeder interne Link führt zu einer Seite, die es gibt', async ({ page, request }) => {
    const links = new Set<string>();
    for (const { path } of PAGES) {
      await page.goto(path);
      const hrefs = await page.$$eval('a[href]', as => as.map(a => (a as HTMLAnchorElement).href));
      hrefs.filter(h => h.startsWith(new URL(page.url()).origin)).forEach(h => links.add(h.split('#')[0]));
    }
    expect(links.size).toBeGreaterThan(3);
    for (const link of links) {
      const res = await request.get(link);
      expect(res.status(), link).toBe(200);
    }
  });
});

test.describe('404-Seite', () => {
  test('unbekannte Adresse: Status 404, eigene Seite, Wege zurück auf DE und RU', async ({ page }) => {
    const res = await page.goto('/gibt-es-nicht/seite');
    expect(res?.status()).toBe(404);
    expect(res?.headers()['cache-control']).toBe('no-store');
    await expect(page.locator('h1')).toHaveText('Diese Seite gibt es nicht.');
    await expect(page.locator('meta[name="robots"]')).toHaveAttribute('content', 'noindex');
    await expect(page.locator('main a[href="/"]').last()).toBeVisible();
    await expect(page.locator('a[href="/ru/"]')).toBeVisible();
    await expect(page.locator('.logo img')).toHaveJSProperty('complete', true);
    expect(await page.locator('.logo img').evaluate(i => (i as HTMLImageElement).naturalWidth)).toBeGreaterThan(0);

    const overflow = await horizontalOverflow(page);
    expect(overflow.scrollWidth, overflow.culprits.join(', ')).toBeLessThanOrEqual(overflow.width);
  });

  test('Tippziele ≥ 44 px und Schrift ≥ 12 px', async ({ page, isMobile }) => {
    test.skip(!isMobile, 'Tippziele zählen auf Touch-Geräten');
    await page.goto('/irgendwas');
    const tooSmall = await page.$$eval('a', as => as
      .map(a => ({ text: a.textContent?.trim() || a.getAttribute('aria-label'), box: a.getBoundingClientRect() }))
      .filter(({ box }) => box.width < 44 || box.height < 44)
      .map(({ text, box }) => `${text} ${Math.round(box.width)}×${Math.round(box.height)}`));
    expect(tooSmall).toEqual([]);
    const tinyText = await page.$$eval('body *', els => els
      .filter(el => [...el.childNodes].some(n => n.nodeType === 3 && n.textContent?.trim()))
      .filter(el => parseFloat(getComputedStyle(el).fontSize) < 12)
      .map(el => el.textContent?.trim()));
    expect(tinyText).toEqual([]);
  });
});
