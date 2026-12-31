import { SITE } from './config.js';
import { fillLegal } from './legal.js';
import { recognize, SUGGESTIONS, TIER_LABEL } from './cars.js';

const gsap = window.gsap;
const ScrollTrigger = window.ScrollTrigger;
gsap.registerPlugin(ScrollTrigger, window.ScrollToPlugin);

document.documentElement.classList.add('js');
const params = new URLSearchParams(location.search);
if (params.has('nolag')) gsap.ticker.lagSmoothing(0); // QA: keep wall-clock timing on slow renderers
const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches || params.has('final');
const isMobile = window.matchMedia('(max-width: 760px)').matches;
// Phones and small touch tablets get a plain, native scroll: no scroll-driven story.
const phone = isMobile || window.matchMedia('(pointer: coarse) and (max-width: 1100px)').matches;
const storyOn = !reduced && !phone;
// Phones: the car intro, then straight on to the services; the stages are left out.
if (phone) document.documentElement.classList.add('is-phone');
// Phones: the browser bars (address, translate) slide in and out while scrolling
// and change the viewport height. The first screen keeps the height it opened
// with, so the car never stretches; only turning the phone re-measures it.
if (phone) {
  const lockStage = () => document.documentElement.style.setProperty('--stage-lock', `${Math.max(window.innerHeight, 600)}px`);
  let lockW = window.innerWidth;
  lockStage();
  window.addEventListener('resize', () => { if (window.innerWidth !== lockW) { lockW = window.innerWidth; lockStage(); } });
}
// Mobile URL bar show/hide must not re-measure every trigger mid-scroll.
ScrollTrigger.config({ ignoreMobileResize: true });
if ('scrollRestoration' in history) history.scrollRestoration = 'manual';

/* Scroll lock for the intro: the page holds still until the car has been shown.
   iOS ignores overflow:hidden on body, so touch and wheel are stopped too. */
let introSkip = null;
const scrollLock = (() => {
  let on = false;
  const stop = (e) => { if (e.touches && e.touches.length > 1) return; if (e.cancelable) e.preventDefault(); };
  const keys = (e) => {
    if (e.target.closest && e.target.closest('button, a, input, select, textarea, [contenteditable]')) return;
    if ([' ', 'PageDown', 'PageUp', 'ArrowDown', 'ArrowUp', 'Home', 'End'].includes(e.key)) e.preventDefault();
  };
  return (v) => {
    if (v === on) return;
    on = v;
    document.documentElement.classList.toggle('is-locked', v);
    const m = v ? 'addEventListener' : 'removeEventListener';
    window[m]('wheel', stop, { passive: false });
    window[m]('touchmove', stop, { passive: false });
    window[m]('keydown', keys);
  };
})();
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];

applyConfig();
fillLegal();
initNav();
initMenu();
initHero();
initSweeps();
initReveals();
initServices();
initBeforeAfter();
initProcess();
initNavActive();
initAbout();
initForm();
initCallbar();
initMap();
initShots();

/* ───────── Config → DOM ───────── */
function applyConfig() {
  const setText = (el, text) => {
    const span = el.querySelector('span') || el;
    if (/\d|@/.test(span.textContent)) span.textContent = text;
  };
  $$('[data-site="phonePrimary"]').forEach((el) => { el.href = `tel:${SITE.phonePrimary.tel}`; setText(el, SITE.phonePrimary.display); });
  $$('[data-site="phoneSecondary"]').forEach((el) => {
    if (!SITE.phoneSecondary) { el.remove(); return; }
    el.href = `tel:${SITE.phoneSecondary.tel}`; setText(el, SITE.phoneSecondary.display);
  });
  $$('[data-site="email"]').forEach((el) => { el.href = `mailto:${SITE.email}`; setText(el, SITE.email); });
  $$('[data-site="facebook"]').forEach((el) => { el.href = SITE.facebook; });
  const a = SITE.address;
  $$('[data-site="address"]').forEach((el) => {
    el.textContent = `${a.street}, ${a.district}, ${a.postalCode ? a.postalCode + ' ' : ''}${a.city}`;
  });
  // The studio's place in Google Maps (its card with photos and reviews), found by name and address
  $$('[data-site="maps"]').forEach((el) => {
    el.href = `https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(SITE.mapsQuery)}`;
  });
  $$('[data-site="directions"]').forEach((el) => {
    el.href = `https://www.google.com/maps/dir/?api=1&destination=${encodeURIComponent(SITE.mapsQuery)}`;
  });
  if (SITE.hours) {
    const row = $('[data-site-row="hours"]');
    row.hidden = false;
    $('[data-site="hours"]').textContent = SITE.hours;
  }
  $$('[data-year]').forEach((el) => { el.textContent = new Date().getFullYear(); });
}

/* ───────── Smooth anchor scrolling + nav state ───────── */
function scrollToHash(hash) {
  if (introSkip) introSkip();
  const target = hash === '#top' ? 0 : $(hash);
  if (target === null) return;
  const navH = $('[data-nav]').offsetHeight;
  gsap.to(window, {
    scrollTo: { y: target, offsetY: hash === '#top' ? 0 : navH - 1, autoKill: true },
    duration: reduced ? 0 : 1.15,
    ease: 'power3.inOut',
  });
  history.replaceState(null, '', hash === '#top' ? location.pathname : hash);
  // move focus for keyboard and screen reader users
  if (hash !== '#top') {
    const h = target.querySelector('h2, h1');
    if (h) { h.setAttribute('tabindex', '-1'); h.focus({ preventScroll: true }); }
  }
}

function initNav() {
  document.addEventListener('click', (e) => {
    const a = e.target.closest('a[href^="#"]');
    if (!a) return;
    const hash = a.getAttribute('href');
    if (hash.length < 2) return;
    e.preventDefault();
    if (a.dataset.service) preselectService(a.dataset.service);
    closeMenu(false);
    scrollToHash(hash);
  });

  // solid as soon as the page moves, and still solid at the very bottom
  const nav = $('[data-nav]');
  const solid = () => nav.classList.toggle('is-solid', window.scrollY > 24);
  window.addEventListener('scroll', solid, { passive: true });
  solid();
}

/* Active section in the nav. Created after the process pin exists, so the
   positions below it include the pin's scroll distance. */
function initNavActive() {
  const links = $$('.nav__links a');
  links.forEach((link) => {
    const sec = $(link.getAttribute('href'));
    if (!sec) return;
    ScrollTrigger.create({
      trigger: sec, start: 'top 45%', end: 'bottom 45%',
      onToggle: (self) => link.classList.toggle('is-active', self.isActive),
    });
  });
}

/* ───────── Full-screen menu ───────── */
let lastFocus = null;
function initMenu() {
  const menu = $('#menu');
  const open = $('[data-menu-open]');
  open.addEventListener('click', () => {
    lastFocus = document.activeElement;
    menu.hidden = false;
    open.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
    if (!reduced) {
      gsap.fromTo(menu, { clipPath: 'inset(0 0 100% 0)' }, { clipPath: 'inset(0 0 0% 0)', duration: 0.7, ease: 'expo.out' });
      gsap.fromTo($$('.menu__links a', menu), { y: 30, opacity: 0 }, { y: 0, opacity: 1, duration: 0.6, stagger: 0.05, ease: 'expo.out', delay: 0.15 });
    }
    $('[data-menu-close]').focus();
  });
  $('[data-menu-close]').addEventListener('click', () => closeMenu(true));
  menu.addEventListener('keydown', (e) => {
    if (e.key === 'Escape') closeMenu(true);
    if (e.key !== 'Tab') return;
    const f = $$('a, button', menu);
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  });
}
function closeMenu(restoreFocus) {
  const menu = $('#menu');
  if (menu.hidden) return;
  menu.hidden = true;
  $('[data-menu-open]').setAttribute('aria-expanded', 'false');
  document.body.style.overflow = '';
  if (restoreFocus && lastFocus) lastFocus.focus();
}

