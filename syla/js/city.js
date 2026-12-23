// Нощният коледен град: истински сгради с изпечена светлина, улици с мокър асфалт, коли, гирлянди, елха и сняг.
// Координати като в Blender: x надясно, y навътре (магазинът гледа към -y), z нагоре; в three това е (x, z, -y).
import * as THREE from 'three';

const rnd = seed => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const P3 = (x, y, z) => new THREE.Vector3(x, z, -y);
export const STREET_X = [-150, -60, 60, 150], STREET_Y = [-169.5, -89.5, -9.5, 70.5, 150.5];
const LINE = 9.5, CURB = 5.15, ROAD = -.14, TREE = [-60, -89.5];
const IDS = ['ff1', 'ff3', 'ff5', 'ff8', 'ff12', 'ff9', 'ff4', 'cl1', 'deco', 'cof', 'res3', 'tow', 'bof', 'shop'];
export const CITY_TEX = IDS;
const LOW = ['ff1', 'ff3', 'ff5', 'ff8', 'ff12', 'ff9', 'ff4', 'cl1'], BIG = ['deco', 'cof', 'res3', 'tow'];
const FOG = dens => `vec3 fogged(vec3 c, float d, float h){ float f=1.-exp(-d*${dens}); f=f*f*(3.-2.*f); float w=exp(-max(h,0.)/26.); return mix(c, mix(vec3(.010,.011,.021),vec3(.058,.030,.026),w), f*.94); }`;
const END = `\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n`;

/* ---------------------------------------------------------------- подредба */
function layout(meta) {
  const r = rnd(2411), out = [], W = id => meta[id].w;
  const fill = (L, first, last, pool) => {              // редица сгради, която запълва дължината почти точно
    let best = null; for (let k = 0; k < 500; k++) {
      const s = first ? [first] : []; let w = s.reduce((a, i) => a + W(i), 0) + (last ? W(last) : 0); if (w > L * 1.06) return first || last ? fill(L, null, null, pool) : [pool[3]];
      for (let g = 0; g < 14 && w < L * .95; g++) { const c = pool[Math.floor(r() * pool.length)]; if (c === s.at(-1) || w + W(c) > L * 1.06) continue; s.push(c); w += W(c); }
      if (last) s.push(last); const e = Math.abs(Math.log(L / w)); if (!best || e < best.e) best = { s, e, k: L / w }; if (e < .012) break;
    } return best;
  };
  const row = (ids, k, x, y, dir) => { for (const id of ids) { const w = W(id) * k; out.push({ id, x: x + dir * w / 2, y, a: dir > 0 ? 0 : Math.PI, k }); x += dir * w; } };
  const xs = [-240, ...STREET_X, 240], ys = [-250, ...STREET_Y, 230];
  for (let a = 0; a < xs.length - 1; a++) for (let b = 0; b < ys.length - 1; b++) {
    const x0 = xs[a] + LINE, x1 = xs[a + 1] - LINE, y0 = ys[b] + LINE, y1 = ys[b + 1] - LINE, L = x1 - x0, home = x0 < 0 && x1 > 0 && Math.abs(y0) < 1;
    if (home) { row(['ff12', 'ff3', 'ff8'], 45.5 / (W('ff12') + W('ff3') + W('ff8')), x0, y0, 1); out.push({ id: 'shop', x: 0, y: 0, a: 0, k: 1 }); row(['ff5', 'ff12', 'ff4'], 45.5 / (W('ff5') + W('ff12') + W('ff4')), 5, y0, 1); }
    else { const A = BIG[Math.floor(r() * 4)], B = BIG[Math.floor(r() * 4)], f = fill(L, A, L > 85 ? B : null, LOW); row(f.s, f.k, x0, y0, 1); }
    const f = fill(L, r() > .55 ? 'bof' : null, null, LOW); row(f.s, f.k, x1, y1, -1);
    for (const [x, ang] of [[x0, -Math.PI / 2], [x1, Math.PI / 2]]) {   // празнината към напречната улица
      const at = out.filter(o => Math.abs(o.x - x) < W(o.id) * .62 && o.y >= y0 - 1 && o.y <= y1 + 1); let lo = y0, hi = y1; for (const o of at) if (o.a === 0) lo = Math.max(lo, y0 + meta[o.id].d); else hi = Math.min(hi, y1 - meta[o.id].d);
      if (hi - lo > 8) { const n = Math.max(1, Math.round((hi - lo) / 11)); for (let i = 0; i < n; i++) { const id = (i + a + b) % 2 ? 'ff8' : 'ff4', w = (hi - lo) / n; out.push({ id, x, y: lo + (i + .5) * w, a: ang, k: w / W(id) }); } }
    }
  }
  return out;
}

