// Draws scenes in a headless browser. stills() for looking, clip() for the film: raw frames go straight to ffmpeg.
import path from 'node:path';
import fs from 'node:fs';
import { spawn } from 'node:child_process';
import puppeteer from 'puppeteer-core';
const CHROME = process.env.CHROME_PATH || ['/Applications/Google Chrome.app/Contents/MacOS/Google Chrome', '/usr/bin/google-chrome', '/usr/bin/chromium'].find((f) => fs.existsSync(f));
const FONTS = path.join(import.meta.dirname, '../../assets/fonts'), faces = [...fs.readdirSync(path.join(FONTS, 'film')).filter((f) => f.endsWith('.ttf')).map((f) => [f.slice(0, -4), `film/${f}`, '100 900']),
  ['Anton', 'Anton-Regular.ttf', '100 900'], ['Inter', 'Inter-Regular.ttf', '400'], ['Inter', 'Inter-Bold.ttf', '700'], ['JetBrains Mono', 'JetBrainsMono-Regular.ttf', '400'], ['JetBrains Mono', 'JetBrainsMono-Bold.ttf', '700']];
export const fontNames = new Set(faces.map(([n]) => n));
export async function stage(scale = 1) {
  const browser = await puppeteer.launch({ executablePath: CHROME, headless: true, args: ['--no-sandbox', '--allow-file-access-from-files', '--hide-scrollbars', '--mute-audio', '--force-color-profile=srgb'] });
  const page = await browser.newPage(); page.setDefaultTimeout(60_000);
  await page.setViewport({ width: 1080, height: 1920, deviceScaleFactor: scale });
  await page.goto('file://' + path.join(import.meta.dirname, 'page.html'));
  await page.evaluate((all) => Promise.all(all.map(async ([name, url, weight]) => document.fonts.add(await new FontFace(name, `url("${url}")`, { weight }).load()))), faces.map(([n, f, w]) => [n, 'file://' + encodeURI(path.join(FONTS, f)), w]));
  const shot = (type = 'jpeg') => page.screenshot({ type, ...(type === 'jpeg' ? { quality: 96 } : {}), optimizeForSpeed: true });
  return { page, shot, load: (film, sc, d) => page.evaluate((f, s, x) => window.load(f, s, x), film, quoted(sc), d),
    draw: (t) => page.evaluate((x) => { window.draw(x); return [...window.missing]; }, t), close: () => browser.close() };
}
// a font name with a digit in it needs quotes of its own
const quoted = (sc) => JSON.parse(JSON.stringify(sc).replaceAll('\\"Press Start 2P', '\\"\'Press Start 2P\''));
/** Loads a scene and draws it at a few moments. Returns the problems a machine can see. */
export async function stills(film, sc, d, at, name) {
  const s = await stage(0.5), bad = [];
  try {
    const got = await s.load(film, sc, d); if (got.bad) bad.push('the SVG does not parse');
    const other = [...new Set([...`${film.hero}${film.prop}${sc.layers}${sc.defs}`.matchAll(/font-family="([^"]+)"/g)].map((m) => m[1].split(',')[0].replace(/['"]/g, '').trim()))].filter((n) => !fontNames.has(n)); if (other.length) bad.push(`there is no font called ${other.join(' or ')}`);
    for (const [i, t] of at.entries()) { const m = await s.draw(t); if (m.length) bad.push(`motion looks for ${m.join(', ')}, which is not in the picture`); fs.writeFileSync(`${name}-${i}.jpg`, await s.shot()); }
  } catch (e) { bad.push(String(e.message).split('\n')[0]); } finally { await s.close(); }
  return [...new Set(bad)];
}
export async function clip(film, sc, d, frames, fps, out) {
  const s = await stage(1); await s.load(film, sc, d);
  const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-f', 'image2pipe', '-c:v', 'mjpeg', '-framerate', fps, '-i', '-', '-c:v', 'libx264', '-crf', '10', '-preset', 'veryfast', '-pix_fmt', 'yuv444p', out], { stdio: ['pipe', 'inherit', 'inherit'] });
  const end = new Promise((ok, no) => ff.on('close', (c) => (c ? no(new Error(`ffmpeg ${c}`)) : ok())));
  for (let i = 0; i < frames; i++) { await s.draw(i / fps); if (!ff.stdin.write(await s.shot())) await new Promise((r) => ff.stdin.once('drain', r)); }
  ff.stdin.end(); await end; await s.close();
}
