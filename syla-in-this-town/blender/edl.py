"""Build the HyperFrames edit from the rendered shots.

python3 edl.py [--encode]
  --encode  turn renders/<shot>/f_####.png into video/assets/shots/<shot>.mp4 first

Writes video/index.html and video/compositions/captions.html from the shot
list below, each shot's meta (frame count, lip-sync start frames) and
video/assets/words.json.
"""
import json, os, subprocess, sys, html

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
VID = os.path.join(ROOT, "video")
META = os.path.join(ROOT, "renders", "meta")
FPS = 24

# (shot, in-trim seconds, duration seconds or None for the whole shot)
EDIT = [
    ("s01", 0, 3.2), ("s02", 0, "n2a"), ("s03", 0, "n2b"), ("s04", 0, 1.75), ("s05", 0, 2.3),
    ("s06", 0.1, 1.35), ("s08", 0, 1.1), ("s09", 0, 1.2), ("s10", 0, 1.1), ("s11", 0.4, 1.6),
    ("s12", 0.25, 1.6), ("s13", 0, 1.5), ("s15", 0, 1.9),
    ("s17", 0, 2.3), ("s18", 0, 1.9), ("s20", 0, 2.0), ("s22", 0, 2.2),
    ("s23", 0, 2.9), ("s24", 0, 2.1),
    ("s30", 0.6, 2.1), ("s31", 0.25, 2.3), ("s32", 0, 1.0),
    ("s33", 0, 1.3), ("s36", 0, 2.2), ("s37", 0, 1.5), ("s39", 0, 1.8), ("s40", 0, 1.7),
    ("s41", 0, 1.4), ("s43", 0, 1.2), ("s44", 0.5, 1.4),
    ("s46", 0, 3.0), ("s47", 0, 1.2),
]
TARGET = 60.0
HERO_LINES = {"p1", "p2", "p3", "p4", "p5", "p6", "p7"}
GAP_BEFORE_END = 0.12

SFX = {  # file in media-use's bundled set -> where (shot, seconds into shot), gain
    "whoosh-cinematic": [("s06", 0.05, 0.9)],
    "impact-bass-2": [("s11", 0.0, 0.8)],
    "impact-bass-1": [("END", 0.0, 1.0)],
    "riser": [("END", "pre", 0.45)],
    "pop": [("s43", 0.3, 0.7)],
    "whoosh": [("s17", 0.0, 0.5), ("s33", 0.0, 0.5)],
    "whoosh-short": [("s41", 0.0, 0.55)],
    "error": [("s32", 0.3, 0.45)],
}


def meta(shot):
    return json.load(open(os.path.join(META, shot + ".json")))


def encode(shot):
    src = os.path.join(ROOT, "renders", shot, "f_%04d.png")
    out = os.path.join(VID, "assets", "shots", shot + ".mp4")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", str(FPS), "-i", src,
                    "-vf", "scale=1080:1920:flags=lanczos", "-c:v", "libx264", "-preset", "slow", "-crf", "17",
                    "-pix_fmt", "yuv420p", "-g", "12", "-movflags", "+faststart", out], check=True)


def r3(x):
    return round(x + 1e-9, 3)


