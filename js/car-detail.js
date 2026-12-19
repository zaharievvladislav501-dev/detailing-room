/*
  Detail pass for the BMW X6 (G06) stand-in model, applied after hero.js has
  fitted the car (4.6 m long, nose to -Z, wheels on the floor).
  - an M-style steering wheel in place of the low-poly one (same centre/plane)
  - lit displays: instrument cluster + central display
  - ambient light strips on the dash and doors (BMW-style, in the brand green)
  - leather grain, metallic flake in the paint, sharper textures at angles
  Coordinates below were measured on this model after the fit; if the model
  changes, detailCar() finds no steering wheel and does nothing.
*/
import * as THREE from 'three';

const GREEN = new THREE.Color('#3cf28c');

// Display corners in fitted world space (TL, TR, BR, BL), measured by raycasting.
const CLUSTER = [[-0.548, 1.152, -0.628], [-0.214, 1.152, -0.624], [-0.192, 1.071, -0.593], [-0.540, 1.068, -0.590]];
const CENTRE = [[-0.142, 1.163, -0.617], [0.124, 1.164, -0.570], [0.119, 1.072, -0.538], [-0.145, 1.070, -0.589]];

export function detailCar(car, { renderer, bodyMat, lowPower = false } = {}) {
  let wheel = null, body = null, interior = null;
  const interiors = [];
  car.traverse((o) => {
    if (!o.isMesh) return;
    if (o.name === 'steering_leather') wheel = o;
    if (o.name === 'body') body = o;
    if (o.name === 'interior') { interior = o; interiors.push(o); }
  });
  if (!wheel || !body) return null;

  const group = new THREE.Group();
  group.name = 'detail';
  const maxAniso = Math.min(8, renderer.capabilities.getMaxAnisotropy());

  // Sharper textures at grazing angles (tyre sidewalls, door cards, badges).
  car.traverse((o) => {
    if (!o.isMesh) return;
    const mats = Array.isArray(o.material) ? o.material : [o.material];
    mats.forEach((m) => ['map', 'normalMap', 'roughnessMap'].forEach((k) => {
      if (m[k]) { m[k].anisotropy = maxAniso; m[k].needsUpdate = true; }
    }));
  });

  /* ── Paint: fine metallic flake under the clear coat ── */
  if (bodyMat && !lowPower) {
    bodyMat.normalMap = flakeTexture();
    bodyMat.normalMap.repeat.set(18, 18);
    bodyMat.normalScale = new THREE.Vector2(0.07, 0.07);
    bodyMat.needsUpdate = true;
  }

  /* ── Leather: grain + soft sheen ── */
  const grain = leatherTexture();
  const leather = (color) => new THREE.MeshPhysicalMaterial({
    color, roughness: 0.58, metalness: 0, sheen: 0.35, sheenRoughness: 0.6, sheenColor: new THREE.Color(0x3a3430),
    normalMap: grain, normalScale: new THREE.Vector2(0.35, 0.35),
  });
  if (interior) {
    const m = interior.material;
    interior.material = leather(m.color ? m.color.clone() : new THREE.Color(0x0b0a09));
    interior.material.side = m.side;
  }

  /* ── Steering wheel: same centre and plane, M-sport shape ── */
  // Wheel plane measured on the original rim (its triangles also hold the
  // column, which fools a fitted plane): centre, and 22° back from vertical.
  const fit = wheelFrame(wheel);
  fit.centre.set(fit.centre.x, 1.09, -0.39);
  fit.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeRotationX(-THREE.MathUtils.degToRad(22)));
  wheel.visible = false;
  interiors.forEach((m) => clearOldWheel(m, fit));
  clearLenses(car);
  lightLamps(car);
  group.add(daytimeLights());
  const sw = steeringWheel(leather(new THREE.Color(0x0c0b0a)));
  sw.position.copy(fit.centre);
  sw.quaternion.copy(fit.quaternion);
  sw.scale.setScalar(0.92);             // model is ~93% of the real car's length
  group.add(sw);

  /* ── Displays ── */
  group.add(screen(CLUSTER, clusterTexture(), 0.004));
  group.add(screen(CENTRE, centreTexture(), 0.004));

  /* ── Ambient light: strips traced over the trim by raycasting ── */
  const strip = new THREE.MeshBasicMaterial({ color: GREEN.clone().multiplyScalar(1.6), toneMapped: false });
  const ray = new THREE.Raycaster();
  const targets = [];
  car.traverse((o) => { if (o.isMesh && /^(dash|door_cards|interior)$/.test(o.name)) targets.push(o); });
  const byName = (n) => targets.filter((t) => t.name === n);
  const hitAt = (from, dir, only, ok) => {
    ray.set(from, dir);
    ray.far = 1.2;
    const sides = targets.map((t) => { const s = t.material.side; t.material.side = THREE.DoubleSide; return s; });
    const h = ray.intersectObjects(targets, false)[0];
    targets.forEach((t, i) => { t.material.side = sides[i]; });
    if (!h || !only.includes(h.object) || !ok(h.point)) return null;
    return h.point.clone().addScaledVector(dir, -0.006);
  };
  // one tube per unbroken run of hits; a jump means the line left the panel
  const trace = (points) => {
    let run = [];
    const flush = () => {
      if (run.length >= 5) {
        const curve = new THREE.CatmullRomCurve3(run);
        group.add(new THREE.Mesh(new THREE.TubeGeometry(curve, run.length * 3, 0.0022, 6, false), strip));
      }
      run = [];
    };
    points.forEach((p) => {
      if (!p) { flush(); return; }
      if (run.length && p.distanceTo(run[run.length - 1]) > 0.06) flush();
      run.push(p);
    });
    flush();
  };
  // dash: a line across the cabin just under the displays
  const dash = [];
  for (let x = -0.68; x <= 0.68; x += 0.03) dash.push(hitAt(new THREE.Vector3(x, 0.985, 0.25), new THREE.Vector3(0, 0, -1), byName('dash'), (p) => p.z < -0.38));
  trace(dash);
  // front doors: a line along each door card
  for (const side of [-1, 1]) {
    const door = [];
    for (let z = -0.42; z <= 0.62; z += 0.03) door.push(hitAt(new THREE.Vector3(0, 0.955, z), new THREE.Vector3(side, 0, 0), byName('door_cards'), (p) => Math.abs(p.x) > 0.6));
    trace(door);
  }

  // The cabin's own soft green fill, seen only from inside.
  const glow = new THREE.PointLight(GREEN, 0, 1.6, 1.8);
  glow.position.set(0, 1.0, -0.35);
  group.add(glow);

  car.parent.add(group);
  return { group, glow };
}

