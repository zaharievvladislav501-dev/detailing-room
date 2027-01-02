# Builds Episode 2's sound: a placed voice stem, an original procedural score (ducked under
# the voice) and a sound-effects stem, all 70.0 s at 48 kHz. Deterministic (seeded).
import numpy as np, wave, os, subprocess, json
SR = 48000; DUR = 70.0; N = int(SR * DUR)
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
SFXLIB = '/root/.claude/skills/media-use/audio/assets/sfx'
rng = np.random.default_rng(2424)
t_all = np.arange(N) / SR

def read_wav(p):
    w = wave.open(p); n = w.getnframes(); sr = w.getframerate(); ch = w.getnchannels()
    a = np.frombuffer(w.readframes(n), dtype=np.int16).astype(np.float32) / 32768; w.close()
    if ch > 1: a = a.reshape(-1, ch).mean(1)
    if sr != SR: a = np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a)
    return a

def lib(name):
    out = f'/tmp/claude-0/s/284280991203/scratchpad/sfx_{name}.wav'
    if not os.path.exists(out):
        subprocess.run(['ffmpeg', '-nostdin', '-v', 'error', '-y', '-i', f'{SFXLIB}/{name}.mp3', '-ac', '1', '-ar', str(SR), out], check=True)
    return read_wav(out)

def write_wav(p, a):
    a = np.clip(a, -1, 1); st = np.stack([a, a], 1) if a.ndim == 1 else a
    w = wave.open(p, 'w'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR)
    w.writeframes((st * 32767).astype(np.int16).tobytes()); w.close()

def place(buf, sig, t, gain=1.0):
    i = int(t * SR); j = min(N, i + len(sig))
    if i < N: buf[i:j] += sig[:j - i] * gain

def env(n, a=0.01, r=0.3, hold=None):
    e = np.ones(n); na = min(n, max(1, int(a * SR))); nr = min(n - na if n > na else n, max(1, int(r * SR)))
    e[:na] = np.linspace(0, 1, na)
    e[-nr:] *= np.linspace(1, 0, nr) ** 2
    return e

def fft_lp(x, fc, fc2=None):  # zero-phase brick-ish filter in the frequency domain (fast)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    g = 1 / (1 + (f / fc) ** 4)
    if fc2: g *= 1 - 1 / (1 + (f / fc2) ** 4)
    return np.fft.irfft(X * g, len(x))

def fft_hp(x, fc):
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR)
    return np.fft.irfft(X * (1 - 1 / (1 + (f / fc) ** 4)), len(x))

def reverb(x, secs=2.5, mix=0.3, seed=1):
    r = np.random.default_rng(seed); n = int(secs * SR)
    ir = r.standard_normal(n) * np.exp(-np.arange(n) / (SR * secs / 6)); ir = fft_lp(ir, 5000); ir /= np.sqrt((ir ** 2).sum())
    L = len(x) + n; Y = np.fft.irfft(np.fft.rfft(x, L) * np.fft.rfft(ir, L), L)[:len(x)]
    return x * (1 - mix) + Y * mix * 0.6

def tone(freq, dur, kind='sine', detune=0.0):
    t = np.arange(int(dur * SR)) / SR
    if kind == 'sine': return np.sin(2 * np.pi * freq * t)
    if kind == 'saw':
        s = np.zeros_like(t)
        for d in (-detune, 0, detune): s += 2 * ((t * freq * (1 + d)) % 1) - 1
        return s / 3
    if kind == 'tri': return 2 * np.abs(2 * ((t * freq) % 1) - 1) - 1
    if kind == 'square': return np.sign(np.sin(2 * np.pi * freq * t))

def midi(m): return 440 * 2 ** ((m - 69) / 12)

# ============================================================ VOICE stem
lines = [l.split('\t') for l in open(f'{HERE}/lines.tsv').read().strip().split('\n')]
lines = [['00', 'dbl', '', '', "I'm you."]] + lines          # Episode 1's last line opens the episode
VO_AT = {'00': 0.15, '01': 3.0, '02': 8.5, '03': 10.6, '04': 13.1, '05': 26.1, '06': 49.6, '07': 52.8, '08': 56.2, '09': 60.9, '10': 63.3}
voice = np.zeros(N); vo_files = {}
for n_, who, v, sp, txt in lines:
    a = read_wav(f'{ROOT}/assets/vo/{n_}.wav'); vo_files[n_] = len(a) / SR
    place(voice, a, VO_AT[n_], 1.0)
