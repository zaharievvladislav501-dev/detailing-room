// Последен слой върху кадъра: размазване по посока на полета, сияние около лампите, лек винет.
import * as THREE from 'three';
export function createPost(renderer) {
  let tex = null; const size = new THREE.Vector2(), scene = new THREE.Scene(), cam = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const u = { m: { value: null }, v: { value: 0 }, b: { value: .5 }, a: { value: 1 }, t: { value: 0 }, fast: { value: 0 } };
  const q = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: 'varying vec2 u_; void main(){ u_=uv; gl_Position=vec4(position.xy,0.,1.); }',
    fragmentShader: `uniform sampler2D m; uniform float v,b,a,t; varying vec2 u_; float h(vec2 p){ return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453); }
      vec3 g(vec2 p,float l){ vec3 c=textureLod(m,p,l).rgb; return c*c; }
      void main(){ vec2 c=u_-.5; float r=length(c*vec2(min(a,1.6),1.)); vec3 o;
        if(v>.02){ float j=h(gl_FragCoord.xy+fract(t)*61.)-.5, k=v*.085*smoothstep(.10,.75,r); o=vec3(0.); float w=0.; for(int i=0;i<10;i++){ float s=(float(i)+j)/9.; float e=1.-.45*s; vec2 p=.5+c*(1.-k*s); vec3 q=textureLod(m,p,k*9.).rgb; o+=q*e; w+=e; } o/=w; o.r=mix(o.r,textureLod(m,.5+c*(1.-k*.22),0.).r,.5); } else o=textureLod(m,u_,0.).rgb;
        vec3 s=vec3(0.); s+=max(g(u_,3.)-.30,0.)*.55; s+=max(g(u_,4.5)-.20,0.)*.60; s+=max(g(u_+vec2(.004,.003),6.)-.12,0.)*.60; o=1.-(1.-o)*(1.-clamp(s*b,0.,.85)); o*=1.-.34*smoothstep(.42,.95,r); o+=(h(gl_FragCoord.xy+t)-.5)/255.;
        gl_FragColor=vec4(o,1.); }` }));
  q.frustumCulled = false; scene.add(q);
  return (v, b, W, H, camera, t) => {
    renderer.getDrawingBufferSize(size); const w = size.x, h = size.y; if (!tex || tex.image.width !== w || tex.image.height !== h) { tex?.dispose(); tex = new THREE.FramebufferTexture(w, h); tex.generateMipmaps = true; tex.minFilter = THREE.LinearMipmapLinearFilter; tex.magFilter = THREE.LinearFilter; u.m.value = tex; }
    renderer.copyFramebufferToTexture(tex); { const gl = renderer.getContext(); renderer.state.bindTexture(gl.TEXTURE_2D, renderer.properties.get(tex).__webglTexture); gl.generateMipmap(gl.TEXTURE_2D); renderer.state.unbindTexture(); } u.v.value = v; u.b.value = b; u.a.value = w / h; u.t.value = t % 10; const ac = renderer.autoClear; renderer.autoClear = false; renderer.render(scene, cam); renderer.autoClear = ac;
  };
}
