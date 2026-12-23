import * as THREE from 'three';
import { GLTFLoader } from '../vendor/GLTFLoader.js';
import { MeshoptDecoder } from '../vendor/meshopt_decoder.module.js';
import { SHOP, PRODUCTS, SETS, setFull, setPrice } from './config.js';
import { createCity, CITY_TEX } from './city.js';
import { createPost } from './post.js';
import * as sound from './sound.js';
import { createStore, V } from './store.js';
import * as cart from './cart.js';

const $ = s => document.querySelector(s), $$ = s => [...document.querySelectorAll(s)];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)), lerp = (a, b, t) => a + (b - a) * t;
const ease = t => Math.min(1, t * t * t * (t * (t * 6 - 15) + 10)), outCubic = t => 1 - (1 - t) ** 3;
const calm = matchMedia('(prefers-reduced-motion: reduce)').matches, coarse = matchMedia('(pointer: coarse)').matches;
const mobile = coarse && Math.min(screen.width, screen.height) < 900;
const params = new URLSearchParams(location.search);
const store_ = { get: k => { try { return sessionStorage.getItem(k); } catch { return null; } }, set: (k, v) => { try { sessionStorage.setItem(k, v); } catch { /* частен режим */ } } };

document.documentElement.classList.toggle('coarse', coarse);
const STATIONS = ['vhod', 'tshirts', 'pants', 'tracksuits', 'probna', 'kasa'];
let mode = 'load', view = { w: innerWidth, h: innerHeight, portrait: false };

/* ------------------------------------------------ без WebGL: обикновен каталог */
function fallback(err) {
  if (err) console.error(err);
  document.body.className = 'flat'; document.body.dataset.mode = 'flat'; $$('.stop').forEach(e => { e.inert = false; }); $('#loader')?.remove(); mode = 'flat';
  cart.init({ onBuy: () => openCheckout(), onChange: () => {} });
}

/* ------------------------------------------------ зареждане */
const lost = { get() { try { return +sessionStorage.getItem('syla-lost') || 0; } catch { return 9; } }, set(n) { try { sessionStorage.setItem('syla-lost', n); } catch {} } };
const drops = lost.get(), lite = drops === 1 || params.has('lite');
let renderer;
try { if (drops > 1 && drops < 9) { lost.set(0); throw new Error('видеопаметта не стига'); } renderer = new THREE.WebGLRenderer({ canvas: $('#scene'), antialias: true, powerPreference: 'high-performance' }); } catch (e) { fallback(e); }
if (renderer) boot().catch(fallback);

async function loadAll() {
  const names = ['tee_f', 'tee_b', 'sweat_f', 'sweat_b', 'jacket_f', 'jacket_b', 'track_f', 'track_b', 'beanie', 'look1', 'look2', 'look1_f', 'look1_b', 'look2_f', 'look2_b', 'logo', 'syla', 'decals', 'fir', 'concrete', 'plaster', 'floor', 'asphalt', 'gL', 'gR', 'gP', 'gQ', ...CITY_TEX.map(n => 'city/' + n), 'city/cars', 'city/iron1', 'city/iron2', 'lm_shell', 'lm_fix', 'lm_street'];
  const tiled = new Set(['concrete', 'plaster', 'floor', 'asphalt']), graf = n => /^g[LRPQ]$/.test(n); let done = 0; const total = names.length + 5;
  const step = () => { done++; const k = done / total; $('#bar').style.transform = `scaleX(${k})`; $('#loader').style.setProperty('--k', k); $('#pct').textContent = Math.round(k * 100) + '%'; };
  const aniso = Math.min(8, renderer.capabilities.getMaxAnisotropy()), tex = {};
  const raw = n => tiled.has(n) || graf(n) || n.startsWith('city/') || n === 'decals' || n.startsWith('lm_');       // тези ползват UV директно от glTF (начало горе)
  const cap = n => lite ? 1024 : !mobile ? 9999 : n.startsWith('lm_') || n === 'decals' ? 1536 : n === 'beanie' || n === 'city/cars' ? 1024 : 9999;   // телефонът пази памет
  const shrink = async (img, n) => { const k = cap(n) / Math.max(img.width, img.height); if (k >= 1) return img; const o = await createImageBitmap(img, { resizeWidth: Math.round(img.width * k), resizeHeight: Math.round(img.height * k), resizeQuality: 'high', premultiplyAlpha: 'none' }); img.close(); return o; };
  const image = async n => {
    for (let a = 0; ; a++) try { const r = await fetch(`img/${n}${mobile && CITY_TEX.includes(n.slice(5)) ? '_s' : ''}.webp`); if (!r.ok) throw new Error(n + ' ' + r.status); const b = await r.blob(); try { return { img: await shrink(await createImageBitmap(b, { imageOrientation: raw(n) ? 'none' : 'flipY', premultiplyAlpha: 'none' }), n), flip: false }; } catch { const i = new Image(); i.src = URL.createObjectURL(b); await i.decode(); return { img: i, flip: !raw(n) }; } } catch (e) { if (a > 1) throw e; await new Promise(r => setTimeout(r, 400 * (a + 1))); }
  };
  const jobs = names.map(async n => { const { img, flip } = await image(n); const t = new THREE.Texture(img); t.flipY = flip; t.colorSpace = tiled.has(n) || n.startsWith('city/iron') ? THREE.NoColorSpace : THREE.SRGBColorSpace; if (tiled.has(n) || graf(n) || n.startsWith('city/iron')) t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = n.startsWith('lm_') ? 1 : aniso; if (n.startsWith('lm_')) t.channel = 1; t.needsUpdate = true; tex[n] = t; step(); });
  // моделите пътуват като текст (base64 в JSON), защото не всеки хостинг сервира .glb и .bin
  const get = async (f, a = 0) => { try { const r = await fetch(f); if (!r.ok) throw new Error(f + ' ' + r.status); return await r.json(); } catch (e) { if (a > 1) throw e; await new Promise(r => setTimeout(r, 400 * (a + 1))); return get(f, a + 1); } };
  const bin = async f => { const s = atob((await get(f)).b64), u = new Uint8Array(s.length); for (let i = 0; i < u.length; i++) u[i] = s.charCodeAt(i); return u.buffer; };
  const model = f => bin(f).then(b => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b, '')).then(g => (step(), g)), json = f => get(f).then(p => (step(), p));
  const [gltf, cityGltf, places, meta, extra] = await Promise.all([model('models/store_glb.json'), model('models/city_glb.json'), json('models/place.json'), json('models/city.json'), bin('models/extra_bin.json').then(b => (step(), unpack(b))), ...jobs]);
  return { tex, gltf, cityGltf, places, meta, extra };
}

