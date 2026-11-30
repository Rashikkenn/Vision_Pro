# Pinterest on Vision Pro: concept video

| File | Size | Use |
|------|------|-----|
| `out/pinterest-visionpro-full.mp4` | about 24 MB, 1080p60, 30.6 s | Master: intro + first-person video + outro |
| `out/pinterest-visionpro-web-1080p.mp4` | about 11 MB | **Portfolio page (recommended)** |
| `out/pinterest-visionpro-web-720p.mp4` | about 5 MB | Fallback for slow connections or mobile |
| `out/poster-frame.jpg` | 0.3 MB | Still shown before the video loads |
| `out/pinterest-visionpro-pov.mp4` | about 19 MB, 25.6 s | First-person part only, without the intro |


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

## Intro (done)
- **Source:** `intro/intro_source.mp4`, an 8 s AI clip (Google Flow / Veo) of a man on the terrace putting on the headset. It carries the tool's small sparkle watermark in the corner.
- **What's used:** only the first 5.0 s, up to when the headset is on. The later push-in on the lens is cut. The last 0.4 s fades to black, and the first-person video then opens on that black, so the join is seamless.
- **Audio:** the clip's own audio is replaced by the same faint breeze, in mono.
- **How it's joined:** `assemble.sh` builds `out/pinterest-visionpro-full.mp4` (30.6 s) and the web versions.

Full rebuild, from the repository root:
```bash
python3 video/build_assets.py
node video/render.js 60 video/out/pinterest-visionpro-pov.mp4
bash video/assemble.sh
```

## Known limits
- Screens 1–5 arrived at 2000 px and 6–9 at 2800 px, so the video is 1080p, not 4K.
- The terrace behind some home icons had to be reconstructed. The animation is timed so that patch is never visible.
- Pinterest and Apple names, logos and the pin artwork belong to their owners. This is an unofficial concept.
