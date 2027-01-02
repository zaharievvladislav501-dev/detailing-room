# Writes index.html and the scene files from the shot list, the voice timings and the script.
import json, os, wave, re
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__))
W, H, DUR = 1080, 1920, 70.0

# ------------------------------------------------------------ the cut (global seconds)
SHOTS = [('sh01', 0.0, 2.6), ('sh02', 2.6, 2.2), ('sh03', 4.8, 2.9), ('sh04', 7.7, 1.2), ('sh05', 8.9, 1.1),
         ('sh06', 10.0, 1.4), ('sh07', 11.4, 2.8), ('sh08', 14.2, 2.2), ('sh09', 16.4, 1.6), ('sh10', 18.0, 2.0),
         ('sh11', 20.0, 5.4), ('sh13', 25.4, 3.4), ('sh14', 28.8, 1.6), ('sh15', 30.4, 2.0), ('sh16', 32.4, 2.4),
         ('sh17', 34.8, 1.1), ('sh18', 35.9, 2.7), ('sh19', 38.6, 1.9), ('sh20', 40.5, 1.8),
         ('sh22', 44.3, 2.0), ('sh23', 46.3, 2.3), ('sh24', 48.6, 2.6), ('sh25', 51.2, 0.8), ('sh26', 52.0, 3.6),
         ('sh27', 55.6, 1.4), ('sh28', 57.0, 2.9), ('sh29', 59.9, 1.9), ('sh30', 61.8, 1.6), ('sh31', 63.4, 1.6),
         ('sh32', 65.0, 1.6)]
SCENES = [('title', 0.0, 2.6), ('clock', 42.3, 2.0), ('phone', 51.3, 1.5), ('flip', 66.6, 0.8), ('endcard', 67.4, 2.6)]

# ------------------------------------------------------------ captions
vo_t = json.load(open(f'{ROOT}/audio/vo_times.json'))
CAP = {  # display text per line, chunks split with " | ", *word* = red emphasis
    '01': 'Yo, bro!', '02': "What's up?", '03': 'Are we still | going tonight?', '04': 'Going where?',
    '05': 'Hey, Sarah.', '06': 'Sorry... | do I know you?', '07': 'What the hell...?', '08': "You're him, right?",
    '09': 'Who?', '10': 'The guy | *nobody* *remembers.*', '11': 'What are you | talking about?',
    '12': 'My brother | disappeared yesterday. | At *8:24.*', '13': 'Listen carefully. | Don\'t go home *tonight.*',
    '14': 'Who is this?', '15': "I'm the reason | you still exist.", '16': 'Who the hell | are you?', '17': "*I'M* *YOU.*"}
WHO = {'13': 'UNKNOWN CALLER', '15': 'UNKNOWN CALLER'}
# spoken words per display word (8:24 is said as two words)
WEIGHT = {'8:24.': 2.2}

def speech_span(n):
    w = wave.open(f'{ROOT}/assets/vo/{n}.wav'); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(float) / 32768
    sr = w.getframerate(); hop = sr // 100; e = np.array([np.sqrt((a[i:i + hop] ** 2).mean()) for i in range(0, len(a) - hop, hop)])
    on = np.where(e > 0.02)[0]
    return on[0] / 100, on[-1] / 100

def words_for(n):
    s0, s1 = speech_span(n); g0 = vo_t[n][0]
    chunks = [c.strip().split() for c in CAP[n].split('|')]
    flat = [w for c in chunks for w in c]
    wt = [WEIGHT.get(w.strip('*'), 1.0) * (0.6 + 0.4 * len(w.strip('*'))) for w in flat]
    tot = sum(wt); t = g0 + s0; out = []
    for w, x in zip(flat, wt):
        d = (s1 - s0) * x / tot; out.append((w, t, t + d)); t += d
    res = []; k = 0
    for c in chunks:
        res.append(out[k:k + len(c)]); k += len(c)
    return res

cap_groups = []
order = sorted(vo_t, key=lambda k: vo_t[k][0])
for i, n in enumerate(order):
    for j, ch in enumerate(words_for(n)):
        cap_groups.append({'line': n, 'words': ch, 'who': WHO.get(n) if j == 0 else WHO.get(n)})
for i, g in enumerate(cap_groups):
    st = g['words'][0][1] - 0.04
    nxt = cap_groups[i + 1]['words'][0][1] - 0.04 if i + 1 < len(cap_groups) else 999
    en = min(g['words'][-1][2] + 0.45, nxt)
    if en - st < 0.6: en = min(st + 0.6, nxt)
    g['start'], g['end'] = round(st, 3), round(en, 3)

