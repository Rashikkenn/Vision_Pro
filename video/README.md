# Pinterest on Vision Pro: concept video

`out/pinterest-visionpro-pov.mp4`: 25.6 s, 1920×1080, 60 fps, with an Indian terrace ambience and soft UI sounds.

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
- `make_audio.py` synthesises all the sound, so there is nothing to license:
  - the ambience: leaves in a breeze, distant traffic with the odd horn, an Asian koel, sparrows and a bulbul-like whistle;
  - the UI cues.

  The ambience ducks in the immersive view and goes silent before the outro.
- The grid pin in the results (column 3) is replaced with the immersive artwork, so the pin you tap is the one that opens.

Rebuild, from the repository root:
```bash
python3 video/build_assets.py
node video/render.js 60 video/out/pinterest-visionpro-pov.mp4
```
Needs Python 3 with numpy, Pillow and opencv-python-headless, Node 22 with Playwright, and ffmpeg.

## Still to do: the person intro (about 3 s, goes before 0:00)
It needs real footage or an AI video tool. The POV clip starts on black, so the intro should **end by pushing into the dark front glass of the headset**. That makes the cut seamless.

Prompt for an AI video tool (Veo, Sora, Runway, Kling):
> Cinematic 4-second shot, late morning sunlight. A young Indian man sits on a woven green charpai on a bright rooftop terrace in an Indian home: mustard-yellow jaali wall, frangipani tree in a concrete planter, white horizontal slatted railing, white walls, grey stone floor, yellow bolster cushion. He lifts an Apple Vision Pro–style headset and puts it on. The camera slowly dollies in toward his face and ends in a close-up of the dark glossy front glass of the headset, filling the frame with black. Natural light, shallow depth of field, photoreal, 16:9.

Joining the clips: put the intro first and let its last frames (the black glass) overlap the first 0.4 s of the POV clip, which is also black.

## Known limits
- Screens 1–5 arrived at 2000 px and 6–9 at 2800 px, so the video is 1080p, not 4K.
- The terrace behind some home icons had to be reconstructed. The animation is timed so that patch is never visible.
- Pinterest and Apple names, logos and the pin artwork belong to their owners. This is an unofficial concept.
