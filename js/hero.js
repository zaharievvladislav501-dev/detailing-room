/*
  Hero scene: a dark detailing bay, three overhead spots, a green rim and a
  studio environment that lands as reflections on brushed metal and black paint.
  The intro shows the studio's 3D logo; the car for the scroll story is loaded
  afterwards (desktop only) and takes over in a short blackout on the first scroll.
  The intro choreography lives in main.js; it only tweens `state`.
*/
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';
import { DRACOLoader } from 'three/addons/loaders/DRACOLoader.js';
import { MeshoptDecoder } from 'three/addons/libs/meshopt_decoder.module.js';
import { DecalGeometry } from 'three/addons/geometries/DecalGeometry.js';
import { detailCar } from './car-detail.js';

const GREEN = new THREE.Color('#3cf28c');
const SPOT_WHITE = new THREE.Color('#f1fff7');

export function createHero(canvas, { modelUrl, logoUrl, lowPower = false, onDemand = false } = {}) {
  const renderer = new THREE.WebGLRenderer({
    canvas, antialias: true, alpha: true, powerPreference: 'high-performance',
  });
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.0;
  // Sharp on phones (their screens are 3x): start at up to 2x and step down
  // only if this device cannot hold the frame rate (see frame()).
  // Never below 1.5 on a sharp (2x/3x) screen: below that the car looks pixelated.
  const dprSteps = [2, 1.75, 1.5].filter((d) => d <= (window.devicePixelRatio || 1));
  if (!dprSteps.length) dprSteps.push(window.devicePixelRatio || 1);
  let dprStep = 0;
  renderer.setPixelRatio(dprSteps[0]);

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(30, 1, 0.1, 80);

  /* ── Studio environment, reflected by paint ── */
  const pmrem = new THREE.PMREMGenerator(renderer);
  scene.environment = pmrem.fromScene(buildStudio(), 0.035).texture;
  scene.environmentIntensity = 0;

  /* ── Lights ── */
  const hemi = new THREE.HemisphereLight(0xcfe8dc, 0x050605, 0.0);
  scene.add(hemi);

  const spotDefs = [
    { pos: [0, 6.2, -2.3] },
    { pos: [0, 6.2, 0] },
    { pos: [0, 6.2, 2.3] },
  ];
  const spots = spotDefs.map(({ pos }) => {
    const s = new THREE.SpotLight(SPOT_WHITE, 0, 14, 0.42, 0.55, 1.6);
    s.position.set(...pos);
    s.target.position.set(pos[0], 0, pos[2]);
    scene.add(s, s.target);
    return s;
  });

  const rims = [
    [-5.5, 1.1, -5.5],
    [5.5, 1.1, -5.5],
    [0, 0.8, 6.5],
  ].map((p, i) => {
    const s = new THREE.SpotLight(GREEN, 0, 16, 0.55, 0.9, 1.4);
    s.position.set(...p);
    s.target.position.set(0, 0.6, i === 2 ? 1 : 0);
    scene.add(s, s.target);
    return s;
  });

  /* ── Visible light cones ── */
  const coneMat = new THREE.ShaderMaterial({
    transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
    uniforms: { uOpacity: { value: 0 }, uColor: { value: new THREE.Color('#dff7ea') }, uH: { value: 6.2 } },
    vertexShader: /* glsl */`
      varying float vT; varying vec3 vN; varying vec3 vV;
      uniform float uH;
      void main(){
        vT = (position.y + uH * 0.5) / uH;           // 0 floor, 1 lamp
        vec4 mv = modelViewMatrix * vec4(position, 1.0);
        vN = normalize(normalMatrix * normal);
        vV = normalize(-mv.xyz);
        gl_Position = projectionMatrix * mv;
      }`,
    fragmentShader: /* glsl */`
      varying float vT; varying vec3 vN; varying vec3 vV;
      uniform float uOpacity; uniform vec3 uColor;
      void main(){
        float edge = pow(abs(dot(vN, vV)), 1.6);       // soft cone edges
        float fall = pow(vT, 1.8) * 0.9 + 0.04;          // brighter at the lamp
        float floorFade = smoothstep(0.0, 0.18, vT);
        float a = uOpacity * edge * fall * floorFade * 0.22;
        gl_FragColor = vec4(uColor * a, a);
      }`,
  });
  const cones = spots.map((s) => {
    const h = 6.2;
    const geo = new THREE.ConeGeometry(Math.tan(0.42) * h * 0.92, h, 48, 1, true);
    const m = new THREE.Mesh(geo, coneMat.clone());
    m.position.set(s.position.x, h / 2, s.position.z);
    m.renderOrder = 10;
    scene.add(m);
    return m;
  });

  /* ── Floor: glossy dark resin that fades into the page ── */
  const floorAlpha = radialTexture();
  const floorMat = new THREE.MeshStandardMaterial({
    color: 0x0a0d0b, roughness: 0.28, metalness: 0.0,
    transparent: true, alphaMap: floorAlpha, opacity: lowPower ? 1 : 0.86,
  });
  const floor = new THREE.Mesh(new THREE.CircleGeometry(13, 96), floorMat);
  floor.rotation.x = -Math.PI / 2;
  floor.renderOrder = 1;
  scene.add(floor);

  /* ── Car ── */
  const carGroup = new THREE.Group();
  scene.add(carGroup);
  let mirror = null;
  let body = null, wheel = null, detail = null;
  const story = createStory(scene, { lowPower });

  const materials = {
    body: new THREE.MeshPhysicalMaterial({
      color: 0x0b0d0c, metalness: 0.72, roughness: 0.3, clearcoat: 1, clearcoatRoughness: 0.025,
    }),
    detail: new THREE.MeshStandardMaterial({ color: 0x343b37, metalness: 1, roughness: 0.22 }),
    glass: new THREE.MeshPhysicalMaterial({
      color: 0x060807, metalness: 0.6, roughness: 0.02, transparent: true, opacity: 0.9,
    }),
  };

  /* ── Logo: outlines from logo.json, extruded into thick brushed silver and gold ──
     The intro brings it in as two halves, split down the middle along a zigzag:
     each half is the whole logo drawn with the other side of the cut discarded,
     and the open cut shows as a dark face that glows green as the halves weld. */
  const LOGO_H = 2.36;           // metres, DETAILING top to ROOM bottom
  const LOGO_Y = 0.32 + LOGO_H / 2;
  const SPLIT_X = 1.5, SPLIT_Z = 0.7, SPLIT_TURN = 0.55; // where the halves start (state.split = 1)
  const logoGroup = new THREE.Group();
  logoGroup.rotation.y = Math.PI; // faces the camera's final position (−z)
  logoGroup.position.y = LOGO_Y;
  scene.add(logoGroup);
  const halves = [new THREE.Group(), new THREE.Group()]; // [left of the cut, right of it] in logo units
  halves.forEach((h) => logoGroup.add(h));
  let logoMirror = null;
  const cutU = { uCut: { value: 1 }, uGlow: { value: 0 } };
  function cutMaterial(params, side) {
    const m = new THREE.MeshPhysicalMaterial({ ...params, side: THREE.DoubleSide });
    m.userData.side = side;
    m.onBeforeCompile = function (sh) {
      sh.uniforms.uCut = cutU.uCut; sh.uniforms.uGlow = cutU.uGlow;
      sh.uniforms.uSide = { value: this.userData.side };
      sh.vertexShader = sh.vertexShader
        .replace('#include <common>', '#include <common>\nvarying vec3 vLogo;')
        .replace('#include <begin_vertex>', '#include <begin_vertex>\nvLogo = position;');
      sh.fragmentShader = sh.fragmentShader
        .replace('#include <common>', `#include <common>
varying vec3 vLogo; uniform float uCut, uGlow, uSide;
float zigzag(float y) { return 44.0 * (abs(fract(y / 120.0 + 0.25) * 2.0 - 1.0) * 2.0 - 1.0); }`)
        .replace('#include <clipping_planes_fragment>', `#include <clipping_planes_fragment>
float dCut = vLogo.x - zigzag(vLogo.y);
if (uCut > 0.5 && dCut * uSide < 0.0) discard;`)
        .replace('#include <opaque_fragment>', `outgoingLight += vec3(0.24, 1.0, 0.56) * uGlow * 2.6 * (1.0 - smoothstep(0.0, 7.0, abs(dCut)));
if (!gl_FrontFacing) outgoingLight = vec3(0.012, 0.016, 0.014) + vec3(0.24, 1.0, 0.56) * uGlow * 1.6;
#include <opaque_fragment>`);
    };
    return m;
  }
  const METAL = {
    silver: { color: 0xd4d9dd, metalness: 1, roughness: 0.24, anisotropy: 0.55, clearcoat: 0.4, clearcoatRoughness: 0.12 },
    gold: { color: 0xe0b260, metalness: 1, roughness: 0.27, anisotropy: 0.55, clearcoat: 0.4, clearcoatRoughness: 0.12 },
  };
  const metal = [-1, 1].map((side) => ({ silver: cutMaterial(METAL.silver, side), gold: cutMaterial(METAL.gold, side) }));
  const metalList = metal.flatMap((m) => [m.silver, m.gold]);
  // The logo reflects its own neutral studio (softboxes, no green), so silver reads silver and gold gold.
  const logoEnv = pmrem.fromScene(buildLogoStudio(), 0.02).texture;
  metalList.forEach((m) => { m.envMap = logoEnv; m.envMapIntensity = 0; });
  async function loadLogo() {
    const data = await (await fetch(logoUrl)).json();
    const unit = LOGO_H / 712;
    data.parts.forEach((part) => {
      const shapes = part.shapes.map((sh) => {
        const shape = new THREE.Shape(sh.o.map(([x, y]) => new THREE.Vector2(x, y)));
        shape.holes = sh.h.map((h) => new THREE.Path(h.map(([x, y]) => new THREE.Vector2(x, y))));
        return shape;
      });
      // a solid badge, not a sheet: the ring and monogram are as deep as they are wide, the letters a little less
      const depth = part.text ? 24 : 34;
      const geo = new THREE.ExtrudeGeometry(shapes, part.text
        ? { depth, bevelEnabled: true, bevelThickness: 2.6, bevelSize: 1.4, bevelSegments: 2, curveSegments: 4 }
        : { depth, bevelEnabled: true, bevelThickness: 3.4, bevelSize: 2.6, bevelSegments: 3, curveSegments: 4 });
      geo.translate(0, 0, -depth / 2 + (part.z || 0));
      geo.computeVertexNormals();
      halves.forEach((h, i) => {
        const m = new THREE.Mesh(geo, metal[i][part.mat]);
        m.scale.setScalar(unit);
        h.add(m);
      });
    });
    if (!lowPower) {
      logoMirror = logoGroup.clone();
      logoMirror.scale.y = -1;
      logoMirror.position.y = -LOGO_Y;
      logoMirror.renderOrder = 0;
      scene.add(logoMirror);
    }
  }
  // the halves at a given split (1 = apart and turned away, 0 = one logo)
  function placeHalves(split) {
    const k = split;
    halves.forEach((h, i) => {
      const side = i ? 1 : -1;
      h.position.set(side * SPLIT_X * k, side * 0.1 * k, -SPLIT_Z * k);
      h.rotation.set(0, -side * SPLIT_TURN * k, side * 0.06 * k);
    });
    const whole = k <= 0.0005;
    cutU.uCut.value = whole ? 0 : 1; // joined: the left half draws the whole logo, the right one rests
    halves[1].visible = !whole;
    if (logoMirror) logoMirror.children.forEach((h, i) => { h.position.copy(halves[i].position); h.rotation.copy(halves[i].rotation); h.visible = halves[i].visible; });
  }

  async function load(onProgress) {
    await loadLogo();
    if (onProgress) onProgress(0.92);
    await nextFrame();
    await warmUp();
  }

  let carLoading = null, carReady = false;
  function loadCar() {
    if (!carLoading) carLoading = loadCarModel().then(() => { carReady = true; dirty = true; });
    return carLoading;
  }

  function loadCarModel() {
    const draco = new DRACOLoader().setDecoderPath('assets/vendor/draco/');
    draco.preload(); // the decoder gets ready while the model downloads
    const loader = new GLTFLoader().setDRACOLoader(draco).setMeshoptDecoder(MeshoptDecoder);
    return new Promise((resolve, reject) => {
      loader.load(modelUrl, async (gltf) => { try {
        const car = gltf.scene;
        // Known part names of the stand-in model; harmless for other models.
        car.traverse((o) => {
          if (!o.isMesh) return;
          const n = (o.name || '').toLowerCase();
          if (n === 'body' || n === 'yellow_trim') o.material = materials.body;
          else if (n.startsWith('rim_') || n === 'trim') o.material = materials.detail;
          else if (n === 'glass') o.material = materials.glass;
          if (n === 'body') body = o;
          if (n === 'steering_leather') wheel = o;
        });
        // Fit: wheels on the floor, centred, ~4.6 m long.
        const box = new THREE.Box3().setFromObject(car);
        const size = box.getSize(new THREE.Vector3());
        const scale = 4.6 / Math.max(size.x, size.z);
        car.scale.setScalar(scale);
        box.setFromObject(car);
        const c = box.getCenter(new THREE.Vector3());
        car.position.x -= c.x; car.position.z -= c.z; car.position.y -= box.min.y;
        carGroup.add(car);
        box.setFromObject(car);

        car.updateMatrixWorld(true);
        // Let the loader paint between the heavy steps.
        await nextFrame();
        detail = detailCar(car, { renderer, bodyMat: materials.body, lowPower });

        // Contact shadow
        const ao = new THREE.TextureLoader().load('assets/models/car_ao.png');
        const shadow = new THREE.Mesh(
          // car_ao.png is the footprint baked with 0.45 m / 0.5 m of margin (see the model notes)
          new THREE.PlaneGeometry(box.max.x - box.min.x + 0.9, box.max.z - box.min.z + 1.0),
          new THREE.MeshBasicMaterial({ map: ao, blending: THREE.MultiplyBlending, toneMapped: false, transparent: true, premultipliedAlpha: true }),
        );
        shadow.rotation.x = -Math.PI / 2;
        shadow.position.y = 0.002;
        shadow.renderOrder = 2;
        carGroup.add(shadow);

        // Mirrored copy under the floor: the showroom reflection.
        if (!lowPower) {
          mirror = car.clone();
          mirror.scale.y *= -1;
          mirror.position.y = -car.position.y;
          scene.add(mirror);
          mirror.renderOrder = 0;
        }
        draco.dispose();
        car.updateMatrixWorld(true);
        story.attach({ car, body, wheel, bodyMat: materials.body });
        carGroup.visible = false;
        if (mirror) mirror.visible = false;
        await nextFrame();
        // compile the car's shaders now, while it is still hidden, not on the first scroll
        carGroup.visible = true; if (mirror) mirror.visible = true;
        try { renderer.compile(scene, camera); } catch { /* first render compiles instead */ }
        carGroup.visible = false; if (mirror) mirror.visible = false;
        resolve();
      } catch (err) { reject(err); } }, undefined, reject);
    });
  }

  const nextFrame = () => new Promise((r) => requestAnimationFrame(() => r()));
  /* Shaders and textures are prepared while the loader is still up, so the
     first lit frame of the intro does not stall (that stall read as a stutter
     right when the spots come on). */
  async function warmUp() {
    scene.traverse((o) => {
      if (!o.material) return;
      (Array.isArray(o.material) ? o.material : [o.material]).forEach((m) => {
        for (const k in m) { const v = m[k]; if (v && v.isTexture && !v.isRenderTargetTexture) renderer.initTexture(v); }
      });
    });
    update();
    try { if (renderer.compileAsync) await renderer.compileAsync(scene, camera); else renderer.compile(scene, camera); } catch { /* first render compiles instead */ }
    renderer.render(scene, camera);
    await nextFrame();
  }

  /* ── State driven by GSAP ── */
  const state = {
    // the intro's first frame: close in front of the logo, its two halves apart in a dim bay
    angle: Math.PI * 3, radius: 5.4, height: 1.5,
    tx: 0, ty: 1.5, tz: 0,
    s0: 0, s1: 0, s2: 0, rim: 0, env: 0.22,
    split: 1, glow: 0, flash: 0, spin: 0, // the logo intro: halves apart, weld glow, light burst, turn
    scroll: 0, px: 0, py: 0,
    t: 0, // story time in seconds; 0 = hero only (see STORY below)
  };
  let fit = 1;
  let still = false; // snapshot: no idle sway

  let lastW = 0, lastH = 0, dirty = true;
  function resize() {
    const w = canvas.clientWidth, h = canvas.clientHeight;
    if (!w || !h) return;
    // Phones fire resize when the URL bar slides; only a real size change re-allocates.
    if (lowPower && w === lastW && Math.abs(h - lastH) < 160) return;
    lastW = w; lastH = h; dirty = true;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    // Keep the car's length in frame on narrow screens.
    fit = camera.aspect < 1.25 ? Math.min(1.65, 1 + (1.25 - camera.aspect) * 0.85) : 1;
    camera.updateProjectionMatrix();
  }

  const t0 = performance.now();
  const orbitPos = new THREE.Vector3(), orbitTgt = new THREE.Vector3();
  function update() {
    const t = (performance.now() - t0) / 1000;
    const sc = state.scroll;
    const idle = onDemand || still ? 0 : Math.sin(t * 0.18) * 0.03;
    const a = state.angle + idle + state.px * 0.07 + sc * 0.55;
    const r = state.radius * fit * (1 - sc * 0.18);
    const y = state.height + state.py * 0.12 + sc * 0.9;
    orbitPos.set(Math.sin(a) * r, y, Math.cos(a) * r);
    orbitTgt.set(state.tx, state.ty + sc * 0.15, state.tz);
    // Logo ↔ car: the first scroll dims the bay, the logo lifts away and the car is there.
    const st = state.t;
    const onLogo = !carReady || st < SWAP;
    const lift = carReady ? smooth01(STORY.start, SWAP, st) : 0;
    logoGroup.visible = onLogo;
    if (logoMirror) logoMirror.visible = onLogo;
    carGroup.visible = !onLogo;
    if (mirror) mirror.visible = !onLogo;
    logoGroup.position.y = LOGO_Y + lift * lift * 0.9 + (onDemand || still ? 0 : Math.sin(t * 0.7) * 0.025 * (1 - state.split));
    logoGroup.rotation.y = Math.PI + state.spin + lift * lift * 0.7;
    if (onLogo) placeHalves(state.split);
    cutU.uGlow.value = Math.min(1, state.glow);
    if (logoMirror) { logoMirror.position.y = -logoGroup.position.y; logoMirror.rotation.y = logoGroup.rotation.y; }
    const dim = carReady ? (st < SWAP ? 1 - smooth01(STORY.start, SWAP - 0.05, st) : smooth01(SWAP + 0.05, SWAP + 0.6, st)) : 1;
    const fx = onLogo
      ? story.apply(STORY.start, t, camera, orbitPos, orbitTgt, fit)
      : story.apply(st, t, camera, orbitPos, orbitTgt, fit);

    const level = [state.s0, state.s1, state.s2];
    spots.forEach((s, i) => { s.intensity = level[i] * 95 * (1 - sc * 0.5) * fx.spot; });
    cones.forEach((c, i) => { c.material.uniforms.uOpacity.value = level[i] * (1 - sc * 0.7) * fx.cone; });
    rims.forEach((s, i) => { s.intensity = state.rim * (i === 2 ? 4 : 9) * fx.rim * (onLogo ? 0.12 : 1); });
    metalList.forEach((m) => { m.envMapIntensity = state.env * 1.15; });
    renderer.toneMappingExposure = fx.exposure * (0.02 + 0.98 * dim * dim) * (1 + state.flash * 0.9);
    if (detail) detail.glow.intensity = fx.inside * 0.45;
    scene.environmentIntensity = state.env * 1.05;
    hemi.intensity = state.env * 0.08;
  }

  let raf = 0, running = false;
  // On phones the frame is drawn only when something changed, so a still car
  // costs nothing while the page scrolls.
  let lastKey = '';
  let lastDraw = 0;
  // Resolution follows the GPU, judged on a rolling window of back-to-back
  // frames: a single hitch (a long task while scrolling) changes nothing,
  // and a step down is undone when the device has headroom again.
  const times = [];
  function adapt(now) {
    const dt = now - lastDraw;
    lastDraw = now;
    if (dt > 100) { times.length = 0; return; }
    times.push(dt);
    if (times.length < 90) return;
    const sorted = times.slice().sort((x, y) => x - y);
    const median = sorted[45];
    times.length = 0;
    let next = dprStep;
    if (median > 24 && dprStep < dprSteps.length - 1) next++;
    else if (median < 15 && dprStep > 0) next--;
    if (next !== dprStep) {
      dprStep = next;
      renderer.setPixelRatio(dprSteps[dprStep]); lastW = 0; resize();
    }
  }

  function frame(now) {
    raf = requestAnimationFrame(frame);
    if (onDemand) {
      const k = `${state.angle},${state.radius},${state.height},${state.tx},${state.ty},${state.tz},${state.s0},${state.s1},${state.s2},${state.rim},${state.env},${state.scroll},${state.t},${carReady},${state.split},${state.glow},${state.flash},${state.spin}`;
      if (k === lastKey && !dirty) return;
      lastKey = k;
    }
    dirty = false;
    update();
    renderer.render(scene, camera);
    adapt(now);
  }
  function start() { if (!running) { running = true; raf = requestAnimationFrame(frame); } }
  function stop() { running = false; cancelAnimationFrame(raf); }

  resize();
  window.addEventListener('resize', resize);

  return {
    state, load, loadCar, start, stop, resize,
    invalidate: () => { dirty = true; },
    prepareStory: () => loadCar().then(() => story.prepare()).then(() => { dirty = true; }),
    renderOnce: () => { update(); renderer.render(scene, camera); },
    // QA/build: one frame at a given size and framing, as a PNG (used to make the instant poster)
    snapshot: (w, h, f) => {
      renderer.setPixelRatio(1); renderer.setSize(w, h, false);
      camera.aspect = w / h; camera.updateProjectionMatrix(); fit = f;
      still = true; update(); renderer.render(scene, camera); still = false;
      const url = canvas.toDataURL('image/png');
      renderer.setPixelRatio(dprSteps[dprStep]); lastW = 0; resize(); dirty = true;
      return url;
    },
    debug: { scene, camera, carGroup, logoGroup, THREE, renderer },
  };
}