def cap_html():
    els, tw = [], []
    for i, g in enumerate(cap_groups):
        cid = f'cap{i:02d}'
        big = ' big' if g['line'] == '17' else ''
        spans = []
        for k, (w, a, b) in enumerate(g['words']):
            red = w.startswith('*'); txt = w.strip('*')
            spans.append(f'<span id="{cid}w{k}" class="w{" red" if red else ""}">{txt}</span>')
        who = f'<div class="who">{g["who"]}</div>' if g['who'] else ''
        els.append(f'      <div id="{cid}" class="clip cap{big}" data-start="{g["start"]}" data-duration="{round(g["end"] - g["start"], 3)}">{who}<div class="line">{" ".join(spans)}</div></div>')
        tw.append(f'      tl.fromTo("#{cid} .line", {{ scale: 0.86, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.14, ease: "back.out(2)" }}, {g["start"]});')
        for k, (w, a, b) in enumerate(g['words']):
            tw.append(f'      tl.fromTo("#{cid}w{k}", {{ opacity: 0.45 }}, {{ opacity: 1, duration: 0.06 }}, {round(max(a, g["start"]), 3)});')
        if g['line'] == '17':
            tw.append(f'      tl.fromTo("#{cid} .line", {{ x: -6 }}, {{ x: 0, duration: 0.3, ease: "rough({{strength: 2, points: 12, randomize: false}})" }}, {g["start"]});')
    return '\n'.join(els), '\n'.join(tw)

FONTS = '''    @font-face { font-family: "Marker"; src: url("assets/fonts/permanent-marker-latin-400-normal.ttf"); }
    @font-face { font-family: "MontBlack"; src: url("assets/fonts/montserrat-latin-900-normal.ttf"); }
    @font-face { font-family: "AntonX"; src: url("assets/fonts/anton-latin-400-normal.ttf"); }'''

def scene(cid, body_css, body_html, script, extra_head=''):
    return f'''<template>
  <style>
{FONTS}
    #root {{ position: absolute; inset: 0; overflow: hidden; }}
{body_css}
  </style>
  <div id="root" data-composition-id="{cid}" data-width="{W}" data-height="{H}">
{body_html}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
{script}
    window.__timelines["{cid}"] = tl;
  </script>
</template>
'''

os.makedirs(f'{ROOT}/compositions', exist_ok=True)
# ---------------- captions scene (0–70)
ch, ct = cap_html()
open(f'{ROOT}/compositions/captions.html', 'w').write(scene('captions', '''    .cap { position: absolute; left: 110px; right: 110px; top: 1060px; height: 190px; display: flex; flex-direction: column;
           align-items: center; justify-content: flex-end; text-align: center; }
    .line { font-family: "MontBlack", "Montserrat", sans-serif; font-size: 68px; line-height: 1.05; color: #fff;
            letter-spacing: 0.01em; text-transform: uppercase;
            -webkit-text-stroke: 9px #000; paint-order: stroke fill; text-shadow: 0 6px 18px rgba(0,0,0,0.65); }
    .big .line { font-size: 104px; }
    .w.red { color: #ff2a2a; }
    .who { font-family: "MontBlack", "Montserrat", sans-serif; font-size: 30px; letter-spacing: 0.18em; color: #ff3b3b;
           -webkit-text-stroke: 5px #000; paint-order: stroke fill; margin-bottom: 10px; }''', ch, ct))