export async function createCity({ gltf, meta, tex, glow, uniforms, mobile, renderer, streetGroup }) {
  const group = new THREE.Group(), r = rnd(77), u = uniforms, mesh = {}; gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(o => { if (o.isMesh) mesh[o.parent && o.parent !== gltf.scene && /^(b_|i_|car|lamp)/.test(o.parent.name) ? o.parent.name : o.name] = o; });
  const FOG_ = FOG(mobile ? '.0088' : '.0050');
  const FAR = mobile ? 250 : 420, lit = (frag, extra = {}, opt = {}) => new THREE.ShaderMaterial({ uniforms: { t: u.t, ...extra }, ...opt,
    vertexShader: `varying vec2 U; varying vec3 W; varying vec3 N; void main(){ U=uv; mat4 m=modelMatrix; mat4 im=mat4(1.);\n#ifdef USE_INSTANCING\n im=instanceMatrix;\n#endif\n vec4 w=im*vec4(position,1.); W=w.xyz; N=normalize(mat3(im)*normal); w=m*w; gl_Position=projectionMatrix*viewMatrix*w; }`,
    fragmentShader: `uniform float t; varying vec2 U; varying vec3 W; varying vec3 N; ${FOG_}\n${frag}` });
  /* ---- групи от копия с отсяване по видимост: рисува се само това, което е в кадъра */
  const sets = [];
  const setOf = (name, mat, items, far, r0, extra) => {
    const o = mesh[name]; if (!o || !items.length) return null; const im = new THREE.InstancedMesh(o.geometry, mat, items.length); im.frustumCulled = false; im.count = 0;
    const base = o.matrixWorld.clone(); for (const i of items) (i.m ||= {})[name] = new THREE.Matrix4().compose(P3(i.x, i.y, i.z || 0), new THREE.Quaternion().setFromAxisAngle(new THREE.Vector3(0, 1, 0), i.a), new THREE.Vector3(i.k || 1, 1, 1)).multiply(base);
    group.add(im); const s = { im, items, far, r0, name, base }; sets.push(s); return s;
  };
  const B = layout(meta), by = {}; for (const b of B) (by[b.id] ||= []).push(b);
  for (const id of IDS) {
    const map = tex['city/' + id], H = meta[id].h; if (!by[id] || !map) continue;
    setOf('b_' + id, lit(`uniform sampler2D map; void main(){ vec3 c=texture2D(map,U).rgb*2.5; float l=max(c.r,max(c.g,c.b)); c*=mix(1.9,1.25,smoothstep(.05,.7,l)); if(N.y>.6) c=mix(c,vec3(dot(c,vec3(.3,.5,.2)))*vec3(.98,1.02,1.18),.62); if(W.y<9.) c*=1.+.30*(1.-W.y/9.); gl_FragColor=vec4(fogged(c,distance(W,cameraPosition),W.y),1.);${END}}`, { map: { value: map } }), by[id], FAR, Math.hypot(meta[id].w, H, meta[id].d) * .62);
    const iron = tex[['deco', 'cof', 'res3', 'tow', 'bof'].includes(id) ? 'city/iron2' : 'city/iron1'];
    setOf('i_' + id, lit(`uniform sampler2D map; void main(){ if(texture2D(map,U).r<.34) discard; vec3 c=mix(vec3(.030,.020,.016),vec3(.10,.050,.026),exp(-W.y/5.)); c+=vec3(.05,.055,.075)*smoothstep(.5,.9,abs(N.y)); gl_FragColor=vec4(fogged(c,distance(W,cameraPosition),W.y),1.);${END}}`, { map: { value: iron } }, { side: THREE.DoubleSide }), by[id], mobile ? 60 : 110, 20);
  }

  /* ---- улични лампи */
  const lamps = [], nearShop = (x, y) => Math.abs(x) < 6 && y > -6 && y < 1;
  const cross = (v, S) => S.some(s => Math.abs(v - s) < 8.5);
  for (const X of STREET_X) for (let y = -234; y < 226; y += 18) for (const s of [-1, 1]) if (!cross(y, STREET_Y)) lamps.push({ x: X + s * 6.3, y, a: s > 0 ? Math.PI : 0, z: 0 });
  for (const Y of STREET_Y) for (let x = -234; x < 236; x += 18) for (const s of [-1, 1]) if (!cross(x, STREET_X) && !nearShop(x, Y + s * 6.3)) lamps.push({ x, y: Y + s * 6.3, a: s > 0 ? -Math.PI / 2 : Math.PI / 2, z: 0 });
  setOf('lamp', lit(`void main(){ vec3 c=vec3(.012,.012,.015)+vec3(.22,.11,.05)*pow(max(0.,1.-abs(W.y-4.4)/1.7),2.)+vec3(.05,.03,.02)*max(N.y,0.); gl_FragColor=vec4(fogged(c,distance(W,cameraPosition),W.y),1.);${END}}`), lamps, mobile ? 55 : 95, 5);
  const lampTip = l => [l.x + Math.cos(l.a) * 1.55, l.y + Math.sin(l.a) * 1.55, 4.62];

  /* ---- коли */
  const carMat = lit(`uniform sampler2D map; void main(){ vec3 c=texture2D(map,U).rgb*2.5; vec3 V=normalize(cameraPosition-W), R=reflect(-V,normalize(N)); float f=.05+.55*pow(1.-max(dot(V,normalize(N)),0.),3.5); vec3 e=mix(vec3(.05,.03,.025),vec3(.02,.03,.07),smoothstep(-.1,.7,R.y))+vec3(1.6,.85,.40)*pow(max(0.,1.-abs(R.y-.42)*2.6),6.); gl_FragColor=vec4(fogged(c*1.15+e*f,distance(W,cameraPosition),W.y),1.);${END}}`, { map: { value: tex['city/cars'] } });
  const parked = [[], [], [], [], []], moving = [];
  const park = (x, y, a) => { if (r() < .30 || Math.hypot(x - TREE[0], y - TREE[1]) < 20) return; parked[Math.floor(r() * 5)].push({ x, y, a: a + (r() - .5) * .03, z: ROAD }); };
  for (const X of STREET_X) for (let y = -238; y < 228; y += 6.4) if (!STREET_Y.some(s => Math.abs(y - s) < 13)) { park(X + 4.05, y, Math.PI / 2); park(X - 4.05, y, -Math.PI / 2); }
  for (const Y of STREET_Y) for (let x = -238; x < 238; x += 6.4) if (!STREET_X.some(s => Math.abs(x - s) < 13) && !(Y === -9.5 && Math.abs(x) < 9)) { park(x, Y - 4.05, 0); park(x, Y + 4.05, Math.PI); }
  parked.forEach((p, i) => setOf('car' + i, carMat, p, mobile ? 95 : 170, 3));
  for (const X of STREET_X) for (const s of [-1, 1]) for (let i = 0; i < (mobile ? 4 : 7); i++) moving.push({ ax: 1, c: X + s * 1.75, a: s * Math.PI / 2, o: r() * 460, v: s * (8 + r() * 5), lo: X === -60 ? -74 : -235, hi: 228, t: Math.floor(r() * 5) });
  for (const Y of STREET_Y) for (const s of [-1, 1]) for (let i = 0; i < (mobile ? 4 : 7); i++) moving.push({ ax: 0, c: Y - s * 1.75, a: s > 0 ? 0 : Math.PI, o: r() * 460, v: s * (8 + r() * 5), lo: Y === -89.5 ? -44 : -235, hi: 235, t: Math.floor(r() * 5) });
  const mv = [0, 1, 2, 3, 4].map(i => { const n = moving.filter(m => m.t === i).length, o = mesh['car' + i], im = new THREE.InstancedMesh(o.geometry, carMat, Math.max(1, n)); im.frustumCulled = false; im.userData.base = o.matrixWorld.clone(); group.add(im); return im; });
  const beam = new THREE.InstancedMesh(new THREE.PlaneGeometry(9, 4.4).rotateX(-Math.PI / 2).translate(6.2, 0, 0), new THREE.ShaderMaterial({ uniforms: { map: { value: glow } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, vertexShader: 'varying vec2 U; void main(){ U=uv; gl_Position=projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: `uniform sampler2D map; varying vec2 U; void main(){ float a=texture2D(map,vec2(.5+(U.x-.25)*.5,U.y)).a; a*=smoothstep(0.,.12,U.x)*smoothstep(1.,.55,U.x)*smoothstep(0.,.25,U.y)*smoothstep(1.,.75,U.y); gl_FragColor=vec4(vec3(1.,.86,.62)*a*.13,1.);${END}}` }), moving.length); beam.frustumCulled = false; group.add(beam);

  /* ---- светлини: лампи, фарове, гирлянди (точки) */
  const Pp = [], Pc = [], Ps = [], Pk = []; const bulb = (x, y, z, c, s, k = 1) => { Pp.push(x, z, -y); Pc.push(...c); Ps.push(s); Pk.push(k); };
  const WARM = [1, .60, .26], RED = [1, .06, .045], ICE = [.72, .82, 1];
  for (const l of lamps) bulb(...lampTip(l), [1, .60, .28], 2.5, 0);
  const strand = (a, b, sag, step, c, s) => { const L = Math.hypot(b[0] - a[0], b[1] - a[1], b[2] - a[2]), n = Math.max(2, Math.round(L / step)); for (let i = 0; i <= n; i++) { const t = i / n; bulb(a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t), Array.isArray(c[0]) ? c[i % c.length] : c, s); } };
  const step = mobile ? .85 : .46, near = (x, y) => (Math.abs(x + 60) < 45 && y < 0) || (Math.abs(x - 60) < 45 && y > -110 && y < 15) || (y > -115 && y < 15 && Math.abs(x) < 75);
  for (const b of B) { const C = Math.cos(b.a), S = Math.sin(b.a), n = near(b.x, b.y); if (mobile && !n) continue; for (const [p, q, k] of meta[b.id].lines) { const T = ([x, y, z]) => [b.x + C * x * b.k - S * (y - .06), b.y + S * x * b.k + C * (y - .06), z]; strand(T(p), T(q), 0, n ? step : 1.6, k ? RED : WARM, n ? .20 : .34); } }
  // гирлянди и светещи фигури над улиците
  const motifs = [], sign = (x, y, z, a, k, w) => motifs.push({ x, y, z, a, k, w }); let mi = 0;
  const over = (X, y, alongX) => { const A = alongX ? [y, X - 9.3, 9.6] : [X - 9.3, y, 9.6], C = alongX ? [y, X + 9.3, 9.6] : [X + 9.3, y, 9.6]; for (const [d, sg] of [[0, 1.5], [.0, 2.6]]) strand(A, C, sg, step * .8, d ? RED : [WARM, WARM, WARM, RED], .24); const k = mi++ % 4; if (alongX) sign(y, X, 8.3, Math.PI / 2, k, 3.1); else sign(X, y, 8.3, 0, k, 3.1); };
  for (let y = -226; y < 60; y += 26) if (!cross(y, STREET_Y)) { over(-60, y); if (y > -110) over(60, y); }
  for (let x = -40; x < 45; x += 27) { over(-89.5, x, 1); if (Math.abs(x) > 9) over(-9.5, x, 1); }
  // елхата на кръстовището
  const tree = bigTree(tex.fir, mobile ? 520 : 1250, r); tree.position.copy(P3(...TREE, 0)); group.add(tree);
  { const n = mobile ? 420 : 1050; for (let i = 0; i < n; i++) { const t = i / n, a = t * 6.283 * 15, R = 5.6 * (1 - t) ** .92 + .15; bulb(TREE[0] + Math.cos(a) * R, TREE[1] + Math.sin(a) * R, 1.7 + 20.6 * t, i % 9 === 0 ? RED : i % 5 === 0 ? ICE : WARM, .30); } }
  const pts = (P, C, S, K, dyn) => { const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('c', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('s', new THREE.Float32BufferAttribute(S, 1)); g.setAttribute('k', new THREE.Float32BufferAttribute(K, 1)); if (dyn) { g.attributes.position.setUsage(THREE.DynamicDrawUsage); g.attributes.s.setUsage(THREE.DynamicDrawUsage); }
    const m = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: { map: { value: glow }, t: u.t, px: u.px }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
      vertexShader: `attribute vec3 c; attribute float s,k; uniform float t,px; varying vec3 C; varying float A; void main(){ vec4 e=viewMatrix*modelMatrix*vec4(position,1.); float d=-e.z; float ph=fract(sin(dot(position,vec3(12.9,78.2,37.7)))*4375.5); C=c; float z=s*2.3*px/max(d,.1); float mn=k>.5?1.6:2.4; A=(k>.5?.62+.38*sin(t*(1.+ph*1.8)+ph*40.):1.)*min(1.,.35+z/mn*.65)*smoothstep(.3,1.6,d)*(k>.5?.25+.75*exp(-d*.0050):(.10+.90*exp(-d*.030))*smoothstep(${(FAR*.95).toFixed(1)},${(FAR*.5).toFixed(1)},d)); gl_PointSize=clamp(z,mn,k>.5?70.:240.); if(s<=0.||(k>.5&&d>${FAR.toFixed(1)})) gl_Position=vec4(2.,2.,2.,1.); else gl_Position=projectionMatrix*e; }`,
      fragmentShader: `uniform sampler2D map; varying vec3 C; varying float A; void main(){ float g=texture2D(map,gl_PointCoord).a; float core=smoothstep(.45,.95,g); gl_FragColor=vec4((C*g*.9+(C*.5+.5)*core)*A,1.);\n#include <colorspace_fragment>\n}` })); m.frustumCulled = false; m.renderOrder = 5; group.add(m); return m; };
  pts(Pp, Pc, Ps, Pk);
  const cl = pts(new Array(moving.length * 12).fill(0), moving.flatMap(() => [1, .93, .80, 1, .93, .80, 1, .04, .03, 1, .04, .03]), new Array(moving.length * 4).fill(0), new Array(moving.length * 4).fill(0), true);
  // фигурите: снежинка, 24, звезда, SYLA
  { const c = document.createElement('canvas'); c.width = 1024; c.height = 256; const x = c.getContext('2d'); x.lineCap = 'round'; const neon = f => { for (const [w, a] of [[22, .10], [13, .22], [6, 1]]) { x.lineWidth = w; x.globalAlpha = a; f(); } x.globalAlpha = 1; };
    x.strokeStyle = '#fff'; neon(() => { for (let i = 0; i < 6; i++) { x.save(); x.translate(128, 128); x.rotate(i * Math.PI / 3); x.beginPath(); x.moveTo(0, 0); x.lineTo(0, -100); for (const y of [-40, -68]) { x.moveTo(0, y); x.lineTo(-22, y - 24); x.moveTo(0, y); x.lineTo(22, y - 24); } x.stroke(); x.restore(); } });
    neon(() => { x.beginPath(); for (let i = 0; i <= 10; i++) { const a = i * Math.PI / 5 - Math.PI / 2, R = i % 2 ? 44 : 104; x[i ? 'lineTo' : 'moveTo'](640 + Math.cos(a) * R, 130 + Math.sin(a) * R); } x.stroke(); });
    x.save(); x.scale(1, -1); x.drawImage(tex.logo.image, 256 + 46, -250, 164, 244); x.drawImage(tex.syla.image, 768 + 8, -164, 240, 68); x.restore(); const mt = new THREE.CanvasTexture(c); mt.anisotropy = 4;
    const g = new THREE.PlaneGeometry(1, 1), n = motifs.length, im = new THREE.InstancedMesh(g, new THREE.ShaderMaterial({ uniforms: { map: { value: mt } }, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending, vertexShader: 'attribute float k; varying vec2 U; varying float K; varying float D; void main(){ U=vec2((uv.x+k)*.25,uv.y); K=k; vec4 e=viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); D=-e.z; gl_Position=projectionMatrix*e; }', fragmentShader: `uniform sampler2D map; varying vec2 U; varying float K,D; void main(){ float a=texture2D(map,U).a; vec3 c=(K>.5&&K<1.5)||K>2.5?vec3(1.9,.05,.05):K<.5?vec3(1.1,1.15,1.3):vec3(1.9,1.1,.45); gl_FragColor=vec4(c*a*exp(-D*.006),1.);${END}}` }), n); g.setAttribute('k', new THREE.InstancedBufferAttribute(new Float32Array(motifs.map(m => m.k)), 1)); const o = new THREE.Object3D();
    motifs.forEach((m, i) => { o.position.copy(P3(m.x, m.y, m.z)); o.rotation.set(0, m.a, 0); o.scale.setScalar(m.w); o.updateMatrix(); im.setMatrixAt(i, o.matrix); }); im.frustumCulled = false; im.renderOrder = 6; group.add(im); }
  // билбордове с кампанията и вертикални неонови табели
  const boards = [['look2', -69.35, -128, 15, -1], ['look1', -50.65, -152, 13, 1], ['look1', 69.35, -52, 13, 1], ['look2', 50.65, -38, 13, -1]];
  for (const [k, x, y, z, s] of boards) { const g = new THREE.Group(), w = 6.4, h = 9.6; const f = new THREE.Mesh(new THREE.BoxGeometry(w + .5, h + .5, .3), new THREE.MeshBasicMaterial({ color: 0x050405 })); const p = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ map: tex[k], color: new THREE.Color(2.3, 2.2, 2.1) })); p.position.z = .17; g.add(f, p); g.position.copy(P3(x, y, z)); g.rotation.y = x < -60 || (x > 0 && x < 60) ? Math.PI / 2 : -Math.PI / 2; group.add(g); void s; }
  { const m = new THREE.MeshBasicMaterial({ map: tex.syla, color: new THREE.Color(1.6, .04, .05), transparent: true, side: THREE.DoubleSide, depthWrite: false, toneMapped: false }), bk = new THREE.MeshBasicMaterial({ color: 0x060304 });
    for (const [x, y, z, a] of [[-52, -200, 9, 0], [-68, -176, 10, 0], [-20, -81.5, 9, 1], [24, -97.5, 10, 1], [68, -66, 9, 0], [36, -2, 10.4, 1], [-22, -2, 9.4, 1]]) { const g = new THREE.Group(), b = new THREE.Mesh(new THREE.BoxGeometry(5.6, 1.75, .18), bk); g.add(b); for (const s of [-1, 1]) { const q = new THREE.Mesh(new THREE.PlaneGeometry(5, 1.42), m); q.position.z = s * .1; if (s < 0) q.rotation.y = Math.PI; g.add(q); } const h = new THREE.Group(); g.rotation.z = Math.PI / 2; h.add(g); h.rotation.y = a ? Math.PI / 2 : 0; h.position.copy(P3(x, y, z)); group.add(h); } }

  /* ---- земя: асфалт, тротоари, сняг, отражения */
  const RT = !mobile ? new THREE.WebGLRenderTarget(16, 16, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter, samples: 0 }) : null;
  const gu = { asphalt: { value: tex.asphalt }, pave: { value: tex.floor }, refl: { value: RT?.texture || null }, res: { value: new THREE.Vector2(1, 1) }, on: { value: 0 }, t: u.t };
  const gm = new THREE.ShaderMaterial({ uniforms: gu, vertexShader: `varying vec3 W; varying vec3 N; void main(){ vec4 w=modelMatrix*vec4(position,1.); W=w.xyz; N=normal; gl_Position=projectionMatrix*viewMatrix*w; }`, fragmentShader: `uniform sampler2D asphalt,pave,refl; uniform vec2 res; uniform float on,t; varying vec3 W; varying vec3 N; ${FOG_}
    float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); } float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
    void main(){ vec2 p=vec2(W.x,-W.z); vec4 ax=abs(vec4(p.x+150.,p.x+60.,p.x-60.,p.x-150.)); float dx=min(min(ax.x,ax.y),min(ax.z,ax.w)); float dy=min(min(abs(p.y+169.5),abs(p.y+89.5)),min(abs(p.y+9.5),min(abs(p.y-70.5),abs(p.y-150.5))));
      float d=min(dx,dy), al=dx<dy?p.y:p.x, far=distance(W,cameraPosition); float nn=n(p*.8)*.6+n(p*3.1)*.4, big=n(p*.13); float walk=step(${CURB.toFixed(2)},d);
      float a1=texture2D(asphalt,p/5.).r, a2=texture2D(asphalt,p/1.7+.3).r, pv=texture2D(pave,p/2.7).r;
      float inter=step(max(dx,dy),${(CURB + 4).toFixed(2)});
      vec3 road=vec3(.030,.030,.036)*(.45+a1*.9+a2*.5); float slush=smoothstep(.50,.80,nn*.7+big*.45)*(1.-smoothstep(.75,.35,abs(d-1.05))*.75)*(1.-smoothstep(.75,.35,abs(d-2.45))*.75); slush=max(slush*.55, smoothstep(3.0,4.9,d+nn*1.1-.5)*(1.-inter)); road=mix(road,vec3(.30,.31,.35)*(.55+.6*nn),slush);
      float aw=fwidth(d)+.01; float dash=(1.-smoothstep(.07,.07+aw,d))*step(.45,fract(al/5.))*(1.-inter); float e=abs(max(dx,dy)); float zebra=step(${(CURB + .6).toFixed(2)},e)*step(e,${(CURB + 3.4).toFixed(2)})*step(.5,fract((dx<dy?p.x:p.y)/1.05))*step(d,4.6); road=mix(road,vec3(.36,.35,.33),max(dash,zebra)*.62*(1.-slush));
      float sn=smoothstep(.30,.62,nn*.75+.35*smoothstep(1.2,0.,abs(d-5.9))+.30*smoothstep(1.4,.2,abs(d-9.3))-.18*smoothstep(1.3,.3,abs(d-7.7))); vec3 wk=mix(vec3(.105,.10,.10)*(.5+pv),vec3(.46,.48,.55)*(.75+.35*nn),sn); float jt=min(min(fract(p.x/1.5),1.-fract(p.x/1.5)),min(fract(p.y/1.5),1.-fract(p.y/1.5))); wk*=mix(1.,smoothstep(0.,.02,jt)*.45+.55,(1.-sn)*exp(-far*.05));
      vec3 c=mix(road,wk,walk); if(N.y<.5) c=vec3(.16,.15,.15);
      vec2 l=vec2((fract(al/18.+.5)-.5)*18.,d-4.75); float pool=exp(-(l.x*l.x*.040+l.y*l.y*.075)); vec3 L=vec3(.16,.19,.30)*.75+vec3(1.,.56,.27)*(pool*2.3*(.45+.55*exp(-far*.014))+.20)*(1.-inter*.55);
      L+=vec3(1.,.70,.40)*.75*exp(-max(0.,9.5-d)*.42)*(.6+.4*sin(al*.35+big*9.));                       // светлина от витрините
      float sh=exp(-dot(vec2(p.x*.24,min(0.,p.y)*.20),vec2(p.x*.24,min(0.,p.y)*.20)))*step(p.y,.4)*step(-19.,p.y); L+=vec3(1.5,.08,.07)*sh+vec3(.80,.66,.50)*exp(-(p.x*p.x*.30+p.y*p.y*.10))*step(p.y,.5);
      float tr=distance(p,vec2(${TREE.join('.,')})); L+=vec3(1.5,.85,.42)*exp(-tr*tr*.0040); c*=smoothstep(3.2,7.,tr)*.75+.25;
      L/=1.+.30*L; c*=L*1.12; vec3 V=normalize(cameraPosition-W); float wet=(1.-walk)*(1.-slush*.9)*(.55+.45*smoothstep(.62,.30,nn))+walk*(1.-sn)*.35; float fr=.035+.965*pow(1.-max(V.y,0.),4.6);
      if(on>.5){ vec2 q=gl_FragCoord.xy/res; vec2 j=(vec2(a2,a1)-.42)*vec2(.018,.05); float st=.030+.045*(1.-wet); vec3 R=vec3(0.); for(int i=0;i<6;i++){ float k=(float(i)-2.5)/2.5; R+=min(textureLod(refl,q+j+vec2(k*.0025,k*st),2.2+1.5*abs(k)).rgb,vec3(4.)); } c+=R/6.*wet*(fr*1.25+.10); }
      else { float s2=exp(-l.x*l.x*.35)*exp(-abs(l.y)*.10); c+=vec3(1.,.55,.25)*s2*wet*(fr*1.6+.05); }
      float gl=step(.9965,h(floor(p*38.)))*sn*walk*(.5+.5*sin(t*3.+h(floor(p*38.))*900.)); c+=gl*L*.6*exp(-far*.12);
      gl_FragColor=vec4(fogged(c,far,0.),1.);${END}}` });
  const ground = new THREE.Group(); group.add(ground);
  { const xs = [-260, ...STREET_X, 260], ys = [-270, ...STREET_Y, 250], pos = [], nor = [], idx = []; const quad = (a, b, c, d, nn) => { const k = pos.length / 3; for (const p of [a, b, c, d]) { pos.push(p[0], p[2], -p[1]); nor.push(...nn); } idx.push(k, k + 1, k + 2, k, k + 2, k + 3); };
    for (let i = 0; i < 26; i++) for (let j = 0; j < 26; j++) { const a = -520 + i * 40, b = -520 + j * 40; quad([a, b, ROAD], [a + 40, b, ROAD], [a + 40, b + 40, ROAD], [a, b + 40, ROAD], [0, 1, 0]); }
    for (let a = 0; a < xs.length - 1; a++) for (let b = 0; b < ys.length - 1; b++) { const x0 = xs[a] + CURB, x1 = xs[a + 1] - CURB, y0 = ys[b] + CURB, y1 = ys[b + 1] - CURB; const home = x0 < 0 && x1 > 0 && y0 > -5 && y0 < 0; const top = (p, q, s, w) => quad([p, q, 0], [s, q, 0], [s, w, 0], [p, w, 0], [0, 1, 0]); if (home) { top(x0, y0, x1, -.02); } else top(x0, y0, x1, y1); quad([x0, y0, ROAD], [x1, y0, ROAD], [x1, y0, 0], [x0, y0, 0], [0, 0, 1]); quad([x1, y1, ROAD], [x0, y1, ROAD], [x0, y1, 0], [x1, y1, 0], [0, 0, -1]); quad([x1, y0, ROAD], [x1, y1, ROAD], [x1, y1, 0], [x1, y0, 0], [1, 0, 0]); quad([x0, y1, ROAD], [x0, y0, ROAD], [x0, y0, 0], [x0, y1, 0], [-1, 0, 0]); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx); const m = new THREE.Mesh(g, gm); m.frustumCulled = false; ground.add(m); }

  /* ---- пара от шахтите */
  const steam = new THREE.Group(); { const st = cloudTexture(9); for (const [x, y] of [[-58, -146], [-61.5, -205], [-12, -90.5], [22, -88], [61, -48], [30, -10.5], [-14, -8.5]]) for (let i = 0; i < 3; i++) { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: st, transparent: true, depthWrite: false, color: new THREE.Color(.36, .26, .22) })); s.position.copy(P3(x, y, 0)); s.userData = { o: i / 3, x, y }; steam.add(s); } group.add(steam); }

  /* ---- сняг: прашинките се разтягат по посоката на движение */
  const vel = { value: new THREE.Vector3() }, snow = (() => {
    const n = mobile ? 900 : 2600, g = new THREE.InstancedBufferGeometry(), q = rnd(5), P = [], S = []; for (let i = 0; i < n; i++) { P.push(q(), q(), q()); S.push(.4 + q()); }
    g.setAttribute('position', new THREE.Float32BufferAttribute([0, -1, 0, 1, -1, 0, 1, 1, 0, 0, 1, 0], 3)); g.setIndex([0, 1, 2, 0, 2, 3]); g.setAttribute('o', new THREE.InstancedBufferAttribute(new Float32Array(P), 3)); g.setAttribute('s', new THREE.InstancedBufferAttribute(new Float32Array(S), 1)); g.instanceCount = n;
    const m = new THREE.Mesh(g, new THREE.ShaderMaterial({ uniforms: { t: u.t, vel, asp: { value: 1 } }, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: `attribute vec3 o; attribute float s; uniform float t,asp; uniform vec3 vel; varying vec2 Q; varying float A; void main(){ vec3 B=vec3(30.,20.,30.); vec3 p=o*B; p.y-=t*(1.1+s*.7); p.x+=sin(t*.6+o.z*40.)*.5+t*.35; p.z+=cos(t*.5+o.x*40.)*.4; p=mod(p-cameraPosition+B*.5,B)-B*.5+cameraPosition;
        vec4 a=projectionMatrix*viewMatrix*vec4(p,1.), b=projectionMatrix*viewMatrix*vec4(p-vel*.018,1.); float d=a.w; Q=vec2(position.x,position.y); if(a.w<.25||b.w<.25||p.y<-.1||(p.z<.35&&abs(p.x)<5.2)){ gl_Position=vec4(2.,2.,2.,1.); return; }
        vec2 A2=a.xy/a.w,B2=b.xy/b.w; vec2 dir=(B2-A2)*vec2(asp,1.); float L=length(dir); dir=L>1e-5?dir/L:vec2(1.,0.); vec2 nr=vec2(-dir.y,dir.x); float w=max(.0011,.011*s/d); vec2 c=mix(A2-dir*w/vec2(asp,1.),B2+dir*w/vec2(asp,1.),position.x)+nr*position.y*w/vec2(asp,1.); A=smoothstep(.4,2.,d)*smoothstep(15.,8.,d)*.8/(1.+L*5./max(w*60.,.05)*.35); gl_Position=vec4(c,a.z/a.w,1.); }`,
      fragmentShader: `varying vec2 Q; varying float A; void main(){ float e=1.-Q.y*Q.y; float f=smoothstep(0.,.25,Q.x)*smoothstep(1.,.75,Q.x); gl_FragColor=vec4(.90,.90,.98,A*e*mix(1.,f,.6));\n#include <colorspace_fragment>\n}` })); m.frustumCulled = false; m.renderOrder = 7; group.add(m); return m; })();

  /* ---- небе и облаци */
  const sky = new THREE.Mesh(new THREE.SphereGeometry(520, 24, 14), new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, vertexShader: 'varying vec3 v; void main(){ v=position; gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 v; float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); } float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); } void main(){ vec3 d=normalize(v); float y=d.y; vec3 c=mix(vec3(.058,.030,.028),vec3(.010,.012,.026),smoothstep(-.02,.45,y)); vec2 q=d.xz/(abs(y)+.22); float k=n(q*1.6)*.55+n(q*3.7)*.3+n(q*8.)*.15; c+=vec3(.030,.020,.024)*smoothstep(.42,.78,k)*smoothstep(-.02,.2,y); c+=(h(gl_FragCoord.xy)-.5)*.004; gl_FragColor=vec4(c,1.);${END}}` })); sky.renderOrder = -10; sky.frustumCulled = false; group.add(sky);

  /* ---- всеки кадър */
  const fr = new THREE.Frustum(), pm = new THREE.Matrix4(), sp = new THREE.Sphere(), o3 = new THREE.Object3D(), m4 = new THREE.Matrix4(), prev = new THREE.Vector3(), v3 = new THREE.Vector3(); let first = true;
  const cull = cam => { pm.multiplyMatrices(cam.projectionMatrix, cam.matrixWorldInverse); fr.setFromProjectionMatrix(pm); for (const s of sets) { let n = 0; for (const i of s.items) { sp.center.set(i.x, 0, -i.y); const d = Math.hypot(sp.center.x - cam.position.x, sp.center.z - cam.position.z, cam.position.y * .6); if (d > s.far + s.r0) continue; sp.center.y = Math.min(s.r0 * .5, 20); sp.radius = s.r0 + 3; if (d > s.r0 && !fr.intersectsSphere(sp)) continue; s.im.setMatrixAt(n++, i.m[s.name]); } s.im.count = n; s.im.visible = n > 0; s.im.instanceMatrix.needsUpdate = true; } };
  const drive = cam => { const n = [0, 0, 0, 0, 0], pa = cl.geometry.attributes.position, sa = cl.geometry.attributes.s; let bn = 0; const t = u.t.value;
    moving.forEach((m, j) => { const L = m.hi - m.lo, q = m.lo + (((m.o + m.v * t) % L) + L) % L, x = m.ax ? m.c : q, y = m.ax ? q : m.c, d = Math.hypot(x - cam.position.x, -y - cam.position.z); const show = d < (mobile ? 130 : 260); const f = Math.min(1, (q - m.lo) / 6, (m.hi - q) / 6);
      o3.position.set(x, ROAD, -y); o3.rotation.set(0, m.a, 0); o3.scale.setScalar(Math.max(.001, f)); o3.updateMatrix(); if (show) { mv[m.t].setMatrixAt(n[m.t]++, m4.multiplyMatrices(o3.matrix, mv[m.t].userData.base)); beam.setMatrixAt(bn++, o3.matrix); }
      const c = Math.cos(m.a), s = Math.sin(m.a), front = (cam.position.x - x) * c + (-cam.position.z - y) * s; for (let k = 0; k < 4; k++) { const fx = k < 2 ? 2.25 : -2.25, fy = k % 2 ? .68 : -.68; pa.setXYZ(j * 4 + k, x + c * fx - s * fy, ROAD + (k < 2 ? .66 : .78), -(y + s * fx + c * fy)); sa.setX(j * 4 + k, show && f > .9 && (k < 2 ? front > 1 : front < -1) ? (k < 2 ? 1.15 : .85) : 0); } });
    mv.forEach((im, i) => { im.count = n[i]; im.instanceMatrix.needsUpdate = true; }); beam.count = bn; beam.instanceMatrix.needsUpdate = true; pa.needsUpdate = sa.needsUpdate = true; };
  const api = {
    group, reflect: !!RT, sky,
    update(cam, dt) {
      if (first || dt <= 0) { prev.copy(cam.position); first = false; } v3.copy(cam.position).sub(prev).divideScalar(Math.max(dt, .008)); if (v3.length() > 120) v3.setScalar(0); vel.value.lerp(v3, .5); prev.copy(cam.position); snow.material.uniforms.asp.value = cam.aspect;
      sky.position.copy(cam.position); cull(cam); drive(cam); const t = u.t.value; for (const s of steam.children) { const k = (t * .16 + s.userData.o) % 1; s.position.set(s.userData.x + Math.sin(k * 5 + s.userData.o * 9) * .4, ROAD + k * 4.6, -s.userData.y); s.scale.setScalar(1.2 + k * 3.6); s.material.opacity = .5 * Math.sin(k * Math.PI) ** 1.2; s.material.rotation = k * 1.4 + s.userData.o * 6; }
    },
    // мокрият асфалт: градът се рисува още веднъж обърнат надолу, на по-ниска резолюция
    mirror(scene, cam, W, H) {
      gu.on.value = 0; if (!RT || !api.reflect || cam.position.y > 34) return; const w = Math.round(W * .5), h = Math.round(H * .5); if (RT.width !== w || RT.height !== h) RT.setSize(w, h); gu.res.value.set(W, H);
      ground.visible = snow.visible = beam.visible = sky.visible = false; for (const g of [group, streetGroup]) { g.scale.y = -1; g.position.y = 2 * ROAD; g.updateMatrixWorld(true); }
      const hide = scene.children.filter(c => c !== group && c.visible && c !== streetGroup.parent), sib = streetGroup.parent.children.filter(c => c !== streetGroup && c.visible); hide.concat(sib).forEach(c => { c.visible = false; });
      const cc = renderer.getClearColor(new THREE.Color()).clone(); renderer.setClearColor(0x0d0708); renderer.setRenderTarget(RT); renderer.clear(); renderer.render(scene, cam); renderer.setRenderTarget(null); renderer.setClearColor(cc);
      hide.concat(sib).forEach(c => { c.visible = true; }); for (const g of [group, streetGroup]) { g.scale.y = 1; g.position.y = 0; g.updateMatrixWorld(true); } ground.visible = snow.visible = beam.visible = sky.visible = true; gu.on.value = 1;
    },
    count: () => ({ buildings: B.length, lamps: lamps.length, bulbs: Ps.length, cars: parked.flat().length + moving.length })
  };
  return api;
}

