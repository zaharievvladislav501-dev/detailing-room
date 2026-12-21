"""Word timings for each voice line, from the known text and the audio envelope.

Pauses (>= 110 ms under the threshold) split the line into phrases; phrases are
matched to the text's punctuation groups; words share a phrase's time by length.
Writes video/assets/words.json: {line_id: [{text, start, end}], ...}
"""
import json, os, re, wave, struct

HERE = os.path.dirname(os.path.abspath(__file__))
VO = os.path.join(HERE, "..", "video", "assets", "vo")
HOP = 0.01


def envelope(path):
    w = wave.open(path); n = w.getnframes(); sr = w.getframerate(); sw = w.getsampwidth()
    data = struct.unpack("<" + "h" * n, w.readframes(n)); w.close()
    hop = int(sr * HOP)
    env = []
    for i in range(0, n, hop):
        seg = data[i:i + hop]
        env.append((sum(x * x for x in seg) / max(1, len(seg))) ** 0.5 / 32768)
    return env


def segments(env, thr_ratio=0.06, min_gap=0.11):
    peak = max(env)
    thr = peak * thr_ratio
    on = [e > thr for e in env]
    segs = []; start = None; gap = 0
    for i, v in enumerate(on):
        if v:
            if start is None:
                start = i
            gap = 0; last = i
        elif start is not None:
            gap += 1
            if gap * HOP >= min_gap:
                segs.append([start * HOP, (last + 1) * HOP]); start = None
    if start is not None:
        segs.append([start * HOP, (last + 1) * HOP])
    return segs


def weight(word):
    w = re.sub(r"[^A-Za-z0-9]", "", word)
    return max(2, len(w)) + 1.5


def main():
    lines = {}
    for row in open(os.path.join(HERE, "lines.tsv")):
        lid, voice, speed, text = row.rstrip("\n").split("\t")
        lines[lid] = text
    out = {}
    for lid, text in lines.items():
        env = envelope(os.path.join(VO, lid + ".wav"))
        segs = segments(env)
        # phrase groups from punctuation
        groups = [g.strip() for g in re.split(r"(?<=[.!?,])\s+|\.\.\.\s*", text) if g.strip()]
        groups = [g.split() for g in groups]
        # merge or split audio segments to match the number of groups
        while len(segs) > len(groups):
            # merge the smallest gap
            gaps = [segs[i + 1][0] - segs[i][1] for i in range(len(segs) - 1)]
            k = gaps.index(min(gaps))
            segs[k] = [segs[k][0], segs[k + 1][1]]; del segs[k + 1]
        while len(segs) < len(groups):
            # split the longest segment in proportion
            k = max(range(len(segs)), key=lambda i: segs[i][1] - segs[i][0])
            a, b = segs[k]; m = (a + b) / 2
            segs[k:k + 1] = [[a, m - 0.02], [m + 0.02, b]]
        words = []
        for g, (a, b) in zip(groups, segs):
            tot = sum(weight(w) for w in g)
            t = a
            for w in g:
                d = (b - a) * weight(w) / tot
                words.append({"text": w, "start": round(t, 3), "end": round(t + d, 3)})
                t += d
        out[lid] = words
    path = os.path.join(HERE, "..", "video", "assets", "words.json")
    json.dump(out, open(path, "w"), indent=1)
    for k, v in out.items():
        print(k, " ".join(f"{w['text']}@{w['start']:.2f}" for w in v))


if __name__ == "__main__":
    main()