# ---------------- title (0–2.6): the hook on frame 0
open(f'{ROOT}/compositions/title.html', 'w').write(scene('title', '''    #t-wrap { position: absolute; left: 120px; right: 120px; top: 330px; text-align: center; }
    #t-ep { font-family: "MontBlack", sans-serif; font-size: 30px; letter-spacing: 0.4em; color: #fff;
            -webkit-text-stroke: 4px #000; paint-order: stroke fill; }
    #t-a { font-family: "Marker", sans-serif; font-size: 86px; color: #fff; line-height: 1; margin-top: 18px;
           -webkit-text-stroke: 8px #000; paint-order: stroke fill; transform: rotate(-3deg); }
    #t-b { font-family: "Marker", sans-serif; font-size: 112px; color: #e8141b; line-height: 0.95; margin-top: 6px;
           -webkit-text-stroke: 9px #000; paint-order: stroke fill; transform: rotate(-3deg);
           text-shadow: 0 0 40px rgba(255,0,0,0.45); }''',
'''    <div id="t-wrap">
      <div id="t-ep">EPISODE 1</div>
      <div id="t-a">IN THIS TOWN:</div>
      <div id="t-b">THE CITY<br/>FORGOT HIM</div>
    </div>''',
'''    tl.fromTo("#t-ep", { opacity: 0, y: -10 }, { opacity: 1, y: 0, duration: 0.25, ease: "power2.out" }, 0.0);
    tl.fromTo("#t-a", { opacity: 1, scale: 1.0 }, { opacity: 1, scale: 1.02, duration: 2.0, ease: "none" }, 0.0);
    tl.fromTo("#t-b", { opacity: 0, scale: 1.25, rotation: -3 }, { opacity: 1, scale: 1, rotation: -3, duration: 0.22, ease: "power4.out" }, 0.18);
    tl.fromTo("#t-wrap", { opacity: 1 }, { opacity: 0, duration: 0.25, ease: "power1.in" }, 2.3);'''))

# ---------------- seven-segment digits (SVG, drawn statically)
SEG = {'0': 'abcdef', '1': 'bc', '2': 'abdeg', '3': 'abcdg', '4': 'bcfg', '5': 'acdfg', '6': 'acdefg', '7': 'abc', '8': 'abcdefg', '9': 'abcdfg'}
def seg_polys(x0, y0, w=150, h=270, t=26):
    hw = w; hh = h / 2; s = t
    def hseg(x, y): return f'{x+s/2},{y} {x+s},{y-s/2} {x+hw-s},{y-s/2} {x+hw-s/2},{y} {x+hw-s},{y+s/2} {x+s},{y+s/2}'
    def vseg(x, y): return f'{x},{y+s/2} {x+s/2},{y+s} {x+s/2},{y+hh-s} {x},{y+hh-s/2} {x-s/2},{y+hh-s} {x-s/2},{y+s}'
    return {'a': hseg(x0, y0), 'g': hseg(x0, y0 + hh), 'd': hseg(x0, y0 + h), 'f': vseg(x0, y0), 'b': vseg(x0 + hw, y0),
            'e': vseg(x0, y0 + hh), 'c': vseg(x0 + hw, y0 + hh)}
def digits_svg(txt, idp, cls='seg'):
    out = []; x = 40
    for ch in txt:
        if ch == ':':
            out.append(f'<g class="colon"><rect x="{x}" y="90" width="30" height="30" rx="4"/><rect x="{x}" y="200" width="30" height="30" rx="4"/></g>'); x += 80; continue
        P = seg_polys(x + 20, 30)
        for k, pts in P.items():
            on = k in SEG[ch]
            out.append(f'<polygon class="{"on" if on else "off"}" points="{pts}"/>')
        x += 230
    return f'<svg id="{idp}" class="{cls}" viewBox="0 0 {x + 20} 330" xmlns="http://www.w3.org/2000/svg">{"".join(out)}</svg>'

CLOCK_CSS = '''    .bg { position: absolute; inset: 0; background: radial-gradient(ellipse at 50% 48%, #2a0406 0%, #0b0102 45%, #000 80%); }
    .seg { position: absolute; left: 50%; top: 50%; width: 900px; transform: translate(-50%, -50%); }
    .seg .on, .seg .colon rect { fill: #ff1e1e; filter: drop-shadow(0 0 10px rgba(255,30,30,0.9)) drop-shadow(0 0 34px rgba(255,0,0,0.55)); }
    .seg .off { fill: rgba(255,40,40,0.07); }
    .pm { position: absolute; left: 50%; top: 1190px; transform: translateX(-50%); font-family: "AntonX", sans-serif;
          font-size: 64px; letter-spacing: 0.3em; color: #ff2626; text-shadow: 0 0 20px rgba(255,0,0,0.7); }
    .scan { position: absolute; inset: 0; background: repeating-linear-gradient(0deg, rgba(0,0,0,0.28) 0 3px, rgba(0,0,0,0) 3px 6px); }
    .frame { position: absolute; left: 70px; right: 70px; top: 640px; height: 640px; border-radius: 40px;
             background: linear-gradient(#141010, #070505); box-shadow: inset 0 0 0 6px #1d1717, 0 40px 120px rgba(0,0,0,0.8); }'''
