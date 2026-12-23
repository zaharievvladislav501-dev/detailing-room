// Нощният град отвън: сгради, улици, лампи, движещи се коли, облаци и сняг.
import * as THREE from 'three';

const rnd = seed => () => ((seed = (seed * 16807) % 2147483647) / 2147483647);
const FOG = new THREE.Color(0x140d16);
const glsl = `vec3 fogged(vec3 c, float d, float h){ float f = 1. - exp(-d*.0052); vec3 fc = mix(vec3(.026,.012,.016), vec3(.009,.008,.014), clamp(h/70.,0.,1.)); return mix(c, fc, f*f*(3.-2.*f)); }`;

export const STREET_X = [-150, -60, 60, 150];   // улици, успоредни на входа на магазина
export const STREET_Y = [-169.5, -89.5, -9.5, 70.5, 150.5];

function buildings(tex) {
  const r = rnd(2424), P = [], U = [], Q = [], N = [], I = [];
  const quad = (a, b, c, d, n, u, v, q) => {
    const k = P.length / 3; P.push(...a, ...b, ...c, ...d); U.push(0, 0, u, 0, u, v, 0, v);
    for (let i = 0; i < 4; i++) { N.push(...n); Q.push(...q); } I.push(k, k + 1, k + 2, k, k + 2, k + 3);
  };
  const block = (x0, x1, y0, y1, h) => {           // y е дълбочина (Blender), z = -y
    const q = [[0, .5], [.5, .5], [0, 0], [.5, 0]][Math.floor(r() * 4)], t = .8 + r() * .5, id = [...q, t, r()];
    const w = (x1 - x0) / 14, d = (y1 - y0) / 14, H = h / 14;
    const u = Math.max(.25, Math.round(w * 4) / 4), ud = Math.max(.25, Math.round(d * 4) / 4), v = Math.max(.5, Math.round(H * 4) / 4);
    quad([x0, 0, -y0], [x1, 0, -y0], [x1, h, -y0], [x0, h, -y0], [0, 0, 1], u, v, id);
    quad([x1, 0, -y1], [x0, 0, -y1], [x0, h, -y1], [x1, h, -y1], [0, 0, -1], u, v, id);
    quad([x1, 0, -y0], [x1, 0, -y1], [x1, h, -y1], [x1, h, -y0], [1, 0, 0], ud, v, id);
    quad([x0, 0, -y1], [x0, 0, -y0], [x0, h, -y0], [x0, h, -y1], [-1, 0, 0], ud, v, id);
    quad([x0, h, -y0], [x1, h, -y0], [x1, h, -y1], [x0, h, -y1], [0, 1, 0], 1, 1, id);
    if (r() > .45) {                               // комин / машинно помещение
      const cx = x0 + (x1 - x0) * (.25 + r() * .5), cy = y0 + (y1 - y0) * (.3 + r() * .4), s = 1.2 + r() * 1.6, hh = h + 1.5 + r() * 2;
      const i2 = [...q, .35, -1];
      quad([cx - s, h, -cy + s], [cx + s, h, -cy + s], [cx + s, hh, -cy + s], [cx - s, hh, -cy + s], [0, 0, 1], .01, .01, i2);
      quad([cx + s, h, -cy + s], [cx + s, h, -cy - s], [cx + s, hh, -cy - s], [cx + s, hh, -cy + s], [1, 0, 0], .01, .01, i2);
      quad([cx - s, h, -cy - s], [cx - s, h, -cy + s], [cx - s, hh, -cy + s], [cx - s, hh, -cy - s], [-1, 0, 0], .01, .01, i2);
      quad([cx - s, hh, -cy + s], [cx + s, hh, -cy + s], [cx + s, hh, -cy - s], [cx - s, hh, -cy - s], [0, 1, 0], 1, 1, i2);
    }
  };
  const xs = [-240, ...STREET_X, 240], ys = [-250, ...STREET_Y, 230];
  for (let a = 0; a < xs.length - 1; a++) for (let b = 0; b < ys.length - 1; b++) {
    const bx0 = xs[a] + 9.5, bx1 = xs[a + 1] - 9.5, by0 = ys[b] + 9.5, by1 = ys[b + 1] - 9.5, D = 15;
    const home = bx0 < 0 && bx1 > 0 && by0 >= -1 && by0 < 5;
    for (const [y0, y1] of [[by0, by0 + D], [by1 - D, by1]]) {
      let x = bx0;
      while (x < bx1 - 4) {
        let w = 11 + r() * 8; if (bx1 - x - w < 8) w = bx1 - x;
        let x1 = x + w;
        if (home && y0 === by0) { if (x < -5 && x1 > -5) x1 = -5; if (x >= -5 && x < 5) { x = 5; continue; } }
        const h = home && y0 === by0 && Math.abs(x + w / 2) < 26 ? 13 + r() * 7 : 14 + r() * r() * 34;
        block(x, x1, y0, y1, h); x = x1;
      }
    }
    for (const [x0, x1] of [[bx0, bx0 + D], [bx1 - D, bx1]]) {
      let y = by0 + D; while (y < by1 - D - 4) { let w = 12 + r() * 8; if (by1 - D - y - w < 8) w = by1 - D - y; block(x0, x1, y, y + w, 14 + r() * r() * 26); y += w; }
    }
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(U, 2));
  g.setAttribute('normal', new THREE.Float32BufferAttribute(N, 3)); g.setAttribute('q', new THREE.Float32BufferAttribute(Q, 4)); g.setIndex(I);
  const m = new THREE.ShaderMaterial({
    uniforms: { map: { value: tex } },
    vertexShader: `attribute vec4 q; varying vec2 vU; varying vec4 vQ; varying vec3 vN, vW; varying float vD;
      void main(){ vU=uv; vQ=q; vN=normal; vW=position; vec4 e=viewMatrix*vec4(position,1.); vD=-e.z; gl_Position=projectionMatrix*e; }`,
    fragmentShader: `uniform sampler2D map; varying vec2 vU; varying vec4 vQ; varying vec3 vN, vW; varying float vD; ${glsl}
      void main(){ vec3 c;
        if(vN.y>.5){ c=vec3(.050,.056,.078)*vQ.z; }
        else { vec2 g=fract(vU)*.5+vQ.xy; vec3 t=textureGrad(map,g,dFdx(vU)*.5,dFdy(vU)*.5).rgb; float lum=max(t.r,max(t.g,t.b));
          if(vQ.w<0.) t=vec3(.02);
          float glow=smoothstep(.13,.40,lum); float street=exp(-vW.y/4.2); t=mix(t,mix(vec3(lum*.8),t,.55)*.8,1.-glow);
          vec3 wall=t*(vec3(.42,.42,.55)*vQ.z + vec3(1.5,.86,.50)*street*(.35+.65*pow(.5+.5*cos((vW.x+vW.z)*.349),2.)) + .10*abs(vN.x));
          c=mix(wall,t*1.55,glow); c*= mix(1.,.55,step(vW.y,.2)); }
        gl_FragColor=vec4(fogged(c,vD,vW.y),1.); #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`.replace('; #include', ';\n#include'),
  });
  const mesh = new THREE.Mesh(g, m); mesh.frustumCulled = false; return mesh;
}