/* Wheel plane from the old mesh: centre = bbox centre, normal = least-variance axis. */
function wheelFrame(mesh) {
  const pos = mesh.geometry.attributes.position;
  const v = new THREE.Vector3(), pts = [];
  for (let i = 0; i < pos.count; i += 2) pts.push(v.fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld).clone());
  const centre = new THREE.Box3().setFromPoints(pts).getCenter(new THREE.Vector3());
  // covariance → smallest eigenvector by power iteration on (trace·I − C)
  const c = [[0, 0, 0], [0, 0, 0], [0, 0, 0]];
  pts.forEach((p) => {
    const d = [p.x - centre.x, p.y - centre.y, p.z - centre.z];
    for (let i = 0; i < 3; i++) for (let j = 0; j < 3; j++) c[i][j] += d[i] * d[j];
  });
  const tr = c[0][0] + c[1][1] + c[2][2];
  let n = new THREE.Vector3(0.1, 0.4, 0.9);
  for (let k = 0; k < 60; k++) {
    const x = (tr - c[0][0]) * n.x - c[0][1] * n.y - c[0][2] * n.z;
    const y = -c[1][0] * n.x + (tr - c[1][1]) * n.y - c[1][2] * n.z;
    const z = -c[2][0] * n.x - c[2][1] * n.y + (tr - c[2][2]) * n.z;
    n.set(x, y, z).normalize();
  }
  if (n.z < 0) n.negate();                          // face the driver (rearwards = +Z)
  const up = new THREE.Vector3(0, 1, 0).projectOnPlane(n).normalize();
  const right = new THREE.Vector3().crossVectors(up, n).normalize();
  const m = new THREE.Matrix4().makeBasis(right, up, n);
  return { centre, quaternion: new THREE.Quaternion().setFromRotationMatrix(m) };
}

