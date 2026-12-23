// Магазинът: изпечена светлина върху стените, рейките с дрехи, елхата, екраните, съблекалнята.
import * as THREE from 'three';
import { PRODUCTS, SHOP } from './config.js';

export const V = (x, y, z) => new THREE.Vector3(x, z, -y);      // Blender (x, дълбочина, височина) -> three
const RANGE = 3;
const lin = (r, g, b) => new THREE.Color(r, g, b);
const rnd = s => () => ((s = (s * 16807) % 2147483647) / 2147483647);

// цвят (линеен), текстура
const MATS = {
  floor: [[.075, .066, .066], 'floor'], wallL: [[.115, .105, .105], 'concrete'], wallR: [[.17, .010, .014], 'plaster'], ceil: [[.018, .016, .017], 'plaster'],
  panelBone: [[.42, .36, .28], 'plaster'], panelRed: [[.23, .010, .016], 'plaster'], booth: [[.36, .32, .28], 'concrete'],
  black: [[.016, .015, .016]], steel: [[.16, .155, .16]], curtain: [[.20, .008, .014]], leather: [[.028, .022, .022], 'plaster'],
  counter: [[.20, .009, .013], 'plaster'], top: [[.05, .046, .046], 'floor'], white: [[.72, .66, .56]], ribbon: [[.45, .012, .018]], kraft: [[.02, .018, .018]],
  brick: [[.085, .072, .075], 'brick'], paving: [[.20, .19, .20], 'floor'], road: [[.085, .085, .095], 'asphalt'], snow: [[.75, .77, .82]], facadeB: [[.10, .095, .10], 'concrete'],
  dBone: [[.80, .66, .45], 'decals'], dRed: [[.50, .010, .018], 'decals'], dBlack: [[.012, .010, .011], 'decals'],
  gL: [[.5, .5, .5], 'gL'], gR: [[.5, .5, .5], 'gR'], gP: [[.5, .5, .5], 'gP'], gQ: [[.5, .5, .5], 'gQ'], gC: [[.15, .135, .135], 'gL'], ePort: [[3.2, 2.7, 2.1]],
  eLed: [[2.6, 2.15, 1.55]], eRed: [[.80, .006, .011]], eLamp: [[4, 2.5, 1.2]], eWin: [[1.05, .62, .30]],
};

export function floatGeometry(mesh) {                            // разкомпресира квантуваните атрибути
  const g = new THREE.BufferGeometry(), src = mesh.geometry;
  for (const k of ['position', 'normal', 'uv']) {
    const a = src.attributes[k]; if (!a) continue; const o = new Float32Array(a.count * a.itemSize);
    for (let i = 0; i < a.count; i++) for (let j = 0; j < a.itemSize; j++) o[i * a.itemSize + j] = k === 'uv' && j ? 1 - a.getComponent(i, j) : a.getComponent(i, j);
    g.setAttribute(k, new THREE.BufferAttribute(o, a.itemSize));
  }
  g.setIndex(Array.from(src.index.array)); mesh.updateWorldMatrix(true, false); g.applyMatrix4(mesh.matrixWorld); g.computeVertexNormals(); g.computeBoundingBox(); g.computeBoundingSphere(); return g;
}

const garmentShader = (m, u) => {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, u);
    s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vWN, vWV;')
      .replace('#include <project_vertex>', '#include <project_vertex>\nvWN=normalize(mat3(modelMatrix)*normal); vWV=cameraPosition-(modelMatrix*vec4(transformed,1.)).xyz;');
    s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vWN, vWV; uniform float uGain, uGamma, uRim, uLit;')
      .replace('#include <map_fragment>', `#include <map_fragment>
        { vec3 N=normalize(vWN), Vv=normalize(vWV); float f=max(dot(N,Vv),0.); float up=.5+.5*N.y;
          vec3 c=pow(max(diffuseColor.rgb,vec3(1e-5)),vec3(uGamma))*uGain; float sh=mix(1.,.62+.42*f+.16*(up-.5),uLit);
          c*=sh; c+=vec3(1.,.80,.62)*uRim*pow(1.-f,3.)*(.35+.65*up); diffuseColor.rgb=c; }`);
  };
  m.customProgramCacheKey = () => 'garment'; return m;
};

