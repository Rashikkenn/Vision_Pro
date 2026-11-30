"""Cut the design screens into animatable layers for the video.

All coordinates are in the 2000x1118 space of the design screens.
Run: python3 video/build_assets.py   (from the repository root)
"""
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = Path(__file__).resolve().parent.parent
IMG = ROOT / "images"
OUT = ROOT / "video" / "src" / "assets"
OUT.mkdir(parents=True, exist_ok=True)
W, H = 2000, 1118


def load(name):
    im = Image.open(IMG / f"{name}.jpg").convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return np.asarray(im).astype(np.float32)


def save(arr, name, alpha=None):
    arr = np.clip(arr, 0, 255).astype(np.uint8)
    if alpha is not None:
        a = np.clip(alpha * 255, 0, 255).astype(np.uint8)
        Image.fromarray(np.dstack([arr, a]), "RGBA").save(OUT / name, optimize=True)
    else:
        Image.fromarray(arr).save(OUT / name, quality=95)


def rrect_mask(rects, size=(W, H), feather=1.2):
    m = Image.new("L", size, 0)
    d = ImageDraw.Draw(m)
    for (x0, y0, x1, y1, r) in rects:
        d.rounded_rectangle((x0, y0, x1, y1), radius=r, fill=255)
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather))
    return np.asarray(m).astype(np.float32) / 255.0


s2 = load("02-home-screen")
s3 = load("03-home-feed")
s4 = load("04-recent-searches")
s5 = load("05-search-suggestions")
s6 = load("06-search-results")
s7 = load("07-pin-detail")
s8 = load("08-immersive-view")

# The grid pin the user taps (screen 6, column 3) shows a different Miles
# Morales artwork than the detail and immersive views. Replace it with the
# immersive artwork so the tap leads to the same image.
_px0, _py0, _px1, _py1 = 893, 200, 1108, 561
_art = s8[95:957, 722:1277]                      # immersive artwork (555x862)
_tw, _th = _px1 - _px0, _py1 - _py0
_cw = int(round(_art.shape[0] * _tw / _th))      # crop to the pin's aspect
_c0 = (_art.shape[1] - _cw) // 2
_art = np.asarray(Image.fromarray(np.clip(_art[:, _c0:_c0 + _cw], 0, 255).astype(np.uint8))
                  .resize((_tw, _th), Image.LANCZOS)).astype(np.float32)
_mask = Image.new("L", (_tw, _th), 0)
ImageDraw.Draw(_mask).rounded_rectangle((0, 0, _tw - 1, _th - 1), radius=16, fill=255)
_mask = (np.asarray(_mask.filter(ImageFilter.GaussianBlur(0.6))).astype(np.float32) / 255)[..., None]
s6[_py0:_py1, _px0:_px1] = _art * _mask + s6[_py0:_py1, _px0:_px1] * (1 - _mask)

# ---------------------------------------------------------------- icons
ICONS = {  # name: (cx, cy, label)
    "tv": (625, 330, "Headline"), "music": (875, 330, "Music"),
    "mindfulness": (1125, 330, "Mindfulness"), "settings": (1375, 330, "Settings"),
    "freeform": (500, 540, "Freeform"), "safari": (750, 540, "Safari"),
    "pinterest": (1000, 542, "Pinterest"), "notes": (1250, 540, "Notes"),
    "appstore": (1500, 540, "App Store"), "mail": (625, 750, "Mail"),
    "messages": (875, 750, "Messages"), "keynote": (1125, 750, "Keynote"),
    "files": (1375, 750, "Files"),
}
R = 64
for name, (cx, cy, _) in ICONS.items():
    box = (cx - R - 4, cy - R - 4, cx + R + 4, cy + R + 4)
    crop = s2[box[1]:box[3], box[0]:box[2]]
    size = crop.shape[1], crop.shape[0]
    a = rrect_mask([(5, 5, 3 + 2 * R, 3 + 2 * R, R - 1)], size=size, feather=0.6)
    save(crop, f"icon_{name}.png", a)