/* M-sport style wheel in its own frame: X right, Y up, Z towards the driver. */
function steeringWheel(leatherMat) {
  const g = new THREE.Group();
  const gloss = new THREE.MeshPhysicalMaterial({ color: 0x060707, metalness: 0.1, roughness: 0.22, clearcoat: 1, clearcoatRoughness: 0.08 });
  const satin = new THREE.MeshStandardMaterial({ color: 0x9aa0a4, metalness: 1, roughness: 0.3 });
  const dark = new THREE.MeshStandardMaterial({ color: 0x0b0c0c, metalness: 0.2, roughness: 0.62 });
  const R = 0.183;
  const add = (geo, mat, x = 0, y = 0, z = 0) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; };
  const plate = (shape, depth, bevel) => {
    const geo = new THREE.ExtrudeGeometry(shape, { depth, bevelEnabled: true, bevelThickness: bevel, bevelSize: bevel, bevelSegments: 4, curveSegments: 18 });
    geo.translate(0, 0, -depth / 2);
    return geo;
  };
  const rounded = (w, h, r, topW = w) => {
    const s = new THREE.Shape(), hw = w / 2, ht = topW / 2, hh = h / 2;
    s.moveTo(-hw + r, -hh); s.lineTo(hw - r, -hh); s.quadraticCurveTo(hw, -hh, hw, -hh + r);
    s.lineTo(ht, hh - r); s.quadraticCurveTo(ht, hh, ht - r, hh); s.lineTo(-ht + r, hh);
    s.quadraticCurveTo(-ht, hh, -ht, hh - r); s.lineTo(-hw, -hh + r); s.quadraticCurveTo(-hw, -hh, -hw + r, -hh);
    return s;
  };

  // rim: round leather section, fuller at the 9 and 3 o'clock grips, flat at the bottom
  const pts = [];
  for (let i = 0; i < 128; i++) {
    const a = (i / 128) * Math.PI * 2;
    let y = Math.sin(a) * R;
    if (y < -R * 0.9) y = -R * 0.9 + (y + R * 0.9) * 0.25;
    pts.push(new THREE.Vector3(Math.cos(a) * R, y, 0));
  }
  const rimGeo = new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts, true, 'centripetal'), 256, 0.0175, 20, true);
  const p = rimGeo.attributes.position, nrm = rimGeo.attributes.normal, tmp = new THREE.Vector3(), nv = new THREE.Vector3();
  for (let i = 0; i < p.count; i++) {
    tmp.fromBufferAttribute(p, i); nv.fromBufferAttribute(nrm, i);
    const a = Math.atan2(tmp.y, tmp.x);
    tmp.addScaledVector(nv, Math.pow(Math.abs(Math.cos(a)), 8) * 0.004);
    tmp.z *= 1.08;
    p.setXYZ(i, tmp.x, tmp.y, tmp.z);
  }
  rimGeo.computeVertexNormals();
  add(rimGeo, leatherMat);
  // 12 o'clock marker, M-style tricolour reduced to the brand green
  const mark = add(new THREE.TorusGeometry(R, 0.0179, 12, 24, 0.07), new THREE.MeshStandardMaterial({ color: 0x1f6b43, roughness: 0.55 }));
  mark.rotation.z = Math.PI / 2 - 0.035;

  // spokes: wide gloss-black arms at 3 and 9 o'clock, satin edge underneath
  for (const sx of [-1, 1]) {
    const s = new THREE.Shape();
    s.moveTo(0.055, 0.03); s.lineTo(R - 0.004, 0.018); s.lineTo(R - 0.004, -0.03); s.quadraticCurveTo(0.12, -0.05, 0.055, -0.05); s.lineTo(0.055, 0.03);
    const arm = add(plate(s, 0.012, 0.004), gloss, 0, -0.004, -0.012);
    arm.scale.x = sx;
    const edge = add(new THREE.BoxGeometry(0.1, 0.0035, 0.006), satin, sx * 0.118, -0.048, -0.006);
    edge.rotation.z = sx * 0.08;
    // button cluster
    add(plate(rounded(0.058, 0.032, 0.008), 0.003, 0.0015), dark, sx * 0.112, 0.0, 0.0);
    for (let i = 0; i < 4; i++) {
      const b = add(new THREE.CylinderGeometry(0.0042, 0.0042, 0.0025, 20), satin, sx * (0.094 + (i % 2) * 0.034), 0.0075 - Math.floor(i / 2) * 0.015, 0.0035);
      b.rotation.x = Math.PI / 2;
    }
    // shift paddle behind the arm
    const paddle = add(plate(rounded(0.07, 0.045, 0.012), 0.004, 0.0015), satin, sx * 0.135, 0.02, -0.05);
    paddle.rotation.z = sx * -0.25;
  }

  // lower spoke: split satin twin bars, the M signature
  for (const sx of [-1, 1]) {
    const s = new THREE.Shape();
    s.moveTo(sx * 0.008, -0.045); s.lineTo(sx * 0.026, -0.045); s.lineTo(sx * 0.02, -R * 0.9 + 0.004); s.lineTo(sx * 0.006, -R * 0.9 + 0.004);
    add(plate(s, 0.008, 0.002), satin, 0, 0, -0.008);
  }

  // airbag cover: soft rounded trapezoid, BMW proportions
  const hub = add(plate(rounded(0.142, 0.1, 0.034, 0.128), 0.026, 0.012), leatherMat, 0, 0.002, -0.012);
  hub.scale.z = 1;
  const badge = add(new THREE.CylinderGeometry(0.013, 0.013, 0.003, 40), satin, 0, 0.012, 0.0145);
  badge.rotation.x = Math.PI / 2;
  const badgeIn = add(new THREE.CylinderGeometry(0.0105, 0.0105, 0.0032, 40), dark, 0, 0.012, 0.0148);
  badgeIn.rotation.x = Math.PI / 2;

  // column and shroud into the dash
  const col = add(new THREE.CylinderGeometry(0.028, 0.034, 0.08, 28), dark, 0, 0, -0.07);
  col.rotation.x = Math.PI / 2;
  const shroud = add(new THREE.CylinderGeometry(0.048, 0.056, 0.2, 32), dark, 0, -0.01, -0.2);
  shroud.rotation.x = Math.PI / 2; shroud.scale.set(1.35, 1, 0.85);
  return g;
}

