{
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const clamp = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
const reduced = matchMedia('(prefers-reduced-motion: reduce)').matches;
const finePointer = matchMedia('(pointer: fine)').matches;
const narrowMQ = matchMedia('(max-width: 900px)');
const MIN_VIDEO_MEMORY_GB = 4;
// The hero loop is ~1 MB: skip it when the visitor asked to save data, is on a slow connection,
// or the phone reports little memory (deviceMemory is Chromium-only; Safari never reports it).
const lightMode = navigator.connection?.saveData === true
  || /2g|3g/.test(navigator.connection?.effectiveType || '')
  || (navigator.deviceMemory || MIN_VIDEO_MEMORY_GB) < MIN_VIDEO_MEMORY_GB;

/* UI strings; the page language comes from <html lang> (index.html = de, ru/index.html = ru) */
const STRINGS = {
  de: {
    waDefault: 'Hallo Olga, ich möchte gerne einen Termin bei OG Nails anfragen.',
    waPick: txt => `Hallo Olga, ich möchte gerne einen Termin anfragen: ${txt}. Wann hättest du Zeit?`,
    pickNone: 'Leistung nach Beratung',
    pickExt: ' + Nagelverlängerung (+10 €)',
    menuOpen: 'Menü öffnen',
    menuClose: 'Menü schließen',
    shotNo: 'No.',
    openNow: 'Jetzt geöffnet · bis 16:00 Uhr',
    openToday: 'Heute ab 9:00 Uhr geöffnet',
    closed: when => `Geschlossen · wieder ${when} ab 9:00 Uhr`,
    tomorrow: 'morgen',
    onDay: ['am Sonntag', 'am Montag', 'am Dienstag', 'am Mittwoch', 'am Donnerstag', 'am Freitag', 'am Samstag'],
    mapTitle: 'Karte: OG Nails, Münchner Str. 81, Simbach am Inn'
  },
  ru: {
    waDefault: 'Здравствуйте, Ольга! Хочу записаться к вам.',
    waPick: txt => `Здравствуйте, Ольга! Хочу записаться: ${txt}. Когда у вас есть свободное окошко?`,
    pickNone: 'услуга после консультации',
    pickExt: ' + наращивание (+10 €)',
    menuOpen: 'Открыть меню',
    menuClose: 'Закрыть меню',
    shotNo: '№',
    openNow: 'Сейчас открыто · до 16:00',
    openToday: 'Сегодня открыто с 9:00',
    closed: when => `Закрыто · откроемся ${when} в 9:00`,
    tomorrow: 'завтра',
    onDay: ['в воскресенье', 'в понедельник', 'во вторник', 'в среду', 'в четверг', 'в пятницу', 'в субботу'],
    mapTitle: 'Карта: OG Nails, Münchner Str. 81, Simbach am Inn'
  }
};
const T = STRINGS[document.documentElement.lang.slice(0, 2)] || STRINGS.de;

const PHONE = '4915238931238';
const waLink = text => `https://wa.me/${PHONE}?text=${encodeURIComponent(text)}`;
$$('.js-wa').forEach(a => { a.href = waLink(T.waDefault); a.target = '_blank'; a.rel = 'noopener'; });

/* language switch: keep the section the visitor is reading, remember an explicit choice */
const LANG_KEY = 'og-lang';
const store = {
  get: () => { try { return localStorage.getItem(LANG_KEY); } catch { return null; } },
  set: v => { try { localStorage.setItem(LANG_KEY, v); } catch { /* private mode: choice just isn't remembered */ } }
};
const currentSectionId = () => {
  const passed = $$('main > section[id]').filter(s => s.getBoundingClientRect().top < innerHeight * .35);
  return passed.length ? passed[passed.length - 1].id : '';
};
$$('.lang a, [data-lang-link]').forEach(a => a.addEventListener('click', () => {
  store.set(a.hreflang);
  const id = currentSectionId();
  if (id && id !== 'top') a.hash = id;
}));
const langHint = $('#langHint');
if (langHint && !store.get() && /^ru\b/i.test(navigator.languages?.[0] || navigator.language || '')) {
  langHint.hidden = false;
  $('#langHintClose').addEventListener('click', () => { langHint.hidden = true; store.set('de'); });
}

/* mobile menu */
const menuBtn = $('#menuBtn');
const setMenu = open => {
  document.body.classList.toggle('menu-open', open);
  menuBtn.setAttribute('aria-expanded', String(open));
  menuBtn.setAttribute('aria-label', open ? T.menuClose : T.menuOpen);
};
menuBtn.addEventListener('click', () => setMenu(!document.body.classList.contains('menu-open')));
$$('#mobileMenu a').forEach(a => a.addEventListener('click', () => setMenu(false)));
addEventListener('keydown', e => { if (e.key === 'Escape') setMenu(false); });

/* reveal */
const revealObserver = new IntersectionObserver(entries => {
  entries.forEach(e => {
    if (!e.isIntersecting) return;
    e.target.classList.add('in');
    revealObserver.unobserve(e.target);
  });
}, { threshold: .12, rootMargin: '0px 0px -40px 0px' });
$$('.rv').forEach(el => revealObserver.observe(el));

/* hero: intro, image reel, background video */
const hero = $('.hero');
const heroCopy = $('#heroCopy');
const heroBg = $('.hero-bg');
void hero.offsetWidth;
hero.classList.add('ready');

const reel = $$('#heroReel img');
const loadReel = img => { if (img.dataset.src && !img.getAttribute('src')) img.src = img.dataset.src; };
if (!reduced && reel.length > 1) {
  let cur = 0;
  setTimeout(() => loadReel(reel[1]), 1500);
  setInterval(() => {
    if (document.hidden) return;
    const next = (cur + 1) % reel.length;
    const show = () => {
      reel[cur].classList.remove('on');
      reel[next].classList.add('on');
      cur = next;
      loadReel(reel[(cur + 1) % reel.length]);
    };
    loadReel(reel[next]);
    if (reel[next].complete) show();
    else reel[next].addEventListener('load', show, { once: true });
  }, 5200);
}

const video = $('#heroVideo');
const playVideo = () => video.play().catch(err => {
  // NotAllowedError = autoplay refused (iOS low-power mode, browser policy), AbortError = interrupted by pause():
  // both are expected and the poster simply stays. Anything else means the file is unusable.
  if (err.name === 'NotAllowedError' || err.name === 'AbortError') return;
  video.remove();
});
const startVideo = () => {
  if (reduced || lightMode || video.getAttribute('src')) return;
  video.src = narrowMQ.matches ? video.dataset.srcNarrow : video.dataset.srcWide;
  video.addEventListener('playing', () => video.classList.add('on'), { once: true });
  video.addEventListener('error', () => video.remove(), { once: true });
  playVideo();
};
addEventListener('load', () => setTimeout(startVideo, 250));
new IntersectionObserver(([e]) => {
  if (!video.isConnected || !video.getAttribute('src')) return;
  if (e.isIntersecting) playVideo();
  else video.pause();
}).observe(hero);

const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
if (!reduced && finePointer) {
  hero.addEventListener('pointermove', e => {
    pointer.tx = (e.clientX / innerWidth) * 2 - 1;
    pointer.ty = (e.clientY / innerHeight) * 2 - 1;
  });
  hero.addEventListener('pointerleave', () => { pointer.tx = 0; pointer.ty = 0; });
}

/* statement: words light up while scrolling */
const statement = $('#statement');
const words = statement.textContent.trim().split(/\s+/);
statement.textContent = '';
words.forEach((w, i) => {
  const span = document.createElement('span');
  span.className = 'w';
  span.textContent = w;
  statement.append(span, i < words.length - 1 ? ' ' : '');
});
statement.classList.add('split');
const wordEls = $$('.w', statement);

/* lookbook: filter, pinned horizontal scroll on large screens, native swipe elsewhere */
const gal = $('#galerie');
const track = $('#track');
const shots = $$('.shot', track);
shots.forEach((s, i) => { $('.cap', s).dataset.n = `${T.shotNo} ${String(i + 1).padStart(2, '0')}`; });
let galDist = 0;
const setupGallery = () => {
  const pin = !reduced && innerWidth >= 900 && innerHeight >= 600;
  gal.classList.toggle('pinned', pin);
  track.style.transform = '';
  if (!pin) { gal.style.height = ''; galDist = 0; return; }
  galDist = Math.max(0, track.offsetWidth - innerWidth);
  gal.style.height = `${innerHeight + galDist}px`;
};
const visibleShots = () => shots.filter(s => !s.hidden);
const chips = $$('.chip', gal);
const matches = (s, f) => f === 'all' || (f === 'top' ? 'top' in s.dataset : s.dataset.c === f);
const applyFilter = f => {
  chips.forEach(c => c.setAttribute('aria-pressed', String(c.dataset.f === f)));
  shots.forEach(s => { s.hidden = !matches(s, f); });
};
chips.forEach(c => {
  const n = document.createElement('span');
  n.className = 'n';
  n.textContent = shots.filter(s => matches(s, c.dataset.f)).length;
  c.append(' ', n);
});
applyFilter('top');
chips.forEach(chip => chip.addEventListener('click', () => {
  applyFilter(chip.dataset.f);
  track.scrollLeft = 0;
  setupGallery();
  if (gal.classList.contains('pinned') && gal.getBoundingClientRect().top < 0) {
    scrollTo({ top: scrollY + gal.getBoundingClientRect().top, behavior: 'auto' });
  }
  kick();
}));
const galStep = dir => track.scrollBy({ left: dir * track.clientWidth * .8, behavior: reduced ? 'auto' : 'smooth' });
$('#galPrev').addEventListener('click', () => galStep(-1));
$('#galNext').addEventListener('click', () => galStep(1));

/* lightbox */
const lb = $('#lb');
const lbImg = $('#lbImg');
const lbCap = $('#lbCap');
const lbCount = $('#lbCount');
let lbList = [];
let lbIndex = 0;
const showShot = i => {
  lbIndex = (i + lbList.length) % lbList.length;
  const shot = lbList[lbIndex];
  const img = $('img', shot);
  lbImg.src = img.getAttribute('src').replace('-640.webp', '-1080.webp');
  lbImg.alt = img.alt;
  lbCap.textContent = $('.cap', shot).textContent;
  lbCount.textContent = `${lbIndex + 1} / ${lbList.length}`;
};
shots.forEach(s => s.addEventListener('click', () => {
  lbList = visibleShots();
  showShot(lbList.indexOf(s));
  lb.showModal();
}));
$('#lbClose').addEventListener('click', () => lb.close());
$('#lbPrev').addEventListener('click', () => showShot(lbIndex - 1));
$('#lbNext').addEventListener('click', () => showShot(lbIndex + 1));
lb.addEventListener('click', e => { if (e.target === lb || e.target.classList.contains('lb-in')) lb.close(); });
lb.addEventListener('keydown', e => {
  if (e.key === 'ArrowLeft') showShot(lbIndex - 1);
  if (e.key === 'ArrowRight') showShot(lbIndex + 1);
});
lb.addEventListener('close', () => lbList[lbIndex]?.focus({ preventScroll: true }));
const SWIPE_MIN = 45;
let touchStart = null;
lb.addEventListener('touchstart', e => {
  const t = e.changedTouches[0];
  touchStart = { x: t.clientX, y: t.clientY };
}, { passive: true });
lb.addEventListener('touchend', e => {
  if (!touchStart) return;
  const t = e.changedTouches[0];
  const dx = t.clientX - touchStart.x;
  const dy = t.clientY - touchStart.y;
  touchStart = null;
  if (Math.abs(dx) > SWIPE_MIN && Math.abs(dx) > Math.abs(dy) * 1.4) showShot(lbIndex + (dx < 0 ? 1 : -1));
  else if (dy > SWIPE_MIN * 2 && Math.abs(dy) > Math.abs(dx) * 1.4) lb.close();
}, { passive: true });

/* price picker → selection bar with prefilled WhatsApp text */
const pick = { o: null, x: false };
const prices = $$('#menu .pr');
const pickBar = $('#pick');
const pickTxt = $('#pickTxt');
const pickWa = $('#pickWa');
pickWa.target = '_blank';
pickWa.rel = 'noopener';
const renderPick = () => {
  prices.forEach(b => b.setAttribute('aria-pressed', String(b.dataset.x ? pick.x : b.dataset.o === pick.o)));
  const any = Boolean(pick.o || pick.x);
  pickBar.hidden = !any;
  document.body.classList.toggle('picking', any);
  $('#menuHint').hidden = any;
  if (!any) return;
  const txt = `${pick.o || T.pickNone}${pick.x ? T.pickExt : ''}`;
  pickTxt.textContent = txt;
  pickWa.href = waLink(T.waPick(txt));
};
prices.forEach(b => {
  b.setAttribute('aria-pressed', 'false');
  b.addEventListener('click', () => {
    if (b.dataset.x) pick.x = !pick.x;
    else pick.o = pick.o === b.dataset.o ? null : b.dataset.o;
    renderPick();
  });
});
$('#pickClear').addEventListener('click', () => { pick.o = null; pick.x = false; renderPick(); });

/* opening status (Europe/Berlin) */
const OPEN_MIN = 9 * 60;
const CLOSE_MIN = 16 * 60;
const isWorkday = d => d >= 1 && d <= 5;
const berlinNow = () => {
  const parts = Object.fromEntries(new Intl.DateTimeFormat('en-US', {
    timeZone: 'Europe/Berlin', weekday: 'short', hour: '2-digit', minute: '2-digit', hourCycle: 'h23'
  }).formatToParts(new Date()).map(p => [p.type, p.value]));
  const day = ['Sun', 'Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat'].indexOf(parts.weekday);
  return { day, min: Number(parts.hour) * 60 + Number(parts.minute) };
};
const statusText = ({ day, min }) => {
  if (isWorkday(day) && min >= OPEN_MIN && min < CLOSE_MIN) return { open: true, txt: T.openNow };
  if (isWorkday(day) && min < OPEN_MIN) return { open: false, txt: T.openToday };
  let next = (day + 1) % 7;
  while (!isWorkday(next)) next = (next + 1) % 7;
  const when = next === (day + 1) % 7 ? T.tomorrow : T.onDay[next];
  return { open: false, txt: T.closed(when) };
};
const renderStatus = () => {
  const now = berlinNow();
  const { open, txt } = statusText(now);
  $$('[data-status]').forEach(box => {
    box.classList.toggle('closed', !open);
    $('.status-txt', box).textContent = txt;
  });
  $$('#hours [data-d]').forEach(r => r.classList.toggle('today', Number(r.dataset.d) === now.day));
};
renderStatus();
setInterval(renderStatus, 60000);

/* map: loads from OpenStreetMap only after a click */
const map = $('#map');
$('#mapLoad').addEventListener('click', () => {
  const frame = document.createElement('iframe');
  frame.title = T.mapTitle;
  frame.src = map.dataset.src;
  frame.loading = 'lazy';
  map.append(frame);
  map.classList.add('loaded');
});

/* scroll-driven scene */
const root = document.documentElement;
const header = $('#header');
const fab = $('#fab');
const parallax = $$('[data-speed]').map(el => ({ el, speed: Number(el.dataset.speed), depth: Number(el.dataset.depth || 0), ref: el.parentElement }));
const story = $('#studio');
const storyMedia = $('.story-media', story);
const storyLines = $$('.story-lines span', story);
const steps = $('#steps');
const stepItems = $$('.step', steps);
const navLinks = $$('nav.primary a[href^="#"]:not(.btn)');
const navTargets = navLinks.map(a => $(a.getAttribute('href')));
const PARALLAX_NARROW = .3;
const PARALLAX_MAX = 140;
const HEADER_HIDE_AFTER = 1.2;
let lastY = scrollY;

const updateHeader = (y, vh) => {
  const overHero = hero.getBoundingClientRect().bottom > header.offsetHeight;
  header.classList.toggle('on-dark', overHero);
  header.classList.toggle('solid', y > 12);
  const menuOpen = document.body.classList.contains('menu-open');
  if (y > lastY + 6 && y > vh * HEADER_HIDE_AFTER && !menuOpen) header.classList.add('hide');
  else if (y < lastY - 6 || y < vh) header.classList.remove('hide');
  lastY = y;
};

const updateHero = (y, vh) => {
  if (y > vh * 1.2) return;
  const p = clamp(y / vh);
  heroCopy.style.transform = `translate3d(0,${(p * 90).toFixed(1)}px,0)`;
  heroCopy.style.opacity = String(clamp(1 - p * 1.3));
  heroBg.style.setProperty('--hs', (1.06 + p * .14).toFixed(4));
};

const updateStory = vh => {
  const r = story.getBoundingClientRect();
  const p = clamp(-r.top / Math.max(1, r.height - vh));
  const zoom = clamp(p / .55);
  const narrow = narrowMQ.matches;
  storyMedia.style.setProperty('--ci-y', `${(narrow ? 20 : 14) * (1 - zoom)}%`);
  storyMedia.style.setProperty('--ci-x', `${(narrow ? 8 : 32) * (1 - zoom)}%`);
  storyMedia.style.setProperty('--cr', `${Math.round(600 * (1 - zoom))}px`);
  storyMedia.style.setProperty('--si', String(1.2 - .2 * zoom));
  storyMedia.style.setProperty('--so', String(clamp((p - .25) / .3)));
  storyLines.forEach((s, i) => s.classList.toggle('on', p > .36 + i * .16));
};

const updateStatement = vh => {
  const r = statement.getBoundingClientRect();
  const p = clamp((vh * .86 - r.top) / (r.height + vh * .3));
  const lit = Math.round(p * wordEls.length);
  wordEls.forEach((w, i) => w.classList.toggle('lit', i < lit));
};

const frame = () => {
  const y = scrollY;
  const vh = innerHeight;
  const max = root.scrollHeight - vh;
  root.style.setProperty('--sp', String(max > 0 ? y / max : 0));
  updateHeader(y, vh);
  fab.classList.toggle('show', y > vh * .6);

  if (!reduced) {
    pointer.x += (pointer.tx - pointer.x) * .08;
    pointer.y += (pointer.ty - pointer.y) * .08;
    updateHero(y, vh);
    const k = narrowMQ.matches ? PARALLAX_NARROW : 1;
    parallax.forEach(({ el, speed, depth, ref }) => {
      const r = ref.getBoundingClientRect();
      if (r.bottom < -200 || r.top > vh + 200) return;
      const shift = clamp((r.top + r.height / 2 - vh / 2) * speed * k, -PARALLAX_MAX, PARALLAX_MAX);
      el.style.transform = `translate3d(${(pointer.x * depth).toFixed(2)}px,${(shift + pointer.y * depth).toFixed(2)}px,0)`;
    });
    updateStory(vh);
    updateStatement(vh);
    if (galDist) {
      const r = gal.getBoundingClientRect();
      track.style.transform = `translate3d(${(-clamp(-r.top / galDist) * galDist).toFixed(1)}px,0,0)`;
    }
  }

  const sr = steps.getBoundingClientRect();
  const lp = reduced ? 1 : clamp((vh * .72 - sr.top) / sr.height);
  steps.style.setProperty('--lp', lp.toFixed(3));
  stepItems.forEach((s, i) => s.classList.toggle('on', lp >= (i + .2) / stepItems.length || lp >= .99));

  let active = -1;
  navTargets.forEach((t, i) => { if (t && t.getBoundingClientRect().top <= vh * .35) active = i; });
  navLinks.forEach((a, i) => a.classList.toggle('active', i === active));
};

let ticking = false;
let idle = 0;
const loop = () => {
  frame();
  const settling = Math.abs(pointer.tx - pointer.x) > .002 || Math.abs(pointer.ty - pointer.y) > .002;
  if (settling || ++idle < 2) { requestAnimationFrame(loop); return; }
  ticking = false;
};
function kick() {
  idle = 0;
  if (ticking) return;
  ticking = true;
  requestAnimationFrame(loop);
}
addEventListener('scroll', kick, { passive: true });
addEventListener('pointermove', kick, { passive: true });
let resizeTimer;
addEventListener('resize', () => {
  clearTimeout(resizeTimer);
  resizeTimer = setTimeout(() => { setupGallery(); kick(); }, 120);
});
addEventListener('load', () => { setupGallery(); kick(); });
if (reduced) wordEls.forEach(w => w.classList.add('lit'));
setupGallery();
kick();
}