/* ───────── Hero: the reveal ───────── */
function splitLetters(el) {
  [...el.children].forEach((line) => {
    const text = line.textContent;
    line.textContent = '';
    [...text].forEach((ch) => {
      const s = document.createElement('span');
      s.className = 'ch';
      s.style.display = 'inline-block';
      s.textContent = ch;
      line.appendChild(s);
    });
  });
}

async function initHero() {
  const section = $('.hero');
  const show = $('[data-show]');
  const canvas = $('.hero__canvas', show);
  // the wordmark is drawn twice: DETAILING behind the car, ROOM in front of it
  const word = $$('.hero__word', show);
  const copyItems = [...$('.hero__lead', section).children, ...$$('.hero__cta .btn', section)];
  const bar = $('.hero__loader-bar i', show);
  word.forEach(splitLetters);
  // The offer reads from the first moment, while the car still loads behind it.
  // Its fade-in is a CSS animation (see .hero__lead in style.css): it runs on the
  // compositor, so it stays smooth while the car is parsed on the main thread.

  let hero;
  const endIntro = () => { introSkip = null; document.body.classList.remove('is-intro'); scrollLock(false); };
  const showText = (instant) => {
    gsap.set(word, { opacity: 1 });
    if (instant) { gsap.set([...word.flatMap((w) => $$('.ch', w)), ...copyItems], { opacity: 1, y: 0, filter: 'none' }); return gsap.timeline(); }
    return gsap.timeline()
      .fromTo(word.flatMap((w) => $$('.ch', w)), { yPercent: 60, opacity: 0, filter: 'blur(12px)' },
        { yPercent: 0, opacity: 1, filter: 'blur(0px)', duration: 1.3, ease: 'expo.out', stagger: { each: 0.035, from: 'center' } });
  };

  const fail = () => {
    document.documentElement.classList.add('no-webgl');
    document.documentElement.classList.remove('has-story');
    show.classList.add('is-loaded');
    showText(true);
    endIntro();
  };

  if (!webglOK()) { fail(); return; }
  // The scroll story needs motion; with reduced motion the stages stay plain text.
  if (storyOn) document.documentElement.classList.add('has-story');

  // Hold the page at the top while the car loads and the intro plays.
  // "Пропусни" (and any menu link) releases it at once.
  let skipped = false;
  let seen = false;
  try { seen = sessionStorage.getItem('dr-intro') === '1'; sessionStorage.setItem('dr-intro', '1'); } catch { /* storage blocked: treat as first visit */ }
  // The page never waits for the intro: scrolling skips it, from the first moment.
  if (!seen && window.scrollY < window.innerHeight * 0.5) window.scrollTo(0, 0);
  introSkip = () => { skipped = true; show.classList.add('is-loaded'); showText(true); endIntro(); };
  $('[data-skip]').addEventListener('click', () => introSkip && introSkip());
  // In a hurry: a visitor who scrolls while the car is still loading or the intro
  // is still playing skips both and lands on the services, not in the scroll story.
  // Once the intro is over, scrolling drives the story as usual.
  // On a phone a thumb resting on the screen moves the page a little, so the
  // jump waits for a real swipe, and only while the loader is still up: once
  // the car is on screen, a swipe finishes the intro quickly and the page
  // scrolls on into the story, with no cut.
  // The instant first frame (a still of the intro's first lit moment): the live car replaces it
  // once it draws the same frame. It stays as the picture if WebGL is missing.
  const poster = $('[data-poster]', show);
  const frames = (n = 2) => new Promise((r) => { const f = () => (--n ? requestAnimationFrame(f) : r()); requestAnimationFrame(f); });
  const posterOff = async () => {
    if (!poster || poster.classList.contains('is-off')) return;
    hero.invalidate(); hero.start();
    await frames(2); // the canvas has drawn the frame under the still
    poster.classList.add('is-off');
    setTimeout(() => poster.remove(), 450);
  };
  const posterDone = () => (poster ? Promise.all(poster.getAnimations().map((a) => a.finished)).catch(() => {}) : Promise.resolve());
  const fromTop = window.scrollY < 30;
  const touch = isMobile || window.matchMedia('(pointer: coarse)').matches;
  const early = touch ? 90 : 30;
  const earlyScroll = () => {
    if (window.scrollY <= early) return;
    window.removeEventListener('scroll', earlyScroll);
    if (!introSkip) return; // the intro is already over (or a menu link took over)
    const loading = !show.classList.contains('is-loaded');
    if (touch && !loading) { introSkip(true); return; }
    introSkip();
    if (fromTop && !reduced) jumpTo('#uslugi');
  };
  window.addEventListener('scroll', earlyScroll, { passive: true });

  try {
    const { createHero } = await import('./hero.js');
    hero = createHero(canvas, { modelUrl: SITE.carModel, logoUrl: SITE.logoModel, lowPower: isMobile, onDemand: isMobile });
    await hero.load((p) => { bar.style.transform = `scaleX(${p})`; });
  } catch (err) {
    console.error(err);
    fail();
    return;
  }
  // One quiet frame between the loader fading out and the first spot.
  await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  show.classList.add('is-loaded');
  if (params.has('debug')) window.__hero = hero; // QA: inspect any story moment

  const s = hero.state;
  const portrait = window.innerWidth / window.innerHeight < 0.8;
  // The logo faces the camera head-on: centred above the copy on a phone, right of it on a wide screen.
  const FINAL_PORTRAIT = { angle: Math.PI * 3, radius: 7.4, height: 1.55, ty: 0.55, tz: 0, tx: 0, s0: 1, s1: 1, s2: 1, rim: 1, env: 1, split: 0, glow: 0, flash: 0, spin: 0 };
  const FINAL_LAND = { angle: Math.PI * 3, radius: 7.6, height: 1.45, ty: 1.45, tz: 0, tx: 0.95, s0: 1, s1: 1, s2: 1, rim: 1, env: 1, split: 0, glow: 0, flash: 0, spin: 0 };
  const FINAL = portrait ? FINAL_PORTRAIT : FINAL_LAND;

  // The intro starts closer in, on the same line of sight: the logo sits where it ends up, only bigger.
  // (portrait here as the instant still is: taller than wide)
  const AIM = window.innerWidth < window.innerHeight ? FINAL_PORTRAIT : FINAL_LAND;
  const LOGO_Y = 1.5, near = 6.0 / AIM.radius;
  const START = {
    angle: AIM.angle, radius: 6.0, tz: 0, tx: AIM.tx * near,
    ty: LOGO_Y + (AIM.ty - LOGO_Y) * near, height: LOGO_Y + (AIM.height - LOGO_Y) * near,
    s0: 0, s1: 0, s2: 0, rim: 0, env: 0.22, split: 1, glow: 0.18, flash: 0, spin: 0, // a faint green on the open cuts
  };
  Object.assign(s, START);
  if (params.has('debug')) window.__heroStart = START; // QA: the poster is rendered from this frame

  // Render only while the car is on screen.
  new IntersectionObserver(([e]) => (e.isIntersecting ? hero.start() : hero.stop())).observe(storyOn ? show : section);

  if (storyOn) initStory(hero, show, section);
  if (storyOn) gsap.to('.hero__copy', { y: -60, opacity: 0, ease: 'none', scrollTrigger: { trigger: section, start: '8% top', end: '45% top', scrub: true } });

  // Pointer parallax after the intro
  if (!isMobile && !reduced) {
    window.addEventListener('pointermove', (e) => {
      gsap.to(s, { px: (e.clientX / window.innerWidth - 0.5) * 2, py: (e.clientY / window.innerHeight - 0.5) * 2, duration: 1.6, ease: 'power3.out', overwrite: 'auto' });
    }, { passive: true });
  }

  const prepare = () => { if (storyOn) hero.prepareStory(); };
  // A phone visitor who went on to the services while the car was loading
  // still gets the intro: it plays when they come back up to the car.
  const deferred = phone && !reduced && (skipped || window.scrollY > window.innerHeight * 0.5);
  if (!deferred && (reduced || skipped || window.scrollY > window.innerHeight * 0.5)) {
    Object.assign(s, FINAL);
    hero.invalidate();
    showText(true);
    endIntro();
    prepare();
    posterOff();
    return;
  }

  if (deferred) {
    endIntro();
    await new Promise((res) => {
      const io = new IntersectionObserver(([e]) => { if (e.intersectionRatio >= 0.6) { io.disconnect(); res(); } }, { threshold: [0, 0.6] });
      io.observe(section);
    });
  }

  /* The intro: the logo comes in as two halves, split along a zigzag, out of a dim bay.
     They slam together, the weld flashes green and the bay lights up; then the logo
     turns once while the camera draws back to its place beside the copy. */
  const JOIN = 1.45;
  const tl = gsap.timeline({ delay: 0.05, onComplete: () => { endIntro(); prepare(); } });
  tl.to(s, { split: 0, duration: JOIN - 0.1, ease: 'power3.in' }, 0.1)
    .to(s, { keyframes: [{ flash: 1, duration: 0.06, ease: 'none' }, { flash: 0, duration: 1.1, ease: 'power2.out' }] }, JOIN)
    .fromTo(s, { glow: 1 }, { glow: 0, duration: 2.2, ease: 'power2.in', immediateRender: false }, JOIN)
    .to(s, { env: 1, duration: 0.7, ease: 'power2.out' }, JOIN)
    .to(s, { s0: 1, s1: 1, s2: 1, duration: 0.9, ease: 'power2.out' }, JOIN + 0.05)
    .to(s, { rim: 1, duration: 1.4, ease: 'power2.out' }, JOIN + 0.2)
    // one full turn, easing in and out, while the camera pulls back
    .fromTo(s, { spin: -Math.PI * 2 }, { spin: 0, duration: 3.6, ease: 'power3.inOut', immediateRender: false }, JOIN + 0.25)
    .to(s, { radius: FINAL.radius, height: FINAL.height, ty: FINAL.ty, tx: FINAL.tx, duration: 3.6, ease: 'power2.inOut' }, JOIN + 0.25)
    .add(showText(false), JOIN + 3.0);

  // progress(1) also covers the short delay before the first spot, when the timeline is not active yet
  // soft: a swipe on a phone; the camera glides to its last frame instead of cutting
  introSkip = (soft) => {
    if (tl.progress() >= 1) { endIntro(); return; }
    if (!soft) { tl.progress(1); return; }
    introSkip = null;
    tl.pause();
    gsap.to(tl, { progress: 1, duration: 0.7, ease: 'power2.out' });
  };
  // The still is the intro's first frame (the two halves, apart): the live logo takes over
  // under it on the same frame and the intro starts from there.
  if (poster) {
    tl.pause();
    await posterDone();
    if (tl.progress() === 0) {
      await posterOff();
      tl.play(0);
    } else posterOff(); // a swipe or skip already moved the intro on
  }
  // F5: Escape keeps working whatever was pressed before it; gone once the intro ends.
  const onEsc = (e) => { if (e.key !== 'Escape') return; if (introSkip) introSkip(); else window.removeEventListener('keydown', onEsc); };
  window.addEventListener('keydown', onEsc);
}