open(f'{ROOT}/compositions/clock.html', 'w').write(scene('clock', CLOCK_CSS + '''
    #clk-wrap .seg { top: 760px; } #clk-wrap .pm { top: 930px; } #clk-frame { top: 470px; height: 580px; }''',
f'''    <div class="bg"></div>
    <div id="clk-frame" class="frame"></div>
    <div id="clk-wrap" style="position:absolute; inset:0;">{digits_svg("8:24", "clk-digits")}<div class="pm">PM</div></div>
    <div class="scan"></div>''',
'''    tl.fromTo("#clk-wrap", { scale: 1.0 }, { scale: 1.07, duration: 2.0, ease: "none" }, 0);
    tl.fromTo("#clk-frame", { scale: 1.0 }, { scale: 1.07, duration: 2.0, ease: "none" }, 0);
    tl.fromTo("#clk-digits .colon", { opacity: 1 }, { opacity: 0.15, duration: 0.05 }, 0.5);
    tl.to("#clk-digits .colon", { opacity: 1, duration: 0.05 }, 1.0);
    tl.to("#clk-digits .colon", { opacity: 0.15, duration: 0.05 }, 1.5);
    tl.fromTo("#clk-digits", { opacity: 0.0 }, { opacity: 1, duration: 0.12 }, 0);
    tl.to("#clk-digits", { opacity: 0.55, duration: 0.03 }, 0.62);
    tl.to("#clk-digits", { opacity: 1, duration: 0.03 }, 0.66);'''))

# ---------------- flip (66.6–67.4): 8:23 -> 8:24, glitch, then black
open(f'{ROOT}/compositions/flip.html', 'w').write(scene('flip', CLOCK_CSS + '''
    .rgb { position: absolute; inset: 0; mix-blend-mode: screen; }
    #flip-r .on, #flip-r .colon rect { fill: #ff0000; } #flip-c .on, #flip-c .colon rect { fill: #00e5ff; }
    .slice { position: absolute; left: 0; right: 0; height: 70px; background: rgba(255,30,30,0.18); }
    #flip-flash { position: absolute; inset: 0; background: #fff; }''',
f'''    <div class="bg"></div>
    <div class="frame"></div>
    <div id="flip-a" style="position:absolute; inset:0;">{digits_svg("8:23", "flip-d23")}</div>
    <div class="pm">PM</div>
    <div id="flip-b" style="position:absolute; inset:0;">{digits_svg("8:24", "flip-d24")}</div>
    <div id="flip-r" class="rgb">{digits_svg("8:24", "flip-dr")}</div>
    <div id="flip-c" class="rgb">{digits_svg("8:24", "flip-dc")}</div>
    <div id="flip-s1" class="slice" style="top:860px"></div><div id="flip-s2" class="slice" style="top:1010px"></div>
    <div class="scan"></div>
    <div id="flip-flash"></div>''',
'''    tl.fromTo("#flip-b", { opacity: 0 }, { opacity: 0, duration: 0.01 }, 0);
    tl.fromTo("#flip-a", { opacity: 1 }, { opacity: 0, duration: 0.01 }, 0.3);
    tl.to("#flip-b", { opacity: 1, duration: 0.01 }, 0.3);
    tl.fromTo(["#flip-r", "#flip-c", "#flip-s1", "#flip-s2"], { opacity: 0 }, { opacity: 0, duration: 0.01 }, 0);
    tl.fromTo("#flip-flash", { opacity: 0 }, { opacity: 0, duration: 0.01 }, 0);
    // glitch: fixed jitter steps after the flip (seeded by hand, every frame identical on each render)
    const J = [[0.30, -26, 18, 40], [0.36, 34, -22, -60], [0.42, -14, 30, 90], [0.48, 40, -10, -30], [0.54, -30, 26, 70], [0.60, 18, -34, -90], [0.66, -44, 12, 50]];
    J.forEach(([t, r, c, s]) => {
      tl.set("#flip-r", { opacity: 0.9, x: r, y: c * 0.3 }, t);
      tl.set("#flip-c", { opacity: 0.9, x: c, y: r * -0.2 }, t);
      tl.set("#flip-b", { x: s * 0.2, skewX: s * 0.05 }, t);
      tl.set("#flip-s1", { opacity: 1, y: s }, t); tl.set("#flip-s2", { opacity: 1, y: -s * 1.4 }, t);
    });
    tl.set("#flip-flash", { opacity: 0.45 }, 0.3); tl.set("#flip-flash", { opacity: 0 }, 0.34);
    tl.set("#flip-flash", { opacity: 0.4, background: "#000" }, 0.72);
    tl.set("#flip-flash", { opacity: 1, background: "#000" }, 0.76);'''))

