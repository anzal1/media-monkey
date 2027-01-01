// film.mjs dir out.mp4: sound events, every scene drawn frame by frame, joined, captioned and mixed.
// For a puppet film the frames are photographed elsewhere: FRAMES=dir/of/00000.png. ONLY=sounds stops after choosing the sounds.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ask } from '../llm.mjs';
import { clip } from './shoot.mjs';
const [dir, out] = process.argv.slice(2), FPS = 24, j = (f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const story = j('story.json'), PUPPET = fs.existsSync(path.join(dir, 'hero.py')), film = PUPPET ? null : j('hero.json'), tl = j('story.timeline.json'), n = story.scenes.length, sc = story.scenes.map((_, i) => (PUPPET ? { motion: fs.readFileSync(path.join(dir, `scene-${i + 1}.py`), 'utf8') } : j(`scene-${i + 1}.json`)));
const cut = [0, ...tl.lines.slice(1).map((l) => Math.round((l.start - 0.12) * FPS)), Math.ceil(tl.duration * FPS)];
if (!fs.existsSync(path.join(dir, 'sounds.json'))) {
  const num = { type: 'number' }, o = (p) => ({ type: 'object', properties: p, required: Object.keys(p), additionalProperties: false });
  fs.writeFileSync(path.join(dir, 'sounds.json'), await ask({ label: 'sounds', batch: true,
    prompt: 'Place the sound effects for this short film. Only things we see happen, at the moment they land, two to four a scene, sparse and dry. ' +
      '`beds` is one background per scene. Times are seconds from the start of the film; `pan` is -1 left to 1 right.\n\n' +
      sc.map((s, i) => `Scene ${i + 1} runs ${(cut[i] / FPS).toFixed(2)} to ${(cut[i + 1] / FPS).toFixed(2)} s; in its code t = 0 is the start of the scene. We see: ${story.scenes[i].see}\n${s.motion}`).join('\n\n'),
    schema: o({ beds: { type: 'array', items: { type: 'string', enum: ['none', 'rain', 'wind', 'crowd', 'hum'] } }, events: { type: 'array', items: o({ t: num, pan: num, kind: { type: 'string', enum: ['stamp', 'press', 'paper', 'flutter', 'click', 'type', 'whoosh', 'thud', 'radio', 'fireworks', 'crack', 'bell'] } }) } }) }));
}
if (process.env.ONLY === 'sounds') process.exit(0);
const t0 = Date.now(), work = sc.map((_, i) => i), many = Number(process.env.MANY || 4);
if (PUPPET) {
  const F = process.env.FRAMES, have = fs.readdirSync(F).filter((f) => f.endsWith('.png')).length; if (have !== cut.at(-1)) throw new Error(`${have} frames of ${cut.at(-1)} arrived`);
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-framerate', String(FPS), '-i', path.join(F, '%05d.png'), '-c:v', 'libx264', '-crf', '8', '-preset', 'medium', '-pix_fmt', 'yuv444p', path.join(dir, 'world.mp4')]);
} else {
await Promise.all(Array.from({ length: many }, async () => { for (let i; (i = work.shift()) !== undefined;) await clip(film, sc[i], (cut[i + 1] - cut[i]) / FPS, cut[i + 1] - cut[i], FPS, path.join(dir, `clip-${i + 1}.mp4`)); }));
console.log(`${cut.at(-1)} frames drawn in ${((Date.now() - t0) / 1000).toFixed(0)} s`);
fs.writeFileSync(path.join(dir, 'clips.txt'), sc.map((_, i) => `file 'clip-${i + 1}.mp4'`).join('\n'));
execFileSync('ffmpeg', ['-v', 'error', '-y', '-f', 'concat', '-i', path.join(dir, 'clips.txt'), '-c', 'copy', path.join(dir, 'world.mp4')]);
}
execFileSync('python3', [path.join(import.meta.dirname, 'sound.py'), dir, path.join(dir, 'sound.wav')], { stdio: 'inherit' });
execFileSync(path.join(import.meta.dirname, '../world/finish_story.sh'), [path.join(dir, 'world.mp4'), path.join(dir, 'sound.wav'), story.hook, out, path.join(dir, 'story.timeline.json')], { stdio: 'inherit', env: { ...process.env, LOOK: PUPPET ? 'puppet' : 'drawn' } });
console.log(`film ready after ${((Date.now() - t0) / 1000).toFixed(0)} s`);