/* A quick cut under a veil: the page goes straight to a section without
   running every scroll animation on the way. */
function jumpTo(hash) {
  const target = $(hash);
  if (!target) return;
  const veil = document.createElement('div');
  veil.className = 'jump-veil';
  document.body.append(veil);
  requestAnimationFrame(() => veil.classList.add('is-on'));
  setTimeout(() => {
    const navH = $('[data-nav]').offsetHeight;
    window.scrollTo({ top: Math.round(target.getBoundingClientRect().top + window.scrollY - navH + 1), behavior: 'instant' });
    ScrollTrigger.update();
    requestAnimationFrame(() => {
      veil.classList.remove('is-on');
      setTimeout(() => veil.remove(), 600);
    });
  }, 260);
}

/* ───────── Story: scroll drives the camera through the work ─────────
   First screen of scroll: t 2.4 → 5.0 (the dive to the bonnet, hero copy leaves).
   Then the story section: t 5.0 → 22.8, the last 6% holds the finale.        */
function initStory(hero, show, heroSection) {
  const s = hero.state;
  const wordWrap = $$('.show__word');
  const stages = $$('[data-stage]');
  const cta = $('[data-story-cta]');
  const shade = $('[data-story-shade]');
  const rail = $('.story__rail');
  const railBtns = $$('[data-rail]');
  const T0 = 2.4, T1 = 5.0, TEND = 22.8, HOLD = 0.94;
  const STOPS = [7.2, 12.6, 17.8, TEND];
  const smooth = (a, b, x) => Math.min(1, Math.max(0, (x - a) / (b - a)));

  const range = () => {
    const h = heroSection.offsetHeight;
    return { top: show.offsetTop, h, total: Math.max(h + 1, show.offsetHeight - h) };
  };
  const tFromY = (y) => {
    const { top, h, total } = range();
    const d = y - top;
    if (d <= 0) return T0;
    if (d < h) return T0 + (d / h) * (T1 - T0);
    return T1 + Math.min(1, (d - h) / (total - h) / HOLD) * (TEND - T1);
  };
  const yFromT = (t) => {
    const { top, h, total } = range();
    if (t <= T1) return top + ((t - T0) / (T1 - T0)) * h;
    return top + h + ((t - T1) / (TEND - T1)) * HOLD * (total - h);
  };

  // Stages fade by opacity only, so their headings stay in the accessibility
  // tree; the CTA (links) is also hidden from focus while invisible.
  const fade = (el, a, b, c, d, t, hide = false) => {
    const i = smooth(a, b, t), o = smooth(c, d, t), v = Math.min(i, 1 - o);
    el.style.opacity = v;
    if (hide) el.style.visibility = v > 0.01 ? 'visible' : 'hidden';
    el.style.transform = `translate3d(0,${(1 - i) * 24 - o * 24}px,0)`;
    return v;
  };
  let lastActive = -2, ctaOn = false, inStory = true;
  const paint = () => {
    const t = s.t;
    // The big wordmark belongs to the car's finale; the hero has the logo.
    const back = smooth(21.2, 22.4, t);
    wordWrap.forEach((w) => {
      w.style.opacity = back;
      w.style.transform = `translate3d(0,${(1 - back) * 40}px,0)`;
    });
    const v = [
      fade(stages[0], 5.0, 5.8, 9.2, 9.8, t),
      fade(stages[1], 10.6, 11.4, 14.4, 15.0, t),
      fade(stages[2], 16.4, 17.2, 19.4, 20.0, t),
    ];
    shade.style.opacity = Math.max(...v);
    ctaOn = fade(cta, 21.9, 22.6, 99, 100, t, true) > 0.05;
    document.body.classList.toggle('cta-on', ctaOn && inStory);
    const railOn = t > 4.6;
    rail.classList.toggle('is-on', railOn);
    rail.inert = !railOn;
    const active = t < 4.6 ? -1 : t < 10 ? 0 : t < 15.4 ? 1 : t < 20.3 ? 2 : 3;
    if (active !== lastActive) {
      lastActive = active;
      railBtns.forEach((b, i) => (i === active ? b.setAttribute('aria-current', 'step') : b.removeAttribute('aria-current')));
    }
  };

  // Scroll sets the target; a short tween eases the camera onto it.
  // Phones: momentum scrolling throws the page far and fast, and a camera tied to
  // every pixel jumps between moments. There the story moves in chapters: the
  // scroll position only picks the nearest moment, and the camera glides to it.
  const touch = isMobile || window.matchMedia('(pointer: coarse)').matches;
  const CH = [T0, ...STOPS];
  let chapter = -1;
  const follow = () => {
    const raw = tFromY(window.scrollY);
    if (!touch) { gsap.to(s, { t: raw, duration: 0.7, ease: 'power3.out', overwrite: 'auto', onUpdate: paint }); return; }
    let i = 0;
    CH.forEach((c, k) => { if (Math.abs(raw - c) < Math.abs(raw - CH[i])) i = k; });
    if (i === 0 && raw > T0 + 0.8) i = 1; // leave the hero as soon as its copy has gone
    if (i === chapter) return;
    const first = chapter === -1;
    chapter = i;
    if (first) { s.t = CH[i]; paint(); return; }
    const dist = Math.abs(CH[i] - s.t);
    gsap.to(s, { t: CH[i], duration: Math.min(2, 0.6 + dist * 0.12), ease: 'power2.inOut', overwrite: 'auto', onUpdate: paint });
  };
  ScrollTrigger.create({
    trigger: show, start: 'top top', end: 'bottom bottom', onUpdate: follow, onRefresh: follow,
    // past the story the call bar comes back, whatever the last camera moment was
    onToggle: (self) => { inStory = self.isActive; document.body.classList.toggle('cta-on', ctaOn && inStory); },
  });
  if (touch) follow(); else { s.t = tFromY(window.scrollY); paint(); }

  railBtns.forEach((b, i) => b.addEventListener('click', () => {
    gsap.to(window, { scrollTo: { y: yFromT(STOPS[i]), autoKill: true }, duration: 1.4, ease: 'power2.inOut' });
  }));
}

