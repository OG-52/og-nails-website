import { test, expect } from '@playwright/test';
import { PAGES, watchProblems, scrollThrough, horizontalOverflow } from './helpers';

// Apple HIG / WCAG 2.5.5 (AAA). Die Seite wird fast nur mit dem Daumen bedient.
const MIN_TAP = 44;
const MIN_FONT_PX = 12;
const HEADER_SLIDE_MS = 700;
const BOXES = '.fact, .hours div, .menu-card tr, .btn, .chip, .quote, .info, .faq summary, .step, .usps li, .pickbar, .status, footer.site .top > *';
const TAP_TARGETS = '.btn, .chip, .pr, #menuBtn, .lang a, #fab, #pickClear, #pickWa, #mapLoad, .faq summary';

for (const { path, lang } of PAGES) {
  test.describe(path, () => {
    test('lädt fehlerfrei und scrollt nie seitlich', async ({ page }) => {
      const problems = watchProblems(page);
      await page.goto(path);
      await expect(page.locator('html')).toHaveAttribute('lang', lang);

      const before = await horizontalOverflow(page);
      expect(before.scrollWidth, before.culprits.join(', ')).toBeLessThanOrEqual(before.width);
      await scrollThrough(page);
      const after = await horizontalOverflow(page);
      expect(after.scrollWidth, after.culprits.join(', ')).toBeLessThanOrEqual(after.width);

      expect(problems.consoleErrors).toEqual([]);
      expect(problems.failedRequests).toEqual([]);
    });

    test('jedes referenzierte Bild existiert und geladene Bilder sind intakt', async ({ page, request }) => {
      await page.goto(path);
      await scrollThrough(page);
      const { sources, broken } = await page.evaluate(() => {
        const imgs = [...document.querySelectorAll('img')];
        const srcset = imgs.flatMap(i => (i.getAttribute('srcset') ?? '').split(',').map(s => s.trim().split(' ')[0]).filter(Boolean));
        const all = [...imgs.map(i => i.getAttribute('src') ?? ''), ...srcset].filter(Boolean).map(s => new URL(s, location.href).href);
        return {
          sources: [...new Set(all)],
          broken: imgs.filter(i => i.complete && i.currentSrc && i.naturalWidth === 0).map(i => i.currentSrc),
        };
      });
      expect(broken).toEqual([]);
      for (const src of sources) {
        const res = await request.head(src);
        expect(res.status(), src).toBe(200);
      }
    });

    test(`Schrift nirgends kleiner als ${MIN_FONT_PX}px`, async ({ page }) => {
      await page.goto(path);
      const tooSmall = await page.evaluate(min => [...document.querySelectorAll<HTMLElement>('body *')]
        .filter(el => [...el.childNodes].some(n => n.nodeType === Node.TEXT_NODE && n.textContent!.trim()))
        .filter(el => el.getClientRects().length && getComputedStyle(el).visibility !== 'hidden')
        // .brand = Logo-Schriftzug (Grafik, kein Lesetext)
        .filter(el => !el.closest('.sr-only, [hidden], [aria-hidden="true"], .brand'))
        .map(el => ({ el: `${el.tagName.toLowerCase()}.${[...el.classList].join('.')}`, size: parseFloat(getComputedStyle(el).fontSize), text: el.textContent!.trim().slice(0, 30) }))
        .filter(x => x.size < min), MIN_FONT_PX);
      expect(tooSmall).toEqual([]);
    });
  });
}