function unpack(buf) {                                  // хората и хвърлените дрехи
  const n = new DataView(buf).getUint32(0, true), H = JSON.parse(new TextDecoder().decode(new Uint8Array(buf, 4, n))), o = 4 + n, out = {}; const f = (T, [a, c], k) => { const q = new T(buf, o + a, c), r = new Float32Array(c); for (let i = 0; i < c; i++) r[i] = q[i] / k; return r; };
  for (const k in H) { const e = H[k]; out[k] = { p: f(Int16Array, e.p, 16000), uv: f(Uint16Array, e.uv, 65535), i: new Uint16Array(buf, o + e.i[0], e.i[1]), feet: e.feet }; if (e.f) { out[k].f = f(Int16Array, e.f, 16000); out[k].ao = f(Uint8Array, e.ao, 200); } } return out;
}
function glowTexture() { const c = document.createElement('canvas'); c.width = c.height = 128; const x = c.getContext('2d'), g = x.createRadialGradient(64, 64, 0, 64, 64, 64); for (let i = 0; i <= 16; i++) { const t = i / 16; g.addColorStop(t, `rgba(255,255,255,${(Math.pow(1 - t, 2.6)).toFixed(4)})`); } x.fillStyle = g; x.fillRect(0, 0, 128, 128); return new THREE.CanvasTexture(c); }

let scene, camera, shop, city, post, uniforms, held = null, pr = 1;
const pose = { pos: new THREE.Vector3(), look: new THREE.Vector3(), fov: 50, roll: 0, sx: 0, sy: 0 };
const pointer = { x: 0, y: 0, sx: 0, sy: 0, inside: false, down: null };

async function boot() {
  const fonts = Promise.all(['italic 900 40px "Sofia Sans Extra Condensed"', '600 20px "Sofia Sans"'].map(f => document.fonts.load(f, 'АбвAbc€').catch(() => 0)));
  const { tex, gltf, cityGltf, places, meta, extra } = await loadAll(); await fonts;
  renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.35; renderer.setClearColor(0x090507);
  scene = new THREE.Scene(); camera = new THREE.PerspectiveCamera(50, 1, .05, 1200); camera.rotation.order = 'YXZ';
  uniforms = { t: { value: 0 }, px: { value: 800 } }; const glow = glowTexture();
  shop = await createStore({ gltf, extra, places, tex, glow, uniforms, mobile, renderer }); if (calm) shop.sway.uAmp.value = 0;
  city = await createCity({ gltf: cityGltf, meta, tex, glow, uniforms, mobile, renderer, streetGroup: shop.street }); post = createPost(renderer);
  scene.add(shop.root, city.group);
  pr = Math.min(devicePixelRatio || 1, lite ? 1.25 : mobile ? 1.75 : 2); resize(); addEventListener('resize', resize);
  cart.init({ onBuy: buy, onChange: onCart }); bindUI();
  // всичко се подготвя преди първия кадър, за да няма насичане после
  for (const t of Object.values(tex)) renderer.initTexture(t);
  city.group.visible = false; shop.captureReflections(scene); city.group.visible = true;
  shop.looks.look1.visible = shop.looks.look2.visible = shop.dim.visible = true; await renderer.compileAsync(scene, camera); pose.pos.copy(V(0, 1, 1.6)); pose.look.copy(V(0, 12, 1.5)); applyCamera(0); renderer.render(scene, camera); shop.dim.visible = false; showLook('red');
  flight(.1); applyCamera(0); city.update(camera, 0); city.mirror(scene, camera, view.w, view.h); draw(.5);
  for (const t of Object.values(tex)) t.image?.close?.();                                    // вече са във видеопаметта
  // при загубена видеопамет: веднъж по-лека версия, после каталогът без 3D, никога безкрайно презареждане
  renderer.domElement.addEventListener('webglcontextlost', e => { e.preventDefault(); lost.set(lost.get() + 1); location.reload(); });
  setTimeout(() => lost.set(0), 90000);
  history.scrollRestoration = 'manual'; const hash = STATIONS.indexOf(location.hash.slice(1));
  $('#loader').classList.add('gone'); setTimeout(() => $('#loader')?.remove(), 900);
  if (hash > 0) { enterWalk(); jump(hash, true); } else if (calm || (store_.get('syla-in') && !params.has('intro'))) enterWalk(true); else startIntro();
  last = performance.now(); renderer.setAnimationLoop(frame);
  if (params.has('debug')) window.__syla = { shop, pose, scene, camera, renderer, city, jump, goFitting, openProduct, get mode() { return mode; }, draw, get pr() { return pr; }, set time(t) { introT = t; flightJump = true; }, set speed(v) { introSpeed = v; }, get time() { return introT; } };
}

function resize() {
  const w = innerWidth, h = innerHeight; if (coarse && view.ready && w === view.w && Math.abs(h - view.h) < 130) return;   // лентата на браузъра не мести кадъра
  view = { w, h: coarse ? Math.max(h, $('#lvh').offsetHeight) : h, portrait: w / h < .85, ready: true };
  renderer.setPixelRatio(pr); renderer.setSize(view.w, view.h, false); renderer.domElement.style.height = view.h + 'px'; camera.aspect = view.w / view.h; uniforms.px.value = view.h * pr; computeShift();
}

/* ------------------------------------------------ интро: скок от покрив, люлеене между сградите, приземяване пред витрината */
const KEYS = [ // време, позиция (x, y, z). Погледът следва посоката на летене.
  [0, -75.5, -262, 88], [1.0, -72, -254, 86], [1.9, -64.5, -238, 66], [2.8, -60.5, -212, 26], [3.45, -58.4, -186, 4.6], [3.95, -58.6, -165, 3.5], [4.7, -61.5, -138, 15.5], [5.35, -64.6, -118, 21],
  [5.95, -67.6, -100, 14.5], [6.5, -68.4, -87.5, 9.0], [7.1, -60, -80.6, 6.2], [7.8, -37, -85.5, 3.3], [8.4, -9, -92, 10.5], [9.05, 16, -93.2, 18.5], [9.75, 42, -91.8, 12.5],
  [10.35, 58.2, -82, 5.2], [10.95, 62.2, -61, 3.4], [11.6, 63.2, -38, 10.5], [12.2, 59.5, -18.5, 13.2], [12.8, 45, -9.2, 8.2], [13.5, 24, -8.6, 3.1], [14.2, 8.2, -10.6, 2.1], [14.9, .7, -10.1, 1.58], [15.5, 0, -9.3, 1.63],
  [16.3, 0, -8.2, 1.62], [17.4, 0, -3.0, 1.64], [18.4, 0, .1, 1.65], [19.2, 0, 1.15, 1.65]];
