// look.mjs film.mp4 dir: Claude looks over the finished film, three moments of every scene with captions and title in
// place. Exit 1 when something looks broken, and notes.json says what, so draw.mjs can put those scenes right.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ask } from '../llm.mjs';
const [film, dir] = process.argv.slice(2), read = (f) => JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const story = read('story.json'), { lines, duration } = read('story.timeline.json'), tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'look-'));
const from = lines.map((l, i) => (i ? l.start - 0.12 : 0)), ff = (...a) => execFileSync('ffmpeg', ['-v', 'error', '-y', ...a]);
const sheets = lines.map((_, i) => {
  const d = (from[i + 1] ?? duration) - from[i];
  [0.15, 0.55, 0.92].forEach((k, n) => ff('-ss', (from[i] + d * k).toFixed(2), '-i', film, '-frames:v', '1', '-vf', 'scale=420:-2', path.join(tmp, `${i}-${n}.png`)));
  const out = path.join(tmp, `${i}.jpg`); ff('-i', path.join(tmp, `${i}-%d.png`), '-vf', 'tile=3x1:padding=6', '-frames:v', '1', '-q:v', '4', out); return out;
});
const o = (p) => ({ type: 'object', properties: p, required: Object.keys(p), additionalProperties: false });
const schema = o({ problems: { type: 'array', items: o({ scene: { type: 'integer' }, what: { type: 'string' }, broken: { type: 'boolean' } }) } });
const { problems } = JSON.parse(await ask({ label: 'look', batch: true, schema, prompt: [
  ...sheets.flatMap((f, i) => [{ type: 'text', text: `Scene ${i + 1}. Voice: "${story.scenes[i].say}" Meant to show: ${story.scenes[i].see}` }, { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(f).toString('base64') } }]),
  { type: 'text', text: `That is a finished drawn short film, three moments of each scene. Look: ${story.look.name}. The hero: ${story.hero}\nThe words in the lower part are captions and the big title at the top of scene 1 is the film's own; both are added on top.\n\n` +
    'List what is wrong, scene by scene. Set broken to true only when an ordinary viewer would think the video is faulty or look away: an empty or half-drawn picture, the hero missing, torn apart, upside down or floating where it should stand, ' +
    'writing that spills off its object, collides with the title or cannot be read, a captions band full of detail so the words are lost, something that reads as a weapon or as offensive, or a picture nobody could make sense of. ' +
    'Say exactly what to change. Small matters of taste are broken false. An empty list is a fine answer.' },
] }));
for (const p of problems) console.log(`${p.broken ? 'BROKEN' : 'note'}: scene ${p.scene}: ${p.what}`);
const notes = {}; for (const p of problems) if (p.broken) notes[p.scene] = [notes[p.scene], p.what].filter(Boolean).join('; ');
fs.writeFileSync(path.join(dir, 'notes.json'), JSON.stringify(notes, null, 1)); const broken = Object.keys(notes).length;
console.log(broken ? `${broken} scenes to put right` : 'looks fine'); process.exit(broken ? 1 : 0);