function ground() {
  const g = new THREE.PlaneGeometry(700, 700).rotateX(-Math.PI / 2);
  const m = new THREE.ShaderMaterial({
    vertexShader: `varying vec3 vW; varying float vD; void main(){ vec4 w=modelMatrix*vec4(position,1.); vW=w.xyz; vec4 e=viewMatrix*w; vD=length(e.xyz); gl_Position=projectionMatrix*e; }`,
    fragmentShader: `varying vec3 vW; varying float vD; ${glsl}
      float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
      float n(vec2 p){ vec2 i=floor(p),f=fract(p); f=f*f*(3.-2.*f); return mix(mix(h(i),h(i+vec2(1,0)),f.x),mix(h(i+vec2(0,1)),h(i+vec2(1,1)),f.x),f.y); }
      float band(float v, float a){ return abs(v-a); }
      void main(){ vec2 p=vec2(vW.x,-vW.z);
        float dx=min(min(band(p.x,-150.),band(p.x,-60.)),min(band(p.x,60.),band(p.x,150.)));
        float dy=min(min(band(p.y,-169.5),band(p.y,-89.5)),min(band(p.y,-9.5),min(band(p.y,70.5),band(p.y,150.5))));
        float d=min(dx,dy); float aa=fwidth(d)+.02;
        float road=1.-smoothstep(4.4-aa,4.4+aa,d); float walk=1.-smoothstep(9.4-aa,9.4+aa,d);
        float nn=n(p*.9)*.6+n(p*3.7)*.4;
        vec3 c=mix(vec3(.045,.05,.072), mix(vec3(.085,.085,.10),vec3(.12,.12,.15),smoothstep(.40,.85,nn)), walk);
        vec3 as=mix(vec3(.022,.021,.026),vec3(.10,.10,.125),smoothstep(.55,.85,n(p*.35)*.55+nn*.45));
        as=mix(as,as*.45,smoothstep(.45,.2,abs(d-1.9)));
        c=mix(c,as,road);
        float along = dx<dy ? p.y : p.x; float inX=step(4.5,max(dx,dy));
        float dash=(1.-smoothstep(.08,.08+aa,d))*step(.5,fract(along/6.))*inX; c=mix(c,vec3(.30,.29,.28),dash*.7);
        vec2 l=vec2(abs(fract(along/18.+.5)-.5)*18., abs(d-5.)); float pool=exp(-(l.x*l.x*.045+l.y*l.y*.055));
        c*= .55+pool*vec3(3.9,2.1,1.1)*walk + .30*walk*vec3(1.5,.9,.6);
        gl_FragColor=vec4(fogged(c,length(vW-cameraPosition),0.),1.);
        #include <tonemapping_fragment>
        #include <colorspace_fragment>
      }`,
  });
  const mesh = new THREE.Mesh(g, m); mesh.position.y = -.34; return mesh;
}