json.dump({k: [VO_AT[k], VO_AT[k] + vo_files[k]] for k in VO_AT}, open(f'{HERE}/vo_times.json', 'w'), indent=1)

# ============================================================ SCORE
music = np.zeros(N)
def pad(notes, t0, t1, amp=0.05, kind='saw', fc=900, att=1.5, rel=2.0, detune=0.004):
    d = t1 - t0; s = np.zeros(int(d * SR))
    for m in notes: s += tone(midi(m), d, kind, detune)
    s = fft_lp(s, fc) * env(len(s), att, rel) * amp / max(1, len(notes)) * 3
    place(music, s, t0)
def pluck(m, t0, amp=0.08, dec=0.9):
    d = 1.6; t = np.arange(int(d * SR)) / SR
    s = (np.sin(2 * np.pi * midi(m) * t) + 0.3 * np.sin(4 * np.pi * midi(m) * t)) * np.exp(-t / dec * 3)
    place(music, s * amp, t0)
def sub_hit(t0, amp=0.5, f0=70, f1=32, d=1.6):
    t = np.arange(int(d * SR)) / SR; f = f1 + (f0 - f1) * np.exp(-t * 6)
    place(music, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 2.2) * amp, t0)
def braam(t0, d=2.4, amp=0.22):
    s = np.zeros(int(d * SR))
    for m in (26, 33, 38, 39): s += tone(midi(m), d, 'saw', 0.006)
    place(music, fft_lp(s, 600) * env(len(s), 0.04, 1.6) * amp / 2, t0)
def riser(t0, d, amp=0.12):
    t = np.arange(int(d * SR)) / SR; nz = rng.standard_normal(len(t))
    s = fft_hp(nz, 800) * (t / d) ** 2.2
    f = 200 + 1800 * (t / d) ** 2; s += np.sin(2 * np.pi * np.cumsum(f) / SR) * (t / d) ** 2 * 0.4
    place(music, s * amp, t0)
def pulse_seq(t0, t1, bpm, seq, amp, cut0, cut1):
    st = 60 / bpm / 4; k = 0
    while t0 + k * st < t1:
        tt = t0 + k * st; d = st * 0.9
        cut = cut0 + (cut1 - cut0) * (tt - t0) / (t1 - t0)
        place(music, fft_lp(tone(midi(seq[k % len(seq)]), d, 'saw', 0.003), cut) * env(int(d * SR), 0.003, 0.08) * amp, tt); k += 1

# 0–1.6: Episode 1's last breath — the high wrong cluster, then the wake-up hit
pad([86, 87, 88], 0.0, 1.55, 0.02, 'sine', 9000, 0.05, 0.1)
braam(0.0, 1.5, 0.18)
sub_hit(1.6, 0.75, 90, 30, 1.8); riser(0.9, 0.7, 0.12)
# 1.6–8.2: morning, but wrong — the Episode 1 music-box motif, slower and detuned
pad([50, 53, 57, 62], 1.8, 8.4, 0.035, 'tri', 1600, 1.0, 1.0)
motif = [74, 77, 81, 77, 74, 76, 77, 70]
for k in range(12):
    tt = 2.0 + k * 0.5
    if tt > 8.0: break
    pluck(motif[k % 8] - (0.3 if k % 3 == 2 else 0), tt, 0.04)
sub_hit(5.6, 0.3, 80, 35, 1.0)                     # 8:24
# 8.2–18.2: back to normal? — a light bouncy figure with something rotten underneath
pad([38, 45, 50, 53], 8.2, 18.4, 0.04, 'saw', 450, 0.6, 0.8)
bounce = [62, 69, 65, 69, 62, 69, 64, 69]
for k in range(19):
    tt = 8.3 + k * 0.5
    if tt > 14.7: break
    pluck(bounce[k % 8], tt, 0.028, 0.5)
