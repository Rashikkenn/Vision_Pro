"""Synthesise soft UI sounds at the cue times exported by the renderer.

Usage: python3 video/make_audio.py audio_events.json out.wav
All sounds are generated here (sine tones + filtered noise), so there is
nothing to license.
"""
import json, sys, wave
import numpy as np

SR = 48000
ev = json.load(open(sys.argv[1]))
dur = ev["duration"]
L = np.zeros(int(SR * (dur + 1)))
R = np.zeros_like(L)
rng = np.random.default_rng(7)


def env(n, a, d):
    t = np.arange(n) / SR
    return np.minimum(1, t / max(a, 1e-4)) * np.exp(-t / d)


def tone(f, n, a, d, f_end=None):
    t = np.arange(n) / SR
    fr = np.linspace(f, f_end or f, n)
    return np.sin(2 * np.pi * np.cumsum(fr) / SR) * env(n, a, d)


def lowpass(x, cutoff):
    a = np.exp(-2 * np.pi * cutoff / SR); y = np.zeros_like(x); acc = 0.0
    for i, v in enumerate(x):
        acc = (1 - a) * v + a * acc; y[i] = acc
    return y


def noise_swell(n, cutoff, peak):
    x = lowpass(rng.standard_normal(n), cutoff)
    t = np.linspace(0, 1, n)
    shape = np.sin(np.pi * t ** 0.7) ** 2
    return x / (np.abs(x).max() + 1e-9) * shape * peak


def add(sig, t, gain=1.0, pan=0.0):
    i = int(t * SR); j = min(len(L), i + len(sig))
    L[i:j] += sig[: j - i] * gain * (1 - pan) ; R[i:j] += sig[: j - i] * gain * (1 + pan)


def mix(*xs):
    out = np.zeros(max(len(x) for x in xs))
    for x in xs:
        out[: len(x)] += x
    return out


SOUNDS = {
    "boot": lambda: mix(tone(523.25, SR * 2, 0.6, 0.9), 0.7 * tone(783.99, SR * 2, 0.8, 0.9), 0.4 * tone(1046.5, SR * 2, 1.0, 0.7)) * 0.10,
    "bloom": lambda: mix(noise_swell(int(SR * 1.2), 1800, 0.05), tone(1318.5, SR, 0.3, 0.35) * 0.03),
    "tap": lambda: mix(tone(1250, int(SR * 0.09), 0.002, 0.018, 900) * 0.22, lowpass(rng.standard_normal(int(SR * 0.02)), 4000) * env(int(SR * 0.02), 0.001, 0.004) * 0.15),
    "key": lambda: tone(1900, int(SR * 0.04), 0.001, 0.008, 1500) * 0.08,
    "whoosh": lambda: noise_swell(int(SR * 0.55), 1200, 0.09),
    "panel": lambda: noise_swell(int(SR * 0.35), 2200, 0.05),
    "immersive": lambda: mix(noise_swell(int(SR * 1.4), 700, 0.12), (tone(196, SR * 3, 0.8, 1.6) + 0.6 * tone(293.66, SR * 3, 1.0, 1.6)) * 0.07),
}
for name, t in ev["events"]:
    add(SOUNDS[name](), t, pan=rng.uniform(-0.15, 0.15))

# Gentle room tone so silence never sounds "dead", then a fade out with the picture.
room = lowpass(rng.standard_normal(len(L)), 400); room = room / np.abs(room).max() * 0.006
L += room; R += room
n = len(L); fade = np.ones(n); fo = int((dur - 0.6) * SR); fade[fo:] = np.linspace(1, 0, n - fo).clip(0)
fi = int(0.3 * SR); fade[:fi] *= np.linspace(0, 1, fi)
L *= fade; R *= fade
peak = max(np.abs(L).max(), np.abs(R).max()); L, R = L / peak * 0.7, R / peak * 0.7
pcm = (np.stack([L, R], 1)[: int(SR * dur)] * 32767).astype("<i2")
with wave.open(sys.argv[2], "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", sys.argv[2])