# ---------------- phone card (51.3–52.8)
open(f'{ROOT}/compositions/phone.html', 'w').write(scene('phone', '''    #ph-card { position: absolute; left: 130px; right: 130px; top: 330px; height: 230px; border-radius: 48px;
               background: rgba(18,22,30,0.86); box-shadow: 0 30px 80px rgba(0,0,0,0.6), inset 0 0 0 2px rgba(255,255,255,0.08);
               display: flex; align-items: center; padding: 0 40px; gap: 30px; }
    #ph-av { width: 120px; height: 120px; border-radius: 60px; background: #2b3340; color: #9aa6b8; font-family: "MontBlack", sans-serif;
             font-size: 64px; display: flex; align-items: center; justify-content: center; }
    #ph-txt { flex: 1; }
    #ph-name { font-family: "MontBlack", sans-serif; font-size: 46px; color: #fff; }
    #ph-sub { font-family: "Inter", sans-serif; font-size: 32px; color: #9aa6b8; margin-top: 6px; }
    .ph-btn { width: 96px; height: 96px; border-radius: 48px; display: flex; align-items: center; justify-content: center; }
    #ph-no { background: #e3262f; } #ph-yes { background: #24c45a; }
    .ph-btn svg { width: 46px; height: 46px; fill: #fff; }''',
'''    <div id="ph-card">
      <div id="ph-av">?</div>
      <div id="ph-txt"><div id="ph-name">Unknown</div><div id="ph-sub">calling...</div></div>
      <div id="ph-no" class="ph-btn"><svg viewBox="0 0 24 24"><path d="M12 9c-1.6 0-3.15.25-4.6.72v3.1c0 .39-.23.74-.56.9-.98.49-1.87 1.12-2.66 1.85-.18.18-.43.28-.7.28-.28 0-.53-.11-.71-.29L.29 13.08a.956.956 0 010-1.36C3.34 8.78 7.46 7 12 7s8.66 1.78 11.71 4.72c.18.18.29.44.29.71 0 .28-.11.53-.29.71l-2.48 2.48c-.18.18-.43.29-.71.29-.27 0-.52-.11-.7-.28a11.27 11.27 0 00-2.67-1.85.996.996 0 01-.56-.9v-3.1C15.15 9.25 13.6 9 12 9z"/></svg></div>
      <div id="ph-yes" class="ph-btn"><svg viewBox="0 0 24 24"><path d="M20 15.5c-1.25 0-2.45-.2-3.57-.57a1.02 1.02 0 00-1.02.24l-2.2 2.2a15.045 15.045 0 01-6.59-6.59l2.2-2.21a.96.96 0 00.25-1A11.36 11.36 0 018.5 4c0-.55-.45-1-1-1H4c-.55 0-1 .45-1 1 0 9.39 7.61 17 17 17 .55 0 1-.45 1-1v-3.5c0-.55-.45-1-1-1z"/></svg></div>
    </div>''',
'''    tl.fromTo("#ph-card", { y: -260, opacity: 0 }, { y: 0, opacity: 1, duration: 0.3, ease: "power3.out" }, 0);
    tl.fromTo("#ph-yes", { scale: 1 }, { scale: 1.12, duration: 0.25, ease: "sine.inOut", yoyo: true, repeat: 3 }, 0.3);
    tl.fromTo("#ph-sub", { opacity: 1 }, { opacity: 1, duration: 0.01 }, 0);
    tl.set("#ph-sub", { textContent: "connected 0:00" }, 0.95);
    tl.to("#ph-card", { y: -260, opacity: 0, duration: 0.3, ease: "power2.in" }, 1.18);'''))