sub_hit(14.8, 0.45, 70, 30, 1.6); pad([87, 88], 14.8, 18.2, 0.012, 'sine', 9000, 0.4, 0.8)   # the mark
# 18.2–28.2: following him — a ticking pulse that tightens
pulse_seq(18.2, 28.0, 96, [38, 38, 50, 38, 41, 38, 49, 38], 0.03, 250, 900)
pad([26, 33, 38], 20.6, 28.4, 0.05, 'saw', 320, 1.2, 0.6)
sub_hit(24.6, 0.4, 80, 32, 1.4)                    # the mark on the door
# 28.2–40.4: the warehouse and the elevator — low drone, then the drop
pad([26, 33, 39], 28.2, 40.6, 0.055, 'saw', 300, 0.8, 0.4)
pad([74, 75], 30.0, 34.8, 0.008, 'sine', 9000, 1.5, 0.6)
riser(35.4, 3.3, 0.12)
sub_hit(38.8, 0.55, 70, 26, 2.0)
# 40.4–52.4: the facility — slow electronic pulses, the reveal
pad([38, 41, 45, 50], 40.4, 52.6, 0.04, 'saw', 600, 1.4, 0.5)
pulse_seq(40.4, 47.0, 80, [50, 0, 50, 0, 53, 0, 50, 0], 0.025, 400, 1200)
braam(47.2, 2.4, 0.24); sub_hit(47.2, 0.55, 70, 25, 2.2)
pad([86, 87], 49.4, 52.4, 0.016, 'sine', 9000, 1.2, 0.3)
# 52.4–60: the recording — glitch hit, a pulsing low heartbeat, the screen dies
sub_hit(52.45, 0.5, 90, 30, 1.4)
for k in range(9): sub_hit(53.4 + k * 0.72, 0.13, 70, 45, 0.35)
pad([26, 32], 52.4, 58.4, 0.05, 'saw', 260, 0.4, 0.4)
sub_hit(58.3, 0.6, 65, 22, 2.2)
# 60–67.8: the lake — strings-like pad that slowly grows, a lonely high note, silence, impact
pad([38, 45, 50, 53, 57], 60.0, 67.15, 0.05, 'saw', 700, 3.0, 0.2)
pad([50, 57, 62], 62.5, 67.15, 0.04, 'tri', 2200, 2.5, 0.15)
for k, m in enumerate([74, 72, 69, 70]): pluck(m, 60.4 + k * 1.6, 0.03, 1.6)
riser(65.6, 1.5, 0.08)
sub_hit(67.8, 1.0, 65, 20, 2.2); braam(67.8, 2.2, 0.28)
music = reverb(music, 2.8, 0.32, 2)

ve = np.abs(voice); k = int(0.25 * SR); ve = np.convolve(ve, np.ones(k) / k, 'same')
duck = 1 - 0.82 * np.clip(ve / 0.02, 0, 1)
k2 = int(0.12 * SR); duck = np.convolve(duck, np.ones(k2) / k2, 'same')
music *= duck

# ============================================================ SFX
sfx = np.zeros(N)
def step(t0, amp=0.16, seed=0, fc=900):
    r = np.random.default_rng(seed); d = 0.12; n = int(d * SR); tt = np.arange(n) / SR
    s = fft_lp(r.standard_normal(n), fc) * np.exp(-tt * 45) + np.sin(2 * np.pi * 80 * tt) * np.exp(-tt * 60) * 0.6
    place(sfx, s * amp * r.uniform(0.75, 1.1), t0)
def steps(t0, t1, every, amp=0.16, seed=0, fc=900):
    k = 0; tt = t0
    while tt < t1: step(tt, amp, seed + k, fc); tt += every; k += 1
def chirp(t0, amp=0.02):
    d = 0.09; tt = np.arange(int(d * SR)) / SR; f = 3500 + 1800 * np.sin(np.pi * tt / d)
    place(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / d) * amp, t0)
def noise_bed(t0, t1, fc_lo, fc_hi, amp, seed, a=0.6, r=0.6):
    n = int((t1 - t0) * SR); s = fft_lp(np.random.default_rng(seed).standard_normal(n), fc_hi, fc_lo)
    place(sfx, s * env(n, a, r) * amp, t0)