/* Hide what is left of the original wheel inside the cabin mesh: triangles
   lying in the wheel's plane, within its radius. */
function clearOldWheel(mesh, fit) {
  const geo = mesh.geometry, pos = geo.attributes.position;
  const inv = new THREE.Matrix4().compose(fit.centre, fit.quaternion, new THREE.Vector3(1, 1, 1)).invert()
    .multiply(mesh.matrixWorld);
  const v = new THREE.Vector3();
  const inside = new Uint8Array(pos.count);
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(inv);
    inside[i] = Math.abs(v.z) < 0.055 && Math.hypot(v.x, v.y) < 0.225 ? 1 : 0;
  }
  const idx = geo.index ? geo.index.array : null;
  const n = idx ? idx.length : pos.count;
  const keep = [];
  let dropped = 0;
  for (let i = 0; i < n; i += 3) {
    const a = idx ? idx[i] : i, b = idx ? idx[i + 1] : i + 1, c = idx ? idx[i + 2] : i + 2;
    if (inside[a] && inside[b] && inside[c]) { dropped++; continue; }
    keep.push(a, b, c);
  }
  if (dropped) geo.setIndex(keep);
  return dropped;
}

/* The headlight lenses share the tinted window glass; give them their own
   clear, hard-coated lens so the units' insides read. */
