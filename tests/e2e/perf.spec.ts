import { test, expect, type Page, type CDPSession } from '@playwright/test';

// Lighthouse-Mobilprofil: 4× langsamere CPU, „Slow 4G“ (150 ms RTT, 1,6 Mbit/s runter, 750 kbit/s hoch).
const CPU_SLOWDOWN = 4;
const SLOW_4G = { offline: false, latency: 150, downloadThroughput: (1.6 * 1024 * 1024) / 8, uploadThroughput: (750 * 1024) / 8 };
const SLOW_3G = { offline: false, latency: 400, downloadThroughput: (400 * 1024) / 8, uploadThroughput: (400 * 1024) / 8, connectionType: 'cellular3g' as const };

// Google-Grenzwerte für „gut“ (Core Web Vitals) und ein eigenes Datenbudget für den ersten Aufruf.
const LCP_BUDGET_MS = 2500;
const CLS_BUDGET = 0.1;
const BLOCKING_BUDGET_MS = 300;
const FIRST_LOAD_BUDGET_KB = 700;
const SETTLE_MS = 3000;

interface Vitals { lcp: number; lcpEl: string; cls: number; blocking: number; bytesAtLoad: number; bytesTotal: number }

async function throttle(page: Page, network: typeof SLOW_4G | typeof SLOW_3G): Promise<CDPSession> {
  const cdp = await page.context().newCDPSession(page);
  await cdp.send('Network.enable');
  await cdp.send('Network.emulateNetworkConditions', network);
  await cdp.send('Emulation.setCPUThrottlingRate', { rate: CPU_SLOWDOWN });
  return cdp;
}

async function observeVitals(page: Page): Promise<void> {
  await page.addInitScript(() => {
    const w = window as unknown as { __v: { lcp: number; lcpEl: string; cls: number; blocking: number } };
    w.__v = { lcp: 0, lcpEl: '', cls: 0, blocking: 0 };
    new PerformanceObserver(list => {
      for (const e of list.getEntries() as (PerformanceEntry & { element?: Element })[]) {
        w.__v.lcp = e.startTime;
        w.__v.lcpEl = e.element ? `${e.element.tagName}.${e.element.className}` : '';
      }
    }).observe({ type: 'largest-contentful-paint', buffered: true });
    new PerformanceObserver(list => {
      for (const e of list.getEntries() as (PerformanceEntry & { value: number; hadRecentInput: boolean })[]) {
        if (!e.hadRecentInput) w.__v.cls += e.value;
      }
    }).observe({ type: 'layout-shift', buffered: true });
    new PerformanceObserver(list => {
      for (const e of list.getEntries()) w.__v.blocking += Math.max(0, e.duration - 50);
    }).observe({ type: 'longtask', buffered: true });
  });
}

async function readVitals(page: Page): Promise<Vitals> {
  return page.evaluate(() => {
    const v = (window as unknown as { __v: Omit<Vitals, 'bytesAtLoad' | 'bytesTotal'> }).__v;
    const nav = performance.getEntriesByType('navigation')[0] as PerformanceNavigationTiming;
    const res = performance.getEntriesByType('resource') as PerformanceResourceTiming[];
    const sum = (list: PerformanceResourceTiming[]) => list.reduce((a, r) => a + (r.transferSize || r.encodedBodySize), 0);
    return {
      ...v,
      bytesAtLoad: nav.transferSize + sum(res.filter(r => r.responseEnd <= nav.loadEventEnd)),
      bytesTotal: nav.transferSize + sum(res),
    };
  });
}

test.describe('Leistung auf schwachen Handys', () => {
  test.beforeEach(({ browserName }, info) => {
    test.skip(browserName !== 'chromium' || info.project.name !== 'low-end-android', 'Drosselung per CDP nur in Chromium; ein Profil reicht');
  });

  test('Core Web Vitals im Lighthouse-Mobilprofil', async ({ page }, info) => {
    await observeVitals(page);
    await throttle(page, SLOW_4G);
    await page.goto('/', { waitUntil: 'load' });
    await page.waitForTimeout(SETTLE_MS);
    const v = await readVitals(page);
    await info.attach('vitals.json', { body: JSON.stringify(v, null, 2), contentType: 'application/json' });

    expect(v.lcp, `LCP-Element: ${v.lcpEl}`).toBeLessThan(LCP_BUDGET_MS);
    expect(v.cls).toBeLessThan(CLS_BUDGET);
    expect(v.blocking).toBeLessThan(BLOCKING_BUDGET_MS);
    expect(v.bytesAtLoad / 1024).toBeLessThan(FIRST_LOAD_BUDGET_KB);
  });

  // Resource-Timing meldet eine Datei erst nach dem Download; ein angefangener Video-Download zählt aber schon.
  test('bei langsamer Verbindung wird kein Hero-Video geladen', async ({ page }) => {
    const videoRequests: string[] = [];
    page.on('request', r => { if (r.url().endsWith('.mp4')) videoRequests.push(r.url()); });
    await throttle(page, SLOW_3G);
    await page.goto('/', { waitUntil: 'load' });
    await page.waitForTimeout(SETTLE_MS);
    expect(videoRequests).toEqual([]);
    await expect(page.locator('.hero img').first()).toBeVisible();
  });

  test('Scrollen bleibt bei 4× langsamer CPU flüssig', async ({ page }, info) => {
    await page.goto('/', { waitUntil: 'load' });
    const cdp = await throttle(page, SLOW_4G);
    await page.evaluate(() => {
      const w = window as unknown as { __frames: number[] };
      w.__frames = [];
      let last = performance.now();
      const tick = (t: number) => { w.__frames.push(t - last); last = t; requestAnimationFrame(tick); };
      requestAnimationFrame(tick);
    });
    const height = await page.evaluate(() => document.documentElement.scrollHeight);
    await cdp.send('Input.synthesizeScrollGesture', { x: 180, y: 400, yDistance: -Math.min(height, 9000), speed: 2500, gestureSourceType: 'touch', repeatCount: 1 });
    const frames = await page.evaluate(() => (window as unknown as { __frames: number[] }).__frames.slice(1).sort((a, b) => a - b));
    const p = (q: number) => frames[Math.min(frames.length - 1, Math.floor(frames.length * q))];
    const stats = { frames: frames.length, median: Math.round(p(0.5)), p90: Math.round(p(0.9)), worst: Math.round(frames[frames.length - 1]) };
    await info.attach('frames.json', { body: JSON.stringify(stats, null, 2), contentType: 'application/json' });

    // 4× gedrosselt sind 30 fps im Median das, was ein Mittelklasse-Handy ungedrosselt mit 60 fps schafft.
    expect(stats.median).toBeLessThan(34);
    expect(stats.p90).toBeLessThan(60);
  });
});