def hum(t0, t1, amp=0.03, f0=50):
    d = t1 - t0; tt = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * f0 * h * tt) / h for h in (1, 2, 3, 5)) + 0.4 * fft_lp(rng.standard_normal(len(tt)), 2500, 300)
    place(sfx, s * env(len(tt), 0.4, 0.2) * amp, t0)
def beep(t0, f=1800, d=0.08, amp=0.05):
    x = np.arange(int(d * SR)) / SR; place(sfx, np.sin(2 * np.pi * f * x) * env(len(x), 0.002, 0.02) * amp, t0)
def creak(t0, d=0.9, amp=0.06, base=140):
    x = np.arange(int(d * SR)) / SR; f = base + 60 * np.sin(2 * np.pi * 3 * x) + 40 * x
    place(sfx, fft_lp(2 * ((np.cumsum(f) / SR) % 1) - 1, 1400) * env(len(x), 0.05, 0.3) * amp, t0)
def clank(t0, amp=0.12, f=320, dec=9, seed=0):
    r = np.random.default_rng(seed); d = 1.2; x = np.arange(int(d * SR)) / SR
    s = sum(np.sin(2 * np.pi * f * m * x + r.uniform(0, 6)) / (1 + i) for i, m in enumerate((1, 2.76, 5.4, 8.9)))
    s += fft_lp(r.standard_normal(len(x)), 3000) * np.exp(-x * 40) * 2
    place(sfx, reverb(s * np.exp(-x * dec), 1.5, 0.4, seed + 7) * amp, t0)
def slide(t0, d, amp=0.06, fc=1200, seed=0):
    n = int(d * SR); s = fft_lp(np.random.default_rng(seed).standard_normal(n), fc, 120)
    s *= 0.6 + 0.4 * np.sin(2 * np.pi * 17 * np.arange(n) / SR); place(sfx, s * env(n, 0.05, 0.15) * amp, t0)
def ding(t0, amp=0.06):
    x = np.arange(int(1.4 * SR)) / SR
    place(sfx, (np.sin(2 * np.pi * 1320 * x) + 0.4 * np.sin(2 * np.pi * 2640 * x)) * np.exp(-x * 3) * amp, t0)
def drip(t0, amp=0.03):
    x = np.arange(int(0.15 * SR)) / SR; f = 900 + 1400 * np.exp(-x * 40)
    place(sfx, np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-x * 30) * amp, t0)
def water(t0, t1, amp=0.03, seed=5):
    n = int((t1 - t0) * SR); s = fft_lp(np.random.default_rng(seed).standard_normal(n), 900, 120)
    x = np.arange(n) / SR; s *= 0.5 + 0.5 * np.sin(2 * np.pi * 0.35 * x) ** 2
    place(sfx, s * env(n, 1.0, 0.3) * amp, t0)