function webglOK() {
  try {
    const c = document.createElement('canvas');
    return !!(window.WebGLRenderingContext && (c.getContext('webgl2') || c.getContext('webgl')));
  } catch { return false; }
}

/* ───────── Inspection sweep for headings ───────── */
function initSweeps() {
  $$('[data-sweep]').forEach((h) => {
    const inner = document.createElement('span');
    inner.className = 'sweep__inner';
    inner.style.display = 'inline-block';
    while (h.firstChild) inner.appendChild(h.firstChild);
    const light = document.createElement('span');
    light.className = 'sweep__light';
    light.setAttribute('aria-hidden', 'true');
    h.append(inner, light);
    if (reduced) return;

    const p = { v: 0 };
    let w = 0; // measured once per run, not on every frame
    const draw = () => {
      inner.style.clipPath = `inset(-20% ${100 - p.v * 100}% -20% 0)`;
      light.style.transform = `translate3d(${p.v * w}px,0,0)`;
    };
    draw();
    gsap.timeline({ scrollTrigger: { trigger: h, start: 'top 85%', once: true } })
      .set(light, { opacity: 1, onComplete: () => { w = inner.offsetWidth; } })
      .to(p, { v: 1, duration: 1.25, ease: 'power3.inOut', onUpdate: draw })
      .to(light, { opacity: 0, duration: 0.4 }, '-=0.15')
      .set(inner, { clipPath: 'none' });
  });
}

/* ───────── Generic reveals ───────── */
function initReveals() {
  if (reduced) { gsap.set('[data-reveal]', { opacity: 1, y: 0 }); return; }
  ScrollTrigger.batch('[data-reveal]', {
    start: 'top 90%', once: true,
    onEnter: (els) => gsap.to(els, { opacity: 1, y: 0, duration: 1.1, ease: 'expo.out', stagger: 0.08, overwrite: true }),
  });
}

/* ───────── Services: accordion ───────── */
function initServices() {
  const items = $$('.svc__item');
  const toggle = (item, open) => {
    const btn = $('.svc__btn', item);
    const panel = $('.svc__panel', item);
    btn.setAttribute('aria-expanded', String(open));
    item.classList.toggle('is-open', open);
    if (open) {
      panel.hidden = false;
      gsap.fromTo(panel, { height: 0, opacity: 0 }, { height: 'auto', opacity: 1, duration: reduced ? 0 : 0.7, ease: 'expo.out', onComplete: () => ScrollTrigger.refresh() });
      if (!reduced) gsap.fromTo($$('.svc__grid > div, .link-arrow', panel), { y: 16, opacity: 0 }, { y: 0, opacity: 1, duration: 0.7, stagger: 0.06, ease: 'expo.out', delay: 0.1 });
    } else {
      gsap.to(panel, { height: 0, opacity: 0, duration: reduced ? 0 : 0.5, ease: 'power3.inOut', onComplete: () => { panel.hidden = true; ScrollTrigger.refresh(); } });
    }
  };
  items.forEach((item) => {
    $('.svc__btn', item).addEventListener('click', () => {
      const willOpen = !item.classList.contains('is-open');
      items.forEach((o) => { if (o !== item && o.classList.contains('is-open')) toggle(o, false); });
      toggle(item, willOpen);
    });
  });
}

// A link from a service to the form ticks that service there.
function preselectService(name) {
  const box = $$('input[name="service"]').find((i) => i.value === name);
  if (!box || box.checked) return;
  box.checked = true;
  box.dispatchEvent(new Event('change', { bubbles: true }));
}

/* ───────── Before / after: paint under an inspection lamp ───────── */
function initBeforeAfter() {
  const fig = $('[data-ba]');
  const canvas = $('.ba__canvas', fig);
  const handle = $('.ba__handle', fig);
  const ctx = canvas.getContext('2d');
  let before, after, pos = 0.5, W = 0, H = 0, dpr = 1;

  const build = () => {
    dpr = Math.min(window.devicePixelRatio || 1, 2);
    W = Math.round(fig.clientWidth * dpr); H = Math.round(fig.clientHeight * dpr);
    if (!W || !H) return;
    canvas.width = W; canvas.height = H;
    before = paintPanel(W, H, dpr, true);
    after = paintPanel(W, H, dpr, false);
    draw();
  };
  const draw = () => {
    if (!before) return;
    const x = Math.round(W * pos);
    ctx.clearRect(0, 0, W, H);
    ctx.drawImage(after, 0, 0);
    ctx.save();
    ctx.beginPath(); ctx.rect(0, 0, x, H); ctx.clip();
    ctx.drawImage(before, 0, 0);
    ctx.restore();
    handle.style.left = `${pos * 100}%`;
    const v = Math.round(pos * 100);
    handle.setAttribute('aria-valuenow', v);
    handle.setAttribute('aria-valuetext', `${v} процента преди`);
  };
  const setPos = (p) => { pos = Math.min(1, Math.max(0, p)); draw(); };

  let dragging = false;
  const fromEvent = (e) => { const r = fig.getBoundingClientRect(); setPos((e.clientX - r.left) / r.width); };
  fig.addEventListener('pointerdown', (e) => { dragging = true; fig.setPointerCapture(e.pointerId); gsap.killTweensOf(state); fromEvent(e); });
  fig.addEventListener('pointermove', (e) => { if (dragging) fromEvent(e); });
  fig.addEventListener('pointerup', () => { dragging = false; });
  fig.addEventListener('pointercancel', () => { dragging = false; });
  handle.addEventListener('keydown', (e) => {
    const step = e.shiftKey ? 0.1 : 0.05;
    if (e.key === 'ArrowLeft' || e.key === 'ArrowDown') { e.preventDefault(); setPos(pos - step); }
    if (e.key === 'ArrowRight' || e.key === 'ArrowUp') { e.preventDefault(); setPos(pos + step); }
    if (e.key === 'Home') { e.preventDefault(); setPos(0); }
    if (e.key === 'End') { e.preventDefault(); setPos(1); }
  });

  const state = { p: 0.92 };
  build();
  let rt;
  new ResizeObserver(() => { clearTimeout(rt); rt = setTimeout(build, 120); }).observe(fig);

  if (reduced) return;
  setPos(0.92);
  ScrollTrigger.create({
    trigger: fig, start: 'top 70%', once: true,
    onEnter: () => gsap.to(state, { p: 0.5, duration: 2.2, ease: 'expo.inOut', onUpdate: () => setPos(state.p) }),
  });
}