const KT = KEYS.map(k => k[0]), KP = KEYS.map(k => V(k[1], k[2], k[3])), END = KT.at(-1);
const KM = KP.map((p, k) => (k === 0 || k === KP.length - 1) ? new THREE.Vector3() : (() => { const h0 = KT[k] - KT[k - 1], h1 = KT[k + 1] - KT[k], a = p.clone().sub(KP[k - 1]).divideScalar(h0), b = KP[k + 1].clone().sub(p).divideScalar(h1); return a.multiplyScalar(h1).addScaledVector(b, h0).divideScalar(h0 + h1); })());
function hermite(t, out) { t = clamp(t, 0, END); let i = 0; while (i < KT.length - 2 && t > KT[i + 1]) i++; const h = KT[i + 1] - KT[i], s = (t - KT[i]) / h, s2 = s * s, s3 = s2 * s; return out.copy(KP[i]).multiplyScalar(2 * s3 - 3 * s2 + 1).addScaledVector(KM[i], (s3 - 2 * s2 + s) * h).addScaledVector(KP[i + 1], -2 * s3 + 3 * s2).addScaledVector(KM[i + 1], (s3 - s2) * h); }
const SHOPLOOK = [[0, [-50, -120, 6]], [1.2, [-55, -170, 10]], [2.2, null], [13.7, null], [14.6, [-1.5, 0, 2.6]], [15.6, [0, 0, 2.85]], [16.4, [0, 0, 2.6]], [17.4, [0, 6, 1.75]], [18.4, [0, 11, 1.55]], [19.2, [0, 12, 1.5]]];
let introT = 0, introSpeed = 1, flightJump = true, speedK = 0; const tmp = new THREE.Vector3(), tmp2 = new THREE.Vector3(), dirA = new THREE.Vector3(), dirB = new THREE.Vector3(), dirC = new THREE.Vector3();
function startIntro() { mode = 'intro'; computeShift(); introT = 0; introSpeed = 1; flightJump = true; landed = false; lock(true); scrollTo(0, 0); document.body.dataset.mode = 'intro'; }
const aim = (T, out) => { let i = 0; while (i < SHOPLOOK.length - 2 && T > SHOPLOOK[i + 1][0]) i++; const d = e => e[1] ? tmp.copy(V(...e[1])).sub(pose.pos).normalize().clone() : (hermite(T + .42, tmp), hermite(T + .04, tmp2), tmp.sub(tmp2).normalize().clone()); const [A, B] = [SHOPLOOK[i], SHOPLOOK[i + 1]], a = d(A), b = d(B), k = ease(clamp((T - A[0]) / (B[0] - A[0]))); return out.copy(a).lerp(b, k).normalize(); };
function flight(T, dt = 0) {
  hermite(T, pose.pos); hermite(T + .12, dirA); hermite(T - .12, dirB); const vel = dirA.clone().sub(dirB).divideScalar(.24), acc = dirA.add(dirB).addScaledVector(pose.pos, -2).divideScalar(.0144), v = vel.length();
  aim(T, dirC); if (T > 2.2 && T < 14) { dirC.y = dirC.y * .82 - .02; dirC.normalize(); }
  const right = tmp2.set(-dirC.z, 0, dirC.x).normalize(), side = right.dot(acc); const bank = T > 14.6 ? 0 : clamp(-side / 46, -.62, .62) + (T > 1.4 && T < 14 ? Math.sin(T * 1.9) * .05 : 0);
  const k = flightJump || !dt ? 1 : 1 - Math.exp(-dt * 6.5); pose.roll = lerp(pose.roll, bank, k); speedK = lerp(speedK, clamp((v - 9) / 34), k); flightJump = false;
  pose.look.copy(pose.pos).addScaledVector(dirC, 10); if (T > 15.02 && T < 15.7) pose.pos.y -= Math.sin((T - 15.02) / .68 * Math.PI) * .24;                                  // приклякане при приземяване
  const base = view.portrait ? 74 : 62; pose.fov = lerp(base + 19 * speedK, stationFov(), ease(clamp((T - 14.2) / 2.2))); if (speedK > .3) { const q = uniforms.t.value; pose.look.y += Math.sin(q * 17) * .035 * speedK; pose.look.x += Math.sin(q * 13.3) * .03 * speedK; }
}
let landed = false;
function introStep(dt) {
  introT += dt * introSpeed; const T = Math.min(introT, END); flight(T, dt); shop.setDoor(ease(clamp((T - 15.9) / 1.3))); sound.wind(speedK); if (T > 15.05 && !landed) { landed = true; sound.thud(); }
  if (introT >= END) enterWalk(true);
}
function enterWalk(top) { mode = 'walk'; computeShift(); pose.roll = 0; speedK = 0; sound.wind(0); store_.set('syla-in', '1'); shop.setDoor(1); document.body.dataset.mode = 'walk'; lock(false); if (top) scrollTo(0, 0); prog = progT = readScroll(); }

/* ------------------------------------------------ разходка със скрол */
const stationFov = () => view.portrait ? 66 : clamp(50 + (1.5 - view.w / view.h) * 14, 46, 62);
const walkKeys = () => { const p = view.portrait; return [
  { a: [[0, 1.15, 1.65], [0, 12, 1.5]], b: [[0, 2.0, 1.63], [0, 12, 1.48]] },
  { a: [[p ? .55 : .35, p ? 5.02 : 5.35, 1.5], [-3.3, p ? 5.02 : 5.55, 1.52]], b: [[p ? .55 : .35, p ? 6.38 : 5.95, 1.5], [-3.3, p ? 6.38 : 5.9, 1.52]] },
  { a: [[p ? -.5 : -.3, p ? 9.45 : 10.0, 1.45], [3.3, p ? 9.45 : 10.2, 1.44]], b: [[p ? -.5 : -.3, p ? 11.35 : 10.8, 1.45], [3.3, p ? 11.35 : 10.6, 1.44]] },
  { a: [[p ? .7 : .95, p ? 13.6 : 14.7, 1.45], [-3.3, p ? 13.6 : 14.9, p ? 1.3 : 1.5]], b: [[p ? .7 : .95, p ? 16.4 : 15.3, 1.45], [-3.3, p ? 16.4 : 15.1, p ? 1.3 : 1.5]] },
  { a: [[p ? .2 : .5, 16.2, 1.58], [6, 16.2, 1.36]], b: [[p ? .9 : 1.2, 16.2, 1.58], [6, 16.2, 1.36]] },
  { a: [[0, p ? 14.9 : 15.7, 1.72], [0, 19.8, 1.55]], b: [[0, p ? 15.3 : 16.2, 1.72], [0, 19.8, 1.5]] }]; };
