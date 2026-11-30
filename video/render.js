// Renders video/src/index.html frame by frame, then encodes with ffmpeg.
// Usage: node video/render.js [fps] [outfile] [--preview t1,t2,...]
const { chromium } = require('playwright');
const { execFileSync } = require('child_process');
const fs = require('fs'), path = require('path');

(async () => {
  const args = process.argv.slice(2);
  const fps = Number(args[0] || 60);
  const out = path.resolve(args[1] || 'video/out/pinterest-visionpro-pov.mp4');
  const pi = args.indexOf('--preview');
  const browser = await chromium.launch();
  const page = await browser.newPage({ viewport: { width: 1920, height: 1080 } });
  await page.goto('file://' + path.resolve(__dirname, 'src/index.html'));
  await page.waitForFunction(() => window.READY === true);
  await page.evaluate(() => Promise.all([...document.images].map(i => i.decode())));
  if (pi >= 0) {
    const dir = path.dirname(out); fs.mkdirSync(dir, { recursive: true });
    for (const t of args[pi + 1].split(',').map(Number)) {
      await page.evaluate(t => renderAt(t), t);
      await page.screenshot({ path: path.join(dir, `preview_${t.toFixed(2)}.jpg`), type: 'jpeg', quality: 85 });
    }
    await browser.close(); return;
  }
  const dur = await page.evaluate(() => window.DURATION);
  const events = await page.evaluate(() => window.AUDIO_EVENTS);
  const scenes = await page.evaluate(() => window.SCENES);
  const frames = fs.mkdtempSync(path.join(require('os').tmpdir(), 'frames-'));
  const n = Math.round(dur * fps);
  for (let i = 0; i < n; i++) {
    await page.evaluate(t => renderAt(t), i / fps);
    await page.screenshot({ path: path.join(frames, `f${String(i).padStart(5, '0')}.jpg`), type: 'jpeg', quality: 95 });
    if (i % 120 === 0) console.log(`frame ${i}/${n}`);
  }
  await browser.close();
  fs.mkdirSync(path.dirname(out), { recursive: true });
  const evFile = path.join(path.dirname(out), 'audio_events.json');
  fs.writeFileSync(evFile, JSON.stringify({ duration: dur, events, scenes }));
  const wav = path.join(path.dirname(out), 'ui_sounds.wav');
  execFileSync('python3', [path.resolve(__dirname, 'make_audio.py'), evFile, wav], { stdio: 'inherit' });
  execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-framerate', String(fps), '-i', path.join(frames, 'f%05d.jpg'),
    '-i', wav, '-c:v', 'libx264', '-preset', 'slow', '-crf', '18', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
    '-c:a', 'aac', '-b:a', '160k', '-shortest', out], { stdio: 'inherit' });
  fs.rmSync(frames, { recursive: true, force: true });
  console.log('wrote', out);
})();