function paintPanel(W, H, dpr, defects) {
  const c = document.createElement('canvas');
  c.width = W; c.height = H;
  const g = c.getContext('2d');
  // deterministic noise so both halves line up
  let seed = 7;
  const rnd = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

  // paint: deep black with a long body-line reflection
  const base = g.createLinearGradient(0, 0, W, H);
  base.addColorStop(0, '#0d110f');
  base.addColorStop(0.5, '#050706');
  base.addColorStop(1, '#0a0d0b');
  g.fillStyle = base; g.fillRect(0, 0, W, H);

  const band = g.createLinearGradient(0, H * 0.58, 0, H * 0.78);
  band.addColorStop(0, 'rgba(190,210,200,0)');
  band.addColorStop(0.5, defects ? 'rgba(190,210,200,0.05)' : 'rgba(205,225,214,0.10)');
  band.addColorStop(1, 'rgba(190,210,200,0)');
  g.fillStyle = band; g.fillRect(0, 0, W, H);

  // green edge light, like the studio strips
  const edge = g.createLinearGradient(0, H, 0, H * 0.82);
  edge.addColorStop(0, defects ? 'rgba(60,242,140,0.10)' : 'rgba(60,242,140,0.22)');
  edge.addColorStop(1, 'rgba(60,242,140,0)');
  g.fillStyle = edge; g.fillRect(0, H * 0.82, W, H * 0.18);

  // softbox reflection across the whole panel: crisp after, smeared before
  g.save();
  g.translate(W * 0.12, H * 0.15);
  g.rotate(-0.035);
  if (defects) g.filter = `blur(${5 * dpr}px)`;
  g.fillStyle = defects ? 'rgba(220,232,226,0.20)' : 'rgba(240,248,244,0.62)';
  roundRect(g, 0, 0, W * 0.78, H * 0.028, 2 * dpr); g.fill();
  g.fillStyle = defects ? 'rgba(220,232,226,0.10)' : 'rgba(240,248,244,0.30)';
  roundRect(g, 0, H * 0.05, W * 0.78, H * 0.012, 2 * dpr); g.fill();
  g.restore();
  g.filter = 'none';

  // body line: a long curved highlight
  g.save();
  if (defects) g.filter = `blur(${3 * dpr}px)`;
  g.strokeStyle = defects ? 'rgba(210,225,218,0.16)' : 'rgba(225,240,232,0.45)';
  g.lineWidth = (defects ? 3 : 1.6) * dpr;
  g.beginPath(); g.moveTo(-10, H * 0.74); g.quadraticCurveTo(W * 0.5, H * 0.66, W + 10, H * 0.76); g.stroke();
  g.restore();
  g.filter = 'none';

  // the inspection lamp
  const lx = W * 0.56, ly = H * 0.42;
  const glow = g.createRadialGradient(lx, ly, 0, lx, ly, Math.max(W, H) * (defects ? 0.42 : 0.24));
  glow.addColorStop(0, defects ? 'rgba(255,255,255,0.45)' : 'rgba(255,255,255,0.8)');
  glow.addColorStop(0.07, defects ? 'rgba(230,240,235,0.22)' : 'rgba(240,250,245,0.16)');
  glow.addColorStop(1, 'rgba(230,240,235,0)');
  g.fillStyle = glow; g.fillRect(0, 0, W, H);
  g.fillStyle = '#fff';
  g.beginPath(); g.arc(lx, ly, (defects ? 10 : 6) * dpr, 0, Math.PI * 2); g.fill();

  if (defects) {
    // swirl marks: fine arcs concentric to the lamp, brightest near it
    g.lineCap = 'round';
    const diag = Math.hypot(W, H);
    for (let i = 0; i < 3200; i++) {
      const r = 14 * dpr + Math.pow(rnd(), 1.5) * diag * 0.55;
      const a0 = rnd() * Math.PI * 2;
      const len = (0.04 + rnd() * 0.2) * (1 + 60 * dpr / r);
      const k = 1 / (1 + Math.pow(r / (diag * 0.13), 2));
      g.strokeStyle = `rgba(235,242,238,${(0.08 + rnd() * 0.5) * k})`;
      g.lineWidth = (0.5 + rnd() * 0.7) * dpr;
      g.beginPath(); g.arc(lx, ly, r, a0, a0 + Math.min(len, 1.2)); g.stroke();
    }
    // a few straight wash scratches
    for (let i = 0; i < 34; i++) {
      const x = rnd() * W, y = rnd() * H, a = rnd() * Math.PI, l = (40 + rnd() * 160) * dpr;
      const k = 1 / (1 + Math.pow(Math.hypot(x - lx, y - ly) / (diag * 0.2), 2));
      g.strokeStyle = `rgba(235,242,238,${0.25 * k})`;
      g.lineWidth = 0.6 * dpr;
      g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
    }
    // oxidised haze
    g.fillStyle = 'rgba(120,130,125,0.05)'; g.fillRect(0, 0, W, H);
  }
  return c;
}
function roundRect(g, x, y, w, h, r) {
  g.beginPath();
  g.moveTo(x + r, y); g.arcTo(x + w, y, x + w, y + h, r); g.arcTo(x + w, y + h, x, y + h, r);
  g.arcTo(x, y + h, x, y, r); g.arcTo(x, y, x + w, y, r); g.closePath();
}

/* ───────── Process: horizontal pass on desktop ───────── */
function initProcess() {
  const section = $('.process');
  const track = $('.process__track', section);
  const fill = $('.process__bar i', section);
  const steps = $$('.step', section);
  const mm = gsap.matchMedia();

  // A plain grid: when it comes into view the line draws and the steps light up in order.
  mm.add('(min-width: 761px) and (prefers-reduced-motion: no-preference)', () => {
    gsap.set(fill, { scaleX: 0 });
    const tl = gsap.timeline({ paused: true })
      .to(fill, { scaleX: 1, duration: 1.6, ease: 'power2.inOut' }, 0);
    steps.forEach((step, i) => tl.call(() => step.classList.add('is-lit'), null, 0.15 + i * 0.3));
    ScrollTrigger.create({ trigger: track, start: 'top 75%', once: true, onEnter: () => tl.play() });
  });

  mm.add('(max-width: 760px), (prefers-reduced-motion: reduce)', () => {
    steps.forEach((step) => {
      ScrollTrigger.create({ trigger: step, start: 'top 70%', toggleClass: { targets: step, className: 'is-lit' }, end: 'max' });
    });
  });
}

