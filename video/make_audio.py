"""Sound for the concept video: soft UI cues over a very quiet breeze.

Usage: python3 video/make_audio.py audio_events.json out.wav

Everything is synthesised here (filtered noise and tones), so there is nothing
to license: a faint breeze in the leaves, plus soft UI taps, keys, whooshes,
a boot chime, an immersive swell and a low swell for the headset outro.
The breeze ducks during the immersive view and goes quiet when the screen dims.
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

# Only a soft breeze: darker leaf rustle with slow gusts (no birds, no traffic).
leaves = bp(rng.standard_normal(N), 500, 2600)
gust = smooth_noise(N, 0.15) ** 2.2          # long quiet stretches, gentle gusts
flutter = 0.75 + 0.25 * smooth_noise(N, 6.0)
amb_L += leaves * gust * flutter * 0.03
amb_R = amb_L  # identical in both ears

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


def bell(f, dur, gain, decay):
    """Soft glassy bell: a pure partial plus quiet inharmonic overtones."""
    n = int(dur * SR)
    e = env(n, 0.004, decay)
    x = (np.sin(2 * np.pi * f * np.arange(n) / SR)
         + 0.18 * np.sin(2 * np.pi * f * 2.76 * np.arange(n) / SR) * env(n, 0.002, decay * 0.4)
         + 0.06 * np.sin(2 * np.pi * f * 5.4 * np.arange(n) / SR) * env(n, 0.001, decay * 0.2))
    return x * e * gain


def pad(freqs, dur, gain, attack, release):
    n = int(dur * SR)
    t = np.arange(n) / SR
    x = sum(np.sin(2 * np.pi * f * t) + 0.5 * np.sin(2 * np.pi * f * 1.003 * t) for f in freqs)
    e = np.minimum(1, t / attack) * np.clip((dur - t) / release, 0, 1)
    return lp(x * e, 3000) * gain / len(freqs)


# Fewer, softer, glassier cues (Apple's guidance: subtle, just enough feedback).
SOUNDS = {
    "boot": lambda: reverb(pad([261.63, 392.0, 493.88, 587.33], 2.6, 0.06, 0.9, 1.4), 2.0, 0.35),
    "tap": lambda: reverb(bell(1760, 0.25, 0.045, 0.05), 0.6, 0.18),
    "key": lambda: bell(rng.uniform(1150, 1300), 0.08, 0.018, 0.012),
    "whoosh": lambda: reverb(mix(bell(880, 0.6, 0.02, 0.18), np.pad(bell(1318.5, 0.6, 0.016, 0.2), (int(0.06 * SR), 0))), 0.9, 0.3),
    "immersive": lambda: reverb(pad([130.81, 196.0, 293.66], 3.2, 0.05, 1.0, 1.6), 2.2, 0.4),
    "powerdown": lambda: reverb(mix(bell(659.25, 0.7, 0.02, 0.25), np.pad(bell(523.25, 0.9, 0.02, 0.3), (int(0.12 * SR), 0))), 1.0, 0.3),
    "outro": lambda: reverb(pad([130.81, 196.0, 261.63, 329.63], 4.2, 0.05, 1.4, 2.0), 2.5, 0.4),
}
for name, tt in ev["events"]:
    if name in SOUNDS:  # "bloom" and "panel" are intentionally silent now
        place(ui_L, SOUNDS[name](), tt)
ui_R = ui_L  # mono: identical in both ears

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
GAIN = 2.2  # fixed master gain so levels stay predictable
L, R = np.clip(L * GAIN, -0.95, 0.95), np.clip(R * GAIN, -0.95, 0.95)
pcm = (np.stack([L, R], 1)[: int(SR * DUR)] * 32767).astype("<i2")
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", sys.argv[2])
