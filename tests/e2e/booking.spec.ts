import { test, expect, type Page } from '@playwright/test';
import { waText } from './helpers';

// Spiegelt STRINGS in js/site.js: ändert sich dort ein Text, muss er hier bewusst nachgezogen werden.
const LANGS = [
  {
    path: '/',
    waDefault: 'Hallo Olga, ich möchte gerne einen Termin bei OG Nails anfragen.',
    waPick: (txt: string) => `Hallo Olga, ich möchte gerne einen Termin anfragen: ${txt}. Wann hättest du Zeit?`,
    pickNone: 'Leistung nach Beratung',
    pickExt: ' + Nagelverlängerung (+10 €)',
  },
  {
    path: '/ru/',
    waDefault: 'Здравствуйте, Ольга! Хочу записаться к вам.',
    waPick: (txt: string) => `Здравствуйте, Ольга! Хочу записаться: ${txt}. Когда у вас есть свободное окошко?`,
    pickNone: 'услуга после консультации',
    pickExt: ' + наращивание (+10 €)',
  },
] as const;

async function isFullyInViewport(page: Page, selector: string): Promise<boolean> {
  return page.locator(selector).evaluate(el => {
    const r = el.getBoundingClientRect();
    return r.top >= 0 && r.left >= 0 && r.bottom <= innerHeight + 1 && r.right <= document.documentElement.clientWidth + 1;
  });
}

for (const L of LANGS) {
  test.describe(`${L.path} Termin per WhatsApp`, () => {
    test('alle WhatsApp-Links tragen die Startnachricht und öffnen in neuem Tab', async ({ page }) => {
      await page.goto(L.path);
      const links = page.locator('.js-wa');
      expect(await links.count()).toBeGreaterThan(5);
      for (const link of await links.all()) {
        expect(waText(await link.getAttribute('href'))).toBe(L.waDefault);
        await expect(link).toHaveAttribute('target', '_blank');
        await expect(link).toHaveAttribute('rel', /noopener/);
      }
    });

    test('Preis antippen füllt die Leiste mit passender Nachricht', async ({ page }) => {
      await page.goto(L.path);
      const pick = page.locator('#pick');
      await expect(pick).toBeHidden();

      const first = page.locator('#menu .pr:not([data-x])').first();
      const offer = (await first.getAttribute('data-o'))!;
      await first.scrollIntoViewIfNeeded();
      await first.click();
      await expect(first).toHaveAttribute('aria-pressed', 'true');
      await expect(pick).toBeVisible();
      await expect(page.locator('#pickTxt')).toHaveText(offer);
      expect(waText(await page.locator('#pickWa').getAttribute('href'))).toBe(L.waPick(offer));
      // die Leiste fährt animiert herein
      await expect.poll(() => isFullyInViewport(page, '#pickWa'), { message: 'WhatsApp-Knopf der Leiste ragt aus dem Bildschirm' }).toBe(true);
      await expect.poll(() => isFullyInViewport(page, '#pickClear')).toBe(true);

      const ext = page.locator('#menu .pr[data-x]').first();
      await ext.scrollIntoViewIfNeeded();
      await ext.click();
      await expect(page.locator('#pickTxt')).toHaveText(offer + L.pickExt);
      expect(waText(await page.locator('#pickWa').getAttribute('href'))).toBe(L.waPick(offer + L.pickExt));

      await first.scrollIntoViewIfNeeded();
      await first.click();
      await expect(first).toHaveAttribute('aria-pressed', 'false');
      await expect(page.locator('#pickTxt')).toHaveText(L.pickNone + L.pickExt);

      await page.locator('#pickClear').click();
      await expect(pick).toBeHidden();
      await expect(page.locator('#menu .pr[aria-pressed="true"]')).toHaveCount(0);
    });

    test('ein zweiter Preis ersetzt den ersten', async ({ page }) => {
      await page.goto(L.path);
      const offers = page.locator('#menu .pr:not([data-x])');
      const a = offers.nth(0);
      const b = offers.nth(2);
      await a.scrollIntoViewIfNeeded();
      await a.click();
      await b.scrollIntoViewIfNeeded();
      await b.click();
      await expect(page.locator('#pickTxt')).toHaveText((await b.getAttribute('data-o'))!);
      await expect(page.locator('#menu .pr[aria-pressed="true"]')).toHaveCount(1);
    });
  });
}