/* ───────── About: words light up as you read ───────── */
function initAbout() {
  const el = $('[data-words]');
  const words = el.innerHTML.split(/ (?![^<]*>)/);
  el.innerHTML = words.map((w) => `<span class="w">${w}</span>`).join(' ');
  if (reduced) return;
  gsap.to($$('.w', el), {
    opacity: 1, ease: 'none', stagger: 0.12,
    scrollTrigger: { trigger: el, start: 'top 78%', end: 'bottom 42%', scrub: true },
  });
}

/* ───────── Booking form ───────── */
function initForm() {
  const form = $('[data-form]');
  const status = $('.form__status', form);
  const fallback = $('[data-fallback]', form);
  let copyText = '';
  $('[data-copy]', fallback).addEventListener('click', async (e) => {
    const btn = e.currentTarget;
    try {
      await navigator.clipboard.writeText(copyText);
      btn.textContent = 'Копирано';
    } catch {
      btn.textContent = 'Копирането не е налично';
    }
    setTimeout(() => { btn.textContent = 'Копирай заявката'; }, 2500);
  });
  const quote = initQuote(form);
  // The button says what it does: with a form service it sends, without one it opens the email app.
  const submit = $('[data-submit]', form);
  if (SITE.formEndpoint) submit.firstChild.textContent = 'Изпрати заявката ';

  const rules = {
    name: (v) => (v.trim().length >= 2 ? '' : 'Въведете име.'),
    phone: (v) => (v.replace(/\D/g, '').length >= 9 && /^[+\d][\d\s()-]+$/.test(v.trim()) ? '' : 'Въведете телефон, напр. 0888 123 456.'),
    email: (v) => (!v.trim() || /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim()) ? '' : 'Имейлът изглежда непълен.'),
    car: (v) => (v.trim().length >= 2 ? '' : 'Напишете марка и модел.'),
    service: () => ($$('input[name="service"]:checked', form).length ? '' : 'Изберете поне една услуга или „Не съм сигурен“.'),
    consent: (_, el) => (el.checked ? '' : 'Потвърдете, че сте прочели Политиката за поверителност.'),
  };

  // the services are a group of checkboxes: their box stands in for one field
  const fieldEl = (name) => (name === 'service' ? $('[data-services]', form) : form.elements[name]);
  const check = (name) => {
    const el = fieldEl(name);
    const msg = rules[name](el.value, el);
    const field = el.closest('.field');
    const err = $(`#e-${name}`);
    field.classList.toggle('is-bad', !!msg);
    el.setAttribute('aria-invalid', msg ? 'true' : 'false');
    if (err) { err.textContent = msg; el.setAttribute('aria-describedby', err.id); }
    return !msg;
  };
  Object.keys(rules).forEach((n) => {
    const el = fieldEl(n);
    el.addEventListener('blur', () => { if (el.value || el.type === 'checkbox') check(n); });
    el.addEventListener('input', () => { if (el.closest('.field').classList.contains('is-bad')) check(n); });
    el.addEventListener('change', () => { if (el.closest('.field').classList.contains('is-bad')) check(n); });
  });

  form.addEventListener('submit', async (e) => {
    e.preventDefault();
    const bad = Object.keys(rules).filter((n) => !check(n));
    status.className = 'form__status';
    fallback.hidden = true;
    if (bad.length) {
      status.textContent = 'Проверете отбелязаните полета.';
      status.classList.add('is-bad');
      (bad[0] === 'service' ? $('input[name="service"]', form) : form.elements[bad[0]]).focus();
      return;
    }
    const fd = new FormData(form);
    const data = Object.fromEntries(fd);
    data.services = fd.getAll('service');
    data.service = data.services.join(', ');
    data.consent = true;
    const btn = $('button[type="submit"]', form);

    if (SITE.formEndpoint) {
      btn.disabled = true;
      status.textContent = 'Изпращаме…';
      try {
        const res = await fetch(SITE.formEndpoint, {
          method: 'POST', headers: { 'Content-Type': 'application/json', Accept: 'application/json' }, body: JSON.stringify(data),
        });
        if (!res.ok) throw new Error(res.status);
        status.textContent = 'Заявката е изпратена. Ще се свържем с вас.';
        status.classList.add('is-ok');
        form.reset();
      } catch {
        status.textContent = `Не успяхме да изпратим заявката. Обадете се на ${SITE.phonePrimary.display}.`;
        status.classList.add('is-bad');
      } finally { btn.disabled = false; }
      return;
    }

    // No backend configured: the visitor sends a ready email from Gmail or their own mail app.
    const q = quote.current();
    const one = data.services.length === 1;
    const intro = one ? (MAIL_INTRO[data.services[0]] || `искам да заявя оглед за „${data.services[0]}“.`) : 'искам да заявя оглед за следните услуги:';
    const picked = q.lines || data.services.map((service) => ({ service }));
    const about = (l) => `${l.service}${l.info ? ` (${l.info})` : ''}`;
    const svcLines = one ? [`Услуга: ${about(picked[0])}${picked[0].range ? `, ${picked[0].range}` : ''}`]
      : picked.map((l) => `• ${about(l)}${l.state ? `: ${l.range || (l.tires ? 'цена по запитване' : 'цена след оглед')}` : ''}`);
    const lines = [
      `Здравейте,`, ``, `${intro.charAt(0).toUpperCase()}${intro.slice(1)}`, ``,
      ...svcLines, ``,
      `Автомобил: ${data.car}${q.carNote ? ` (${q.carNote})` : ''}`,
      q.total ? `Ориентировъчна цена от сайта${one ? '' : ' общо'}: ${q.total}${q.demo ? ' (примерна цена от тестова версия)' : ''}` : null,
      data.when ? `Удобно време: ${data.when}` : null,
      data.message ? `\n${data.message}` : null,
      ``, `Име: ${data.name}`, `Телефон: ${data.phone}`, data.email ? `Имейл: ${data.email}` : null,
      ``, `Поздрави,`, data.name,
    ].filter((l) => l !== null).join('\n');
    const subject = `Заявка за ${one && picked[0].tires ? 'час' : 'оглед'}: ${one ? data.services[0] : `${data.services.length} услуги`}, ${data.car}`;
    const enc = encodeURIComponent;
    $('[data-gmail]', fallback).href = `https://mail.google.com/mail/?view=cm&fs=1&to=${enc(SITE.email)}&su=${enc(subject)}&body=${enc(lines)}`;
    $('[data-mailto]', fallback).href = `mailto:${SITE.email}?subject=${enc(subject)}&body=${enc(lines)}`;
    // Nothing has been sent yet: say so plainly and offer the ways to finish.
    status.textContent = `Имейлът е готов. Изберете как да го изпратите до ${SITE.email}. Ако нищо не се отвори, копирайте заявката или се обадете.`;
    status.classList.add('is-pending');
    copyText = `До: ${SITE.email}\nТема: ${subject}\n\n${lines}`;
    fallback.hidden = false;
    $('[data-gmail]', fallback).focus({ preventScroll: true });
  });
}

/* ───────── Price estimate ─────────
   Detailing: car size × service → a range from SITE.prices.services.
   Tyres: rim size × kind × count → the studio's price list, SITE.prices.tires. */
