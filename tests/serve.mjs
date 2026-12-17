// Lokaler Server, der sich wie Vercel verhält (gzip, Weiterleitungen aus vercel.json),
// damit Tests und Lighthouse dieselben Bytes und Pfade sehen wie Besucher der Live-Seite.
import { createServer } from 'node:http';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, resolve, sep } from 'node:path';
import { gzipSync } from 'node:zlib';
import { fileURLToPath } from 'node:url';

const ROOT = resolve(fileURLToPath(new URL('..', import.meta.url)));
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml', '.json': 'application/json', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8',
  '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4', '.woff2': 'font/woff2',
};
const COMPRESS = new Set(['.html', '.css', '.js', '.svg', '.json', '.xml', '.txt']);

const vercel = JSON.parse(await readFile(join(ROOT, 'vercel.json'), 'utf8'));
const redirects = new Map(vercel.redirects.map(r => [r.source, r.destination]));

async function resolveFile(pathname) {
  let decoded;
  try { decoded = decodeURIComponent(pathname); } catch { return null; }
  const safe = normalize(decoded).replace(/^(\.\.[/\\])+/, '');
  let file = join(ROOT, safe);
  if (file !== ROOT && !file.startsWith(ROOT + sep)) return null;
  const info = await stat(file).catch(() => null);
  if (info?.isDirectory()) file = join(file, 'index.html');
  return (await stat(file).catch(() => null))?.isFile() ? file : null;
}

export function startServer(port = 8091) {
  const server = createServer(async (req, res) => {
    const { pathname } = new URL(req.url, 'http://localhost');
    if (redirects.has(pathname)) {
      res.writeHead(308, { Location: redirects.get(pathname) }).end();
      return;
    }
    const file = await resolveFile(pathname);
    if (!file) {
      res.writeHead(404, { 'Content-Type': 'text/plain' }).end('404');
      return;
    }
    const ext = extname(file);
    let body = await readFile(file);
    const headers = { 'Content-Type': TYPES[ext] ?? 'application/octet-stream', 'Cache-Control': 'no-cache' };
    if (COMPRESS.has(ext) && /\bgzip\b/.test(req.headers['accept-encoding'] ?? '')) {
      body = gzipSync(body);
      headers['Content-Encoding'] = 'gzip';
    }
    headers['Content-Length'] = body.length;
    res.writeHead(200, headers).end(req.method === 'HEAD' ? undefined : body);
  });
  return new Promise(ok => server.listen(port, '127.0.0.1', () => ok(server)));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT ?? 8091);
  await startServer(port);
  console.log(`OG Nails lokal: http://127.0.0.1:${port}`);
}
