import { test } from '@playwright/test';
import { scrollThrough } from './helpers';

// Ganze Seite je Gerät als Bild zum Durchsehen: SCREENSHOTS=1 npx playwright test screens
test.skip(!process.env.SCREENSHOTS, 'nur auf Wunsch (SCREENSHOTS=1)');

for (const [lang, path] of [['de', '/'], ['ru', '/ru/']] as const) {
  test(`ganze Seite ${lang}`, async ({ page }, info) => {
    await page.goto(path, { waitUntil: 'load' });
    await scrollThrough(page, 0.5);
    await page.evaluate(() => scrollTo(0, 0));
    await page.waitForTimeout(800);
    await page.screenshot({ path: `screenshots/${info.project.name}-${lang}.png`, fullPage: true, scale: 'css' });
  });
}