const MAIL_INTRO = {
  'Полиране и корекция на лака': 'искам да заявя оглед за полиране и корекция на лака (драскотини, холограми, матов лак).',
  'Керамична защита': 'искам да заявя оглед за нанасяне на керамична защита.',
  'Екстериорен детайлинг': 'искам да заявя оглед за екстериорен детайлинг (измиване, деконтаминация, джанти).',
  'Интериорен детайлинг': 'искам да заявя оглед за интериорен детайлинг.',
  'Двигателно отделение': 'искам да заявя почистване на двигателното отделение.',
  'Смяна на гуми': 'искам да запазя час за смяна на гуми.',
  'Фолиране': 'интересувам се от фолиране и искам да уговорим оглед.',
  'Не съм сигурен, искам оглед': 'искам оглед и препоръка какво има нужда колата ми.',
};
const inches = (rim) => `${rim.replace('-', '–')} цола`;
const cents = (n) => Math.round(n * 100) / 100;

/* Tyres by the price list. The low end is the listed price, the high end adds the
   balancing weights, which the list charges per tyre. null = not in the list. */
function tirePrice(T, { vehicle, rim, kind, count }) {
  if (vehicle === 'van') return null; // the studio has no list for vans
  const inch = parseInt(rim, 10);
  const table = kind === 'runflat' ? T.runflat : T[vehicle];
  const row = Object.keys(table).find((k) => { const [from, to = from] = k.split('-').map(Number); return inch >= from && inch <= to; });
  if (!row) return null;
  const one = (table[row] / T.priceFor) * (kind === 'offroad' ? T.offroad : 1);
  const weights = inch <= 15 ? T.weights.upTo15 : T.weights.over15;
  return { row, unit: cents(one), lo: cents(one * count), hi: cents((one + weights) * count) };
}

function initQuote(form) {
  const P = SITE.prices;
  const box = $('[data-quote]', form);
  const wrap = $('[data-sizes]', form);
  if (!P || !box) return { current: () => ({}) };
  const T = P.tires;
  const tires = $('[data-tires]', form);
  const car = form.elements.car;
  const found = $('[data-car-found]', form);
  const pill = (name, value, label) => `<label class="pill"><input type="radio" name="${name}" value="${value}"><span>${label}</span></label>`;
  $('#car-list').innerHTML = SUGGESTIONS.map((v) => `<option value="${v}"></option>`).join('');
  wrap.innerHTML = Object.entries(P.sizes).map(([k, label]) => pill('size', k, label)).join('');
  $('[data-rims]', tires).innerHTML = T.rims.map((r) => pill('rim', r, r.replace('-', '–'))).join('');

  let picked = false; // once the visitor chooses a size, the model no longer changes it
  let rec = null;
  let cur = {};
  const thisYear = new Date().getFullYear();
  const step = P.round || 10;
  const round = (n) => Math.round(n / step) * step;
  const num = (n) => n.toLocaleString('bg-BG', { minimumFractionDigits: n % 1 ? 2 : 0, maximumFractionDigits: 2 });
  const eur = (lo, hi) => `${num(lo)}${hi > lo ? `–${num(hi)}` : ''} €`;
  const tight = (text) => text.replace(/(\d) €/g, '$1\u00a0€'); // on the page a price never breaks before the sign
  const ageFactor = (year) => {
    if (!year || !P.age) return 1;
    const age = Math.max(0, thisYear - year);
    return (P.age.find(([upTo]) => age <= upTo) || [0, 1])[1];
  };

  const showFound = () => {
    found.className = 'carline__found';
    if (!rec || car.value.trim().length < 2) { found.textContent = ''; return; }
    if (!rec.known) {
      found.textContent = 'Не разпознахме модела. Изберете размер по-долу, цената пак ще се изчисли.';
      found.classList.add('is-unknown');
      return;
    }
    const bits = [rec.label];
    bits.push(rec.size ? P.sizes[rec.size] : 'изберете размер');
    if (rec.tier && rec.tier !== 'std') bits.push(TIER_LABEL[rec.tier]);
    if (rec.year) bits.push(`${rec.year} г.`);
    found.textContent = `Разпознахме: ${bits.join(' · ')}`;
    found.classList.add('is-known');
  };

  // Which tyre list applies. The model says it; without one, "Голяма / SUV" does.
  const vehicleFor = (size) => {
    if (size === 'van') return 'van';
    const knownCar = rec && rec.known && rec.model && !picked;
    return (rec && rec.suv) || (size === 'large' && !knownCar) ? 'suv' : 'car';
  };
  const KIND = { regular: 'обикновени', runflat: 'Run on Flat', offroad: 'offroad' };
  const VEHICLE = { car: 'лек автомобил', suv: 'SUV / джип' };
  const tireLine = (size) => {
    const get = (name) => ($(`input[name="${name}"]:checked`, tires) || {}).value;
    const rim = get('rim'), kind = get('tireKind'), count = +get('tireCount');
    const line = {
      service: T.service, tires: true, demo: T.demo, rim, kind, count,
      title: [T.service, `${count} бр.`, rim && inches(rim)].filter(Boolean).join(', '),
      info: [`${count} бр.`, rim ? inches(rim) : 'размерът не е избран', KIND[kind]].join(', '),
    };
    if (!size) return { ...line, state: 'size' };
    if (!rim) return { ...line, state: 'rim' };
    const vehicle = vehicleFor(size);
    const price = tirePrice(T, { vehicle, rim, kind, count });
    return { ...line, vehicle, ...price, state: price ? 'ok' : 'ask' };
  };
  const tireWhy = (l) => [
    l.kind === 'runflat' ? `Run on Flat ${inches(l.row)}` : `${VEHICLE[l.vehicle]} · ${inches(l.row)}`,
    l.kind === 'offroad' && `offroad, +${Math.round((T.offroad - 1) * 100)}%`,
    l.count > 1 ? `смяна на ${l.count} гуми по ${num(l.unit)} €` : 'смяна на 1 гума',
  ].filter(Boolean);

  // What a line says while it has no number: no car size yet, no rim size yet, after the inspection, not in the list.
  const PENDING = { size: '—', rim: 'изберете размер', after: 'след оглед', ask: 'по запитване' };

  const update = () => {
    if (!picked) $$('input[name="size"]', wrap).forEach((r) => { r.checked = !!rec && r.value === rec.size; });
    const size = ($('input[name="size"]:checked', wrap) || {}).value;
    const services = $$('input[name="service"]:checked', form).map((i) => i.value);
    const withTires = services.includes(T.service);
    tires.hidden = tires.disabled = !withTires; // disabled: their answers stay out of the request
    const tier = (rec && rec.known && rec.tier) || 'std';
    const year = rec && rec.year;
    const k = ((P.tiers && P.tiers[tier]) || 1) * ageFactor(year);
    const lines = services.map((service) => {
      if (service === T.service) return tireLine(size);
      const t = P.services[service];
      if (!t) return { service, state: 'after' };
      if (!size) return { service, state: 'size', demo: P.demo };
      return { service, state: 'ok', demo: P.demo, lo: round(t[size][0] * k), hi: round(t[size][1] * k) };
    });
    const ok = lines.filter((l) => l.state === 'ok');
    const has = (state) => lines.some((l) => l.state === state);
    ok.forEach((l) => { l.range = eur(l.lo, l.hi); });
    cur = {
      lines, demo: ok.some((l) => l.demo),
      carNote: [size && P.sizes[size], tier !== 'std' && TIER_LABEL[tier], year && `${year} г.`].filter(Boolean).join(', '),
    };
    box.hidden = !services.length;
    if (!services.length) return;

    const demo = $('[data-quote-demo]', box);
    demo.hidden = !lines.some((l) => l.demo);
    demo.textContent = withTires && !T.demo
      ? 'Цената за гуми е по ценоразписа на студиото. Останалите са примерни, за тест.'
      : 'Примерни цени за тест. Не са цените на студиото.';
    const several = services.length > 1;
    $('[data-quote-lines]', box).innerHTML = several
      ? lines.map((l) => `<li><span>${l.title || l.service}</span><b>${l.range || PENDING[l.state]}</b></li>`).join('')
      : '';

    let head, why = [];
    const notes = [];
    if (has('size')) head = 'Напишете колата или изберете размер';
    else if (ok.length) {
      const sum = (key) => ok.reduce((n, l) => n + l[key], 0);
      // several prices together: whole euros, rounded outwards
      cur.total = ok.length > 1 ? eur(Math.floor(cents(sum('lo'))), Math.ceil(cents(sum('hi')))) : ok[0].range;
      head = several ? `Общо ${cur.total}` : cur.total;
      const wheels = ok.find((l) => l.tires);
      const { valve, bag } = T.extras;
      if (ok.some((l) => !l.tires)) {
        why = [P.sizes[size]];
        if (tier !== 'std') why.push(TIER_LABEL[tier]);
        if (year) why.push(ageFactor(year) < 1 ? `${year} г., по-стара кола` : `${year} г.`);
        notes.push('Окончателната цена казваме след оглед: зависи от състоянието на колата.');
        if (wheels) notes.push(`Смяната е по ${num(wheels.unit)} € на гума, без самите гуми; горната граница е с тежестите за баланс. Отделно: вентил с датчик ${num(valve)} €, плик ${num(bag)} €.`);
      } else {
        why = tireWhy(wheels);
        notes.push(`Цената е за смяната, без самите гуми: сваляне и качване, демонтаж, монтаж и баланс. Горната граница е с тежестите за баланс. Отделно: вентил с датчик ${num(valve)} €, плик за гуми ${num(bag)} €. При джанти без централен отвор балансът се плаща двойно.`);
      }
      if (has('after')) notes.push('Услугите „след оглед“ не са в сумата.');
      if (has('rim')) notes.push('Сумата е без гумите: изберете размер на джантите.');
      if (has('ask')) notes.push('Сумата е без гумите: тяхната цена ще ви кажем, когато се свържем с вас.');
    } else if (has('rim')) head = 'Изберете размер на джантите';
    else {
      head = has('after') ? 'Цена след оглед' : 'Цена по запитване';
      if (has('after')) notes.push(`За ${several ? 'тези услуги' : 'тази услуга'} казваме цена, след като видим колата.`);
      else notes.push(lines[0].vehicle === 'van'
        ? 'За ванове и бусове ще ви кажем цената, когато се свържем с вас.'
        : 'Този размер не е в ценоразписа ни. Ще ви кажем цената, когато се свържем с вас.');
    }
    $('[data-quote-price]', box).textContent = tight(head);
    $('[data-quote-why]', box).textContent = why.length ? tight(`Според: ${why.join(' · ')}`) : '';
    $('[data-quote-note]', box).textContent = tight(notes.join(' '));
  };

  const read = () => {
    rec = recognize(car.value);
    if (rec && rec.known && rec.size) picked = false; // a new known model sets its own size again
    showFound(); update();
  };
  let timer;
  car.addEventListener('input', () => { clearTimeout(timer); timer = setTimeout(read, 350); });
  car.addEventListener('change', read); // a picked suggestion
  // Enter on a computer, ✓ (or "Готово") on a phone: read the car now instead of submitting
  const go = () => {
    clearTimeout(timer);
    read();
    if (window.matchMedia('(pointer: coarse)').matches) car.blur();
    found.classList.remove('is-pulse');
    void found.offsetWidth;
    found.classList.add('is-pulse');
  };
  car.addEventListener('keydown', (e) => { if (e.key === 'Enter') { e.preventDefault(); go(); } });
  $('[data-car-go]', form).addEventListener('click', go);
  $('[data-services]', form).addEventListener('change', update);
  tires.addEventListener('change', update);
  wrap.addEventListener('change', () => { picked = true; update(); });
  form.addEventListener('reset', () => { picked = false; setTimeout(read); });
  read();

  // Computers: the form grows and shrinks with the answers, so the menu highlight below it is measured again.
  if (!phone) {
    let height = form.offsetHeight, settle;
    new ResizeObserver(() => {
      clearTimeout(settle);
      settle = setTimeout(() => {
        if (Math.abs(form.offsetHeight - height) < 40) return;
        height = form.offsetHeight;
        ScrollTrigger.refresh();
      }, 300);
    }).observe(form);
  }
  return { current: () => cur };
}

