# Writes index.html and the scene files from the shot list, the voice timings and the script.
import json, os, wave, re
import numpy as np
ROOT = os.path.dirname(os.path.abspath(__file__))
W, H, DUR = 1080, 1920, 70.0

# ------------------------------------------------------------ the cut (global seconds)
_T = [('sh01', 0.0), ('sh02', 1.6), ('sh03', 4.4), ('sh04', 5.6), ('sh05', 7.0), ('sh06', 8.2), ('sh07', 10.4), ('sh08', 12.9),
      ('sh09', 14.8), ('sh10', 16.4), ('sh11', 18.2), ('sh12', 20.6), ('sh13', 22.6), ('sh14', 24.6), ('sh15', 25.9), ('sh16', 28.2),
      ('sh17', 30.8), ('sh18', 32.8), ('sh19', 34.8), ('sh20', 37.0), ('sh21', 38.8), ('sh22', 40.4), ('sh23', 43.2), ('sh24', 45.2),
      ('sh25', 47.2), ('sh26', 49.4), ('sh27', 52.4), ('sh28', 55.4), ('sh29', 57.8), ('sh30', 60.0), ('sh31', 63.0), ('sh32', 66.0)]
END = 67.8
SHOTS = [(n, t, round((_T[i + 1][1] if i + 1 < len(_T) else END) - t, 3)) for i, (n, t) in enumerate(_T)]
SCENES = [('prev', 0.0, 1.6), ('title', 1.6, 2.8), ('endcard', END, 70.0 - END)]

# ------------------------------------------------------------ captions
vo_t = json.load(open(f'{ROOT}/audio/vo_times.json'))
CAP = {  # display text per line, chunks split with " | ", *word* = red emphasis
    '00': "*I'M* *YOU.*", '01': 'Was that real?', '02': 'Yo! Where | have you been?', '03': 'Do you remember | last night?',
    '04': 'What happened | last night?', '05': 'What is | this place?', '06': '*REPLACEMENT...?*', '07': 'You finally | found it.',
    '08': 'Who am I?', '09': 'Keep living | this life...', '10': '...or find out | what really happened | to the *original* *you.*'}
WHO = {'07': 'RECORDING // 24-A'}
WEIGHT = {}
# on-screen words nobody says, shown in the caption style (start, end, text)
TAGS = [(5.75, 6.95, '*8:24*'), (47.35, 49.35, '*SUBJECT* *24*')]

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
for t0, t1, txt in TAGS:
    ws = txt.split(); cap_groups.append({'line': 'tag', 'words': [(w, t0, t1) for w in ws], 'who': None, 'fixed': (t0, t1)})
cap_groups.sort(key=lambda g: g['words'][0][1])
for i, g in enumerate(cap_groups):
    st = g['words'][0][1] - 0.04
    nxt = cap_groups[i + 1]['words'][0][1] - 0.04 if i + 1 < len(cap_groups) else 999
    en = min(g['words'][-1][2] + 0.45, nxt)
    if en - st < 0.6: en = min(st + 0.6, nxt)
    if 'fixed' in g: st, en = g['fixed']
    g['start'], g['end'] = round(st, 3), round(en, 3)

def cap_html():
    els, tw = [], []
    for i, g in enumerate(cap_groups):
        cid = f'cap{i:02d}'
        big = ' big' if g['line'] in ('00', 'tag', '06') else ''
        spans = []
        for k, (w, a, b) in enumerate(g['words']):
            red = w.startswith('*'); txt = w.strip('*')
            spans.append(f'<span id="{cid}w{k}" class="w{" red" if red else ""}">{txt}</span>')
        who = f'<div class="who">{g["who"]}</div>' if g['who'] else ''
        els.append(f'      <div id="{cid}" class="clip cap{big}" data-start="{g["start"]}" data-duration="{round(g["end"] - g["start"], 3)}">{who}<div class="line">{" ".join(spans)}</div></div>')
        tw.append(f'      tl.fromTo("#{cid} .line", {{ scale: 0.86, opacity: 0 }}, {{ scale: 1, opacity: 1, duration: 0.14, ease: "back.out(2)" }}, {g["start"]});')
        for k, (w, a, b) in enumerate(g['words']):
            tw.append(f'      tl.fromTo("#{cid}w{k}", {{ opacity: 0.45 }}, {{ opacity: 1, duration: 0.06 }}, {round(max(a, g["start"]), 3)});')
        if g['line'] in ('00', '06', 'tag'):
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

