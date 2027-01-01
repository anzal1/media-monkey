// look.mjs film.mp4 dir [first]: Claude looks over the finished film, three moments of every scene with captions and title in
// place. Exit 1 when scenes must be drawn again, and notes.json says what, so draw.mjs can put those scenes right.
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
const schema = o({ problems: { type: 'array', items: o({ scene: { type: 'integer' }, what: { type: 'string' }, grade: { type: 'string', enum: ['broken', 'weak', 'taste'] } }) } });
const { problems } = JSON.parse(await ask({ label: 'look', batch: true, schema, prompt: [
  ...sheets.flatMap((f, i) => [{ type: 'text', text: `Scene ${i + 1}. Voice: "${story.scenes[i].say}" Meant to show: ${story.scenes[i].see}` }, { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(f).toString('base64') } }]),
  { type: 'text', text: `That is a finished drawn short film, three moments of each scene. Look: ${story.look.name}. The hero: ${story.hero}\nThe words in the lower part are captions: they show two to four words at a time as they are spoken, fading in, so a line never appears whole and is sometimes dim for a moment. Never report on them. The big title at the top of scene 1 is the film's own. Both are added on top and are not yours to change.\n\n` +
    'You are its art director, and hard to please. Go scene by scene and say what to change, at most three things a scene, each as an exact instruction to the animator (which thing, where to, how big, which colour, when). Grade each one:\n' +
    'broken: an ordinary viewer would think the video is faulty or look away. An empty or half-drawn picture, the hero missing, sliced, torn apart or floating where they should stand, a face covered, writing that spills off its object or cannot be read, detail behind the captions so strong the words are lost, something that reads as a weapon or as offensive, a picture nobody could make sense of, or a name, place, date or number written in the picture that the voice and the plan do not give.\n' +
    'weak: it works but is not good enough to hang on a wall. Thin or empty areas, a stiff pose, nothing moving between the three moments, the hero too small to read, the same thing drawn twice, the joke unclear with the sound off, flat light.\n' +
    'taste: anything smaller. A scene that is right needs no entry.' + (process.argv[4] === 'first' ? '' : '\nThis film has been corrected already and goes out next. Grade broken only what an ordinary viewer would notice within two seconds on a phone and take for a fault.') },
] }));
for (const p of problems) console.log(`${p.grade}: scene ${p.scene}: ${p.what}`);
const first = process.argv[4] === 'first', notes = {}, todo = problems.filter((p) => p.grade === 'broken' || (first && p.grade === 'weak')), broken = new Set(problems.filter((p) => p.grade === 'broken').map((p) => p.scene));
for (const p of todo) notes[p.scene] = [notes[p.scene], p.what].filter(Boolean).join('; ');
fs.writeFileSync(path.join(dir, 'notes.json'), JSON.stringify(notes, null, 1));
const wrong = first ? Object.keys(notes).length : broken.size;      // the first look sends back what is weak too; after that only what is broken stops a film
console.log(wrong ? `${wrong} scenes to put right` : 'looks fine'); process.exit(wrong ? 1 : 0);
