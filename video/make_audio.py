"""Sound for the concept video: an Indian rooftop-terrace ambience plus soft UI cues.

Usage: python3 video/make_audio.py audio_events.json out.wav

Everything is synthesised here (filtered noise, tones, simple bird calls), so
there is nothing to license:
  * leaves rustling in a light breeze
  * distant city traffic with the occasional horn
  * an Asian koel ("ku-OO", the classic Indian summer call), sparrow chirps
    and a bulbul-like whistle
  * soft UI taps, keys, whooshes, a boot chime, an immersive swell
The ambience ducks during the immersive view, goes quiet when the screen dims,
and a low swell carries the headset outro.
"""
import json
import sys
import wave

import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

SR = 48000
ev = json.load(open(sys.argv[1]))
DUR = ev["duration"]
SC = ev.get("scenes", {})
N = int(SR * (DUR + 1.5))
rng = np.random.default_rng(11)
t_all = np.arange(N) / SR


# ---------------------------------------------------------------- building blocks
def bp(x, lo, hi, order=2):
    return sosfilt(butter(order, [lo, hi], btype="band", fs=SR, output="sos"), x)


def lp(x, f, order=2):
    return sosfilt(butter(order, f, btype="low", fs=SR, output="sos"), x)


def hp(x, f, order=2):
    return sosfilt(butter(order, f, btype="high", fs=SR, output="sos"), x)


def smooth_noise(n, rate_hz):
    """Slowly varying random curve in 0..1 (for gusts and swells)."""
    k = max(2, int(n / SR * rate_hz) + 2)
    pts = rng.random(k)
    x = np.interp(np.linspace(0, k - 1, n), np.arange(k), pts)
    return lp(x, rate_hz * 1.5, 1) if n > 10 else x


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def adsr(n, a, r):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    e[:na] = np.linspace(0, 1, na) if na else 1
    if nr:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def sweep(f0, f1, dur, shape=1.0):
    n = int(dur * SR)
    p = np.linspace(0, 1, n) ** shape
    f = f0 + (f1 - f0) * p
    return np.sin(2 * np.pi * np.cumsum(f) / SR)


def reverb(x, secs=1.2, wet=0.25):
    n = int(secs * SR)
    ir = rng.standard_normal(n) * np.exp(-np.arange(n) / SR / (secs / 5))
    ir = lp(ir, 5000)
    ir /= np.sqrt((ir ** 2).sum())
    return x * (1 - wet) + fftconvolve(x, ir)[: len(x)] * wet * 3


def place(buf, sig, t, gain=1.0):
    i = int(t * SR)
    if i >= len(buf):
        return
    j = min(len(buf), i + len(sig))
    buf[i:j] += sig[: j - i] * gain


def stereo_place(L, R, sig, t, gain, pan):
    place(L, sig, t, gain * (1 - pan) / 1.0)
    place(R, sig, t, gain * (1 + pan) / 1.0)


# ---------------------------------------------------------------- ambience
amb_L = np.zeros(N)
amb_R = np.zeros(N)

# Leaves in a breeze: band-passed noise, slow gusts, fast flutter.
for side, buf in ((0, amb_L), (1, amb_R)):
    n = rng.standard_normal(N)
    leaves = bp(n, 900, 6500)
    gust = 0.35 + 0.65 * smooth_noise(N, 0.18) ** 1.5
    flutter = 0.6 + 0.4 * smooth_noise(N, 9.0)
    buf += leaves * gust * flutter * 0.030
    buf += lp(rng.standard_normal(N), 220) * (0.4 + 0.6 * gust) * 0.05  # soft wind body

# Distant traffic: low rumble, slow swells as vehicles pass.
rumble = lp(rng.standard_normal(N), 160, 3) * (0.5 + 0.5 * smooth_noise(N, 0.12))
rumble = rumble / np.abs(rumble).max() * 0.05
amb_L += rumble
amb_R += lp(rumble, 140) * 0.9


def horn(dur, f):
    n = int(dur * SR)
    tt = np.arange(n) / SR
    # Bright two-tone reed horn, heard far away (low-passed, reverberant).
    sig = np.sign(np.sin(2 * np.pi * f * tt)) * 0.5 + np.sign(np.sin(2 * np.pi * f * 1.26 * tt)) * 0.5
    sig = lp(bp(sig, 300, 2500), 1400) * adsr(n, 0.02, 0.06)
    return reverb(sig, 1.6, 0.5)


for tt, d, f, g, pan in ((3.6, 0.35, 410, 0.010, -0.5), (9.1, 0.22, 455, 0.008, 0.6),
                         (9.4, 0.28, 455, 0.008, 0.6), (14.6, 0.5, 380, 0.007, -0.2)):
    stereo_place(amb_L, amb_R, horn(d, f), tt, g, pan)


# Asian koel: "ku-OO", repeated, each call a little higher and more urgent.
def koel_call(step):
    base = 620 * (1.06 ** step)
    a = sweep(base * 0.92, base, 0.16, 0.6) * adsr(int(0.16 * SR), 0.02, 0.06)
    gap = np.zeros(int(0.07 * SR))
    b = sweep(base * 1.05, base * 1.45, 0.42, 0.7)
    b = b + 0.25 * sweep(base * 2.1, base * 2.9, 0.42, 0.7)  # harmonic
    b *= adsr(len(b), 0.04, 0.12)
    return np.concatenate([a, gap, b])


def koel_series(n_calls):
    parts = []
    for k in range(n_calls):
        parts += [koel_call(k), np.zeros(int(0.32 * SR))]
    return reverb(np.concatenate(parts), 2.2, 0.45)


