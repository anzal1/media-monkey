// story.mjs ["topic"]: Claude writes a story, plan.py checks it can be acted, a second model checks the
// facts. Writes stories/<slug>.json and prints the slug on the last line.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { ask } from '../llm.mjs';
import { factCheck } from '../script.mjs';
import { readHistory } from '../topics.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const read = (f) => fs.readFileSync(path.join(HERE, f), 'utf8');
const en = (...v) => ({ type: 'string', enum: v });
const str = { type: 'string' }, int = { type: 'integer' }, yes = { type: 'boolean' };
const obj = (properties, optional = []) => ({ type: 'object', properties, required: Object.keys(properties).filter((k) => !optional.includes(k)), additionalProperties: false });
const list = (items) => ({ type: 'array', items });
// the words plan.py allows, read from it so the two can never disagree
const words = JSON.parse(execFileSync('python3', ['-c', 'import json,plan as p;print(json.dumps(dict(rooms=p.ROOMS,faces=p.FACES,looks=p.LOOKS,moves=p.MOVES,things=p.THINGS,layouts=p.LAYOUTS,colours=p.COLOURS,frames=p.FRAMES)))'], { cwd: HERE, encoding: 'utf8' }));
const who = en('kid', 'other');
export const schema = obj({
  slug: str, hook: str, title: str, caption: str, tags: list(str), source: str, room: en(...words.rooms),
  other: obj({ hoodie: en('red', 'teal', 'mustard', 'plum'), wears: en('glasses', 'headphones', 'nothing') }),
  shots: list(obj({
    say: str, frame: en(...words.frames), push: str,
    beats: list(obj({ on: str, who, face: en(...words.faces), look: en(...words.looks), do: en(...words.moves) }, ['do'])),
    cards: list(obj({ by: who, on: str, copies: int, lines: list(obj({ text: str, size: en('normal', 'big'), colour: en(...words.colours) })), stamp: obj({ text: str, colour: en('red', 'green', 'orange'), on: str }) }, ['stamp'])),
    things: list(obj({ kind: en(...words.things), n: int, layout: en(...words.layouts), on: str, label: str }, ['label'])),
    machine: obj({ button: str, screen: str, bad: yes, changes: list(obj({ on: str, screen: str, bad: yes })) }),
    fly: obj({ on: str, text: str, caught: yes }),
  }, ['push', 'machine', 'fly'])),
});

/** Breathing room after each line: longest after the shock, and at the very end. */
function pace(s) {
  s.shots.forEach((x, i) => { x.after = i === s.shots.length - 1 ? 0.9 : x.beats.some((b) => b.face === 'horror') ? 0.7 : x.stamp || x.cards.some((c) => c.stamp) ? 0.45 : 0.3; });
  return s;
}

function faults(story) {
  const file = path.join(HERE, 'stories', `${story.slug}.json`);
  fs.writeFileSync(file, JSON.stringify(story, null, 1) + '\n');
  try { execFileSync('python3', ['plan.py', file], { cwd: HERE, encoding: 'utf8' }); return []; }
  catch (e) { if (e.stdout?.trim()) return e.stdout.trim().split('\n'); throw e; }
}

export async function writeStory(topic, { log = console.log } = {}) {
  const system = `${read('writer.md')}\n\n## A complete example of the format\n${read('stories/stampede.json')}`;
  let note = '', last = null;
  for (let n = 1; n <= 4; n++) {
    const prompt = last ? `This story about "${topic}" has problems:\n- ${note}\n\nFix them and keep what works. Return the whole story.\n\n${JSON.stringify(last)}`
      : `Write the story for: ${topic}\n\nBefore you settle, think of the funniest true version of this moment, and check that each shot could be understood with the sound off.`;
    const s = pace(JSON.parse(await ask({ label: 'story', prompt, system, schema })));
    s.slug = s.slug.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40); s.topic = topic; last = s;
    const bad = faults(s);
    if (bad.length) { log(`  draft ${n}: ${bad.join('; ')}`); note = bad.join('\n- '); continue; }
    const wrong = await factCheck({ hook: s.hook, beats: s.shots.map((x) => ({ text: x.say, source: s.source })) }, { log });
    if (!wrong) { log(`  story ok on draft ${n}: ${s.shots.length} shots, "${s.hook}"`); return s; }
    note = wrong.map((x) => `the line of shot ${x.beat} says "${x.claim}", which is wrong. True: ${x.fix}`).join('\n- ');
  }
  fs.rmSync(path.join(HERE, 'stories', `${last.slug}.json`), { force: true });
  throw new Error('no usable story after 4 drafts');
}

/** The next idea nobody has filmed: walk the list in order, skipping what history already has. */
export function nextStory() {
  const done = new Set(readHistory().map((h) => h.topic));
  const left = JSON.parse(read('topics.json')).filter((t) => !done.has(t));
  if (!left.length) throw new Error('every story topic is used, add more to world/topics.json');
  return left[0];
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const topic = process.argv[2] || nextStory();
  console.log(`story: ${topic}`);
  console.log((await writeStory(topic)).slug);
}