def build():
    words = json.load(open(os.path.join(VID, "assets", "words.json")))
    n2 = words["n2"]
    # cuts inside "Some were rich. / Some were popular. / Some thought..."
    some2 = [w for w in n2 if w["text"] == "Some"][1]["start"]
    some3 = [w for w in n2 if w["text"] == "Some"][2]["start"]

    t = 0.0
    clips, voice = [], []
    starts = {}
    for shot, tin, dur in EDIT:
        m = meta(shot)
        full = m["N"] / FPS
        if dur == "n2a":
            dur = some2 - 0.06
        elif dur == "n2b":
            dur = some3 - some2
        elif dur is None:
            dur = full - tin
        starts[shot] = t
        clips.append(dict(shot=shot, start=r3(t), dur=r3(dur), tin=r3(tin)))
        for line, f0, who in m["talks"]:
            if line.startswith("n"):
                continue  # narration is placed below, not from lip flaps
            voice.append(dict(line=line, start=r3(t + (f0 - 1) / FPS - tin)))
        t += dur
    end_start = r3(t + GAP_BEFORE_END)
    total = TARGET
    global END_CARD
    END_CARD = r3(total - end_start)

    def vdur(line):
        import wave
        w = wave.open(os.path.join(VID, "assets", "vo", line + ".wav"))
        d = w.getnframes() / w.getframerate(); w.close(); return d

    voice.append(dict(line="n1", start=0.35))
    voice.append(dict(line="n2", start=r3(starts["s02"] + 0.05)))
    voice.append(dict(line="n3", start=r3(starts["s05"] + 0.25)))
    n4 = starts["s41"] + 0.1
    n6 = n4 + vdur("n4") + 0.2
    voice += [dict(line="n4", start=r3(n4)), dict(line="n6", start=r3(n6))]
    voice.sort(key=lambda v: v["start"])
    for v in voice:
        v["dur"] = r3(vdur(v["line"]))

    # ---------------------------------------------------------------- captions
    caps = []
    for v in voice:
        ws = words[v["line"]]
        for i, w in enumerate(ws):
            s = v["start"] + w["start"]
            nxt = v["start"] + ws[i + 1]["start"] if i + 1 < len(ws) else v["start"] + w["end"] + 0.2
            e = min(nxt, s + 1.2) if i + 1 < len(ws) else v["start"] + w["end"] + 0.25
            txt = w["text"].replace("twenty-four", "24").strip()
            txt = txt.rstrip(",")
            caps.append(dict(text=txt, start=r3(s), dur=r3(max(0.12, e - s)),
                             hero=v["line"] in HERO_LINES, narr=v["line"].startswith("n")))
    # never overlap: clip each caption at the next one's start
    caps.sort(key=lambda c: c["start"])
    for a, b in zip(caps, caps[1:]):
        if a["start"] + a["dur"] > b["start"]:
            a["dur"] = r3(max(0.08, b["start"] - a["start"]))

    # ---------------------------------------------------------------- sfx
    sfx = []
    for name, uses in SFX.items():
        for shot, off, gain in uses:
            if off == "pre":
                st = end_start - 3.0
            else:
                st = end_start + off if shot == "END" else starts[shot] + off
            sfx.append(dict(name=name, start=r3(st), gain=gain))
    sfx.sort(key=lambda x: x["start"])

    write_index(clips, voice, sfx, end_start, total)
    write_captions(caps, total)
    json.dump(dict(clips=clips, voice=voice, sfx=sfx, end=end_start, total=total, caps=len(caps)),
              open(os.path.join(VID, "edit.json"), "w"), indent=1)
    print("total", total, "shots", len(clips), "voice", len(voice), "captions", len(caps))


def write_index(clips, voice, sfx, end_start, total):
    v = []
    for i, c in enumerate(clips):
        v.append(f'''      <video id="v-{c['shot']}" class="clip shot" src="assets/shots/{c['shot']}.mp4" muted playsinline
        data-start="{c['start']}" data-duration="{c['dur']}" data-media-start="{c['tin']}" data-track-index="0"></video>''')
    a = []
    for i, x in enumerate(voice):
        a.append(f'''      <audio id="vo-{x['line']}" class="clip" src="assets/vo/{x['line']}.wav" data-start="{x['start']}" data-duration="{x['dur']}" data-track-index="4" data-volume="1"></audio>''')
    # sfx lanes: share a lane unless two overlap
    lanes = []
    s = []
    for i, x in enumerate(sfx):
        d = sfx_dur(x["name"])
        ms = 0.0
        if x["name"] == "riser":
            ms = 0.5; d = 3.9
        lane = 0
        while lane < len(lanes) and lanes[lane] > x["start"]:
            lane += 1
        if lane == len(lanes):
            lanes.append(0)
        lanes[lane] = x["start"] + d
        s.append(f'''      <audio id="sfx-{i}-{x['name']}" class="clip" src="assets/sfx/{x['name']}.mp3" data-start="{x['start']}" data-duration="{r3(d)}" data-media-start="{ms}" data-track-index="{5 + lane}" data-volume="{x['gain']}"></audio>''')
    nl = "\n"
    page = f'''<!doctype html>
<html lang="en" data-resolution="portrait">
  <head>
    <meta charset="UTF-8" />
    <meta name="viewport" content="width=1080, height=1920" />
    <script src="https://cdn.jsdelivr.net/npm/gsap@3.15.0/dist/gsap.min.js"></script>
    <style>
      :root {{
        --ground: #0b0b0c;
        --ink: #ffffff;
        --syla-red: #d4141c;
      }}
      * {{ margin: 0; padding: 0; box-sizing: border-box; }}
      html, body {{ margin: 0; width: 1080px; height: 1920px; overflow: hidden; background: var(--ground); }}
      #root {{ position: relative; width: 100%; height: 100%; overflow: hidden; }}
      #bg {{ position: absolute; inset: 0; background: var(--ground); }}
      .shot {{ position: absolute; left: 0; top: 0; width: 1080px; height: 1920px; object-fit: cover; z-index: 1; }}
      #title, #captions, #end {{ position: absolute; inset: 0; }}
      #title {{ z-index: 5; }}
      #captions {{ z-index: 6; }}
      #end {{ z-index: 7; }}
    </style>
  </head>
  <body>
    <div id="root" data-composition-id="main" data-start="0" data-duration="{total}" data-width="1080" data-height="1920">
      <div id="bg"></div>
{nl.join(v)}
      <div id="title" data-composition-id="title" data-composition-src="compositions/title.html"
        data-start="0" data-duration="3.0" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
      <div id="captions" data-composition-id="captions" data-composition-src="compositions/captions.html"
        data-start="0" data-duration="{total}" data-track-index="2" data-track-kind="captions" data-width="1080" data-height="1920"></div>
      <div id="end" data-composition-id="end" data-composition-src="compositions/end.html"
        data-start="{end_start}" data-duration="{END_CARD}" data-track-index="1" data-track-kind="graphics" data-width="1080" data-height="1920"></div>
{nl.join(a)}
{nl.join(s)}
    </div>
    <script>
      window.__timelines = window.__timelines || {{}};
      window.__timelines["main"] = gsap.timeline({{ paused: true }});
    </script>
  </body>
</html>
'''
    open(os.path.join(VID, "index.html"), "w").write(page)


