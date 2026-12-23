// Звуци без файлове: вятър при летенето, закачалка, плат върху плота. По подразбиране са изключени.
let ctx = null, on = false, master, windG, windF, noise;
function boot() { ctx = new (window.AudioContext || window.webkitAudioContext)(); master = ctx.createGain(); master.gain.value = 0; master.connect(ctx.destination);
  noise = ctx.createBuffer(1, ctx.sampleRate * 2, ctx.sampleRate); const d = noise.getChannelData(0); let b = 0; for (let i = 0; i < d.length; i++) { b = b * .97 + (Math.random() * 2 - 1) * .03; d[i] = b * 9; }
  const s = ctx.createBufferSource(); s.buffer = noise; s.loop = true; windF = ctx.createBiquadFilter(); windF.type = 'bandpass'; windF.frequency.value = 300; windF.Q.value = .7; windG = ctx.createGain(); windG.gain.value = .012; s.connect(windF).connect(windG).connect(master); s.start(); }
export function toggle() { try { if (!ctx) boot(); ctx.resume(); } catch { return false; } on = !on; master.gain.setTargetAtTime(on ? .8 : 0, ctx.currentTime, .12); return on; }
export function wind(k) { if (!on) return; const t = ctx.currentTime; windG.gain.setTargetAtTime(.012 + k * k * .5, t, .12); windF.frequency.setTargetAtTime(260 + k * 900, t, .15); }
function burst(f, q, g, d, type = 'bandpass') { if (!on) return; const t = ctx.currentTime, s = ctx.createBufferSource(), F = ctx.createBiquadFilter(), G = ctx.createGain(); s.buffer = noise; F.type = type; F.frequency.value = f; F.Q.value = q; G.gain.setValueAtTime(0, t); G.gain.linearRampToValueAtTime(g, t + .012); G.gain.exponentialRampToValueAtTime(.0008, t + d); s.connect(F).connect(G).connect(master); s.start(t, Math.random()); s.stop(t + d + .05); }
function ping(f, g, d, w = 0) { if (!on) return; const t = ctx.currentTime + w, o = ctx.createOscillator(), G = ctx.createGain(); o.frequency.value = f; G.gain.setValueAtTime(g, t); G.gain.exponentialRampToValueAtTime(.0006, t + d); o.connect(G).connect(master); o.start(t); o.stop(t + d); }
export const hanger = () => { burst(3200, 3, .5, .16); ping(2310, .03, .3); ping(3470, .02, .22, .04); };
export const drop = () => { burst(320, .6, 1.3, .30, 'lowpass'); burst(1500, .8, .35, .22); };
export const thud = () => burst(140, .7, 2.2, .45, 'lowpass');
export const click = () => { burst(2400, 5, .5, .05); ping(120, .05, .08); };
export const add = () => { ping(880, .06, .25); ping(1320, .05, .35, .09); };