let prog = 0, progT = 0, station = -1;
const secH = () => $('#tshirts').offsetTop - $('#vhod').offsetTop || innerHeight * 1.5;
const readScroll = () => clamp(scrollY / secH(), 0, STATIONS.length - 1 + .4);
const P = { pos: new THREE.Vector3(), look: new THREE.Vector3() };
function walkPose(s, out = P) {
  const K = walkKeys(), i = Math.min(Math.floor(s), K.length - 1), f = s - i, A = K[i], hold = .4;
  if (f <= hold || i === K.length - 1) { const k = clamp(f / hold); out.pos.copy(V(...A.a[0])).lerp(V(...A.b[0]), k); out.look.copy(V(...A.a[1])).lerp(V(...A.b[1]), k); return out; }
  const B = K[i + 1], k = ease((f - hold) / (1 - hold)), k2 = ease(clamp((f - hold) / (1 - hold) * 1.06)); const p0 = V(...A.b[0]), p1 = V(...B.a[0]); out.pos.copy(p0).lerp(p1, k);
  // погледът се завърта през края на магазина, а не през стената
  const d0 = V(...A.b[1]).sub(p0), d1 = V(...B.a[1]).sub(p1), l0 = d0.length(), l1 = d1.length(); const y0 = Math.atan2(d0.x, -d0.z), y1 = Math.atan2(d1.x, -d1.z), e0 = Math.asin(d0.y / l0), e1 = Math.asin(d1.y / l1); const y = lerp(y0, y1, k2), e = lerp(e0, e1, k2), l = lerp(l0, l1, k2);
  out.look.set(Math.sin(y) * Math.cos(e), Math.sin(e), -Math.cos(y) * Math.cos(e)).multiplyScalar(l).add(out.pos); return out;
}
function setStation(s) { const i = clamp(Math.floor(s + .32), 0, STATIONS.length - 1), f = s - i; const show = f > -.2 && f < .62; const id = show ? i : -1; if (id === station) return; station = id;
  $$('.stop').forEach((e, k) => { e.classList.toggle('on', k === id); e.inert = k !== id; }); $$('nav [data-go]').forEach(b => b.toggleAttribute('aria-current', +b.dataset.go === i)); }
let auto = null;
function jump(i, instant) { const y = $('#' + STATIONS[i]).offsetTop + (i ? secH() * .06 : 0); if (instant || calm) { scrollTo(0, y); progT = prog = readScroll(); auto = null; return; } auto = { i, a: scrollY, b: y, t: 0, d: clamp(.9 + Math.abs(y - scrollY) / secH() * .45, 1.1, 2.6) }; }
const lock = on => document.documentElement.classList.toggle('lock', on);

/* ------------------------------------------------ камера при касата и съблекалнята */
let trip = null;
function travel(pos, look, fov, dur, via, done) {
  const dir = pose.look.clone().sub(pose.pos).normalize().multiplyScalar(3).add(pose.pos);
  const pts = [pose.pos.clone(), ...via.map(v => V(...v)), pos]; const curve = new THREE.CatmullRomCurve3(pts, false, 'centripetal');
  trip = { curve: pts.length > 2 ? curve : new THREE.LineCurve3(pts[0], pos), look0: dir, look1: look, f0: pose.fov, f1: fov, t: 0, d: calm ? .01 : dur, done };
}
function tripStep(dt) {
  trip.t += dt / trip.d; const k = ease(clamp(trip.t)); trip.curve.getPointAt(k, pose.pos);
  const p0 = trip.curve.getPointAt(0), p1 = trip.curve.getPointAt(1), d0 = trip.look0.clone().sub(p0), d1 = trip.look1.clone().sub(p1); const y0 = Math.atan2(d0.x, -d0.z); let y1 = Math.atan2(d1.x, -d1.z); while (y1 - y0 > Math.PI) y1 -= 2 * Math.PI; while (y1 - y0 < -Math.PI) y1 += 2 * Math.PI;
  const l0 = d0.length(), l1 = d1.length(), y = lerp(y0, y1, k), e = lerp(Math.asin(d0.y / l0), Math.asin(d1.y / l1), k), l = lerp(l0, l1, k); pose.look.set(Math.sin(y) * Math.cos(e), Math.sin(e), -Math.cos(y) * Math.cos(e)).multiplyScalar(l).add(pose.pos); pose.fov = lerp(trip.f0, trip.f1, k);
  if (trip.t >= 1) { const d = trip.done; trip = null; d?.(); }
}

/* ------------------------------------------------ отместване на кадъра встрани от отворен панел */
const shift = { x: 0, y: 0, w: 1, h: 1 };
function computeShift() {
  const el = $('.panel.open'); if (!el) { Object.assign(shift, { x: 0, y: mode === 'intro' || mode === 'load' ? 0 : view.h * (view.portrait ? .115 : .05), w: view.w, h: view.h }); return; }
  const w = el.offsetWidth, h = el.offsetHeight; if (w < view.w * .8) Object.assign(shift, { x: w / 2, y: 0, w: view.w - w, h: view.h }); else Object.assign(shift, { x: 0, y: (h - 40) / 2, w: view.w, h: view.h - h - 56 });
}

/* ------------------------------------------------ избрана дреха */
const slots = { red: ['tee', 'sweat'], black: ['jacket', 'track'] };
function buildHeld(ids) { const g = new THREE.Group(); let H = 0, W = 0; ids.forEach((id, i) => { const m = shop.garment(id, true), s = shop.size(id); const drop = ids.length > 1 && i ? (ids[0] === 'tee' ? .71 : .70) : 0; m.position.y = -drop; m.position.z = i ? -.025 : 0; g.add(m); H = Math.max(H, drop + s.y); W = Math.max(W, s.x); }); g.children.forEach(m => m.position.y += H / 2); g.userData = { H, W, ids }; return g; }
function takeHeld(ids, from) {
  const g = buildHeld(ids), o = { g, ids, k: 0, yaw: 0, yawT: 0, vy: 0, from: null, to: null, src: from };
  if (from) { const q = new THREE.Quaternion(), p = new THREE.Vector3(); from[0].pivot.updateWorldMatrix(true, true); from[0].g.getWorldPosition(p); from[0].g.getWorldQuaternion(q); const k0 = from[0].k || 1, f = new THREE.Vector3(0, g.userData.H / 2 * k0, 0); p.sub(f); o.s0 = k0; o.from = { p, q }; if (Math.abs(from[0].yaw) > 1.6 && from[0].rail) { o.yaw = o.yawT = Math.PI; q.multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), -Math.PI)); } from.forEach(i => i.pivot.visible = false); }
  scene.add(g); return o;
}
function dropHeld() { if (!held) return; held.src?.forEach(i => i.pivot.visible = true); scene.remove(held.g); held = null; }
const qy = new THREE.Quaternion(), yAx = new THREE.Vector3(0, 1, 0), hp = new THREE.Vector3(), hq = new THREE.Quaternion();
function heldStep(dt, t) {
  const h = held, { H, W } = h.g.userData; h.k = Math.min(1, h.k + dt / (calm ? .01 : .85));
  if (!drag) { h.yaw += (h.yawT - h.yaw) * (1 - Math.exp(-dt * 6)); }
  const tan = Math.tan(pose.fov * Math.PI / 360), dist = Math.max(H / (2 * tan * .80 * shift.h / view.h), W / (2 * tan * camera.aspect * .84 * shift.w / view.w), .6);
  camera.getWorldDirection(tmp); hp.copy(camera.position).addScaledVector(tmp, dist); hq.copy(camera.quaternion).multiply(qy.setFromAxisAngle(yAx, h.yaw + (calm ? 0 : Math.sin(t * .9) * .05)));
  let k = outCubic(h.k), s = 1;
  if (h.from) { h.g.position.copy(h.from.p).lerp(hp, k); h.g.quaternion.copy(h.from.q).multiply(qy.setFromAxisAngle(yAx, h.yaw)).slerp(hq, k); s = lerp(h.s0 || 1, 1, k); } else { h.g.position.copy(hp); h.g.quaternion.copy(hq); s = lerp(.85, 1, k); }
  if (h.to) { h.lk = clamp((h.lk ?? 0) + dt / h.to.d); const a = ease(clamp((h.lk - .45) / .55)); h.g.position.lerp(h.to.p, a); h.g.position.y += Math.sin(a * Math.PI) * .12; h.g.quaternion.slerp(h.to.q, a); s = lerp(s, h.to.s, a); }
  h.g.scale.setScalar(s);
  const dim = shop.dim; h.dim = lerp(h.dim ?? 0, h.to ? 0 : .72, 1 - Math.exp(-dt * 5)); dim.visible = h.dim > .01; dim.material.uniforms.o.value = h.dim;
}