const pointFrag = `uniform sampler2D map; varying vec3 vC; varying float vA; void main(){ float a=texture2D(map,gl_PointCoord).a*vA; gl_FragColor=vec4(vC*a,a);\n#include <colorspace_fragment>\n}`;

function streetLights(glow, u) {
  const P = [], C = [], S = [], M = [], r = rnd(77);
  const add = (x, y, z, c, s, m = [0, 0, 0, 0]) => { P.push(x, z, -y); C.push(...c); S.push(s); M.push(...m); };
  const nearShop = (x, y) => Math.abs(x) < 30 && y > -19 && y < 1;
  for (const X of STREET_X) for (let y = -240; y < 230; y += 18) for (const s of [-1, 1]) add(X + s * 5, y, 5, [1, .60, .28], 3.4);
  for (const Y of STREET_Y) for (let x = -234; x < 236; x += 18) for (const s of [-1, 1]) if (!nearShop(x, Y + s * 5)) add(x, Y + s * 5, 5, [1, .60, .28], 3.4);
  // коли: бели фарове в едната посока, червени стопове в другата
  for (const X of STREET_X) for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { const o = r() * 480, v = 9 + r() * 5; for (const e of [-.7, .7]) add(X + s * 2.1 + e, 0, .4, s > 0 ? [1, .92, .8] : [1, .05, .03], 1.5, [0, 1, o, -s * v]); }
  for (const Y of STREET_Y) for (let i = 0; i < 9; i++) for (const s of [-1, 1]) { const o = r() * 480, v = 9 + r() * 5; for (const e of [-.7, .7]) add(0, Y + s * 2.1 + e, .4, s > 0 ? [1, .05, .03] : [1, .92, .8], 1.5, [1, 0, o, s * v]); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('c', new THREE.Float32BufferAttribute(C, 3)); g.setAttribute('s', new THREE.Float32BufferAttribute(S, 1)); g.setAttribute('m', new THREE.Float32BufferAttribute(M, 4));
  const m = new THREE.ShaderMaterial({
    uniforms: { map: { value: glow }, t: u.t, px: u.px }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `attribute vec3 c; attribute float s; attribute vec4 m; uniform float t, px; varying vec3 vC; varying float vA;
      void main(){ vec3 p=position; float k=mod(m.z+m.w*t,480.)-240.; p.x+=m.x*k; p.z+=m.y*k; vec4 e=viewMatrix*vec4(p,1.); float d=-e.z; vC=c; vA=(.95*exp(-d*.0045)+.05)*smoothstep(1.,5.,d); gl_PointSize=clamp(s*px/d,2.,190.); gl_Position=projectionMatrix*e; }`,
    fragmentShader: pointFrag,
  });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; return pts;
}

function snow(glow, u, count) {
  const r = rnd(5), P = [], S = []; for (let i = 0; i < count; i++) { P.push(r(), r(), r()); S.push(.4 + r()); }
  const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(P, 3)); g.setAttribute('s', new THREE.Float32BufferAttribute(S, 1));
  const m = new THREE.ShaderMaterial({
    uniforms: { map: { value: glow }, t: u.t, px: u.px, wall: { value: .3 } }, transparent: true, depthWrite: false,
    vertexShader: `attribute float s; uniform float t, px, wall; varying vec3 vC; varying float vA;
      void main(){ vec3 B=vec3(26.,18.,26.); vec3 p=position*B; p.y-=t*(1.1+s*.7); p.x+=sin(t*.6+position.z*40.)*.5+t*.35; p.z+=cos(t*.5+position.x*40.)*.4;
        p=mod(p-cameraPosition+B*.5,B)-B*.5+cameraPosition; vec4 e=viewMatrix*vec4(p,1.); float d=-e.z; vC=vec3(.86,.86,.95);
        vA=smoothstep(.5,2.,d)*smoothstep(13.,7.,d)*.75*step(wall,p.z)*step(-.1,p.y); gl_PointSize=clamp(s*.055*px/d,1.,16.); gl_Position=projectionMatrix*e; }`,
    fragmentShader: `uniform sampler2D map; varying vec3 vC; varying float vA; void main(){ float a=smoothstep(.0,.6,texture2D(map,gl_PointCoord).a)*vA; gl_FragColor=vec4(vC,a);\n#include <colorspace_fragment>\n}`,
  });
  const pts = new THREE.Points(g, m); pts.frustumCulled = false; pts.renderOrder = 4; return pts;
}