stereo_place(amb_L, amb_R, koel_series(4), 1.8, 0.030, -0.55)
stereo_place(amb_L, amb_R, koel_series(5), 11.5, 0.022, 0.6)


# House sparrows: clusters of quick bright chirps.
def chirp():
    d = rng.uniform(0.035, 0.07)
    f0 = rng.uniform(3600, 4800)
    s = sweep(f0, f0 * rng.uniform(0.75, 1.25), d, 0.5) * env(int(d * SR), 0.003, d / 3)
    return s


def sparrows(count):
    out = np.zeros(int(SR * (count * 0.16 + 0.5)))
    tt = 0.0
    for _ in range(count):
        place(out, chirp(), tt, rng.uniform(0.5, 1.0))
        tt += rng.uniform(0.07, 0.18)
    return reverb(out, 0.8, 0.3)


for tt, c, g, pan in ((5.2, 7, 0.010, 0.4), (7.9, 5, 0.008, -0.3), (12.9, 8, 0.009, 0.2), (18.2, 5, 0.006, -0.4)):
    stereo_place(amb_L, amb_R, sparrows(c), tt, g, pan)


# Bulbul-like whistle phrase.
def bulbul():
    notes = [(1650, 1900, 0.12), (2100, 2050, 0.10), (1800, 2300, 0.16)]
    parts = []
    for f0, f1, d in notes:
        parts += [sweep(f0, f1, d) * adsr(int(d * SR), 0.01, 0.04), np.zeros(int(0.04 * SR))]
    return reverb(np.concatenate(parts), 1.0, 0.35)


stereo_place(amb_L, amb_R, bulbul(), 6.6, 0.012, 0.5)
stereo_place(amb_L, amb_R, bulbul(), 15.4, 0.009, -0.5)

# Ambience level over time: rises with the passthrough, ducks in the immersive
# view, vanishes as the screen dims, stays silent under the outro.
level = np.ones(N)
imm = SC.get("immersive", DUR)
dim0, dim1 = SC.get("dimOut", [DUR - 1, DUR])
level *= np.clip((t_all - 0.3) / 1.6, 0, 1)                       # fade in with passthrough
level *= 1 - 0.55 * np.clip((t_all - imm) / 1.0, 0, 1)             # immersive duck
level *= 1 - np.clip((t_all - dim0) / (dim1 - dim0), 0, 1)         # screen dims
amb_L *= level
amb_R *= level

# ---------------------------------------------------------------- UI cues
ui_L = np.zeros(N)
ui_R = np.zeros(N)


def tone(f, n, a, d, f_end=None):
    fr = np.linspace(f, f_end or f, n)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, a, d)


def mix(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[: len(x)] += x
    return out


def swell(dur, lo, hi, peak):
    n = int(dur * SR)
    x = bp(rng.standard_normal(n), lo, hi)
    shape = np.sin(np.pi * np.linspace(0, 1, n) ** 0.7) ** 2
    return x / (np.abs(x).max() + 1e-9) * shape * peak


SOUNDS = {
    "boot": lambda: reverb(mix(tone(523.25, SR * 2, 0.5, 0.9), 0.7 * tone(783.99, SR * 2, 0.7, 0.9),
                               0.4 * tone(1046.5, SR * 2, 0.9, 0.7)) * 0.10, 1.5, 0.3),
    "bloom": lambda: mix(swell(1.2, 600, 4000, 0.04), tone(1318.5, SR, 0.3, 0.35) * 0.025),
    "tap": lambda: mix(tone(1250, int(SR * 0.09), 0.002, 0.018, 900) * 0.20,
                       hp(rng.standard_normal(int(SR * 0.015)), 2500) * env(int(SR * 0.015), 0.001, 0.003) * 0.05),
    "key": lambda: tone(1900, int(SR * 0.04), 0.001, 0.008, 1500) * 0.07,
    "whoosh": lambda: swell(0.55, 250, 2500, 0.07),
    "panel": lambda: swell(0.35, 500, 4000, 0.04),
    "immersive": lambda: mix(swell(1.4, 120, 1200, 0.10),
                             reverb((tone(196, SR * 3, 0.8, 1.6) + 0.6 * tone(293.66, SR * 3, 1.0, 1.6)) * 0.06, 2.0, 0.4)),
    "powerdown": lambda: tone(523.25, int(SR * 1.2), 0.05, 0.4, 260) * 0.05,
    "outro": lambda: mix(swell(2.0, 80, 900, 0.10),
                         reverb(mix(tone(130.81, SR * 4, 1.2, 2.2), 0.7 * tone(196.0, SR * 4, 1.4, 2.2),
                                    0.5 * tone(261.63, SR * 4, 1.6, 2.0), 0.25 * tone(392.0, SR * 4, 1.8, 1.8)) * 0.09,
                                2.5, 0.45)),
}
for name, tt in ev["events"]:
    pan = rng.uniform(-0.12, 0.12)
    stereo_place(ui_L, ui_R, SOUNDS[name](), tt, 1.0, pan)

# ---------------------------------------------------------------- master
L = amb_L * 1.0 + ui_L
R = amb_R * 1.0 + ui_R
fade = np.ones(N)
fo = int((DUR - 0.6) * SR)
fade[fo:] = np.clip(np.linspace(1, 0, N - fo) * (N - fo) / (0.6 * SR), 0, 1)
fi = int(0.25 * SR)
fade[:fi] *= np.linspace(0, 1, fi)
L *= fade
R *= fade
peak = max(np.abs(L).max(), np.abs(R).max())
L, R = L / peak * 0.72, R / peak * 0.72
pcm = (np.stack([L, R], 1)[: int(SR * DUR)] * 32767).astype("<i2")
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", sys.argv[2])