let current = null; // { set, part }
function openProduct(set, part, item) {
  if (mode !== 'walk' && mode !== 'inspect' && mode !== 'flat') return; document.body.classList.remove('side'); current = { set, part }; const ids = part === 'set' ? SETS[set].items : [part];
  fillProduct(); openPanel('#product'); if (mode === 'flat') return;
  sound.hanger();
  dropHeld(); const src = item ? (item.set ? shop.stock.filter(s => s.set === item.set && ids.includes(s.p)) : [item]) : null; held = takeHeld(ids, src?.length ? src : null); mode = 'inspect'; document.body.dataset.mode = 'inspect'; lock(true); tip(null); syncFlip();
}
function fillProduct() {
  const { set, part } = current, S = SETS[set], isSet = part === 'set', p = PRODUCTS[part];
  $('#p-name').textContent = isSet ? S.name : p.name; $('#p-price').textContent = (isSet ? setPrice(set) : p.price) + ' €'; $('#p-old').textContent = isSet ? setFull(set) + ' €' : ''; $('#p-old').hidden = !isSet;
  $('#p-text').textContent = isSet ? `${PRODUCTS[S.items[0]].name} и ${PRODUCTS[S.items[1]].name.toLowerCase()}. Заедно излизат ${SHOP.bundleDiscount} € по-евтино.` : p.text;
  $('#p-parts').innerHTML = [...S.items, 'set'].map(id => `<button type="button" data-part="${id}" aria-pressed="${id === part}"><span>${id === 'set' ? 'Комплект' : id === 'tee' ? 'Тениска' : id === 'jacket' ? 'Горнище' : 'Долнище'}</span><b>${id === 'set' ? setPrice(set) : PRODUCTS[id].price} €</b></button>`).join('');
  $('#p-shot').innerHTML = (isSet ? S.items : [part]).map(id => `<img src="img/th_${PRODUCTS[id].front}.webp" alt="${PRODUCTS[id].name}">`).join('');
}
function openPanel(sel) { $$('.panel.open').forEach(p => p.classList.remove('open')); const p = $(sel); p.inert = false; p.classList.add('open'); p.scrollTop = 0; p.querySelector('h2')?.focus({ preventScroll: true }); if (mode !== 'flat') computeShift(); else document.body.classList.add('modal'); }
function closePanels() { $$('.panel').forEach(p => { p.classList.remove('open'); p.inert = true; }); if (mode !== 'flat') computeShift(); document.body.classList.remove('modal'); }
function closeProduct() { closePanels(); dropHeld(); shop.dim.visible = false; mode = 'walk'; document.body.dataset.mode = 'walk'; lock(false); }

/* ------------------------------------------------ каса */
const layK = () => view.portrait ? .84 : .92;
const counter = new THREE.Group(); let settle = null;
function layCounter() {
  counter.clear(); const L = cart.pieces(), n = L.length, P_ = view.portrait, gap = Math.min(P_ ? .50 : .70, (P_ ? .95 : 1.75) / Math.max(1, n - (P_ ? 1 : .4)));
  L.forEach((id, i) => { const g = shop.laid(id), k = layK(), x = (P_ ? 0 : .06) + (i - (n - 1) / 2) * gap; g.scale.setScalar(k); g.rotation.y = [.10, -.22, .30, -.12, .18][i]; g.position.copy(V(x, 19.40 - (i % 2) * .03, 1.056 + i * (n > 2 ? .035 : .012))); g.userData.slot = i; g.userData.m.value = 1; counter.add(g); });
}
function onCart(c) { shop?.till(c.total, c.count); if (shop) layCounter(); }
const cashCam = () => view.portrait ? [V(0, 17.75, 2.45), V(0, 19.45, .95)] : [V(0, 17.8, 2.2), V(0, 19.5, .92)];
function openCheckout(done) {
  openPanel('#checkout'); if (mode === 'flat') { done?.(); return; }
  const was = mode; mode = 'checkout'; document.body.dataset.mode = 'checkout'; lock(true); const [p, l] = cashCam(), z = -pose.pos.z, far = Math.abs(17.5 - z); const d = clamp(1.1 + far * .13, 1.3, 2.7);
  travel(p, l, view.portrait ? 60 : 50, d, was === 'fitting' ? [[3.2, 16.2, 1.62], [1.0, 16.4, 1.85]] : far > 5 ? [[0, z + far * .45, 1.7]] : [], done); return d;
}
function buy(ids, size) {
  if (mode === 'flat') { openCheckout(); return; }
  if (!held) { layCounter(); openCheckout(); return; }
  layCounter(); const g = held; g.src?.forEach(i => i.pivot.visible = true); g.src = null; const mine = counter.children.slice(-ids.length); mine.forEach(m => m.visible = false); const d = openCheckout(() => { mine.forEach(m => { m.visible = true; m.userData.m.value = calm ? 1 : 0; }); settle = calm ? null : { mine, t: 0 }; sound.drop(); dropHeld(); }) || 1;
  const m = mine[0], q_ = m.quaternion.clone().multiply(new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(1, 0, 0), -Math.PI / 2)); g.to = { p: m.position.clone().add(new THREE.Vector3(0, .02, 0)), q: q_, s: layK(), d }; g.yawT = 0;
}
function closeCheckout() { closePanels(); if (mode === 'flat') return; const s = STATIONS.length - 1; jump(s, true); walkPose(prog); travel(P.pos.clone(), P.look.clone(), stationFov(), 1.2, [], () => { mode = 'walk'; document.body.dataset.mode = 'walk'; lock(false); }); }

