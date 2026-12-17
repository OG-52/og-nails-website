// Lighthouse im Mobilprofil (simuliertes Mittelklasse-Android, Slow 4G) gegen den lokalen Vercel-Nachbau.
// npm run lighthouse  →  Berichte in tests/reports/, Exit-Code 1 bei Unterschreiten der Mindestwerte.
import { mkdir, writeFile } from 'node:fs/promises';
import lighthouse from 'lighthouse';
import * as chromeLauncher from 'chrome-launcher';
import { chromium } from '@playwright/test';
import { startServer } from './serve.mjs';

const PORT = 8092;
const PAGES = [['de', '/'], ['ru', '/ru/'], ['impressum', '/impressum.html'], ['datenschutz', '/datenschutz.html']];
// Impressum und Datenschutz tragen bewusst noindex: sie sollen nicht statt der Startseite in Suchergebnissen stehen.
const INTENDED = { '/impressum.html': ['is-crawlable'], '/datenschutz.html': ['is-crawlable'] };
const OUT = new URL('./reports/', import.meta.url);
const MIN_SCORE = { performance: 0.9, accessibility: 0.95, 'best-practices': 0.95, seo: 0.9 };
const RETRIES = 2; // Performance schwankt pro Lauf um einige Punkte: knapp darunter wird nachgemessen, es zählt der Median
const KEY_AUDITS = ['first-contentful-paint', 'largest-contentful-paint', 'total-blocking-time', 'cumulative-layout-shift', 'speed-index'];

const server = await startServer(PORT);
const chrome = await chromeLauncher.launch({ chromePath: chromium.executablePath(), chromeFlags: ['--headless=new', '--no-first-run'] });
await mkdir(OUT, { recursive: true });

const shortfalls = [];
const median = values => [...values].sort((a, b) => a - b)[Math.floor(values.length / 2)];
async function performanceScore(url, first) {
  if (first >= MIN_SCORE.performance) return first;
  const scores = [first];
  for (let i = 0; i < RETRIES; i++) {
    const again = await lighthouse(url, { port: chrome.port, onlyCategories: ['performance'], logLevel: 'error' });
    scores.push(again.lhr.categories.performance.score);
  }
  process.stdout.write(`  Performance nachgemessen: ${scores.map(s => Math.round(s * 100)).join(' / ')} → Median ${Math.round(median(scores) * 100)}\n`);
  return median(scores);
}

try {
  // Der erste Lauf nach Chrome-Start misst Kaltstart (JIT, Caches) mit und liefert sonst Ausreißer.
  await lighthouse(`http://127.0.0.1:${PORT}/`, { port: chrome.port, onlyCategories: ['performance'], logLevel: 'error' });
  for (const [name, path] of PAGES) {
    const url = `http://127.0.0.1:${PORT}${path}`;
    const result = await lighthouse(url, { port: chrome.port, output: ['html', 'json'], logLevel: 'error' });
    if (!result) throw new Error(`Lighthouse lieferte kein Ergebnis für ${path}`);
    const [html, json] = result.report;
    await writeFile(new URL(`lighthouse-${name}.html`, OUT), html);
    await writeFile(new URL(`lighthouse-${name}.json`, OUT), json);

    const { categories, audits } = result.lhr;
    const scores = Object.entries(categories).map(([key, c]) => `${key} ${Math.round(c.score * 100)}`);
    const metrics = KEY_AUDITS.map(id => `${id.replace(/-/g, ' ')}: ${audits[id].displayValue}`);
    process.stdout.write(`\n${path}\n  ${scores.join(' · ')}\n  ${metrics.join('\n  ')}\n`);

    const score = { ...Object.fromEntries(Object.entries(categories).map(([key, c]) => [key, c.score])),
      performance: await performanceScore(url, categories.performance.score) };
    for (const [key, min] of Object.entries(MIN_SCORE)) {
      if (score[key] >= min) continue;
      const failing = Object.values(audits)
        .filter(a => a.score !== null && a.score < 0.9 && categories[key].auditRefs.some(r => r.id === a.id && r.weight > 0))
        .map(a => a.id)
        .filter(id => !(INTENDED[path] || []).includes(id));
      if (failing.length) shortfalls.push(`${path} ${key} ${score[key]} < ${min}: ${failing.join(', ')}`);
    }
  }
} finally {
  await chrome.kill();
  server.close();
}

if (shortfalls.length) {
  process.stderr.write(`\nUnter Mindestwert:\n  ${shortfalls.join('\n  ')}\n`);
  process.exitCode = 1;
}