function clearLenses(car) {
  let glass = null;
  car.traverse((o) => { if (o.isMesh && o.name === 'glass' && !glass) glass = o; });
  if (!glass) return;
  const geo = glass.geometry, pos = geo.attributes.position;
  const toWorld = glass.matrixWorld, v = new THREE.Vector3();
  const lens = new Uint8Array(pos.count);
  for (let i = 0; i < pos.count; i++) {
    v.fromBufferAttribute(pos, i).applyMatrix4(toWorld);
    lens[i] = v.z < -1.6 && v.y < 1.0 ? 1 : 0;
  }
  const idx = geo.index.array, keep = [], take = [];
  for (let i = 0; i < idx.length; i += 3) {
    const a = idx[i], b = idx[i + 1], c = idx[i + 2];
    (lens[a] && lens[b] && lens[c] ? take : keep).push(a, b, c);
  }
  if (!take.length) return;
  geo.setIndex(keep);
  const lgeo = geo.clone();
  lgeo.setIndex(take);
  const mesh = new THREE.Mesh(lgeo, new THREE.MeshPhysicalMaterial({
    color: 0xffffff, metalness: 0, roughness: 0.04, transparent: true, opacity: 0.12,
    clearcoat: 1, clearcoatRoughness: 0.02, side: THREE.DoubleSide, depthWrite: false,
  }));
  mesh.name = 'headlight_lens';
  mesh.position.copy(glass.position); mesh.quaternion.copy(glass.quaternion); mesh.scale.copy(glass.scale);
  mesh.renderOrder = 3;
  glass.parent.add(mesh);
}

/* Lit lamps: white DRL/headlight reflectors, red tail lamps. */
function lightLamps(car) {
  car.traverse((o) => {
    if (!o.isMesh) return;
    if (o.name === 'lamp_reflector') {
      o.material = o.material.clone();
      o.material.emissive = new THREE.Color(0xeaf6ff);
      o.material.emissiveIntensity = 0.85;
    }
    if (o.name === 'lamp_housing') {               // inner chrome of the headlight units
      o.material = o.material.clone();
      o.material.emissive = new THREE.Color(0xdfeeff);
      o.material.emissiveIntensity = 0.06;
    }
    if (o.name === 'accent_blue') {                 // the laser light's blue accent
      o.material = o.material.clone();
      o.material.emissive = new THREE.Color(0x2a6dff);
      o.material.emissiveIntensity = 0.9;
    }
    if (o.name === 'tail_red') {
      o.material = o.material.clone();
      o.material.emissive = new THREE.Color(0xff1a10);
      o.material.emissiveIntensity = 1.4;
    }
  });
}

/* BMW-style hexagonal daytime running lights, traced inside the two headlight
   modules on each side (measured on the model; the units' own inner parts
   share the dark wheel material and cannot glow). */
function daytimeLights() {
  const g = new THREE.Group();
  const mat = new THREE.MeshBasicMaterial({ color: new THREE.Color(0xeef6ff).multiplyScalar(2.6), toneMapped: false });
  const halo = new THREE.MeshBasicMaterial({ map: haloTexture(), color: 0xcfe6ff, transparent: true, opacity: 0.28, blending: THREE.AdditiveBlending, depthWrite: false, toneMapped: false });
  const modules = [ // centre x, y, z, width, height
    [-0.593, 0.835, -2.075, 0.118, 0.088],
    [-0.756, 0.837, -1.962, 0.146, 0.094],
  ];
  for (const side of [1, -1]) {
    for (const [x, y, z, w, h] of modules) {
      const pts = [[-0.5, 0], [-0.31, 0.5], [0.31, 0.5], [0.5, 0], [0.31, -0.5], [-0.31, -0.5]]
        .map(([u, v]) => new THREE.Vector3(side * (x + u * w), y + v * h, z));
      const curve = new THREE.CatmullRomCurve3(pts, true, 'catmullrom', 0.12);
      g.add(new THREE.Mesh(new THREE.TubeGeometry(curve, 72, 0.0026, 6, true), mat));
      const glow = new THREE.Mesh(new THREE.PlaneGeometry(w * 1.9, h * 2.1), halo);
      glow.position.set(side * x, y, z - 0.004);
      glow.rotation.y = Math.PI;
      g.add(glow);
    }
  }
  return g;
}

function haloTexture() {
  return canvasTex(128, 128, (ctx) => {
    const r = ctx.createRadialGradient(64, 64, 4, 64, 64, 64);
    r.addColorStop(0, 'rgba(255,255,255,0.9)'); r.addColorStop(0.45, 'rgba(255,255,255,0.25)'); r.addColorStop(1, 'rgba(255,255,255,0)');
    ctx.fillStyle = r; ctx.fillRect(0, 0, 128, 128);
  });
}

