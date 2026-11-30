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
for side, buf in ((0, amb_L), (1, amb_R)):
    leaves = bp(rng.standard_normal(N), 500, 2600)
    gust = smooth_noise(N, 0.15) ** 2.2          # long quiet stretches, gentle gusts
    flutter = 0.75 + 0.25 * smooth_noise(N, 6.0)
    buf += leaves * gust * flutter * 0.03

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


def glide(f0, f1, dur, gain):
    """Soft tonal 'swish': a sine glide with a smooth bell envelope."""
    n = int(dur * SR)
    shape = np.sin(np.pi * np.linspace(0, 1, n)) ** 2
    return sweep(f0, f1, dur, 0.8) * shape * gain


# Clean, tonal UI sounds only (no noise), kept quiet.
SOUNDS = {
    "boot": lambda: reverb(mix(tone(523.25, SR * 2, 0.5, 0.9), 0.7 * tone(783.99, SR * 2, 0.7, 0.9),
                               0.4 * tone(1046.5, SR * 2, 0.9, 0.7)) * 0.08, 1.5, 0.3),
    "bloom": lambda: reverb(tone(1318.5, SR, 0.3, 0.35) * 0.025, 1.0, 0.3),
    "tap": lambda: tone(1250, int(SR * 0.09), 0.002, 0.018, 900) * 0.16,
    "key": lambda: tone(1900, int(SR * 0.04), 0.001, 0.008, 1500) * 0.05,
    "whoosh": lambda: reverb(glide(520, 780, 0.35, 0.035), 0.8, 0.3),
    "panel": lambda: reverb(glide(700, 880, 0.25, 0.025), 0.6, 0.3),
    "immersive": lambda: reverb((tone(196, SR * 3, 0.8, 1.4) + 0.6 * tone(293.66, SR * 3, 1.0, 1.4)) * 0.035, 2.0, 0.4),
    "powerdown": lambda: tone(523.25, int(SR * 1.2), 0.05, 0.4, 260) * 0.035,
    "outro": lambda: reverb(mix(tone(130.81, SR * 4, 1.2, 2.0), 0.7 * tone(196.0, SR * 4, 1.4, 2.0),
                                0.5 * tone(261.63, SR * 4, 1.6, 1.8), 0.25 * tone(392.0, SR * 4, 1.8, 1.6)) * 0.028,
                            2.5, 0.45),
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
GAIN = 2.2  # fixed master gain so levels stay predictable
L, R = np.clip(L * GAIN, -0.95, 0.95), np.clip(R * GAIN, -0.95, 0.95)
pcm = (np.stack([L, R], 1)[: int(SR * DUR)] * 32767).astype("<i2")
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2)
    w.setsampwidth(2)
    w.setframerate(SR)
    w.writeframes(pcm.tobytes())
print("wrote", sys.argv[2])