/* ───────── STORY ─────────
   One car carries the first screens. Story time t (seconds, 2.4 → 22.8) is set
   from scroll by main.js; everything below is a pure function of t.
     2.4– 4.8  camera dives to the bonnet
     4.8–10.2  inspection lamp shows swirls, the pad polishes them away
    10.2–15.4  ceramic: water beads on bonnet and wings
    15.4–20.2  interior: camera drops into the cabin
    20.2–22.8  back to the front, lights surge (CTA)                         */
export const STORY = { start: 2.4, end: 22.8, stages: [7.2, 12.6, 17.6, 22.8] };
const SWAP = 3.0; // story time when the logo gives way to the car (in the dark)
const smooth01 = (a, b, x) => Math.min(1, Math.max(0, (x - a) / (b - a)));

function createStory(scene, { lowPower }) {
  const v3 = (x, y, z) => new THREE.Vector3(x, y, z);
  const smooth = (a, b, x) => Math.min(1, Math.max(0, (x - a) / (b - a)));
  const ease = (x) => (x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2);
  const up = v3(0, 1, 0);
  const ray = new THREE.Raycaster();
  const neutral = { spot: 1, cone: 1, rim: 1, exposure: 1, inside: 0 };

  let keys = null, ready = false, ctx = null;
  let decal = null, swirlMat = null, pad = null, padBody = null, padRing = null;
  let beadMesh = null, beads = [], U, V, H0, hoodN, decalSize, lastBeadK = -1;

  const lamp = new THREE.SpotLight(0xf4fff8, 0, 4, 0.35, 0.7, 1.2);
  const cabin = new THREE.PointLight(0xfff4e8, 0, 2.2, 1.5);
  scene.add(lamp, lamp.target, cabin);

  function hit(mesh, x, z) {
    ray.set(v3(x, 4, z), v3(0, -1, 0));
    const side = mesh.material.side; mesh.material.side = THREE.DoubleSide;
    const h = ray.intersectObject(mesh, false)[0];
    mesh.material.side = side;
    if (!h) return null;
    const n = h.face.normal.clone().transformDirection(mesh.matrixWorld);
    if (n.y < 0) n.negate();
    return { p: h.point, n };
  }

  // Camera path; needs only the car's bounds, the bonnet and the steering wheel.
  function attach(c) {
    ctx = c;
    if (!c.body) return;
    const box = new THREE.Box3().setFromObject(c.car);
    const front = box.min.z, len = box.max.z - box.min.z;
    const hood = hit(c.body, 0.3, front + len * 0.155);
    if (!hood) return;
    H0 = hood.p; hoodN = hood.n;
    const S = c.wheel ? new THREE.Box3().setFromObject(c.wheel).getCenter(v3()) : v3(0.4, 0.75, -0.4);
    keys = [
      [2.4, null, null, 30], // ← the hero pose, filled in every frame
      [4.8, H0.clone().add(v3(1.05, 0.62, -0.42)), H0.clone().add(v3(-0.12, -0.02, 0.06)), 36],
      [9.0, H0.clone().add(v3(0.92, 0.55, -0.12)), H0.clone().add(v3(-0.16, -0.02, 0.12)), 36],
      [10.6, v3(2.35, 2.05, front - 1.5), v3(-0.5, 0.75, front + 1.0), 32],
      [14.2, v3(2.85, 1.75, front - 0.6), v3(-0.5, 0.7, front + 1.15), 32],
      [15.6, v3(1.7, 2.4, S.z + 0.9), v3(S.x * 0.5, S.y, S.z), 38],
      [17.0, v3(S.x * -0.35, S.y + 0.33, S.z + 0.78), v3(S.x, S.y - 0.06, S.z - 0.6), 52, 'cabin'],
      [19.2, v3(S.x * -0.25, S.y + 0.3, S.z + 0.62), v3(S.x, S.y - 0.06, S.z - 0.6), 52, 'cabin'],
      [20.4, v3(0.4, 3.3, 3.6), v3(0, 0.7, 0), 34],
      [22.2, null, null, 30], // ← back to the hero pose
    ];
    ctx.front = front; ctx.len = len;
  }

  // Swirls, pad and water beads: built once, in an idle moment after the intro.
  let preparing = null;
  function prepare() {
    if (preparing) return preparing;
    preparing = new Promise((resolve) => {
      if (!keys) { resolve(); return; }
      const idle = window.requestIdleCallback || ((f) => setTimeout(f, 60));
      idle(() => {
        buildPolish();
        idle(() => { buildBeads(); ready = true; resolve(); }, { timeout: 1500 });
      }, { timeout: 1500 });
    });
    return preparing;
  }

  function projector(size, at, normal) {
    const o = new THREE.Object3D(); o.position.copy(at); o.lookAt(at.clone().add(normal));
    return { geo: new DecalGeometry(ctx.body, at, o.rotation, size), rot: o.rotation };
  }

  function buildPolish() {
    decalSize = v3(1.25, 0.8, 0.6);
    const { geo, rot } = projector(decalSize, H0, hoodN);
    U = v3(1, 0, 0).applyEuler(rot); V = v3(0, 1, 0).applyEuler(rot);
    swirlMat = new THREE.ShaderMaterial({
      transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      polygonOffset: true, polygonOffsetFactor: -4, side: THREE.DoubleSide,
      uniforms: { map: { value: swirlTexture() }, uLamp: { value: v3() }, uPolish: { value: 0 }, uOn: { value: 0 } },
      vertexShader: /* glsl */`varying vec2 vUv; varying vec3 vW;
        void main(){ vUv = uv; vec4 w = modelMatrix * vec4(position,1.0); vW = w.xyz; gl_Position = projectionMatrix * viewMatrix * w; }`,
      fragmentShader: /* glsl */`uniform sampler2D map; uniform vec3 uLamp; uniform float uPolish; uniform float uOn;
        varying vec2 vUv; varying vec3 vW;
        void main(){
          float d = distance(vW, uLamp);
          float lampFall = 1.0 - smoothstep(0.04, 0.42, d);
          float spot = exp(-d*d/0.012) * 0.35;
          float left = smoothstep(uPolish - 0.035, uPolish + 0.035, vUv.x);
          float edge = smoothstep(0.0, 0.12, vUv.x) * smoothstep(1.0, 0.88, vUv.x) * smoothstep(0.0, 0.12, vUv.y) * smoothstep(1.0, 0.88, vUv.y);
          float s = texture2D(map, vUv).r * lampFall * left * edge;
          vec3 col = vec3(0.86, 0.95, 0.9) * s * 1.25 + vec3(0.78, 1.0, 0.88) * spot * edge;
          gl_FragColor = vec4(col * uOn, 1.0);
        }`,
    });
    decal = new THREE.Mesh(geo, swirlMat);
    decal.visible = false;
    scene.add(decal);

    pad = new THREE.Group();
    padBody = new THREE.Mesh(new THREE.CylinderGeometry(0.105, 0.11, 0.035, 40), new THREE.MeshStandardMaterial({ color: 0x1a1d1b, roughness: 0.85 }));
    padRing = new THREE.Mesh(new THREE.TorusGeometry(0.107, 0.006, 8, 56), new THREE.MeshBasicMaterial({ color: GREEN }));
    padRing.rotation.x = Math.PI / 2; padRing.position.y = 0.012;
    const back = new THREE.Mesh(new THREE.CylinderGeometry(0.06, 0.08, 0.06, 28), new THREE.MeshStandardMaterial({ color: 0x2b302d, metalness: 0.6, roughness: 0.4 }));
    back.position.y = 0.045;
    pad.add(padBody, padRing, back); pad.visible = false;
    scene.add(pad);
  }

  function buildBeads() {
    // Rays hit a small patch of the bonnet/wings, not the whole body: cheap.
    const { front, len } = ctx;
    const zc = front + 0.12 + len * 0.095;
    const top = hit(ctx.body, 0, zc) || { p: v3(0, 0.8, zc) };
    const patch = new THREE.Mesh(projector(v3(2.3, len * 0.21, 1.4), top.p, up).geo, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
    patch.updateMatrixWorld(true);
    let seed = 11; const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;
    const max = lowPower ? 170 : 340;
    for (let i = 0; i < max * 3 && beads.length < max; i++) {
      const x = -1.0 + rnd() * 2.0, z = front + 0.12 + rnd() * len * 0.19;
      const s = hit(patch, x, z);
      const r = 0.007 + Math.pow(rnd(), 2.2) * 0.022, t = rnd();
      if (!s || s.n.y < 0.55) continue;
      beads.push({ p: s.p.addScaledVector(s.n, 0.001), q: new THREE.Quaternion().setFromUnitVectors(up, s.n), r, t });
    }
    patch.geometry.dispose();
    beadMesh = new THREE.InstancedMesh(
      new THREE.SphereGeometry(1, lowPower ? 12 : 18, lowPower ? 8 : 12, 0, Math.PI * 2, 0, Math.PI / 2),
      new THREE.MeshPhysicalMaterial({ color: 0x3a4540, metalness: 0.2, roughness: 0.02, clearcoat: 1, clearcoatRoughness: 0, envMapIntensity: 2.2 }),
      beads.length,
    );
    beadMesh.visible = false;
    scene.add(beadMesh);
    placeBeads(0);
  }

  const m4 = new THREE.Matrix4(), sc3 = v3();
  function placeBeads(k) {
    if (k === lastBeadK) return;
    lastBeadK = k;
    beads.forEach((b, i) => {
      const l = Math.min(1, Math.max(0, (k - b.t * 0.75) / 0.25));
      const s = l === 0 ? 0 : b.r * (1 + 0.25 * Math.sin(l * Math.PI)) * Math.min(1, l * 1.6);
      m4.compose(b.p, b.q, sc3.set(s, s * 0.62, s));
      beadMesh.setMatrixAt(i, m4);
    });
    beadMesh.instanceMatrix.needsUpdate = true;
  }

  const P = v3(), T = v3(), tmp = v3(), tmpT = v3(), L = v3();
  function keyPose(k, orbitPos, orbitTgt, fit, outP, outT) {
    if (!k[1]) { outP.copy(orbitPos); outT.copy(orbitTgt); return; }
    // narrow screens: same shot from further back so the subject stays in frame;
    // inside the cabin there is no further back (the roof), so the lens widens instead
    const f = k[4] === 'cabin' ? 1 : fit;
    outT.copy(k[2]); outP.copy(k[1]).sub(k[2]).multiplyScalar(f).add(k[2]);
  }

  function apply(t, clock, camera, orbitPos, orbitTgt, fit) {
    if (!keys || t <= STORY.start) {
      camera.position.copy(orbitPos); camera.lookAt(orbitTgt);
      if (camera.fov !== 30) { camera.fov = 30; camera.updateProjectionMatrix(); }
      hideFx();
      return neutral;
    }
    let i = 0; while (i < keys.length - 2 && t > keys[i + 1][0]) i++;
    const a = keys[i], b = keys[i + 1];
    const k = ease(smooth(a[0], b[0], t));
    keyPose(a, orbitPos, orbitTgt, fit, P, T);
    keyPose(b, orbitPos, orbitTgt, fit, tmp, tmpT);
    P.lerp(tmp, k); T.lerp(tmpT, k);
    camera.position.copy(P); camera.lookAt(T);
    const wide = (key) => (key[4] === 'cabin' ? 34 : 10);
    const fov = a[3] + (b[3] - a[3]) * k + (fit - 1) * (wide(a) + (wide(b) - wide(a)) * k);
    if (Math.abs(camera.fov - fov) > 1e-4) { camera.fov = fov; camera.updateProjectionMatrix(); }

    if (ready) {
      // 01 polishing
      const lampOn = smooth(4.6, 5.0, t) * (1 - smooth(9.4, 10.0, t));
      const polish = smooth(6.6, 8.6, t);
      decal.visible = lampOn > 0;
      swirlMat.uniforms.uOn.value = lampOn;
      swirlMat.uniforms.uPolish.value = polish * 1.1 - 0.05;
      const sweep = t < 6.6 ? smooth(4.9, 6.5, t) : smooth(8.6, 9.6, t);
      const lu = t < 6.6 ? -0.45 + sweep * 0.9 : t < 8.6 ? polish - 0.5 : 0.45 - sweep * 0.9;
      const lv = Math.sin(t * 2.2) * 0.12;
      L.copy(H0).addScaledVector(U, lu * decalSize.x).addScaledVector(V, lv * decalSize.y);
      swirlMat.uniforms.uLamp.value.copy(L);
      lamp.intensity = lampOn * 7;
      lamp.position.copy(L).addScaledVector(hoodN, 0.9).x += 0.25;
      lamp.target.position.copy(L);
      const haze = (t > 3.6 && t < 10.2) ? (1 - polish) * smooth(4.0, 4.8, t) : 0;
      ctx.bodyMat.clearcoatRoughness = 0.025 + 0.16 * haze;
      ctx.bodyMat.roughness = 0.3 + 0.18 * haze;
      pad.visible = t > 6.3 && t < 9.0;
      if (pad.visible) {
        const pu = polish * 1.1 - 0.55, pv = Math.sin(t * 5.0) * 0.18;
        tmp.copy(H0).addScaledVector(U, pu * decalSize.x).addScaledVector(V, pv * decalSize.y);
        const s = hit(decal, tmp.x, tmp.z) || { p: tmp, n: hoodN };
        const lift = 0.018 + (1 - smooth(6.3, 6.7, t)) * 0.25 + smooth(8.6, 9.0, t) * 0.25;
        pad.position.copy(s.p).addScaledVector(s.n, lift);
        pad.quaternion.setFromUnitVectors(up, s.n);
        padBody.rotation.y = t * 40; padRing.rotation.z = t * 40;
      }
      // 02 ceramic
      beadMesh.visible = t > 10.2 && t < 20.6;
      if (beadMesh.visible) placeBeads(Math.round(smooth(10.4, 13.2, t) * 200) / 200);
    }
    // 03 interior
    const inside = smooth(15.6, 16.8, t) * (1 - smooth(19.2, 20.2, t));
    cabin.position.set(T.x * 0.3, T.y + 0.4, T.z + 0.85);
    cabin.intensity = smooth(15.4, 16.6, t) * (1 - smooth(19.4, 20.2, t)) * 0.9;
    // finale: the lights surge back
    const surge = smooth(21.4, 22.0, t);
    const flick = t > 21.4 && t < 21.9 ? (Math.sin(t * 90) > 0 ? 1 : 0.55) : 1;
    const close = smooth(2.6, 4.4, t) * (1 - smooth(19.8, 21.6, t));
    return {
      spot: (1 + surge * 0.35) * flick * (1 - inside * 0.8),
      cone: 1 - close,
      rim: 1 + surge * 0.6,
      exposure: 1 - inside * 0.5,
      inside,
    };
  }

  function hideFx() {
    lamp.intensity = 0; cabin.intensity = 0;
    if (!ready) return;
    decal.visible = false; pad.visible = false; beadMesh.visible = false;
    ctx.bodyMat.clearcoatRoughness = 0.025; ctx.bodyMat.roughness = 0.3;
  }

  return { attach, prepare, apply };
}

function swirlTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 1024;
  const g = c.getContext('2d');
  g.fillStyle = '#000'; g.fillRect(0, 0, 1024, 1024);
  let s = 5; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
  for (let k = 0; k < 7; k++) { // holograms: arcs around buffer centres
    const cx = 120 + r() * 780, cy = 120 + r() * 780;
    for (let i = 0; i < 70; i++) {
      const rad = 10 + r() * 330, a0 = r() * Math.PI * 2, len = 0.25 + r() * 0.9;
      g.strokeStyle = `rgba(255,255,255,${0.25 + r() * 0.6})`; g.lineWidth = 0.6 + r() * 1.6;
      g.beginPath(); g.arc(cx, cy, rad, a0, a0 + len); g.stroke();
    }
  }
  for (let i = 0; i < 26; i++) { // straight scratches
    const x = r() * 1024, y = r() * 1024, a = r() * Math.PI, l = 80 + r() * 420;
    g.strokeStyle = `rgba(255,255,255,${0.4 + r() * 0.5})`; g.lineWidth = 0.8 + r() * 1.4;
    g.beginPath(); g.moveTo(x, y); g.lineTo(x + Math.cos(a) * l, y + Math.sin(a) * l); g.stroke();
  }
  const t = new THREE.CanvasTexture(c); t.anisotropy = 8; return t;
}