/* ------------------------------------------------ съблекалня */
let look = 'red', turn = 0, turnT = 0, dragLook = 0;
function showLook(id) { look = id; for (const k in SETS) shop.looks[SETS[k].look].visible = k === id; $$('#fitting [data-look]').forEach(b => b.setAttribute('aria-pressed', b.dataset.look === id)); $('#f-price').textContent = setPrice(id) + ' €'; $('#f-old').textContent = setFull(id) + ' €'; }
function goFitting(id = look) {
  if (mode === 'flat') return; dropHeld(); shop.dim.visible = false; closePanels(); showLook(id); turn = turnT = 0; side = flickTo = false; flickT = 1; shop.showSide(false); setSide(false); mode = 'fitting'; document.body.dataset.mode = 'fitting'; lock(true); openPanel('#fitting');
  const z = -pose.pos.z, far = Math.abs(16.2 - z); travel(V(view.portrait ? 4.45 : 4.98, 16.2, 1.42), V(7.7, 16.2, view.portrait ? 1.08 : 1.04), view.portrait ? 60 : 44, clamp(1.6 + far * .12, 1.8, 3), far > 3 ? [[.4, z + (16.2 - z) * .6, 1.6], [2.2, 16.15, 1.6]] : [[2.4, 16.2, 1.6]]);
}
let side = false, flickTo = false, flickT = 1;
function setSide(back) { back = !!back; if (back !== flickTo) { flickTo = back; flickT = 0; sound.click(); if (calm) { side = back; shop.showSide(back); flickT = 1; } } $('#f-turn').textContent = back ? 'Виж отпред' : 'Виж гърба'; $('#f-turn').dataset.back = back ? 1 : ''; }
function figureStep(dt, t) {
  if (!drag) { turnT = 0; turn += (turnT - turn) * (1 - Math.exp(-dt * 4)); }
  if (flickT < 1) { flickT = Math.min(1, flickT + dt / .62); if (flickT > .42 && side !== flickTo) { side = flickTo; shop.showSide(side); turn = side ? .30 : -.30; } }
  const f = flickT, dark = f >= 1 ? 1 : f < .42 ? (f % .14 > .07 ? .12 : .75) * (1 - f / .42) : clamp((f - .42) / .5) * (f % .16 > .11 ? .55 : 1); shop.lookLight(dark); shop.spin.rotation.y = turn + (calm ? 0 : Math.sin(t * .37) * .05);
}
function leaveFitting() { closePanels(); jump(4, true); walkPose(prog); travel(P.pos.clone(), P.look.clone(), stationFov(), 1.5, [[2.6, 16.2, 1.6]], () => { mode = 'walk'; document.body.dataset.mode = 'walk'; lock(false); }); }

/* ------------------------------------------------ посочване и плъзгане */
const ray = new THREE.Raycaster(), ndc = new THREE.Vector2(); let hover = null, drag = null, swipe = 0;
const onUI = e => e.target.closest?.('a,button,input,select,textarea,label,.panel,header');
function hit(x, y) { ndc.set(x / view.w * 2 - 1, 1 - y / view.h * 2); ray.setFromCamera(ndc, camera); return ray.intersectObjects(shop.pick, false).find(i => i.distance < 7)?.object.userData.item || null; }
const itemLabel = i => i.set ? SETS[i.set === 1 ? 'red' : 'black'].name : PRODUCTS[i.p].name + (i.back ? ', гърбът' : ', отпред');
function tip(i, x, y) { const el = $('#tip'); if (!i) { el.classList.remove('on'); document.body.style.cursor = ''; return; } el.textContent = itemLabel(i); el.style.transform = `translate(${clamp(x, 90, view.w - 90)}px,${y - 26}px)`; el.classList.add('on'); document.body.style.cursor = 'pointer'; }
function bindUI() {
  scene.add(counter); layCounter();
  addEventListener('pointermove', e => { pointer.x = e.clientX / view.w * 2 - 1; pointer.y = e.clientY / view.h * 2 - 1; pointer.cx = e.clientX; pointer.cy = e.clientY; pointer.inside = e.pointerType === 'mouse' && !onUI(e);
    if (drag) { const dx = e.clientX - drag.x; drag.x = e.clientX; drag.moved += Math.abs(dx); const r = dx / Math.min(view.w, 700) * 4.2; if (mode === 'inspect' && held) { held.yaw += r; held.yawT = held.yaw; } else if (mode === 'fitting') { turn = clamp(turn + r * .55, -.42, .42); swipe += dx; } } });
  addEventListener('pointerdown', e => { if (onUI(e)) return; pointer.down = { x: e.clientX, y: e.clientY, t: performance.now() }; if (mode === 'inspect' || mode === 'fitting') { drag = { x: e.clientX, moved: 0 }; swipe = 0; } });
  const up = () => { if (drag) { const m = drag.moved; drag = null; const snap = v => Math.round(v / Math.PI) * Math.PI; if (mode === 'inspect' && held) { held.yawT = snap(held.yaw); syncFlip(); } if (mode === 'fitting' && Math.abs(swipe) > Math.min(220, view.w * .42)) setSide(!flickTo); } };
  addEventListener('pointerup', up); addEventListener('pointercancel', () => { up(); pointer.down = null; });
  addEventListener('click', e => { if (mode === 'intro' || !pointer.down || onUI(e)) return; const d = Math.hypot(e.clientX - pointer.down.x, e.clientY - pointer.down.y); if (d > 10) return; if (sideOpen()) { closeSide(); return; } if (mode === 'walk') { const i = hit(e.clientX, e.clientY); if (i) pickItem(i); } });
  document.addEventListener('mouseleave', () => { pointer.inside = false; });
  addEventListener('scroll', () => { progT = readScroll(); }, { passive: true });
  addEventListener('wheel', () => { auto = null; if (mode === 'intro') introSpeed = Math.min(1.8, introSpeed + .08); }, { passive: true }); addEventListener('touchstart', () => { auto = null; }, { passive: true });
  addEventListener('keydown', e => { if (e.key === 'Escape') { if (sideOpen()) closeSide(); else if (mode === 'intro') skip(); else if (mode === 'inspect') closeProduct(); else if (mode === 'fitting' && !trip) leaveFitting(); else if (mode === 'checkout' && !trip) closeCheckout(); } if ((e.key === 'ArrowLeft' || e.key === 'ArrowRight') && !/INPUT|TEXTAREA/.test(document.activeElement.tagName)) { if (mode === 'inspect') flip(); if (mode === 'fitting') setSide(!$('#f-turn').dataset.back); } });
  $('#skip').onclick = skip; $('#replay').onclick = () => { if (mode === 'walk') startIntro(); };
}
const pickItem = i => i.set ? openProduct(i.set === 1 ? 'red' : 'black', 'set', i) : openProduct(PRODUCTS[i.p].set, i.p, i);
function skip() { if (mode === 'intro') { introT = Math.max(introT, END - .01); flightJump = true; $('#cut').classList.add('on'); setTimeout(() => $('#cut').classList.remove('on'), 60); } }
function syncFlip() { if (held) $('#p-flip').textContent = Math.abs(Math.round(held.yawT / Math.PI)) % 2 ? 'Виж отпред' : 'Виж гърба'; }
function flip() { if (mode === 'flat') { const back = $('#p-flip').textContent === 'Виж гърба'; $$('#p-shot img').forEach(i => i.src = back ? i.src.replace('_f.', '_b.') : i.src.replace('_b.', '_f.')); $('#p-flip').textContent = back ? 'Виж отпред' : 'Виж гърба'; return; } if (held) { held.yawT = Math.round(held.yawT / Math.PI) * Math.PI + Math.PI; syncFlip(); } }