/* ───────── Mobile call bar: steps aside while the form is in use ───────── */
function initCallbar() {
  const form = $('[data-form]');
  let seen = false, focused = false;
  const set = () => document.body.classList.toggle('callbar-off', seen || focused);
  new IntersectionObserver(([e]) => { seen = e.isIntersecting; set(); }, { rootMargin: '0px 0px -12% 0px' }).observe(form);
  form.addEventListener('focusin', () => { focused = true; set(); });
  form.addEventListener('focusout', () => { focused = false; set(); });
}

/* ───────── Map: loads only on request ───────── */
function initMap() {
  const btn = $('[data-map-load]');
  btn.addEventListener('click', () => {
    const f = document.createElement('iframe');
    f.src = `https://www.google.com/maps?q=${encodeURIComponent(SITE.mapsQuery)}&output=embed`;
    f.title = 'Карта: DETAILING ROOM, Горубляне, София';
    f.loading = 'lazy';
    f.referrerPolicy = 'no-referrer-when-downgrade';
    $('[data-map]').appendChild(f);
    $('.map__ph').remove();
  });
}

// Fonts change line lengths; recalc triggers once they land.
document.fonts?.ready.then(() => ScrollTrigger.refresh());

/* ───────── Галерия „В студиото“: преглед на цял екран ───────── */
function initShots() {
  const links = $$('[data-shot]');
  const dlg = $('.lb');
  if (!links.length || !dlg || typeof dlg.showModal !== 'function') return;
  const img = $('.lb__img', dlg), cap = $('.lb__cap', dlg);
  let i = 0, opener = null;
  const show = (n) => {
    i = (n + links.length) % links.length;
    const a = links[i], t = $('img', a);
    img.src = a.getAttribute('href');
    img.alt = t.alt;
    const c = $('.shots__cap', a);
    cap.textContent = $('b', c).textContent + ' · ' + $('span', c).textContent.replace(/\s*·\s*$/, '').replace(/·\s*(?=\d)/, '· ');
  };
  links.forEach((a, n) => a.addEventListener('click', (e) => {
    e.preventDefault();
    opener = a;
    show(n);
    dlg.showModal();
    document.body.style.overflow = 'hidden';
  }));
  $('.lb__prev', dlg).addEventListener('click', () => show(i - 1));
  $('.lb__next', dlg).addEventListener('click', () => show(i + 1));
  $('.lb__close', dlg).addEventListener('click', () => dlg.close());
  dlg.addEventListener('click', (e) => { if (e.target === dlg || e.target.classList.contains('lb__fig')) dlg.close(); });
  dlg.addEventListener('keydown', (e) => {
    if (e.key === 'ArrowLeft') show(i - 1);
    else if (e.key === 'ArrowRight') show(i + 1);
  });
  let x0 = null;
  dlg.addEventListener('touchstart', (e) => { x0 = e.touches[0].clientX; }, { passive: true });
  dlg.addEventListener('touchend', (e) => {
    if (x0 === null) return;
    const dx = e.changedTouches[0].clientX - x0; x0 = null;
    if (Math.abs(dx) > 50) show(dx < 0 ? i + 1 : i - 1);
  });
  dlg.addEventListener('close', () => {
    document.body.style.overflow = '';
    opener?.focus({ preventScroll: true });
  });
}