wh = lib('whoosh'); whc = lib('whoosh-cinematic'); whs = lib('whoosh-short')
g1 = lib('glitch-1'); g2 = lib('glitch-2'); g3 = lib('glitch-3'); ib1 = lib('impact-bass-1'); ib2 = lib('impact-bass-2')
# 0–1.6 recap and the wake-up
hum(0.0, 1.6, 0.02)
place(sfx, g2, 1.35, 0.2); place(sfx, ib1, 1.6, 0.3)
x = np.arange(int(0.5 * SR)) / SR; place(sfx, fft_lp(rng.standard_normal(len(x)), 2500, 300) * np.exp(-x * 7) * 0.12, 1.62)  # sheets
# bedroom: room tone, birds outside, the clock
noise_bed(1.6, 8.2, 150, 1800, 0.008, 11, 0.3, 0.2)
for k in range(10): chirp(2.2 + k * 0.6 + (k % 3) * 0.13, 0.007)
for k in range(2): beep(5.7 + k * 0.5, 2200, 0.06, 0.04)
place(sfx, g3, 6.55, 0.18); place(sfx, g1, 7.0, 0.1)
# street: town air, door, footsteps, the friend jogging up
place(sfx, whs, 8.15, 0.15)
noise_bed(8.2, 20.6, 200, 3000, 0.012, 12)
for k in range(16): chirp(8.4 + k * 0.7 + (k % 3) * 0.11, 0.01)
x = np.arange(int(0.3 * SR)) / SR; place(sfx, fft_lp(rng.standard_normal(len(x)), 1200) * np.exp(-x * 25) * 0.15, 8.2)  # front door shuts
steps(8.25, 9.3, 0.46, 0.12, 20); steps(8.2, 9.5, 0.33, 0.1, 30)
place(sfx, whs, 14.75, 0.14)
steps(18.25, 20.6, 0.5, 0.1, 40)
# the lot at dusk: wind, gravel, the door
noise_bed(20.6, 28.3, 60, 700, 0.03, 13)
steps(22.65, 24.4, 0.42, 0.11, 50, 1800)
creak(27.7, 0.8, 0.07, 110)
# inside the warehouse: big space, drips, distant machinery, metal ticks
noise_bed(28.2, 34.8, 40, 400, 0.03, 14)
hum(28.2, 34.8, 0.012, 38)
for k in range(5): drip(28.6 + k * 1.3, 0.035)
for k in range(4): clank(29.0 + k * 1.6, 0.03, 180 + k * 30, 6, k)
steps(28.3, 32.8, 0.5, 0.09, 60)
slide(33.2, 1.0, 0.07, 900, 3); clank(34.2, 0.07, 140, 5, 9)
# the elevator: doors, the hum going down, rattles, the ding, the doors to the facility
slide(35.8, 0.9, 0.05, 1500, 4); clank(36.7, 0.1, 200, 8, 11)
hum(36.8, 39.0, 0.035, 60)
for k in range(9): clank(37.0 + k * 0.22, 0.012, 600 + 37 * k, 25, 20 + k)
ding(38.75, 0.05)
slide(38.95, 0.75, 0.06, 2000, 5); place(sfx, wh, 38.9, 0.15)
# the facility: electronic hum, pod pulses, monitor beeps
hum(39.0, 60.0, 0.02, 60)
for k in range(14): beep(40.6 + k * 0.85, 420, 0.25, 0.012)
for k in range(6): beep(47.25 + k * 0.12, 1700 + 120 * k, 0.05, 0.025)
place(sfx, g1, 52.4, 0.2); place(sfx, g3, 52.55, 0.1)
noise_bed(52.4, 57.9, 1500, 7000, 0.006, 15, 0.1, 0.1)     # the recording's hiss
steps(55.6, 56.4, 0.4, 0.08, 70)
x = np.arange(int(0.7 * SR)) / SR; place(sfx, np.sin(2 * np.pi * np.cumsum(600 * np.exp(-x * 5) + 25) / SR) * np.exp(-x * 4) * 0.08, 58.3)  # power-down
# the lake: wind, water at the dock, crickets
place(sfx, whc, 59.8, 0.18)
noise_bed(60.0, 67.15, 60, 600, 0.025, 16)
water(60.0, 67.15, 0.03)
for k in range(28): chirp(60.2 + k * 0.25 + (k % 4) * 0.03, 0.004)
place(sfx, g2, 60.5, 0.06)                                  # he is suddenly there
place(sfx, ib2, 67.8, 0.45)
# silence after his last word, then the impact
cut = np.ones(N); a, b = int(67.1 * SR), int(67.25 * SR); cut[a:b] = np.linspace(1, 0.05, b - a); cut[b:int(67.78 * SR)] = 0.05
music *= cut; sfx *= cut
sfx[int(67.8 * SR):] *= np.r_[np.ones(int(0.6 * SR)), np.linspace(1, 0.6, N - int(67.8 * SR) - int(0.6 * SR))]

mix = voice + music + sfx
rms_speech = np.sqrt((voice[np.abs(voice) > 0.01] ** 2).mean())
g = 0.235 / rms_speech
voice, music, sfx = voice * g, music * g, sfx * g
lim = lambda x: np.tanh(x * 1.1) / 1.1
voice, music, sfx = lim(voice), lim(music), lim(sfx)
for name, a in (('voice', voice), ('music', music), ('sfx', sfx)):
    write_wav(f'{ROOT}/assets/{name}.wav', a)
write_wav(f'{ROOT}/assets/mix_check.wav', lim(voice + music + sfx))
print('ok', {k: float(np.sqrt((v ** 2).mean())) for k, v in (('voice', voice), ('music', music), ('sfx', sfx))})