/* A small studio: overhead softboxes, green strips low on the walls. */
function buildLogoStudio() {
  const s = new THREE.Scene();
  s.background = new THREE.Color(0x050505);
  const box = (w, h, d, k, x, y, z, color = '#ffffff') => {
    const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k) }));
    m.position.set(x, y, z); s.add(m);
  };
  // behind the camera (−z): a tall softbox in bands, so flat faces catch a graded sheen
  box(9, 1.6, 0.1, 2.6, 0, 4.2, -9);
  box(9, 1.1, 0.1, 1.2, 0, 2.3, -9);
  box(9, 0.7, 0.1, 0.45, 0, 0.9, -9);
  box(2.2, 6, 0.1, 1.6, -5.5, 2.5, -7);
  box(2.2, 6, 0.1, 1.6, 5.5, 2.5, -7);
  // overhead strip and a warm kicker for the gold
  box(8, 0.1, 1.2, 2.2, 0, 7, -2);
  box(0.1, 4, 6, 0.9, 7, 2, 0, '#fff1dc');
  box(0.1, 4, 6, 0.7, -7, 2, 0, '#eef4ff');
  // a lit floor under the camera, so the lower letters (ROOM) catch light too
  box(14, 0.1, 10, 1.1, 0, -2.2, -5);
  box(14, 0.1, 4, 0.5, 0, -2.2, 2);
  // dim strips behind the logo for the orbit's back view
  box(9, 0.6, 0.1, 0.8, 0, 3.5, 9);
  return s;
}