# ---------------- previously (0–1.6): the last second of Episode 1
open(f'{ROOT}/compositions/prev.html', 'w').write(scene('prev', '''    #pv { position: absolute; left: 0; right: 0; top: 250px; text-align: center; font-family: "MontBlack", sans-serif;
          font-size: 34px; letter-spacing: 0.42em; color: #fff; -webkit-text-stroke: 5px #000; paint-order: stroke fill; }
    #pv-dot { display: inline-block; width: 20px; height: 20px; border-radius: 10px; background: #ff2020; margin-right: 18px; }
    .lb { position: absolute; left: 0; right: 0; height: 130px; background: #000; }''',
'''    <div class="lb" style="top:0"></div><div class="lb" style="bottom:0"></div>
    <div id="pv"><span id="pv-dot"></span>PREVIOUSLY</div>''',
'''    tl.fromTo("#pv", { opacity: 0 }, { opacity: 1, duration: 0.2 }, 0.05);
    tl.to("#pv-dot", { opacity: 0.1, duration: 0.05 }, 0.6); tl.to("#pv-dot", { opacity: 1, duration: 0.05 }, 1.0);
    tl.to("#pv", { opacity: 0, duration: 0.15 }, 1.4);'''))

# ---------------- title (1.6–4.4)
open(f'{ROOT}/compositions/title.html', 'w').write(scene('title', '''    #t-wrap { position: absolute; left: 140px; right: 140px; top: 300px; text-align: center; }
    #t-ep { font-family: "MontBlack", sans-serif; font-size: 30px; letter-spacing: 0.4em; color: #fff;
            -webkit-text-stroke: 4px #000; paint-order: stroke fill; }
    #t-a { font-family: "Marker", sans-serif; font-size: 70px; color: #fff; line-height: 1; margin-top: 16px;
           -webkit-text-stroke: 7px #000; paint-order: stroke fill; transform: rotate(-3deg); }
    #t-b { font-family: "Marker", sans-serif; font-size: 92px; color: #e8141b; line-height: 0.95; margin-top: 10px;
           -webkit-text-stroke: 9px #000; paint-order: stroke fill; transform: rotate(-3deg);
           text-shadow: 0 0 40px rgba(255,0,0,0.45); }''',
'''    <div id="t-wrap">
      <div id="t-ep">EPISODE 2</div>
      <div id="t-a">IN THIS TOWN: THE CITY FORGOT HIM</div>
      <div id="t-b">THE<br/>REPLACEMENT</div>
    </div>''',
'''    tl.fromTo("#t-ep", { opacity: 0, y: -10 }, { opacity: 1, y: 0, duration: 0.25, ease: "power2.out" }, 0.15);
    tl.fromTo("#t-a", { opacity: 0 }, { opacity: 1, duration: 0.25 }, 0.15);
    tl.fromTo("#t-b", { opacity: 0, scale: 1.25, rotation: -3 }, { opacity: 1, scale: 1, rotation: -3, duration: 0.22, ease: "power4.out" }, 0.35);
    [[0.6, 7], [0.64, -9], [0.68, 4], [0.72, 0]].forEach(([t, x]) => tl.set("#t-b", { x: x }, t));
    tl.to("#t-wrap", { opacity: 0, duration: 0.25, ease: "power1.in" }, 2.45);'''))

# ---------------- end card (67.8–70)
open(f'{ROOT}/compositions/endcard.html', 'w').write(scene('endcard', '''    #ec-bg { position: absolute; inset: 0; background: #000; }
    #ec-glow { position: absolute; left: 0; right: 0; top: 640px; height: 640px;
               background: radial-gradient(ellipse at 50% 50%, rgba(160,0,0,0.35) 0%, rgba(0,0,0,0) 65%); }
    #ec-a { position: absolute; left: 90px; right: 90px; top: 760px; text-align: center; font-family: "AntonX", sans-serif;
            font-size: 88px; letter-spacing: 0.06em; color: #f2f2f2; }
    #ec-b { position: absolute; left: 160px; right: 160px; top: 900px; text-align: center; font-family: "Marker", sans-serif;
            font-size: 64px; line-height: 1.02; color: #e8141b; transform: rotate(-2deg); text-shadow: 0 0 36px rgba(255,0,0,0.5); }''',
'''    <div id="ec-bg"></div>
    <div id="ec-glow"></div>
    <div id="ec-a">TO BE CONTINUED.</div>
    <div id="ec-b">EPISODE 3<br/>COMING SOON.</div>''',
'''    tl.fromTo("#ec-a", { opacity: 0, scale: 1.12 }, { opacity: 1, scale: 1, duration: 0.3, ease: "power2.out" }, 0.0);
    tl.fromTo("#ec-glow", { opacity: 0 }, { opacity: 1, duration: 0.3 }, 0.1);
    tl.fromTo("#ec-b", { opacity: 0, scale: 1.35, rotation: -2 }, { opacity: 1, scale: 1, rotation: -2, duration: 0.12, ease: "power4.out" }, 0.08);
    [[0.22, 8], [0.26, -10], [0.30, 6], [0.34, 0]].forEach(([t, x]) => tl.set("#ec-b", { x: x }, t));'''))

# ------------------------------------------------------------ index.html
vids = []
for i, (s, st, d) in enumerate(SHOTS):
    vids.append(f'      <video id="v-{s}" class="clip shot" data-start="{st}" data-duration="{d}" data-track-index="0" src="assets/clips/{s}.mp4" muted playsinline></video>')
hosts = []
for sid, st, d in SCENES:
    lane = 0 if sid == 'endcard' else 1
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