export async function createStore({ gltf, extra, places, tex, glow, uniforms, mobile, renderer }) {
  const root = new THREE.Group(), street = new THREE.Group(), interior = new THREE.Group(); root.add(street, interior);
  const by = {}; gltf.scene.updateMatrixWorld(true);
  gltf.scene.traverse(o => { if (o.isMesh) (by[o.parent && o.parent !== gltf.scene && !o.parent.isScene && o.parent.name ? o.parent.name : o.name] ||= []).push(o); });
  const LM = { shell: 'lm_shell', decal: 'lm_shell', fix: 'lm_fix', decalfix: 'lm_fix', street: 'lm_street', decalstreet: 'lm_street' };
  const mats = {}; const reflect = { cube: { value: null }, on: { value: 0 } };
  const material = (group, name) => mats[group + name] ||= (() => {
    const [c, t] = MATS[name]; const decal = t === 'decals', lm = LM[group];
    const m = new THREE.MeshBasicMaterial({ color: lin(...c), map: t ? tex[t] : null, dithering: true });
    if (t && !decal) m.color.multiplyScalar(2);
    if (decal) { m.transparent = true; m.depthWrite = false; m.polygonOffset = true; m.polygonOffsetFactor = -2; m.polygonOffsetUnits = -2; }
    if (name === 'eRed') m.toneMapped = false;
    if (lm) { m.lightMap = tex[lm]; m.lightMapIntensity = Math.PI * RANGE; }
    if (name === 'curtain') {                                                    // кадифе: сянката идва от гънките
      m.side = THREE.DoubleSide; m.lightMap = null;
      m.onBeforeCompile = s => {
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP, vNn;').replace('#include <project_vertex>', '#include <project_vertex>\nvP=(modelMatrix*vec4(transformed,1.)).xyz; vNn=normalize(mat3(modelMatrix)*normal);');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP, vNn;').replace('#include <map_fragment>', `#include <map_fragment>
          { float n=abs(normalize(vNn).x), side=.5+.5*normalize(vNn).z; diffuseColor.rgb*=(.10+.95*n*n*(.55+.45*side))*mix(.30,1.,smoothstep(0.,2.1,vP.y))*mix(1.,.65,smoothstep(2.1,2.55,vP.y)); }`);
      }; m.customProgramCacheKey = () => 'curtain';
    }
    if (['floor', 'top', 'steel'].includes(name) && group !== 'street') {       // полиран под: отражение от кубична карта с корекция на паралакса
      const k = { floor: .55, top: .5, steel: 1.1 }[name];
      m.onBeforeCompile = s => {
        s.uniforms.uCube = reflect.cube; s.uniforms.uOn = reflect.on;
        s.vertexShader = s.vertexShader.replace('#include <common>', '#include <common>\nvarying vec3 vP, vNn;').replace('#include <project_vertex>', '#include <project_vertex>\nvP=(modelMatrix*vec4(transformed,1.)).xyz; vNn=normalize(mat3(modelMatrix)*normal);');
        s.fragmentShader = s.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vP, vNn; uniform samplerCube uCube; uniform float uOn;')
          .replace('#include <opaque_fragment>', `{ vec3 I=normalize(vP-cameraPosition), Nn=normalize(vNn); vec3 R=reflect(I,Nn);
            vec3 a=(vec3(4.,3.8,0.)-vP)/R, b=(vec3(-4.,0.,-22.)-vP)/R; vec3 f=max(a,b); float d=min(min(f.x,f.y),f.z);
            vec3 q=vP+R*max(d,.01)-vec3(0.,1.7,-11.); float fr=.05+.95*pow(1.-max(dot(-I,Nn),0.),4.);
            ${name === 'floor' ? 'float rough=2.2+2.4*texture2D(map,vMapUv*1.7).g;' : 'float rough=3.2;'}
            float ins=step(-22.05,vP.z)*step(vP.z,.1)*step(abs(vP.x),4.05);
            outgoingLight+=textureLod(uCube,q,rough).rgb*fr*${k.toFixed(2)}*uOn*ins; }
            #include <opaque_fragment>`);
      }; m.customProgramCacheKey = () => 'refl' + name;
    }
    return m;
  })();
  for (const g of ['shell', 'fix', 'decal', 'decalfix', 'emit', 'street', 'decalstreet']) for (const o of by[g] || []) {
    const name = o.material.name; const m = new THREE.Mesh(o.geometry, material(g, name)); o.updateWorldMatrix(true, false); m.matrix.copy(o.matrixWorld); m.matrixAutoUpdate = false; m.frustumCulled = false; m.name = g + ':' + name;
    if (g.startsWith('decal')) m.renderOrder = 1;
    ((g === 'street' || g === 'decalstreet' || name === 'eLamp' || name === 'eWin') ? street : interior).add(m);
  }
  // ---- логото 24 от светещи букви
  const logoGeo = floatGeometry(by.logo_out[0]);
  const neon = new THREE.MeshBasicMaterial({ color: 0xf0101c, toneMapped: false }), neonC = neon.color.clone();
  const logoOut = new THREE.Mesh(logoGeo, neon); street.add(logoOut);
  interior.add(new THREE.Mesh(floatGeometry(by.logo_in[0]), neon));
  const sprite = (p, s, c, o, parent, order = 3) => { const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: glow, color: c, opacity: o, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending })); m.position.copy(p); m.scale.set(...s, 1); m.renderOrder = order; parent.add(m); return m; };
  const g1 = sprite(V(0, -.62, 4.34), [4.6, 4.8], lin(.9, .02, .03), .55, street);
  const g2 = sprite(V(0, 21.7, 2.42), [4.4, 4.4], lin(.9, .02, .03), .42, interior);
  if (by.syla_in) interior.add(new THREE.Mesh(floatGeometry(by.syla_in[0]), neon)); const g3 = sprite(V(0, 12.6, 3.02), [4.6, 2.2], lin(.9, .02, .03), .40, interior);

  // ---- екрани и постери
  const uvPlane = (o, m, parent = interior) => { const mesh = new THREE.Mesh(floatGeometry(o[0]), m); parent.add(mesh); return mesh; };
  const poster = t => new THREE.MeshBasicMaterial({ map: t, color: lin(1.75, 1.7, 1.65) });
  for (const k of ['poster1', 'poster2']) { const p = uvPlane(by[k], poster(tex[k === 'poster1' ? 'look1' : 'look2'])); const uv = p.geometry.attributes.uv; for (let i = 0; i < uv.count; i++) uv.setY(i, .02 + uv.getY(i) * .98); }
  const tv = new THREE.ShaderMaterial({
    uniforms: { a: { value: tex.look1 }, b: { value: tex.look2 }, l: { value: tex.logo }, s: { value: tex.syla }, t: uniforms.t },
    vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }',
    fragmentShader: `uniform sampler2D a,b,l,s; uniform float t; varying vec2 u;
      vec3 ph(sampler2D m, float k, float y0, float y1){ vec2 q=vec2(.06+.88*u.x, mix(y0,y1,k)+(u.y-.5)*.33); return texture2D(m,q).rgb; }
      float card(sampler2D m, vec2 c, vec2 sz){ vec2 q=(u-c)/sz+.5; return texture2D(m,q).a*step(0.,q.x)*step(q.x,1.)*step(0.,q.y)*step(q.y,1.); }
      void main(){ float T=mod(t,18.), k; vec3 c; vec2 g=vec2(0.);
        float cut=min(min(abs(T-7.),abs(T-9.)),min(abs(T-16.),min(T,18.-T))); float gl=smoothstep(.22,0.,cut);
        if(T<7.){ k=T/7.; c=ph(a,k,.22,.74);} else if(T<9.){ float z=1.+.04*(T-7.); c=vec3(.10,.002,.004)+vec3(.95,.80,.55)*card(s,vec2(.5),vec2(.82,.43)*z);} else if(T<16.){ k=(T-9.)/7.; c=ph(b,k,.76,.26);} else c=vec3(.004)+vec3(.85,.01,.02)*card(l,vec2(.5),vec2(.36,.90)*(1.+.03*(T-16.)));
        c*=1.9; c+=gl*vec3(.7,.03,.03)*step(.5,fract(u.y*17.+floor(t*24.)*.37)); c*=.88+.12*sin(u.y*520.); float e=u.x*(1.-u.x)*u.y*(1.-u.y); c*=smoothstep(0.,.004,e);
        gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` });
  uvPlane(by.tv, tv);
  const sc = document.createElement('canvas'); sc.width = 512; sc.height = 332; const stx = new THREE.CanvasTexture(sc); stx.colorSpace = THREE.SRGBColorSpace;
  uvPlane(by.screen, new THREE.MeshBasicMaterial({ map: stx, color: lin(1.5, 1.5, 1.5) }));
  const till = (total, n) => { const x = sc.getContext('2d'); x.fillStyle = '#120708'; x.fillRect(0, 0, 512, 332); x.fillStyle = '#7d0a12'; x.fillRect(0, 0, 512, 76); x.fillStyle = '#efdcb4'; x.font = 'italic 900 50px "Sofia Sans Extra Condensed"'; x.fillText('SYLA 24', 26, 56); x.font = 'italic 900 150px "Sofia Sans Extra Condensed"'; x.fillText(total + ' €', 26, 232); x.font = '600 32px "Sofia Sans"'; x.fillStyle = '#c9b48c'; x.fillText(n ? (n === 1 ? '1 артикул' : n + ' артикула') : 'Избери дреха', 28, 298); stx.needsUpdate = true; };
  till(0, 0);

  // ---- врати и стъкла
  const frame = new THREE.MeshBasicMaterial({ color: lin(.006, .005, .006) }), glass = new THREE.MeshBasicMaterial({ color: lin(.30, .10, .09), transparent: true, opacity: .10, depthWrite: false });
  const bar = (w, h, d, x, y, z, p, m = frame) => { const b = new THREE.Mesh(new THREE.BoxGeometry(w, h, d), m); b.position.set(x, y, z); p.add(b); return b; };
  const doors = [-1, 1].map(s => { const d = new THREE.Group(); bar(.06, 2.7, .05, -.52, 1.36, 0, d); bar(.06, 2.7, .05, .52, 1.36, 0, d); bar(1.1, .07, .05, 0, 2.67, 0, d); bar(1.1, .16, .05, 0, .09, 0, d); bar(.03, .9, .03, -s * .40, 1.25, .06, d, new THREE.MeshBasicMaterial({ color: lin(.5, .32, .2) }));
    const gl = new THREE.Mesh(new THREE.PlaneGeometry(1, 2.5), glass); gl.position.y = 1.4; gl.renderOrder = 3; d.add(gl);
    const dec = new THREE.Mesh(new THREE.PlaneGeometry(.72, .205), new THREE.MeshBasicMaterial({ map: tex.syla, color: lin(.8, .66, .45), transparent: true, depthWrite: false })); dec.position.set(0, .62, .01); dec.renderOrder = 4; d.add(dec);
    d.position.copy(V(s * .55, -.06, 0)); street.add(d); d.userData.s = s; return d; });
  const setDoor = k => doors.forEach(d => { d.position.x = d.userData.s * (.55 + 1.02 * k); });
  for (const s of [-1, 1]) { const g = new THREE.Mesh(new THREE.PlaneGeometry(2.3, 2.45), glass); g.position.copy(V(s * 2.6, -.04, 1.68)); g.renderOrder = 3; street.add(g); }
  { const m = new THREE.Mesh(new THREE.PlaneGeometry(1.4, 2.28), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, vertexShader: 'varying vec2 u; void main(){u=uv; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}', fragmentShader: 'varying vec2 u; void main(){ float d=u.x*.9+u.y; float a=smoothstep(.55,.6,d)*smoothstep(.86,.8,d)+.5*smoothstep(.92,.95,d)*smoothstep(1.05,1.0,d); gl_FragColor=vec4(1.,.95,.88,.035*a+.012); }' })); m.rotation.y = -Math.PI / 2; m.position.copy(V(6.235, 16.2, 1.24)); m.renderOrder = 8; interior.add(m); }

  // ---- дрехи
  const geo = {}, mat = {}, heldMat = {};
  const G = { tee: [1.12, .95, .02, 1], sweat: [1.35, .93, .045, 1], jacket: [1.4, .91, .045, 1], track: [1.4, .91, .045, 1], beanie: [1.35, .92, .03, 1] };
  const mk = (n, side, held) => { const f = n === 'beanie' ? 'beanie' : `${n}_${side}`, [a, b, c, d] = G[n];
    const m = garmentShader(new THREE.MeshBasicMaterial({ map: tex[f], toneMapped: false, transparent: held }), { uGain: { value: a }, uGamma: { value: b }, uRim: { value: c }, uLit: { value: d } }); return m; };
  for (const n of Object.keys(G)) for (const s of 'fb') { geo[`${n}_${s}`] = floatGeometry(by[`${n}_${s}`][0]); mat[`${n}_${s}`] = mk(n, s, false); if (PRODUCTS[n]) heldMat[`${n}_${s}`] = mk(n, s, true); }
  const garment = (n, held) => { const g = new THREE.Group(); for (const s of 'fb') { const m = new THREE.Mesh(geo[`${n}_${s}`], (held ? heldMat : mat)[`${n}_${s}`]); if (held) m.renderOrder = 21; g.add(m); } g.userData.p = n; return g; };
  const size = n => geo[`${n}_f`].boundingBox.getSize(new THREE.Vector3());
  // закачалка
  const wire = new THREE.MeshBasicMaterial({ color: lin(.10, .085, .075) });
  const tubeG = (pts, r = .006) => new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts.map(p => new THREE.Vector3(...p)), false, 'catmullrom', .3), 26, r, 6);
  const hook = tubeG([[0, -.05, 0], [0, -.01, 0], [0, .02, .012], [0, .045, .03], [0, .04, -.005], [0, .02, -.024]]);
  const shoulders = tubeG([[-.20, -.17, 0], [-.1, -.10, 0], [0, -.05, 0], [.1, -.10, 0], [.20, -.17, 0]], .008), clip = tubeG([[-.15, -.165, 0], [-.14, -.11, 0], [0, -.05, 0], [.14, -.11, 0], [.15, -.165, 0]]);
  const stock = [], pick = [], pickMat = new THREE.MeshBasicMaterial({ visible: false });
  for (const p of places) {
    const pivot = new THREE.Group(), g = garment(p.p); pivot.position.copy(V(p.x, p.y, p.rail ? 1.92 : p.z)); pivot.rotation.y = -p.yaw; pivot.add(g);
    const s = size(p.p), it = { ...p, pivot, g, home: pivot.position.clone(), yaw0: -p.yaw, yaw: 0, vy: 0, hover: 0, rest: 0, sizeId: p.i };
    const k = it.k = p.k || 1; g.scale.setScalar(k);
    if (p.rail) { g.position.y = p.z - 1.92; it.rest = (p.x < 0 ? -.24 : .24) * (p.i % 2 ? -1 : 1) + (p.back ? Math.PI : 0); it.yaw = it.rest; const h1 = new THREE.Mesh(hook, wire), h2 = new THREE.Mesh(p.p === 'tee' ? shoulders : clip, wire); h2.scale.setScalar(k); pivot.add(h1, h2); if (p.p === 'tee') h2.position.y = .0; else h2.position.y = -.035; }
    if (p.p === 'beanie') { g.position.y = -.02; pivot.position.y -= .05; }
    if (p.rail || p.set) { const w = p.set ? s.x * .95 : (p.p === 'tee' ? .98 : .62) * k; const b = new THREE.Mesh(new THREE.PlaneGeometry(w, s.y * k), pickMat); b.position.set(0, g.position.y - s.y * k / 2, .12); const holder = new THREE.Group(); holder.position.copy(it.home); holder.rotation.y = it.yaw0; holder.add(b); interior.add(holder); b.userData.item = it; pick.push(b); }
    interior.add(pivot); stock.push(it);
  }

  // ---- човекът в огледалото
  const looks = {}; const fig = new THREE.Group(); fig.position.copy(V(7.72, 16.2, .01)); fig.rotation.y = -Math.PI / 2; interior.add(fig);
  const spin = new THREE.Group(); fig.add(spin);
  // снимката е опъната върху релеф с дълбочина; стъпалата не мърдат, тялото диша и пренася тежест
  const sway = { uT: uniforms.t, uAmp: { value: 1 } }, body = {};
  for (const n of ['look1', 'look2']) { const g = new THREE.Group(); body[n] = {};
    for (const sd of 'fb') { const e = extra[`${n}_${sd}`], geo_ = new THREE.BufferGeometry(); geo_.setAttribute('position', new THREE.BufferAttribute(e.p, 3)); geo_.setAttribute('uv', new THREE.BufferAttribute(e.uv, 2)); geo_.setIndex(new THREE.BufferAttribute(e.i, 1)); geo_.computeVertexNormals();
      const m = new THREE.MeshBasicMaterial({ map: tex[`${n}_${sd}`], transparent: true, alphaTest: .03, toneMapped: false, side: THREE.DoubleSide }), seed = n === 'look1' ? 0 : 2.1;
      m.onBeforeCompile = q => { Object.assign(q.uniforms, sway);
        q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nuniform float uT, uAmp; varying vec3 vN2; varying float vH;').replace('#include <begin_vertex>', `#include <begin_vertex>
          { float h=position.y, T=uT+${seed.toFixed(1)}, a=uAmp; float up=smoothstep(.10,1.05,h), sh=smoothstep(.95,1.45,h), hd=smoothstep(1.42,1.62,h);
            float w=sin(T*.62)+.35*sin(T*1.13+1.); transformed.x+=a*(w*.013*up - w*.006*sh + sin(T*.47+.6)*.010*hd); transformed.z+=a*(sin(T*1.55)*.0055*smoothstep(1.0,1.25,h)*(1.-hd*.6) + sin(T*.41)*.010*sh); transformed.y+=a*sin(T*1.55)*.0035*sh; }`)
          .replace('#include <project_vertex>', '#include <project_vertex>\nvN2=normalize(mat3(modelMatrix)*normal); vH=position.y;');
        q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vN2; varying float vH;').replace('#include <map_fragment>', `#include <map_fragment>
          { vec3 N=normalize(vN2)*(gl_FrontFacing?1.:-1.); float side=abs(N.z), top=max(N.y,0.); diffuseColor.rgb=pow(max(diffuseColor.rgb,vec3(1e-5)),vec3(.94))*(1.16+.22*side+.28*top)*mix(.62,1.,smoothstep(-.02,.45,vH)); }`); };
      m.customProgramCacheKey = () => 'body' + n; const me = new THREE.Mesh(geo_, m); me.frustumCulled = false; me.renderOrder = 2; me.visible = sd === 'f';
      const h = new THREE.Group(); h.add(me); me.position.y = -.012; for (const [x, z] of e.feet) for (const [w, d, o] of [[.62, .52, .75], [.30, .42, .95]]) { const c = new THREE.Mesh(new THREE.PlaneGeometry(w, d).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: glow, color: 0x000000, transparent: true, opacity: o, depthWrite: false })); c.position.set(x, .004, z - .085); c.renderOrder = 1; h.add(c); }
      h.visible = sd === 'f'; me.visible = true; g.add(h); body[n][sd] = { h, m }; }
    g.visible = false; spin.add(g); looks[n] = g; }
  const showSide = back => { for (const n in body) { body[n].f.h.visible = !back; body[n].b.h.visible = back; } }, lookLight = v => { for (const n in body) for (const q of 'fb') body[n][q].m.color.setScalar(v); };

  // ---- хвърлена на плота дреха: от гладка (0) до намачкана (1)
  const layGeo = {}, layMat = {};
  for (const n of ['tee', 'sweat', 'jacket', 'track']) { const e = extra['lay_' + n], q = new THREE.BufferGeometry(); q.setAttribute('position', new THREE.BufferAttribute(e.p, 3)); q.setAttribute('flat0', new THREE.BufferAttribute(e.f, 3)); q.setAttribute('uv', new THREE.BufferAttribute(e.uv, 2)); q.setAttribute('ao', new THREE.BufferAttribute(e.ao, 1)); q.setIndex(new THREE.BufferAttribute(e.i, 1)); q.computeVertexNormals(); layGeo[n] = q; }
  const laid = n => { const [a, b, c] = G[n], m = new THREE.MeshBasicMaterial({ map: tex[n + '_f'], toneMapped: false, side: THREE.DoubleSide }), u = { uM: { value: 1 } };
    m.onBeforeCompile = q => { Object.assign(q.uniforms, u);
      q.vertexShader = q.vertexShader.replace('#include <common>', '#include <common>\nattribute vec3 flat0; attribute float ao; uniform float uM; varying vec3 vN2,vW2; varying float vA;').replace('#include <begin_vertex>', 'vec3 transformed=mix(flat0,position,uM);').replace('#include <project_vertex>', '#include <project_vertex>\nvN2=normalize(mat3(modelMatrix)*mix(vec3(0.,0.,1.),normal,uM)); vW2=(modelMatrix*vec4(transformed,1.)).xyz; vA=mix(1.,ao,uM);');
      q.fragmentShader = q.fragmentShader.replace('#include <common>', '#include <common>\nvarying vec3 vN2,vW2; varying float vA;').replace('#include <map_fragment>', `#include <map_fragment>
        { vec3 N=normalize(vN2)*(gl_FrontFacing?1.:-1.); vec3 L=normalize(vec3(-.55,.62,.38)); float d=max(dot(N,L),0.); float r=pow(1.-max(dot(N,normalize(cameraPosition-vW2)),0.),3.); vec3 c=pow(max(diffuseColor.rgb,vec3(1e-5)),vec3(${b.toFixed(3)}))*${a.toFixed(3)}; diffuseColor.rgb=c*(.42+1.12*d)*mix(.45,1.06,smoothstep(.35,1.05,vA))+vec3(1.,.8,.62)*${c.toFixed(3)}*r*.8; }`); };
    m.customProgramCacheKey = () => 'laid' + n; const g = new THREE.Group(), me = new THREE.Mesh(layGeo[n], m); me.rotation.x = -Math.PI / 2; const s = new THREE.Mesh(new THREE.PlaneGeometry(1.15, 1.25).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map: glow, color: 0x000000, transparent: true, opacity: .6, depthWrite: false })); s.position.y = .003; g.add(s, me); g.userData = { p: n, m: u.uM, half: -e0(n) }; return g; };
  const e0 = n => { const b = layGeo[n].boundingBox || (layGeo[n].computeBoundingBox(), layGeo[n].boundingBox); return b.min.y; };

  // ---- коледна украса
  const festive = new THREE.Group(), festiveOut = new THREE.Group(); interior.add(festive); street.add(festiveOut);
  const bulbs = { in: [], out: [] };
  if (SHOP.holiday) {
    const r = rnd(1224); const firM = new THREE.MeshBasicMaterial({ map: tex.fir, alphaTest: .45, side: THREE.DoubleSide });
    const card = new THREE.PlaneGeometry(.5, 1, 1, 3).translate(0, .5, 0); { const a = card.attributes.position; for (let i = 0; i < a.count; i++) a.setZ(i, -.22 * a.getY(i) ** 2 + .12 * Math.abs(a.getX(i))); }
    const ball = new THREE.SphereGeometry(1, 14, 10); const bm = new THREE.ShaderMaterial({ vertexShader: 'varying vec3 n,c; void main(){ c=instanceColor; n=normalize(mat3(modelViewMatrix)*mat3(instanceMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.); }', fragmentShader: 'varying vec3 n,c; void main(){ vec3 N=normalize(n); float d=max(dot(N,normalize(vec3(-.4,.7,.6))),0.); vec3 o=c*(.10+.75*d)+vec3(1.,.8,.6)*(pow(d,40.)*1.2+pow(1.-N.z,3.)*.10); gl_FragColor=vec4(o,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}' });
    const tree = (x, y, z0, h, w, parent, list, n, light) => {
      const im = new THREE.InstancedMesh(card, firM, n), o = new THREE.Object3D(), c = new THREE.Color();
      for (let i = 0; i < n; i++) { const t = Math.pow(i / n, .82), inner = i % 3 === 0; const a = i * 2.39996, R = w * (1 - t) + .03, L = (R * (inner ? .72 : 1.06) + .09) * (.88 + r() * .24);
        o.position.set(0, h * (.10 + .86 * t), 0); o.rotation.set(0, a, 0, 'YXZ'); o.rotateX(1.75 - t * 1.15 + (r() - .5) * .22 - (inner ? .25 : 0)); o.scale.set(Math.max(.10, L * (.95 - .2 * t)), L, L); o.updateMatrix(); im.setMatrixAt(i, o.matrix);
        const k = (inner ? .30 : .85) * (.7 + r() * .6) * light; c.setRGB(k * 1.05, k, k * .95); im.setColorAt(i, c); }
      im.position.copy(V(x, y, z0)); im.frustumCulled = false; parent.add(im);
      const nb = Math.round(n / 9), b = new THREE.InstancedMesh(ball, bm, nb);
      for (let i = 0; i < nb; i++) { const t = .04 + .86 * i / nb, a = i * 2.39996 + 1, R = w * (1 - t) * .93 + .03; o.rotation.set(0, 0, 0); o.position.set(Math.cos(a) * R, h * (.10 + .84 * t) - .05 * h * (1 - t), Math.sin(a) * R); o.scale.setScalar(h * (.017 + r() * .010)); o.updateMatrix(); b.setMatrixAt(i, o.matrix); const q = r(); q < .6 ? c.setRGB(.62, .012, .02) : q < .88 ? c.setRGB(.75, .58, .36) : c.setRGB(.03, .02, .022); b.setColorAt(i, c); }
      b.position.copy(im.position); b.frustumCulled = false; parent.add(b);
      const nl = Math.round(n / 3.2); for (let i = 0; i < nl; i++) { const t = i / nl, a = t * 6.283 * 7, R = w * (1 - t) * 1.0 + .03; list.push([x + Math.cos(a) * R, y + Math.sin(a) * R, z0 + h * (.09 + .86 * t), h * .032 + .012, r() < .22 ? 1 : 0]); }
      const top = new THREE.Mesh(logoGeo, neon); logoGeo.computeBoundingBox(); const bc = logoGeo.boundingBox.getCenter(new THREE.Vector3()); const th = new THREE.Group(); const q = h * .072; top.position.copy(bc).multiplyScalar(-1); th.add(top); th.scale.setScalar(q); th.position.copy(V(x, y, z0 + h * 1.03)); parent.add(th);
    };
    tree(-3.0, 10.4, .16, 2.75, .90, festive, bulbs.in, mobile ? 300 : 460, 1);
    for (const s of [-1, 1]) tree(s * 1.62, -.78, .02, 1.65, .42, festiveOut, bulbs.out, mobile ? 120 : 170, .8);
    const strand = (list, a, b, sag, n, sz) => { for (let i = 0; i <= n; i++) { const t = i / n; list.push([a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t - sag * 4 * t * (1 - t), sz, i % 5 === 0 ? 1 : 0]); } };
    for (let i = 0; i < 6; i++) { const y = 2.2 + i * 3.1, s = i % 2 ? 1 : -1; strand(bulbs.in, [s * 3.9, y, 3.36], [-s * 3.9, y + 3.1, 3.36], .34, 24, .05); }
    strand(bulbs.in, [-1.95, 18.86, 1.0], [0, 18.86, 1.0], .13, 16, .034); strand(bulbs.in, [0, 18.86, 1.0], [1.95, 18.86, 1.0], .13, 16, .034);
    for (const s of [-1, 1]) { strand(bulbs.out, [s * 3.75, -.32, 3.0], [s * 1.3, -.32, 3.0], .14, 20, .06); strand(bulbs.out, [s * 5, -.46, 5.55], [0, -.46, 5.75], .22, 36, .065); }
    // венци на вратите
    for (const d of doors) { const im = new THREE.InstancedMesh(card, firM, 56), o = new THREE.Object3D(), c = new THREE.Color(); for (let i = 0; i < 56; i++) { const a = i / 56 * 6.283; o.position.set(Math.cos(a) * .2, Math.sin(a) * .2, .03 + r() * .03); o.rotation.set(0, 0, a - 1.57 + (i % 2 ? 1.0 : 2.0) + (r() - .5) * .5); o.scale.set(.16, .17, .17); o.updateMatrix(); im.setMatrixAt(i, o.matrix); const k = .8 + r() * .5; im.setColorAt(i, c.setRGB(k, k, k)); } im.position.set(0, 1.72, .02); im.frustumCulled = false; d.add(im);
      const b = new THREE.InstancedMesh(ball, bm, 10); for (let i = 0; i < 10; i++) { const a = i / 10 * 6.283 + .3; o.rotation.set(0, 0, 0); o.position.set(Math.cos(a) * .2, Math.sin(a) * .2, .09); o.scale.setScalar(.021); o.updateMatrix(); b.setMatrixAt(i, o.matrix); b.setColorAt(i, i % 3 ? c.setRGB(.62, .012, .02) : c.setRGB(.75, .58, .36)); } b.position.set(0, 1.72, .02); b.frustumCulled = false; d.add(b); }
    for (const k of ['in', 'out']) {
      const L = bulbs[k], g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(L.flatMap(p => [p[0], p[2], -p[1]]), 3)); g.setAttribute('s', new THREE.Float32BufferAttribute(L.map(p => p[3]), 1)); g.setAttribute('k', new THREE.Float32BufferAttribute(L.map(p => p[4]), 1));
      const pts = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: { map: { value: glow }, t: uniforms.t, px: uniforms.px }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
        vertexShader: `attribute float s,k; uniform float t,px; varying vec3 c; varying float a; void main(){ vec4 e=modelViewMatrix*vec4(position,1.); float d=-e.z; float ph=fract(sin(dot(position,vec3(12.9,78.2,37.7)))*4375.5); a=.55+.45*sin(t*(1.1+ph*1.6)+ph*40.); c=k>.5?vec3(1.,.06,.05):vec3(1.,.70,.36); gl_PointSize=clamp(s*2.6*px/d,1.5,90.); gl_Position=projectionMatrix*e; }`,
        fragmentShader: `uniform sampler2D map; varying vec3 c; varying float a; void main(){ float g=texture2D(map,gl_PointCoord).a; float core=smoothstep(.55,.95,g); vec3 o=(c*g*.8+vec3(1.,.93,.8)*core)*a; gl_FragColor=vec4(o,g);\n#include <colorspace_fragment>\n}` }));
      pts.frustumCulled = false; pts.renderOrder = 5; (k === 'in' ? festive : festiveOut).add(pts);
    }
  }

  // ---- затъмнение зад избраната дреха
  const dim = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: { o: { value: 0 } }, transparent: true, depthTest: false, depthWrite: false, vertexShader: 'varying vec2 u; void main(){ u=uv; gl_Position=vec4(position.xy,0.,1.); }', fragmentShader: 'uniform float o; varying vec2 u; void main(){ gl_FragColor=vec4(.020,.004,.006,o); }' }));
  dim.frustumCulled = false; dim.renderOrder = 20; dim.visible = false; dim.onAfterRender = r => { r.state.buffers.depth.setMask(true); r.clearDepth(); }; root.add(dim);

  // ---- отражения за пода (снимат се веднъж)
  const captureReflections = scene => {
    const rt = new THREE.WebGLCubeRenderTarget(mobile ? 128 : 256, { type: THREE.HalfFloatType, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter }); const cam = new THREE.CubeCamera(.05, 60, rt); cam.position.set(0, 1.7, -11); scene.add(cam); cam.update(renderer, scene); scene.remove(cam); reflect.cube.value = rt.texture; reflect.on.value = 1;
  };
  let flick = 0;
  return { root, street, interior, stock, pick, garment, size, looks, spin, fig, dim, till, setDoor, laid, showSide, lookLight, sway, captureReflections, mats, tick(t, dt) { flick = .93 + .05 * Math.sin(t * 2.1) + (Math.sin(t * 37) > .985 ? -.25 : 0); neon.color.copy(neonC).multiplyScalar(Math.min(1, flick + .06)); g1.material.opacity = .55 * flick; g2.material.opacity = .42 * flick; g3.material.opacity = .40 * flick; } };
}