function buildStudio() {
  const s = new THREE.Scene();
  s.background = new THREE.Color(0x010201);
  const box = (w, h, d, color, k, x, y, z) => {
    const m = new THREE.Mesh(
      new THREE.BoxGeometry(w, h, d),
      new THREE.MeshBasicMaterial({ color: new THREE.Color(color).multiplyScalar(k) }),
    );
    m.position.set(x, y, z);
    s.add(m);
  };
  // overhead strips along the car
  box(0.5, 0.05, 9, '#ffffff', 7, -1.2, 5, 0);
  box(0.5, 0.05, 9, '#ffffff', 7, 1.2, 5, 0);
  box(3.2, 0.05, 0.4, '#ffffff', 4, 0, 4.6, 3.6);
  // green strips low on side walls
  box(0.05, 0.08, 12, '#3cf28c', 2.2, -7, 1.0, 0);
  box(0.05, 0.08, 12, '#3cf28c', 2.2, 7, 1.0, 0);
  box(10, 0.06, 0.05, '#3cf28c', 1.4, 0, 0.6, -7.5);
  // faint front panel for bumper highlights
  box(6, 1.2, 0.05, '#cfe3d8', 1.1, 0, 1.6, 8);
  // studio reflections that read on black paint: a softbox over the nose,
  // tall strips at the front corners, a long line along each side wall
  box(4.2, 0.05, 1.4, '#ffffff', 3.2, 0, 5.3, -2.6);
  box(0.28, 3.4, 0.05, '#ffffff', 2.4, -4.4, 2.3, -5.2);
  box(0.28, 3.4, 0.05, '#ffffff', 2.4, 4.4, 2.3, -5.2);
  box(0.05, 0.14, 10, '#e9fff3', 1.5, -6.6, 2.5, 0);
  box(0.05, 0.14, 10, '#e9fff3', 1.5, 6.6, 2.5, 0);
  return s;
}

function radialTexture() {
  const c = document.createElement('canvas');
  c.width = c.height = 256;
  const g = c.getContext('2d');
  const grd = g.createRadialGradient(128, 128, 10, 128, 128, 128);
  grd.addColorStop(0, '#ffffff');
  grd.addColorStop(0.45, '#bbbbbb');
  grd.addColorStop(1, '#000000');
  g.fillStyle = grd;
  g.fillRect(0, 0, 256, 256);
  const t = new THREE.CanvasTexture(c);
  return t;
}