for (const path of ['/', '/ru/']) {
  test.describe(`${path} Bedienung`, () => {
    // Gemessen wird die tatsächliche Trefferfläche (elementFromPoint), damit per CSS vergrößerte Tippflächen zählen.
    test(`Tippziele mindestens ${MIN_TAP}×${MIN_TAP}px`, async ({ page, isMobile }) => {
      test.skip(!isMobile, 'Tippziele zählen auf Touch-Geräten');
      await page.goto(path);
      await scrollThrough(page);
      await page.evaluate(() => scrollTo(0, 0));
      await expect(page.locator('.lang a').first()).toBeInViewport();
      await page.waitForTimeout(HEADER_SLIDE_MS);
      const small = await page.evaluate(({ sel, min }) => {
        const reach = (el: Element, x: number, y: number, dx: number, dy: number) => {
          let d = 0;
          while (d < min) {
            const hit = document.elementFromPoint(x + dx * (d + 1), y + dy * (d + 1));
            if (!hit || !(hit === el || el.contains(hit))) break;
            d++;
          }
          return d;
        };
        return [...document.querySelectorAll<HTMLElement>(sel)]
          .filter(el => el.getClientRects().length && !el.closest('[hidden]'))
          .map(el => {
            if (!el.closest('header, .fab, .pickbar')) el.scrollIntoView({ block: 'center' });
            const r = el.getBoundingClientRect();
            const x = r.left + r.width / 2;
            const y = r.top + r.height / 2;
            const onScreen = x > 0 && y > 0 && x < innerWidth && y < innerHeight && document.elementFromPoint(x, y) !== null;
            const h = onScreen ? reach(el, x, y, 0, -1) + reach(el, x, y, 0, 1) + 1 : r.height;
            const w = onScreen ? reach(el, x, y, -1, 0) + reach(el, x, y, 1, 0) + 1 : r.width;
            return { el: `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}.${[...el.classList].join('.')}`, text: el.textContent!.trim().slice(0, 24), h: Math.round(Math.max(h, r.height)), w: Math.round(Math.max(w, r.width)) };
          })
          .filter(x => x.h < min || x.w < min);
      }, { sel: TAP_TARGETS, min: MIN_TAP });
      expect(small).toEqual([]);
    });

    test('Schaltflächen brechen nicht in zwei Zeilen um', async ({ page }) => {
      await page.goto(path);
      const wrapped = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('.btn, .chip')]
        .filter(el => el.getClientRects().length && !el.closest('[hidden]'))
        .filter(el => {
          // Nur Textzeilen zählen: Icons (SVG) sitzen oft höher oder tiefer als der Text.
          const walker = document.createTreeWalker(el, NodeFilter.SHOW_TEXT);
          const tops: number[] = [];
          for (let n = walker.nextNode(); n; n = walker.nextNode()) {
            if (!n.textContent!.trim()) continue;
            const range = document.createRange();
            range.selectNodeContents(n);
            tops.push(...[...range.getClientRects()].filter(r => r.width > 1).map(r => r.top));
          }
          const lineGap = parseFloat(getComputedStyle(el).fontSize) * 0.8;
          return tops.length > 1 && Math.max(...tops) - Math.min(...tops) > lineGap;
        })
        .map(el => el.textContent!.trim()));
      expect(wrapped).toEqual([]);
    });

    test('Preise und Uhrzeiten bleiben in einer Zeile', async ({ page }) => {
      await page.goto(path);
      const broken = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('#menu .pr, .hours div span')]
        .filter(el => el.getClientRects().length)
        .filter(el => el.getBoundingClientRect().height > parseFloat(getComputedStyle(el).lineHeight || '0') * 1.5 + 30
          || [...el.getClientRects()].length > 1
          || (() => { const r = document.createRange(); r.selectNodeContents(el); const t = [...r.getClientRects()].map(x => x.top); return t.length > 1 && Math.max(...t) - Math.min(...t) > 4; })())
        .map(el => el.textContent!.trim()));
      expect(broken).toEqual([]);
    });

    // Ragt Inhalt über seine Box hinaus, schneidet ein overflow:hidden weiter oben ihn ab, ohne dass die Seite seitlich scrollt.
    test('Inhalte ragen nicht aus ihren Kästen', async ({ page }) => {
      await page.goto(path);
      const over = await page.evaluate(sel => [...document.querySelectorAll<HTMLElement>(sel)]
        .filter(el => el.getClientRects().length && el.scrollWidth - el.clientWidth > 1)
        .map(el => ({ el: el.className, text: el.textContent!.trim().slice(0, 30), over: el.scrollWidth - el.clientWidth })), BOXES);
      expect(over).toEqual([]);
    });

    test('jede Zeile der Öffnungszeiten passt mit „heute“-Markierung in die Karte', async ({ page }) => {
      await page.goto(path);
      const tooWide = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('.hours div[data-d]')]
        .map(row => {
          const had = row.classList.contains('today');
          row.classList.add('today');
          const over = row.scrollWidth - row.clientWidth;
          if (!had) row.classList.remove('today');
          return { day: row.firstElementChild!.textContent, over };
        })
        .filter(x => x.over > 1));
      expect(tooWide).toEqual([]);
    });

    test('Wisch-Leisten scrollen nur seitlich', async ({ page }) => {
      await page.goto(path);
      const vertical = await page.evaluate(() => [...document.querySelectorAll<HTMLElement>('.track, .quotes, .chips')]
        .filter(el => el.getClientRects().length)
        .filter(el => {
          const oy = getComputedStyle(el).overflowY;
          return (oy === 'auto' || oy === 'scroll') && el.scrollHeight > el.clientHeight + 1;
        })
        .map(el => el.className));
      expect(vertical).toEqual([]);
    });
  });
}
