// Lokaler Server, der sich wie Cloudflare Pages verhält, damit Tests und Lighthouse dieselben Bytes und Pfade
// sehen wie Besucher der Live-Seite: baut dist/ mit tools/build-site.py (wie der Cloudflare-Build), liest
// _redirects und _headers, leitet /seite.html auf /seite um und liefert 404.html mit Status 404 aus.
import { createServer } from 'node:http';
import { execFileSync } from 'node:child_process';
import { readFile, stat } from 'node:fs/promises';
import { extname, join, normalize, resolve, sep } from 'node:path';
import { gzipSync } from 'node:zlib';
import { fileURLToPath } from 'node:url';

const REPO = resolve(fileURLToPath(new URL('..', import.meta.url)));
const ROOT = join(REPO, 'dist');
const TYPES = {
  '.html': 'text/html; charset=utf-8', '.css': 'text/css; charset=utf-8', '.js': 'text/javascript; charset=utf-8',
  '.svg': 'image/svg+xml', '.json': 'application/json', '.xml': 'application/xml', '.txt': 'text/plain; charset=utf-8',
  '.webp': 'image/webp', '.jpg': 'image/jpeg', '.png': 'image/png', '.mp4': 'video/mp4', '.woff2': 'font/woff2',
};
const COMPRESS = new Set(['.html', '.css', '.js', '.svg', '.json', '.xml', '.txt']);
const DEFAULT_CACHE = 'public, max-age=0, must-revalidate';
// Gemessen an ognails-simbach.pages.dev: die 404-Seite kommt mit no-store.
const NOT_FOUND_CACHE = 'no-store';

execFileSync('python3', ['-I', join(REPO, 'tools', 'build-site.py')], { stdio: ['ignore', 'ignore', 'inherit'] });

const contentLines = text => text.split('\n').filter(line => line.trim() && !line.trimStart().startsWith('#'));

function parseRedirects(text) {
  return new Map(contentLines(text).map(line => {
    const [source, destination, code = '302'] = line.trim().split(/\s+/);
    return [source, { destination, status: Number(code) }];
  }));
}

function parseHeaders(text) {
  const rules = [];
  for (const line of contentLines(text)) {
    if (!/^\s/.test(line)) {
      rules.push({ pattern: line.trim(), headers: {} });
      continue;
    }
    const at = line.indexOf(':');
    rules.at(-1).headers[line.slice(0, at).trim()] = line.slice(at + 1).trim();
  }
  return rules;
}

const matches = (pattern, pathname) => pattern.endsWith('*') ? pathname.startsWith(pattern.slice(0, -1)) : pattern === pathname;
const redirects = parseRedirects(await readFile(join(ROOT, '_redirects'), 'utf8'));
const headerRules = parseHeaders(await readFile(join(ROOT, '_headers'), 'utf8'));
const NOT_SERVED = new Set(['/_redirects', '/_headers']);

async function isFile(path) {
  return (await stat(path).catch(() => null))?.isFile() ?? false;
}

function insideRoot(pathname) {
  let decoded;
  try { decoded = decodeURIComponent(pathname); } catch { return null; }
  const file = join(ROOT, normalize(decoded).replace(/^(\.\.[/\\])+/, ''));
  return file === ROOT || file.startsWith(ROOT + sep) ? file : null;
}

// Wie Cloudflare Pages: /x.html → /x und /x/index.html → /x/ umleiten, /x aus x.html und /x/ aus x/index.html bedienen.
async function route(pathname) {
  if (NOT_SERVED.has(pathname)) return { status: 404 };
  if (redirects.has(pathname)) return redirects.get(pathname);
  if (pathname.endsWith('/index.html')) return { status: 308, destination: pathname.slice(0, -'index.html'.length) };
  if (pathname.endsWith('.html') && await isFile(insideRoot(pathname) ?? '')) {
    return { status: 308, destination: pathname.slice(0, -'.html'.length) };
  }
  const file = insideRoot(pathname);
  if (!file) return { status: 404 };
  if (pathname.endsWith('/') && await isFile(join(file, 'index.html'))) return { status: 200, file: join(file, 'index.html') };
  if (await isFile(file)) return { status: 200, file };
  if (!extname(pathname) && await isFile(`${file}.html`)) return { status: 200, file: `${file}.html` };
  return { status: 404 };
}

async function respond(req, res, status, file, pathname) {
  const ext = extname(file);
  let body = await readFile(file);
  const headers = { 'Content-Type': TYPES[ext] ?? 'application/octet-stream', 'Cache-Control': status === 404 ? NOT_FOUND_CACHE : DEFAULT_CACHE };
  for (const rule of headerRules) if (matches(rule.pattern, pathname)) Object.assign(headers, rule.headers);
  if (COMPRESS.has(ext) && /\bgzip\b/.test(req.headers['accept-encoding'] ?? '')) {
    body = gzipSync(body);
    headers['Content-Encoding'] = 'gzip';
  }
  headers['Content-Length'] = body.length;
  res.writeHead(status, headers).end(req.method === 'HEAD' ? undefined : body);
}

export function startServer(port = 8091) {
  const server = createServer(async (req, res) => {
    const { pathname, search } = new URL(req.url, 'http://localhost');
    const target = await route(pathname);
    if (target.destination) {
      res.writeHead(target.status, { Location: target.destination + search }).end();
      return;
    }
    if (target.status === 404) {
      await respond(req, res, 404, join(ROOT, '404.html'), pathname);
      return;
    }
    await respond(req, res, 200, target.file, pathname);
  });
  return new Promise(ok => server.listen(port, '127.0.0.1', () => ok(server)));
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const port = Number(process.env.PORT ?? 8091);
  await startServer(port);
  console.log(`OG Nails lokal (wie Cloudflare Pages): http://127.0.0.1:${port}`);
}
