// look.mjs film.mp4 stories/x.json: one still from the end of every shot goes to Claude, which says whether
// a viewer would think something is broken. Exit 1 stops the film from being queued.
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { ask } from '../llm.mjs';
const [film, file] = process.argv.slice(2);
const story = JSON.parse(fs.readFileSync(file, 'utf8'));
const { lines, duration } = JSON.parse(fs.readFileSync(file.replace(/\.json$/, '.timeline.json'), 'utf8'));
const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'look-'));
const ends = lines.map((l, i) => Math.min(l.end - 0.05, (lines[i + 1]?.start ?? duration) - 0.3));
ends.forEach((t, i) => execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', t.toFixed(2), '-i', film, '-frames:v', '1', '-vf', 'scale=360:-2', path.join(dir, `${String(i).padStart(2, '0')}.png`)]));
const sheet = path.join(dir, 'sheet.jpg');
execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', path.join(dir, '%02d.png'), '-vf', `tile=4x${Math.ceil(ends.length / 4)}`, '-frames:v', '1', '-q:v', '5', sheet]);
const flat = (properties) => ({ type: 'object', properties, required: Object.keys(properties), additionalProperties: false });
const schema = flat({ problems: { type: 'array', items: flat({ shot: { type: 'integer' }, what: { type: 'string' }, broken: { type: 'boolean' } }) } });
const shots = story.shots.map((x, i) => `${i + 1}. frame ${x.frame}, line "${x.say}", cards ${JSON.stringify((x.cards || []).map((c) => [...c.lines.map((l) => l.text), c.stamp?.text].filter(Boolean)))}, things ${JSON.stringify((x.things || []).map((t) => `${t.n || 1} ${t.kind}`))}${x.machine ? `, a payment machine showing "${[x.machine.screen, ...(x.machine.changes || []).map((c) => c.screen)].join('" then "')}"` : ''}`).join('\n');
const { problems } = JSON.parse(await ask({ label: 'look', schema, prompt: [
  { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(sheet).toString('base64') } },
  { type: 'text', text: 'These are stills from a finished animated short, one from the end of each shot, left to right then down. Two toy monkeys ' +
    'act behind a counter; big captions show the words being said; blurred leaves pass close to the camera at the bottom on purpose. ' +
    `The plan for each shot:\n${shots}\n\nList what is wrong. Set broken to true only when an ordinary viewer would stop and think the video is faulty: ` +
    'an empty or black picture, a character missing or torn apart, words cut off or unreadable, a prop covering a face, a caption over a card. ' +
    'Paper cards may float in front of a character, that is the style. Small matters of taste are broken false. An empty list is a fine answer.' },
] }));
for (const p of problems) console.log(`${p.broken ? 'BROKEN' : 'note'}: shot ${p.shot}: ${p.what}`);
console.log(problems.some((p) => p.broken) ? 'not queued' : 'looks fine');
process.exit(problems.some((p) => p.broken) ? 1 : 0);