function screen(c, texture, lift) {
  const [tl, tr, br, bl] = c.map((p) => new THREE.Vector3(...p));
  const n = new THREE.Vector3().crossVectors(tr.clone().sub(tl), bl.clone().sub(tl)).normalize();
  if (n.z < 0) n.negate();
  const off = n.multiplyScalar(lift);
  const geo = new THREE.BufferGeometry();
  const P = [tl, tr, br, bl].map((p) => p.clone().add(off));
  geo.setAttribute('position', new THREE.Float32BufferAttribute(P.flatMap((p) => p.toArray()), 3));
  geo.setAttribute('uv', new THREE.Float32BufferAttribute([0, 1, 1, 1, 1, 0, 0, 0], 2));
  geo.setIndex([0, 3, 1, 1, 3, 2]);
  geo.computeVertexNormals();
  const m = new THREE.Mesh(geo, new THREE.MeshBasicMaterial({ map: texture, toneMapped: false, side: THREE.DoubleSide, polygonOffset: true, polygonOffsetFactor: -2 }));
  m.renderOrder = 3;
  // cover glass: faint reflections of the cabin over the picture
  const glass = new THREE.Mesh(geo.clone().translate(off.x * 0.25, off.y * 0.25, off.z * 0.25), new THREE.MeshPhysicalMaterial({
    color: 0x000000, metalness: 0, roughness: 0.06, clearcoat: 1, clearcoatRoughness: 0.04,
    transparent: true, opacity: 0.22, depthWrite: false, side: THREE.DoubleSide,
  }));
  glass.renderOrder = 4;
  m.add(glass);
  return m;
}

/* ── Textures drawn on canvas ── */
function canvasTex(w, h, draw, srgb = true) {
  const c = document.createElement('canvas'); c.width = w; c.height = h;
  draw(c.getContext('2d'), w, h);
  const t = new THREE.CanvasTexture(c);
  if (srgb) t.colorSpace = THREE.SRGBColorSpace;
  t.anisotropy = 8;
  return t;
}

function clusterTexture() {
  return canvasTex(1024, 256, (g, w, h) => {
    g.fillStyle = '#030505'; g.fillRect(0, 0, w, h);
    const arc = (cx, flip) => {
      g.lineCap = 'round';
      g.strokeStyle = 'rgba(160,180,170,0.18)'; g.lineWidth = 6;
      g.beginPath(); g.arc(cx, 300, 250, Math.PI * 1.15, Math.PI * 1.85); g.stroke();
      g.strokeStyle = '#3cf28c'; g.lineWidth = 6;
      const a0 = flip ? Math.PI * 1.85 : Math.PI * 1.15;
      g.beginPath(); g.arc(cx, 300, 250, flip ? a0 - 0.32 : a0, flip ? a0 : a0 + 0.32); g.stroke();
      for (let i = 0; i <= 12; i++) {
        const a = Math.PI * 1.15 + (i / 12) * Math.PI * 0.7;
        g.strokeStyle = 'rgba(220,235,228,0.55)'; g.lineWidth = 2;
        g.beginPath(); g.moveTo(cx + Math.cos(a) * 232, 300 + Math.sin(a) * 232); g.lineTo(cx + Math.cos(a) * 244, 300 + Math.sin(a) * 244); g.stroke();
      }
    };
    arc(230, false); arc(w - 230, true);
    g.fillStyle = '#e8f1ec'; g.textAlign = 'center';
    g.font = '600 92px Unbounded, Arial, sans-serif'; g.fillText('0', 230, 190);
    g.font = '500 22px Geologica, Arial, sans-serif'; g.fillStyle = 'rgba(220,235,228,0.6)'; g.fillText('km/h', 230, 226);
    g.font = '600 40px Unbounded, Arial, sans-serif'; g.fillStyle = '#e8f1ec'; g.fillText('P', w - 230, 186);
    g.font = '500 20px Geologica, Arial, sans-serif'; g.fillStyle = 'rgba(220,235,228,0.6)'; g.fillText('READY', w - 230, 222);
    g.fillStyle = 'rgba(60,242,140,0.85)'; g.fillRect(w / 2 - 70, 120, 140, 3);
    g.font = '500 22px Geologica, Arial, sans-serif'; g.fillStyle = 'rgba(232,241,236,0.8)'; g.fillText('21°C', w / 2, 100);
  });
}