document.addEventListener('click', e => {
  const b = e.target.closest('[data-go],[data-panel],[data-add],[data-open],[data-part],[data-look],[data-close],[data-fit]'); if (!b) return;
  if (b.dataset.go !== undefined) { e.preventDefault(); const i = +b.dataset.go; if (sideOpen()) closeSide(); if (mode === 'flat') { if (i === 5) openCheckout(); else $('#' + STATIONS[i])?.scrollIntoView(); return; } if (i === 5 && b.dataset.cash !== undefined) { if (mode === 'inspect') { dropHeld(); shop.dim.visible = false; } if (mode === 'walk' || mode === 'inspect' || (mode === 'fitting' && !trip)) openCheckout(); return; } if (mode === 'inspect') closeProduct(); if (mode === 'walk') jump(i); else if (mode === 'fitting' && !trip) { leaveFitting(); } else if (mode === 'checkout' && !trip) { closeCheckout(); } }
  else if (b.dataset.panel) openSide(b.dataset.panel);
  else if (b.dataset.add) { const ids = b.dataset.add.split(','); cart.add(ids, true); sound.add(); toast(`${ids.length > 1 ? 'Комплектът е' : PRODUCTS[ids[0]].name + ' е'} на касата, размер ${cart.currentSize()}`); }
  else if (b.dataset.open) { const [s, p] = b.dataset.open.split(':'); let it = null; if (mode === 'walk') { const cand = shop.stock.filter(x => p === 'set' ? x.set === (s === 'red' ? 1 : 2) : x.p === p && x.rail); it = cand[0] || shop.stock.find(x => x.p === p && x.set); } openProduct(s, p, it); $('#p-flip').textContent = 'Виж гърба'; syncFlip(); }
  else if (b.dataset.part) { openProduct(current.set, b.dataset.part, null); $('#p-flip').textContent = 'Виж гърба'; $(`#p-parts [data-part="${b.dataset.part}"]`).focus({ preventScroll: true }); }
  else if (b.dataset.look) { if (b.dataset.look !== look) { showLook(b.dataset.look); sound.click(); if (!calm) { flickT = .43; turn = .3; } } }
  else if (b.dataset.fit !== undefined) goFitting(b.dataset.fit || current?.set || look);
  else if (b.dataset.close === 'list' || b.dataset.close === 'help') closeSide();
  else if (b.dataset.close === 'product') { if (mode === 'flat') closePanels(); else closeProduct(); }
  else if (b.dataset.close === 'fitting') { if (!trip) leaveFitting(); }
  else if (b.dataset.close === 'checkout') { if (!trip) closeCheckout(); }
});
/* ------------------------------------------------ бърз списък, помощ, стъпки, звук */
const sideOpen = () => $('#list').classList.contains('open') || $('#help').classList.contains('open'); let sideBack = null;
function openSide(id) { if (mode !== 'walk' && mode !== 'flat') return; sideBack = document.activeElement; if (id === 'list') fillList(); openPanel('#' + id); lock(true); tip(null); document.body.classList.add('side'); }
function closeSide() { closePanels(); document.body.classList.remove('side'); if (mode === 'walk') lock(false); sideBack?.focus?.({ preventScroll: true }); }
function fillList() {
  const item = (imgs, name, price, old, add, open) => `<li><button type="button" class="pic" data-open="${open}" aria-label="Разгледай ${name.toLowerCase()}">${imgs.map(i => `<img src="img/th_${i}.webp" alt="">`).join('')}</button><div><b>${name}</b><span class="pr">${price} €${old ? ` <s>${old} €</s>` : ''}</span></div><button type="button" class="ghost" data-add="${add}" aria-label="Добави ${name.toLowerCase()}">Добави</button></li>`;
  $('#l-items').innerHTML = Object.entries(PRODUCTS).map(([id, p]) => item([p.front], p.name, p.price, 0, id, `${p.set}:${id}`)).join('') + Object.entries(SETS).map(([id, x]) => item(x.items.map(i => PRODUCTS[i].front), x.name, setPrice(id), setFull(id), x.items.join(), `${id}:set`)).join('');
}
let toastT = 0; function toast(x) { const e = $('#toast'); e.textContent = x; e.classList.add('on'); clearTimeout(toastT); toastT = setTimeout(() => e.classList.remove('on'), 2600); }
const near = () => clamp(Math.round(progT - .1), 0, STATIONS.length - 1), NAMES = ['Вход', 'T-shirts', 'Pants', 'Tracksuits', 'Съблекалня', 'Каса']; let stepN = -1;
function syncSteps() { const i = near(); if (i === stepN) return; stepN = i; $('#prev').disabled = i === 0; $('#next').disabled = i === 5; $('#prev').textContent = i ? NAMES[i - 1] : 'Назад'; $('#next').textContent = i < 5 ? NAMES[i + 1] : 'Напред'; }
const step = d => { if (mode === 'walk') jump(clamp((auto ? auto.i : near()) + d, 0, 5)); };
$('#prev').onclick = () => step(-1); $('#next').onclick = () => step(1);
$('#sound').onclick = () => { const v = sound.toggle(); $('#sound').setAttribute('aria-pressed', v); $('#sound').textContent = v ? 'Звук: да' : 'Звук'; };
const TOUR = [['red', 'tee'], ['red', 'sweat'], ['black', 'track'], ['black', 'jacket'], ['red', 'set'], ['black', 'set']];
const tour = d => { const i = TOUR.findIndex(([a, b]) => a === current.set && b === current.part), [a, b] = TOUR[(i + d + TOUR.length) % TOUR.length]; openProduct(a, b, null); $('#p-flip').textContent = 'Виж гърба'; };
$('#p-prev').onclick = () => tour(-1); $('#p-next').onclick = () => tour(1);
{ const c = SHOP.contact, L = [c.phone && `<a href="tel:${c.phone.replace(/\s/g, '')}">${c.phone}</a>`, c.email && `<a href="mailto:${c.email}">${c.email}</a>`, c.instagram && `<a href="https://instagram.com/${c.instagram.replace('@', '')}" target="_blank" rel="noopener">@${c.instagram.replace('@', '')}</a>`].filter(Boolean); if (L.length) { $('#contact').hidden = false; $('#contact-lines').innerHTML = L.join('<br>'); } }
$('#p-flip').onclick = flip; $('#p-buy').onclick = () => { if (trip) return; const ids = current.part === 'set' ? SETS[current.set].items : [current.part]; cart.add(ids); };
$('#f-turn').onclick = () => setSide(!$('#f-turn').dataset.back);
$('#f-buy').onclick = () => { if (trip) return; held = takeHeld(SETS[look].items, null); held.k = 1; held.dim = 0; cart.add(SETS[look].items); };