# ---------------------------------------------------------------- clean terrace
# Screen 8 is the empty terrace darkened to 25%. Brighten it back, use the
# sharper screen 2 wherever there are no icons, and inpaint behind the poster.
POSTER = (722, 95, 1277, 957)
# Tight masks only: the icon discs themselves (r=64) and the label text with
# its soft shadow. Everything else stays the original, sharp screen 2, so no
# halos show around the icons.
disc = Image.new("L", (W, H), 0)
d = ImageDraw.Draw(disc)
for cx, cy, _ in ICONS.values():
    d.ellipse((cx - 61, cy - 61, cx + 61, cy + 61), fill=255)
disc = np.asarray(disc.filter(ImageFilter.GaussianBlur(0.8))).astype(np.float32) / 255
# Wider disc (r=67) that also takes the icon's anti-aliased rim and soft shadow,
# so no ghost ring of the old icon is left in the photo.
wide = Image.new("L", (W, H), 0)
dw = ImageDraw.Draw(wide)
for cx, cy, _ in ICONS.values():
    dw.ellipse((cx - 67, cy - 67, cx + 67, cy + 67), fill=255)
wide = np.asarray(wide.filter(ImageFilter.GaussianBlur(1.2))).astype(np.float32) / 255

gray = cv2.cvtColor(np.clip(s2, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
med = cv2.medianBlur(gray.astype(np.uint8), 21).astype(np.float32)
text = np.zeros((H, W), np.uint8)
for cx, cy, _ in ICONS.values():
    y0, y1, x0, x1 = cy + 68, cy + 102, cx - 95, cx + 95
    g, m = gray[y0:y1, x0:x1], med[y0:y1, x0:x1]
    text[y0:y1, x0:x1] = (((g - m) > 28) | ((m - g) > 14)) * 255
    if m.mean() > 185:  # light text on a bright wall: low contrast, take the whole label box
        text[y0 + 4:y1 - 4, x0 + 20:x1 - 20] = 255
text = cv2.dilate(text, np.ones((3, 3), np.uint8), iterations=2)

bright8 = np.clip(s8 * 4.0, 0, 255)
px0, py0, px1, py1 = POSTER
in_poster = np.zeros((H, W), bool); in_poster[py0:py1, px0:px1] = True
# Screen 8 has a dark shadow around the poster, so treat a margin as unusable too.
near_poster = np.zeros((H, W), bool); near_poster[py0 - 60:py1 + 60, px0 - 60:px1 + 60] = True
# Discs outside the poster: the brightened empty terrace from screen 8.
# Undo the poster's soft shadow in screen 8: measure the darkening around each
# spot (screen 2 vs brightened screen 8 where both are clean) and smooth it.
valid = ((wide < 0.01) & (text == 0) & ~in_poster).astype(np.float32)
ratio = np.clip(s2 / (bright8 + 1.0), 0.5, 6.0) * valid[..., None]
num = cv2.GaussianBlur(ratio, (0, 0), 18)
den = cv2.GaussianBlur(valid, (0, 0), 18)[..., None]
gainmap = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 1.0)
bright8 = np.clip(bright8 * gainmap, 0, 255)
use8 = (wide * (~in_poster))[..., None]
clean = s2 * (1 - use8) + bright8 * use8
# Label text everywhere, and discs under the poster: inpaint.
hole = (text > 0) | ((wide > 0.02) & in_poster)
hole = hole.astype(np.uint8) * 255
clean_u8 = np.clip(clean, 0, 255).astype(np.uint8)
inp = cv2.inpaint(cv2.cvtColor(clean_u8, cv2.COLOR_RGB2BGR), hole, 6, cv2.INPAINT_TELEA)
clean = cv2.cvtColor(inp, cv2.COLOR_BGR2RGB).astype(np.float32)
# Discs under the poster have no clean photo; they keep the inpainted fill.
# The animation is timed so these spots are always covered (icons, window or
# the dimmed immersive view); see video/check_hidden.py.
np.save(OUT.parent.parent / "out" / "hidden_spots.npy", ((disc > 0.02) & in_poster))
save(clean, "bg_clean.jpg")

# ---------------------------------------------------------------- app window layers
WINDOW = [
    (394, 176, 1606, 944, 40),   # main window
    (614, 93, 1384, 167, 37),    # search ornament
    (276, 402, 372, 714, 48),    # tab bar
    (917, 955, 1053, 973, 9),    # window grabber
]
wmask = rrect_mask(WINDOW)
for n, s in (("3", s3), ("4", s4), ("5", s5), ("6", s6), ("7", s7)):
    save(s, f"win{n}.png", wmask)

# Screen 7 with the pin image removed (for the shared-element flight).
IMG7 = (823, 200, 1179, 831)
s7h = s7.copy()
x0, y0, x1, y1 = IMG7
left = s7[y0 - 2:y1 + 2, x0 - 6:x0 - 2].mean(1)
right = s7[y0 - 2:y1 + 2, x1 + 2:x1 + 6].mean(1)
t = np.linspace(0, 1, (x1 + 2) - (x0 - 2))[None, :, None]
s7h[y0 - 2:y1 + 2, x0 - 2:x1 + 2] = left[:, None] * (1 - t) + right[:, None] * t
s7h = np.asarray(Image.fromarray(np.clip(s7h, 0, 255).astype(np.uint8))).astype(np.float32)
save(s7h, "win7_noimg.png", wmask)

# Pin crops
PIN6 = (893, 200, 1108, 561)
for name, s, (x0, y0, x1, y1), r in (("pin6", s6, PIN6, 16), ("img7", s7, IMG7, 22)):
    crop = s[y0:y1, x0:x1]
    a = rrect_mask([(0, 0, x1 - x0 - 1, y1 - y0 - 1, r)], size=(x1 - x0, y1 - y0), feather=0.6)
    save(crop, f"{name}.png", a)

# Immersive poster at full brightness area of screen 8
x0, y0, x1, y1 = POSTER
save(s8[y0:y1, x0:x1], "poster.jpg")

# Exit-view pill
EXIT = (912, 991, 1089, 1053)
x0, y0, x1, y1 = EXIT
a = rrect_mask([(1, 1, x1 - x0 - 2, y1 - y0 - 2, 30)], size=(x1 - x0, y1 - y0), feather=0.8)
pill = s8[y0:y1, x0:x1]
save(pill, "exit_pill.png", a)

# Search-field pieces for the typing animation (screen 5)
FIELD = (742, 110, 1000, 150)
x0, y0, x1, y1 = FIELD
blank = s5[y0:y1, x0:x1].copy()
src = s5[y0:y1, 905:905 + 1]  # empty strip right of the typed text
blank[:, :] = src
save(blank, "field_blank.png")
TYPED = (746, 112, 841, 148)
x0, y0, x1, y1 = TYPED
save(s5[y0:y1, x0:x1], "typed.png")
print("assets written to", OUT)

# Blurred "glass" version of the results window, used while content loads.
blur6 = cv2.GaussianBlur(s6 * wmask[..., None], (0, 0), 28)
norm = cv2.GaussianBlur(wmask, (0, 0), 28)[..., None]
blur6 = blur6 / np.maximum(norm, 1e-3)
blur6 = blur6 * 1.03
crisp = np.zeros((H, W), np.float32); crisp[:172, :] = 1; crisp[:, :380] = 1
crisp = cv2.GaussianBlur(crisp, (0, 0), 2)[..., None]
blur6 = blur6 * (1 - crisp) + s6 * crisp
save(blur6, "win6_blur.png", wmask)
print("blurred results layer written")

# Outro: the headset from the closing card (image 09), cropped to 16:9 so the
# contact details along the bottom edge are left out.
card = Image.open(IMG / "09-contact-card.jpg").convert("RGB")
cw, ch = card.size                                   # 2800 x 1561
box_w = int(cw * 0.80); box_h = int(box_w * 9 / 16)
x0 = (cw - box_w) // 2; y0 = int(ch * 0.02)
card.crop((x0, y0, x0 + box_w, y0 + box_h)).resize((1920, 1080), Image.LANCZOS).save(OUT / "outro_card.jpg", quality=94)
print("outro card written")
