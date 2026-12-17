import { test, expect } from '@playwright/test';

const LANG_KEY = 'og-lang';

test.describe('Handy-Menü', () => {
  test.skip(({ isMobile }) => !isMobile, 'Menüknopf gibt es nur auf schmalen Bildschirmen');

  test('öffnet, schließt per Escape und nach Linkwahl', async ({ page }) => {
    await page.goto('/');
    const btn = page.locator('#menuBtn');
    const menu = page.locator('#mobileMenu');
    await expect(btn).toHaveAttribute('aria-expanded', 'false');

    await btn.click();
    await expect(btn).toHaveAttribute('aria-expanded', 'true');
    await expect(btn).toHaveAttribute('aria-label', 'Menü schließen');
    await expect(menu).toBeVisible();
    await page.keyboard.press('Escape');
    await expect(btn).toHaveAttribute('aria-expanded', 'false');

    await btn.click();
    const link = menu.locator('a[href="#galerie"]');
    await link.click();
    await expect(btn).toHaveAttribute('aria-expanded', 'false');
    await expect(page).toHaveURL(/#galerie$/);
    await expect.poll(() => page.locator('#galerie').evaluate(el => Math.abs(el.getBoundingClientRect().top) < innerHeight)).toBe(true);
  });

  test('russisches Menü ist übersetzt', async ({ page }) => {
    await page.goto('/ru/');
    await page.locator('#menuBtn').click();
    await expect(page.locator('#menuBtn')).toHaveAttribute('aria-label', 'Закрыть меню');
    await expect(page.locator('#mobileMenu')).not.toContainText(/Preise|Galerie|Kontakt/);
  });
});

test.describe('Sprachwahl', () => {
  test('Wechsel nimmt die aktuelle Sektion mit und merkt sich die Wahl', async ({ page }) => {
    await page.goto('/');
    await page.locator('#preise').scrollIntoViewIfNeeded();
    await page.evaluate(() => scrollBy(0, 60));
    // Beim Runterscrollen verschwindet der Header; wie im echten Leben kurz hochwischen, dann tippen.
    await page.evaluate(() => scrollBy(0, -40));
    const ru = page.locator('.lang a[hreflang="ru"]');
    await expect(ru).toBeInViewport();
    await ru.click();
    await expect(page).toHaveURL(/\/ru\/#preise$/);
    await expect(page.locator('html')).toHaveAttribute('lang', 'ru');
    expect(await page.evaluate(k => localStorage.getItem(k), LANG_KEY)).toBe('ru');

    await page.evaluate(() => scrollBy(0, -40));
    const de = page.locator('.lang a[hreflang="de"]');
    await expect(de).toBeInViewport();
    await de.click();
    await expect(page.locator('html')).toHaveAttribute('lang', 'de');
    expect(await page.evaluate(k => localStorage.getItem(k), LANG_KEY)).toBe('de');
  });

  test('beide Seiten haben dieselben Sektionen', async ({ page }) => {
    const ids = async (path: string) => {
      await page.goto(path);
      return page.locator('main > section[id]').evaluateAll(s => s.map(x => x.id));
    };
    expect(await ids('/ru/')).toEqual(await ids('/'));
  });

  test('/ru ohne Schrägstrich leitet weiter', async ({ page }) => {
    await page.goto('/ru');
    await expect(page).toHaveURL(/\/ru\/$/);
    await expect(page.locator('html')).toHaveAttribute('lang', 'ru');
  });
});

test.describe('Hinweis für russischsprachige Browser', () => {
  test.use({ locale: 'ru-RU' });

  test('erscheint ohne gemerkte Wahl und verschwindet dauerhaft', async ({ page }) => {
    await page.goto('/');
    const hint = page.locator('#langHint');
    await expect(hint).toBeVisible();
    await page.locator('#langHintClose').click();
    await expect(hint).toBeHidden();
    await page.reload();
    await expect(hint).toBeHidden();
  });

  test('erscheint nicht, wenn schon eine Sprache gewählt wurde', async ({ page }) => {
    await page.addInitScript(k => localStorage.setItem(k, 'de'), LANG_KEY);
    await page.goto('/');
    await expect(page.locator('#langHint')).toBeHidden();
  });
});

test.describe('Hinweis bei deutschem Browser', () => {
  test.use({ locale: 'de-DE' });

  test('bleibt verborgen', async ({ page }) => {
    await page.goto('/');
    await expect(page.locator('#langHint')).toBeHidden();
  });
});