def sfx_dur(name):
    p = os.path.join(VID, "assets", "sfx", name + ".mp3")
    out = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                         capture_output=True, text=True).stdout.strip()
    return float(out)


def write_captions(caps, total):
    items, js = [], []
    for i, c in enumerate(caps):
        cls = "cap hero" if c["hero"] else ("cap narr" if c["narr"] else "cap")
        size = 132 if len(c["text"]) <= 7 else (112 if len(c["text"]) <= 10 else 96)
        items.append(f'''    <div id="cap-{i}" class="clip capline" data-start="{c['start']}" data-duration="{c['dur']}" data-track-index="0">'''
                     f'''<span class="{cls}" style="font-size:{size}px">{html.escape(c['text'])}</span></div>''')
        js.append(f'[{c["start"]},{c["dur"]}]')
    nl = "\n"
    page = f'''<template>
  <style>
    #root {{ position: absolute; inset: 0; pointer-events: none; }}
    .capline {{ position: absolute; left: 0; width: 1080px; top: 1060px; height: 200px; text-align: center; overflow: visible; }}
    .cap {{
      display: inline-block;
      font-family: "Nunito", sans-serif;
      font-weight: 900;
      line-height: 1;
      color: #ffffff;
      -webkit-text-stroke: 16px #111111;
      paint-order: stroke fill;
      text-shadow: 0 8px 0 rgba(0, 0, 0, 0.35);
      letter-spacing: 0.01em;
    }}
    .cap.hero {{ color: #ff2b2b; }}
    .cap.narr {{ color: #fff6d8; }}
  </style>
  <div id="root" data-composition-id="captions" data-width="1080" data-height="1920" data-layout-allow-overlap>
{nl.join(items)}
  </div>
  <script>
    const tl = gsap.timeline({{ paused: true }});
    const T = [{",".join(js)}];
    T.forEach(([s, d], i) => {{
      const el = document.querySelector("#cap-" + i + " .cap");
      tl.fromTo(el, {{ scale: 0.72, y: 14 }}, {{ scale: 1, y: 0, duration: 0.09, ease: "back.out(2.4)" }}, s);
    }});
    window.__timelines["captions"] = tl;
  </script>
</template>
'''
    os.makedirs(os.path.join(VID, "compositions"), exist_ok=True)
    open(os.path.join(VID, "compositions", "captions.html"), "w").write(page)


if __name__ == "__main__":
    if "--encode" in sys.argv:
        for shot, _, _ in EDIT:
            encode(shot)
            print("encoded", shot)
    build()
