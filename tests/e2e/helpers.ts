import { expect, type Page } from '@playwright/test';

export const PAGES = [
  { path: '/', lang: 'de' },
  { path: '/ru/', lang: 'ru' },
  { path: '/impressum', lang: 'de' },
  { path: '/datenschutz', lang: 'de' },
] as const;

export const PHONE = '4915238931238';

export interface PageProblems {
  consoleErrors: string[];
  failedRequests: string[];
}

// Externe Adressen (wa.me, OpenStreetMap) werden in Tests nie geladen: die Karte lädt erst nach Klick,
// WhatsApp-Links werden nur geprüft, nicht geöffnet.
export function watchProblems(page: Page): PageProblems {
  const problems: PageProblems = { consoleErrors: [], failedRequests: [] };
  page.on('console', m => { if (m.type() === 'error') problems.consoleErrors.push(m.text()); });
  page.on('pageerror', e => problems.consoleErrors.push(String(e)));
  page.on('requestfailed', r => problems.failedRequests.push(`${r.url()} ${r.failure()?.errorText ?? ''}`));
  page.on('response', r => { if (r.status() >= 400) problems.failedRequests.push(`${r.status()} ${r.url()}`); });
  return problems;
}

// Scrollt in Bildschirmschritten durch die Seite, damit Lazy-Loading, Reveal-Animationen und Scroll-Szenen auslösen.
export async function scrollThrough(page: Page, stepFactor = 0.8): Promise<void> {
  await page.evaluate(async factor => {
    const pause = (ms: number) => new Promise(r => setTimeout(r, ms));
    // Die Seite scrollt weich (scroll-behavior: smooth): ohne 'instant' wird jeder Schritt zur abgebrochenen Animation,
    // und der letzte lange Zug überspringt unter Last ganze Abschnitte. IntersectionObserver rechnet nur beim Zeichnen,
    // deshalb pro Schritt auf ein gezeichnetes Bild warten, sonst gelten Elemente fälschlich als nie eingeblendet.
    const jump = (top: number) => scrollTo({ top, behavior: 'instant' });
    const frame = () => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
    const step = Math.round(innerHeight * factor);
    for (let y = 0; y < document.documentElement.scrollHeight; y += step) {
      jump(y);
      await frame();
      await pause(60);
    }
    jump(document.documentElement.scrollHeight);
    await pause(200);
  }, stepFactor);
}

export async function horizontalOverflow(page: Page): Promise<{ width: number; scrollWidth: number; culprits: string[] }> {
  return page.evaluate(() => {
    const width = document.documentElement.clientWidth;
    const culprits = [...document.querySelectorAll<HTMLElement>('body *')]
      .filter(el => {
        const r = el.getBoundingClientRect();
        if (!r.width || getComputedStyle(el).position === 'fixed') return false;
        const inScroller = el.closest('.track, .quotes, .chips, .lb, .mobile-menu');
        return !inScroller && (r.right > width + 1 || r.left < -1);
      })
      .slice(0, 8)
      .map(el => `${el.tagName.toLowerCase()}${el.id ? `#${el.id}` : ''}.${[...el.classList].join('.')}`);
    return { width, scrollWidth: document.documentElement.scrollWidth, culprits };
  });
}

export function waText(href: string | null): string {
  expect(href, 'WhatsApp-Link fehlt').toBeTruthy();
  const url = new URL(href!);
  expect(url.hostname).toBe('wa.me');
  expect(url.pathname).toBe(`/${PHONE}`);
  return url.searchParams.get('text') ?? '';
}

// Wischgeste so, wie site.js sie auswertet (touchstart/touchend mit changedTouches).
// Funktioniert in WebKit und Chromium gleich, auch wo der Touch-Konstruktor fehlt.
export async function swipe(page: Page, selector: string, dx: number, dy: number): Promise<void> {
  await page.evaluate(({ selector, dx, dy }) => {
    const el = document.querySelector(selector)!;
    const r = el.getBoundingClientRect();
    const x = r.left + r.width / 2;
    const y = r.top + r.height / 2;
    const fire = (type: string, cx: number, cy: number) => {
      const ev = new Event(type, { bubbles: true, cancelable: true });
      Object.defineProperty(ev, 'changedTouches', { value: [{ clientX: cx, clientY: cy, identifier: 1, target: el }] });
      Object.defineProperty(ev, 'touches', { value: type === 'touchend' ? [] : [{ clientX: cx, clientY: cy }] });
      el.dispatchEvent(ev);
    };
    fire('touchstart', x, y);
    fire('touchend', x + dx, y + dy);
  }, { selector, dx, dy });
}