/* ------------------------------------------------ кадър */
const baseDir = new THREE.Vector3();
function applyCamera(dt) {
  camera.position.copy(pose.pos); baseDir.copy(pose.look).sub(pose.pos); const yaw = Math.atan2(-baseDir.x, -baseDir.z), pitch = Math.asin(clamp(baseDir.y / baseDir.length(), -1, 1));
  const free = !coarse && !calm && (mode === 'walk' || mode === 'fitting' || mode === 'checkout'); const k = 1 - Math.exp(-dt * 4); pointer.sx += ((free ? pointer.x : 0) - pointer.sx) * k; pointer.sy += ((free ? pointer.y : 0) - pointer.sy) * k;
  const amp = mode === 'walk' ? .055 : .018; camera.rotation.set(pitch - pointer.sy * amp * .5, yaw - pointer.sx * amp, pose.roll); if (mode === 'fitting') { camera.position.z += pointer.sx * .10; }
  const s = 1 - Math.exp(-dt * 5); pose.sx += (shift.x - pose.sx) * s; pose.sy += (shift.y - pose.sy) * s;
  camera.fov = pose.fov; camera.aspect = view.w / view.h; if (Math.abs(pose.sx) + Math.abs(pose.sy) > .3) camera.setViewOffset(view.w, view.h, pose.sx, pose.sy, view.w, view.h); else camera.clearViewOffset(); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
}
function draw(v) { renderer.render(scene, camera); if (mode === 'intro' || (!mobile && pr > .95 && !weak)) post(v, mode === 'intro' ? .85 : .42, view.w * pr, view.h * pr, camera, uniforms.t.value); }
let last = 0, slow = 0, frames = 0, weak = false; const pv = new THREE.Vector3();
function frame(now) {
  const raw = Math.max(0, now - last) / 1000; last = now; const dt = Math.min(raw, .1); if (document.hidden) return; uniforms.t.value += dt; const t = uniforms.t.value;
  if (mode === 'intro') introStep(dt);
  else {
    if (auto) { auto.t += dt / auto.d; scrollTo(0, lerp(auto.a, auto.b, ease(clamp(auto.t)))); progT = readScroll(); if (auto.t >= 1) auto = null; }
    if (trip) tripStep(dt);
    else if (mode === 'walk' || mode === 'inspect') { prog += (progT - prog) * (1 - Math.exp(-dt * (auto ? 14 : 6))); walkPose(prog); pose.pos.copy(P.pos); pose.look.copy(P.look); pose.fov = lerp(pose.fov, stationFov(), 1 - Math.exp(-dt * 6)); if (!calm && mode === 'walk') pose.pos.y += Math.sin(t * 1.1) * .006; }
  }
  if (mode === 'walk') { setStation(prog); syncSteps(); } else setStation(-9);
  applyCamera(dt); const by = -camera.position.z;
  city.group.visible = by < .25; shop.street.visible = by < 1.2; shop.interior.visible = camera.position.distanceTo(pv.set(0, 2, 0)) < 75; if (city.group.visible) city.update(camera, dt);
  // рейките: дрехата под мишката се обръща към теб, на телефон се обръща тази в средата на екрана
  let h = null; if (mode === 'walk' && !auto && !sideOpen()) { if (!coarse) { if (pointer.inside && pointer.cx !== undefined) h = hit(pointer.cx, pointer.cy); } else if (station > 0 && station < 3) { let best = .30; for (const i of shop.stock) if (i.rail && (i.x < 0) === (station === 1)) { pv.copy(i.home).project(camera); const d = Math.abs(pv.x); if (d < best) { best = d; h = i; } } } }
  if (h !== hover) hover = h; if (!coarse) tip(hover, pointer.cx, pointer.cy);
  for (const i of shop.stock) {
    if (!i.rail && !i.set) continue; const on = i === hover || (i.set && hover?.set === i.set); i.hover += ((on ? 1 : 0) - i.hover) * (1 - Math.exp(-dt * 7));
    const goal = i.rail ? (on ? (Math.abs(i.rest) > 1.6 ? Math.PI : 0) : i.rest + (calm ? 0 : Math.sin(t * .7 + i.i * 1.7) * .035)) : Math.sin(t * .5 + i.set) * (calm ? 0 : .02) + (on && !coarse ? pointer.sx * .3 : 0);
    if (calm) i.yaw = goal; else { i.vy += (goal - i.yaw) * 62 * dt; i.vy *= Math.exp(-dt * 9); i.yaw += i.vy * dt; } i.pivot.rotation.y = i.yaw0 + i.yaw; const out = i.hover * (i.rail ? .30 : .06); i.pivot.position.x = i.home.x + (i.x < 0 ? out : -out); if (i.rail) i.g.rotation.z = calm ? 0 : clamp(i.vy * .012, -.08, .08);
  }
  if (held) heldStep(dt, t);
  if (mode === 'fitting') figureStep(dt, t);
  if (settle) { settle.t += dt / .55; const k = clamp(settle.t), e = 1 - Math.pow(1 - k, 3) * Math.cos(k * 5); settle.mine.forEach(m => { m.userData.m.value = e; }); if (k >= 1) settle = null; }
  shop.tick(t, dt); if (city.group.visible) city.mirror(scene, camera, view.w * pr, view.h * pr); draw(mode === 'intro' ? speedK : trip || auto ? .06 : 0);
  // ако устройството не смогва, сваляме резолюцията, а не плавността
  if (++frames > 30 && raw < .2) { slow = slow * .95 + raw * .05; if (frames % 45 === 0 && slow > 1 / 48 && !params.has('debug')) { if (city.reflect) city.reflect = false; else weak = true; pr = Math.max(.9, pr * .84); renderer.setPixelRatio(pr); renderer.setSize(view.w, view.h, false); uniforms.px.value = view.h * pr; slow = 1 / 60; } }
}