function cloudTexture() {
  const c = document.createElement('canvas'); c.width = c.height = 256; const x = c.getContext('2d'), r = rnd(9);
  for (let i = 0; i < 70; i++) { const a = r() * 6.28, d = r() * r() * 86, s = 22 + r() * 40, X = 128 + Math.cos(a) * d, Y = 128 + Math.sin(a) * d * .7; const g = x.createRadialGradient(X, Y, 0, X, Y, s); g.addColorStop(0, 'rgba(255,255,255,.12)'); g.addColorStop(1, 'rgba(255,255,255,0)'); x.fillStyle = g; x.fillRect(0, 0, 256, 256); }
  return new THREE.CanvasTexture(c);
}
function clouds() {
  const g = new THREE.Group(), t = cloudTexture(), r = rnd(31);
  for (let i = 0; i < 34; i++) {
    const m = new THREE.Sprite(new THREE.SpriteMaterial({ map: t, color: new THREE.Color().setHSL(.95 - r() * .12, .22, .13 + r() * .12), transparent: true, opacity: .55, depthWrite: false, rotation: r() * 6 }));
    const s = 60 + r() * 70; m.scale.set(s, s * .62, 1); m.position.set(-150 + r() * 230, 104 + r() * 46, 210 - r() * 330); m.userData.v = 1 + r() * 2; g.add(m);
  }
  return g;
}

export function createCity({ tex, glow, uniforms, mobile }) {
  const group = new THREE.Group(); const b = buildings(tex), gr = ground(), l = streetLights(glow, uniforms), c = clouds(), s = snow(glow, uniforms, mobile ? 1100 : 2200);
  group.add(b, gr, l, c, s);
  const sky = new THREE.Mesh(new THREE.SphereGeometry(500, 24, 12), new THREE.ShaderMaterial({
    side: THREE.BackSide, depthWrite: false, vertexShader: `varying vec3 v; void main(){ v=position; gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.); }`,
    fragmentShader: `varying vec3 v; float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); } void main(){ float y=normalize(v).y; vec3 c=mix(vec3(.046,.017,.022),vec3(.006,.006,.012),smoothstep(-.02,.42,y)); c+=(h(gl_FragCoord.xy)-.5)*.004; gl_FragColor=vec4(c,1.);\n#include <tonemapping_fragment>\n#include <colorspace_fragment>\n}` }));
  sky.renderOrder = -10; group.add(sky);
  return { group, snow: s, clouds: c, update(cam, dt) { sky.position.copy(cam.position); c.visible = cam.position.y > 25; if (c.visible) for (const m of c.children) m.position.x += m.userData.v * dt; } };
}