# ---------------- end card (67.4–70.0)
open(f'{ROOT}/compositions/endcard.html', 'w').write(scene('endcard', '''    #ec-bg { position: absolute; inset: 0; background: #000; }
    #ec-glow { position: absolute; left: -200px; right: -200px; top: 700px; height: 600px;
               background: radial-gradient(ellipse at 50% 50%, rgba(160,0,0,0.35) 0%, rgba(0,0,0,0) 65%); }
    #ec-a { position: absolute; left: 100px; right: 100px; top: 660px; text-align: center; font-family: "AntonX", sans-serif;
            font-size: 92px; letter-spacing: 0.12em; color: #f2f2f2; }
    #ec-b { position: absolute; left: 160px; right: 160px; top: 830px; text-align: center; font-family: "Marker", sans-serif;
            font-size: 76px; line-height: 1.02; color: #e8141b; transform: rotate(-2deg); text-shadow: 0 0 36px rgba(255,0,0,0.5); }
    #ec-c { position: absolute; left: 0; right: 0; top: 1160px; text-align: center; font-family: "MontBlack", sans-serif;
            font-size: 26px; letter-spacing: 0.45em; color: rgba(255,255,255,0.55); }''',
'''    <div id="ec-bg"></div>
    <div id="ec-glow"></div>
    <div id="ec-a">EPISODE TWO...</div>
    <div id="ec-b">DON'T TRUST YOUR<br/>BEST FRIEND.</div>''',
'''    tl.fromTo("#ec-a", { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: 0.6, ease: "power2.out" }, 0.15);
    tl.fromTo("#ec-glow", { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.55);
    tl.fromTo("#ec-b", { opacity: 0, scale: 1.35, rotation: -2 }, { opacity: 1, scale: 1, rotation: -2, duration: 0.16, ease: "power4.out" }, 0.55);
    [[0.73, 8], [0.77, -10], [0.81, 6], [0.85, 0]].forEach(([t, x]) => tl.set("#ec-b", { x: x }, t));'''))

# ------------------------------------------------------------ index.html
vids = []
for i, (s, st, d) in enumerate(SHOTS):
    vids.append(f'      <video id="v-{s}" class="clip shot" data-start="{st}" data-duration="{d}" data-track-index="0" src="assets/clips/{s}.mp4" muted playsinline></video>')
hosts = []
for sid, st, d in SCENES:
    lane = 0 if sid in ('clock', 'flip', 'endcard') else 1
    hosts.append(f'      <div id="{sid}" data-composition-id="{sid}" data-composition-src="compositions/{sid}.html" data-start="{st}" data-duration="{d}" data-track-index="{lane}" data-track-kind="graphics" data-width="{W}" data-height="{H}" style="z-index:{5 if lane == 0 else 10}"></div>')
index = f'''<!doctype html>
<html lang="en">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width={W}, height={H}" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: {W}px; height: {H}px; overflow: hidden; background: #000; }}
      #bg {{ position: absolute; inset: 0; background: #000; }}
      .shot {{ position: absolute; left: 0; top: 0; width: {W}px; height: {H}px; object-fit: cover; z-index: 1; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{DUR}" data-width="{W}" data-height="{H}">
      <div id="bg"></div>
{chr(10).join(vids)}
{chr(10).join(hosts)}
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html" data-start="0" data-duration="{DUR}" data-track-index="2" data-track-kind="captions" data-width="{W}" data-height="{H}" style="z-index:20"></div>
      <audio id="a-voice" class="clip" data-start="0" data-duration="{DUR}" data-track-index="3" data-volume="1" src="assets/voice.wav"></audio>
      <audio id="a-music" class="clip" data-start="0" data-duration="{DUR}" data-track-index="4" data-volume="1" data-timeline-role="music" src="assets/music.wav"></audio>
      <audio id="a-sfx" class="clip" data-start="0" data-duration="{DUR}" data-track-index="5" data-volume="1" src="assets/sfx.wav"></audio>
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      const tl = gsap.timeline({{ paused: true }});
      window.__timelines["main"] = tl;
    </script>
  </body>
</html>
'''
open(f'{ROOT}/index.html', 'w').write(index)
# subtitles for upload
def ts(x): h = int(x // 3600); m = int(x % 3600 // 60); s = x % 60; return f'{h:02d}:{m:02d}:{s:06.3f}'.replace('.', ',')
os.makedirs(f'{ROOT}/renders', exist_ok=True)
with open(f'{ROOT}/renders/captions.srt', 'w') as f:
    for i, g in enumerate(cap_groups):
        f.write(f'{i + 1}\n{ts(g["start"])} --> {ts(g["end"])}\n{" ".join(w.strip("*") for w, a, b in g["words"])}\n\n')
print('groups', len(cap_groups))
for g in cap_groups: print(g['start'], g['end'], ' '.join(w for w, a, b in g['words']))