function bigTree(fir, n, r) {                             // голямата елха на кръстовището
  const g = new THREE.Group(), H = 23, R0 = 5.4, card = new THREE.PlaneGeometry(1, 1.7, 1, 3).translate(0, .85, 0); { const a = card.attributes.position; for (let i = 0; i < a.count; i++) a.setZ(i, -.16 * a.getY(i) ** 2 + .18 * Math.abs(a.getX(i))); }
  const im = new THREE.InstancedMesh(card, new THREE.MeshBasicMaterial({ map: fir, alphaTest: .42, side: THREE.DoubleSide }), n), o = new THREE.Object3D(), c = new THREE.Color();
  for (let i = 0; i < n; i++) { const t = Math.pow(i / n, .72), a = i * 2.39996, R = R0 * (1 - t) ** .95; const s = (1.75 - .75 * t) * (.8 + r() * .45), back = 1.2 * s; o.position.set(Math.cos(a) * Math.max(0, R - back * .7), 1.5 + (H - 2.6) * t + .35, Math.sin(a) * Math.max(0, R - back * .7)); o.rotation.set(0, Math.PI / 2 - a, 0, 'YXZ'); o.rotateX(1.62 - t * .75 + (r() - .5) * .4); o.scale.set(s * 1.05, s, s); o.updateMatrix(); im.setMatrixAt(i, o.matrix); const k = .55 + r() * .8, w = r() < .3 ? 1.5 : 0; c.setRGB(k * 1.0 + w * .55, k * 1.0 + w * .60, k * .95 + w * .75); im.setColorAt(i, c); }
  im.frustumCulled = false; g.add(im);
  const b = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 12, 8), new THREE.ShaderMaterial({ vertexShader: 'varying vec3 n,c; void main(){ c=instanceColor; n=normalize(mat3(viewMatrix)*mat3(instanceMatrix)*normal); gl_Position=projectionMatrix*viewMatrix*modelMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: `varying vec3 n,c; void main(){ vec3 N=normalize(n); float d=max(dot(N,normalize(vec3(-.4,.5,.75))),0.); gl_FragColor=vec4(c*(.12+.8*d)+vec3(1.,.8,.6)*(pow(d,36.)*1.3+pow(1.-N.z,3.)*.12),1.);${END}}` }), 150);
  for (let i = 0; i < 150; i++) { const t = (i + .5) / 150 * .93, a = i * 2.39996 + 1, R = R0 * (1 - t) ** .95 + .1; o.rotation.set(0, 0, 0); o.position.set(Math.cos(a) * R, 1.6 + (H - 2.8) * t, Math.sin(a) * R); o.scale.setScalar(.17 + r() * .14); o.updateMatrix(); b.setMatrixAt(i, o.matrix); const q = r(); c.setRGB(...(q < .6 ? [.65, .012, .02] : q < .88 ? [.8, .6, .36] : [.35, .4, .5])); b.setColorAt(i, c); } b.frustumCulled = false; g.add(b);
  const core = new THREE.Mesh(new THREE.ConeGeometry(R0 * .72, H * .92, 16, 1).translate(0, H * .46 + 1.2, 0), new THREE.MeshBasicMaterial({ color: 0x050a06 })); g.add(core); const trunk = new THREE.Mesh(new THREE.CylinderGeometry(1.9, 2.3, 1.1, 24).translate(0, .4, 0), new THREE.MeshBasicMaterial({ color: 0x2a0508 })); g.add(trunk);
  const s = new THREE.Shape(); for (let i = 0; i < 10; i++) { const a = i * Math.PI / 5 + Math.PI / 2, q = i % 2 ? .5 : 1.2; s[i ? 'lineTo' : 'moveTo'](Math.cos(a) * q, Math.sin(a) * q); } const star = new THREE.Mesh(new THREE.ExtrudeGeometry(s, { depth: .25, bevelEnabled: false }).translate(0, 0, -.12), new THREE.MeshBasicMaterial({ color: new THREE.Color(3, 1.9, .8) })); star.position.y = H + .5; g.add(star); return g;
}
function cloudTexture(seed) {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), r = rnd(seed);
  for (let i = 0; i < 70; i++) { const a = r() * 6.28, d = r() * r() * 86, s = 22 + r() * 40, X = 128 + Math.cos(a) * d, Y = 128 + Math.sin(a) * d * .7; const g = x.createRadialGradient(X, Y, 0, X, Y, s); g.addColorStop(0, 'rgba(255,255,255,.12)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); }
  return new THREE.CanvasTexture(c);
}
