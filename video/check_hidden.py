"""Verify the reconstructed spots behind the centre icons never show on screen.

Renders frames across the clip twice, once normally and once with those spots
painted a marker colour, and counts the pixels that differ.
Usage: python3 video/check_hidden.py   (from the repository root)
"""
import subprocess, shutil
import numpy as np
from PIL import Image

A = "video/src/assets/bg_clean.jpg"
spots = np.load("video/out/hidden_spots.npy")
times = [round(t, 2) for t in np.arange(2.3, 21.0, 0.05)]  # boot (0-2.3 s) is fully blurred, see README
arg = ",".join(f"{t:.2f}" for t in times)
subprocess.run(["node", "video/render.js", "60", "video/out/check_ref/x.mp4", "--preview", arg], check=True)
shutil.copy(A, A + ".bak")
try:
    bg = np.asarray(Image.open(A)).copy()
    bg[spots] = (255, 0, 255)
    Image.fromarray(bg).save(A, quality=98)
    subprocess.run(["node", "video/render.js", "60", "video/out/check/x.mp4", "--preview", arg], check=True)
finally:
    shutil.move(A + ".bak", A)
res = []
for t in times:
    f = f"preview_{t:.2f}.jpg"
    a = np.asarray(Image.open("video/out/check/" + f)).astype(int)
    b = np.asarray(Image.open("video/out/check_ref/" + f)).astype(int)
    res.append((int((np.abs(a - b).max(2) > 40).sum()), t))
res.sort(reverse=True)
print("frames where the spots show (pixels, time s):", [r for r in res if r[0] > 0][:10] or "none")