function centreTexture() {
  return canvasTex(1024, 384, (g, w, h) => {
    const bg = g.createLinearGradient(0, 0, w, h);
    bg.addColorStop(0, '#06100b'); bg.addColorStop(1, '#020403');
    g.fillStyle = bg; g.fillRect(0, 0, w, h);
    // faint map grid on the right
    g.strokeStyle = 'rgba(60,242,140,0.12)'; g.lineWidth = 2;
    for (let i = 0; i < 14; i++) { g.beginPath(); g.moveTo(560 + i * 40, 0); g.lineTo(480 + i * 52, h); g.stroke(); }
    g.strokeStyle = 'rgba(60,242,140,0.55)'; g.lineWidth = 5;
    g.beginPath(); g.moveTo(600, h); g.bezierCurveTo(700, 250, 760, 210, 980, 120); g.stroke();
    // welcome tile
    g.fillStyle = '#e8f1ec'; g.textAlign = 'left';
    g.font = '700 54px Unbounded, Arial, sans-serif'; g.fillText('DETAILING', 56, 150);
    g.strokeStyle = 'rgba(232,241,236,0.8)'; g.lineWidth = 2;
    g.font = '700 54px Unbounded, Arial, sans-serif'; g.strokeText('ROOM', 56, 214);
    g.font = '400 24px Geologica, Arial, sans-serif'; g.fillStyle = 'rgba(232,241,236,0.62)'; g.fillText('Горубляне, София', 58, 262);
    g.fillStyle = 'rgba(60,242,140,0.9)'; g.fillRect(56, 296, 64, 4);
    // status bar
    g.font = '500 20px Geologica, Arial, sans-serif'; g.fillStyle = 'rgba(232,241,236,0.55)';
    g.fillText('12:00', 40, 40); g.textAlign = 'right'; g.fillText('21°C', w - 40, 40);
  });
}

function flakeTexture() {
  // tiny random normals = metallic flake glints
  const t = canvasTex(256, 256, (g, w, h) => {
    const img = g.createImageData(w, h);
    let s = 7; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
    for (let i = 0; i < w * h; i++) {
      const x = (r() - 0.5) * 2, y = (r() - 0.5) * 2;
      img.data[i * 4] = 128 + x * 127; img.data[i * 4 + 1] = 128 + y * 127; img.data[i * 4 + 2] = 255; img.data[i * 4 + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  }, false);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  return t;
}

function leatherTexture() {
  // pebble grain as a height field → normal map
  const N = 256;
  const t = canvasTex(N, N, (g) => {
    let s = 3; const r = () => (s = (s * 16807) % 2147483647) / 2147483647;
    const hgt = new Float32Array(N * N);
    for (let k = 0; k < 1400; k++) {
      const cx = r() * N, cy = r() * N, rad = 2 + r() * 5;
      for (let y = -8; y <= 8; y++) for (let x = -8; x <= 8; x++) {
        const d = Math.hypot(x, y) / rad;
        if (d < 1) { const xi = (Math.floor(cx + x) + N) % N, yi = (Math.floor(cy + y) + N) % N; hgt[yi * N + xi] = Math.max(hgt[yi * N + xi], Math.sqrt(1 - d * d)); }
      }
    }
    const img = g.createImageData(N, N);
    for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) {
      const hL = hgt[y * N + (x + N - 1) % N], hR = hgt[y * N + (x + 1) % N];
      const hU = hgt[((y + N - 1) % N) * N + x], hD = hgt[((y + 1) % N) * N + x];
      const nx = (hL - hR) * 1.5, ny = (hU - hD) * 1.5, l = Math.hypot(nx, ny, 1);
      const i = (y * N + x) * 4;
      img.data[i] = (nx / l * 0.5 + 0.5) * 255; img.data[i + 1] = (ny / l * 0.5 + 0.5) * 255; img.data[i + 2] = (1 / l * 0.5 + 0.5) * 255; img.data[i + 3] = 255;
    }
    g.putImageData(img, 0, 0);
  }, false);
  t.wrapS = t.wrapT = THREE.RepeatWrapping;
  t.repeat.set(24, 24);
  return t;
}
