# Pinterest on Vision Pro: concept video

| File | Size | Use |
|------|------|-----|
| `out/pinterest-visionpro-pov.mp4` | about 19 MB, 1080p60 | Master, highest quality |
| `out/pinterest-visionpro-web-1080p.mp4` | about 8 MB, 1080p60 | **Portfolio page (recommended)** |
| `out/pinterest-visionpro-web-720p.mp4` | about 4 MB, 720p30 | Fallback for slow connections or mobile |
| `out/poster-frame.jpg` | 0.3 MB | Still shown before the video loads |

All 25.6 s long.

## What happens in the clip (first-person, what the wearer sees)
| Time | Moment | Motion used |
|------|--------|-------------|
| 0.0–2.0 s | Headset turns on, the terrace fades in from black and blur | Passthrough "wakes up": dark, blurred → clear |
| 0.9–2.4 s | Home View icons bloom outward from the centre | Staggered scale + blur-to-sharp, spring curve |
| 3.0–4.3 s | Look at Pinterest, pinch | Hover highlight (sheen + slight lift), press dip |
| 4.3–5.4 s | Other icons fall away, Pinterest window springs open from the icon | Spring with small overshoot, glass fades in |
| 6.2–7.4 s | Look at search, pinch, Recent Searches panel unrolls | Hover highlight, top-down reveal |
| 8.0–9.0 s | "Spiderman" is typed, suggestions replace recents | Letter-by-letter reveal + caret |
| 9.6–11.6 s | Pick "Spiderman across the spider verse", results load | Window blurs to glass, columns drop in one by one |
| 12.6–14.2 s | Look at the Miles Morales pin, pinch → pin detail | Shared-element flight from grid to detail |
| 15.8–17.8 s | Pinch "Immersive view" | Room dims to 25%, artwork grows, window recedes |
| 17.8–20.3 s | Immersive view holds, slow push-in | Room stays dimmed |
| 20.3–21.1 s | The view dims to black, as if the headset is taken off | Power-down tone |
| 21.3–25.6 s | Outro: the Vision Pro headset blooms in from blur, slow push-in, fade to black | Uses the headset from image 09, with the contact details cropped out |

The small white dot is a **viewer aid** showing where the person looks. Real visionOS shows no cursor, only hover highlights.

## How it is built
- `build_assets.py` cuts the design screens in `../images/` into layers: a clean terrace plate, icons, window states, pin crops and the poster.
- `src/index.html` is the scene. `renderAt(t)` sets every element for time `t`, so each render is identical.
- `render.js` captures every frame with Playwright and encodes it with ffmpeg.
- `make_audio.py` synthesises the sound, in mono (identical in both ears, no panning or effects): soft glassy taps, quiet key ticks, a gentle two-note chime when a window opens, warm pads for boot, the immersive view and the outro, and a very faint breeze. There is nothing to license.
- `check_hidden.py` proves the reconstructed terrace behind the centre icons never shows after boot: it renders every frame twice and compares.
- The grid pin in the results (column 3) is replaced with the immersive artwork, so the pin you tap is the one that opens.

Rebuild, from the repository root:
```bash
python3 video/build_assets.py
node video/render.js 60 video/out/pinterest-visionpro-pov.mp4
```
Needs Python 3 with numpy, Pillow and opencv-python-headless, Node 22 with Playwright, and ffmpeg.

## Still to do: the person intro (about 3 s, goes before 0:00)
It needs real footage or an AI video tool. The POV clip starts on black, so the intro should **end by pushing into the dark front glass of the headset**. That makes the cut seamless.

Generate it in **Google Flow (Veo)** and **Kling**, try 3–4 takes each, and upload the best to `video/intro/`.

**Google Flow (Veo)**, text to video (clips come out at about 8 s; I trim them):
```
Photoreal handheld-free cinematic shot, 16:9, soft late-morning sunlight.
Setting: a rooftop terrace of a home in South India. A mustard-yellow wall with small square openings, a frangipani tree in a concrete planter, white horizontal slatted railing, white walls, pale grey stone floor.
A young Indian man sits on a low traditional daybed woven from green fabric strips, a yellow bolster cushion beside him.
He picks up a sleek mixed-reality headset (curved glossy black glass front, brushed aluminium frame, white knitted headband) and calmly puts it on.
Camera: starts as a medium-wide shot and slowly pushes in toward his face, ending in a close-up of the dark glass front of the headset.
Calm mood, natural colours, shallow depth of field. No text, no logos.
```

**Kling**, text to video, 5 s or 10 s, 16:9 (same prompt), plus this **negative prompt**:
```
text, logo, watermark, extra fingers, deformed hands, warped face, cartoon, distorted headset, flicker, fast camera
```

Tips:
- If the hands or the headset come out warped (AI's weakest spot), keep the take where he *already* holds the headset near his face.
- The final push into pure black does not need to come out perfectly. I add the push-in and fade to black when editing.

Joining the clips: put the intro first and let its last frames (the black glass) overlap the first 0.4 s of the POV clip, which is also black.

## Known limits
- Screens 1–5 arrived at 2000 px and 6–9 at 2800 px, so the video is 1080p, not 4K.
- The terrace behind some home icons had to be reconstructed. The animation is timed so that patch is never visible.
- Pinterest and Apple names, logos and the pin artwork belong to their owners. This is an unofficial concept.
