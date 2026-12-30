// story.mjs ["topic"]: Claude writes a story, plan.py checks it can be acted, a second model checks the
// facts. Writes stories/<slug>.json and prints the slug on the last line.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import { ask } from '../llm.mjs';
import { factCheck } from '../script.mjs';
import { readHistory } from '../topics.mjs';
import { readQueue } from './post-state.mjs';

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

/** What is wrong with the words that are read, not heard: they go out under his name with nobody in between. */
export function textFaults(s) {
  const bad = [], cap = s.caption || '', all = `${s.title}\n${cap}`;
  if (cap.length < 180 || cap.length > 900) bad.push(`the caption is ${cap.length} characters, it needs 180 to 900`);
  if (!cap.includes('\n\n')) bad.push('the caption needs blank lines between its short paragraphs');
  if (!cap.includes('?')) bad.push('the caption needs its one honest question');
  if (!s.title || s.title.length > 60) bad.push('the title must be 1 to 60 characters');
  if (/[\u2014\u2013]|https?:|#/.test(all)) bad.push('no long dashes, links or hashtags in the title or caption');
  const stock = /\b(delve|unlock|supercharge|seamless\w*|game.?changer|dive in|deep dive|elevate|in today's|here's the thing|let that sink in|buckle up|mind.?blow\w*|follow for|link in bio)\b/i.exec(all);
  if (stock) bad.push(`"${stock[0]}" is a stock phrase, say it plainly`);
  if (!/https:\/\/\S+/.test(s.source || '')) bad.push('the source needs its name and its https address');
  if (!(s.tags?.length >= 4 && s.tags.length <= 6)) bad.push('4 to 6 tags');
  return bad;
}

function faults(story) {
  const file = path.join(HERE, 'stories', `${story.slug}.json`);
  fs.writeFileSync(file, JSON.stringify(story, null, 1) + '\n');
  try { execFileSync('python3', ['plan.py', file], { cwd: HERE, encoding: 'utf8' }); return textFaults(story); }
  catch (e) { if (e.stdout?.trim()) return [...e.stdout.trim().split('\n'), ...textFaults(story)]; throw e; }
}

export async function writeStory(topic, { log = console.log } = {}) {
  const system = `${read('writer.md')}\n\n## A complete example of the format\n${read('stories/stampede.json')}`;
  const taken = new Set([...readHistory(), ...readQueue()].map((h) => h.slug));
  let note = '', last = null;
  for (let n = 1; n <= 4; n++) {
    const prompt = last ? `This story about "${topic}" has problems:\n- ${note}\n\nFix them and keep what works. Return the whole story.\n\n${JSON.stringify(last)}`
      : `Write the story for: ${topic}\n\nBefore you settle, think of the funniest true version of this moment, and check that each shot could be understood with the sound off.`;
    const s = pace(JSON.parse(await ask({ label: 'story', prompt, system, schema })));
    s.slug = s.slug.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40); s.topic = topic; last = s;
    if (taken.has(s.slug)) s.slug = `${s.slug.slice(0, 36)}-${taken.size}`;
    const bad = faults(s);
    if (bad.length) { log(`  draft ${n}: ${bad.join('; ')}`); note = bad.join('\n- '); continue; }
    const wrong = await factCheck({ hook: s.hook, beats: [...s.shots.map((x) => x.say), s.caption.replace(/\s+/g, ' ')].map((text) => ({ text, source: s.source })) }, { log });
    if (!wrong) { log(`  story ok on draft ${n}: ${s.shots.length} shots, "${s.hook}"`); return s; }
    note = wrong.map((x) => `${+x.beat > s.shots.length ? 'the caption' : +x.beat ? `the line of shot ${x.beat}` : 'the hook'} says "${x.claim}", which is wrong. True: ${x.fix}`).join('\n- ');
  }
  fs.rmSync(path.join(HERE, 'stories', `${last.slug}.json`), { force: true });
  throw new Error('no usable story after 4 drafts');
}

/** An idea nobody has filmed. When the list runs out, Claude adds to it in the same style. */
export async function nextStory(now = Date.now()) {
  const list = JSON.parse(read('topics.json'));
  const made = fs.readdirSync(path.join(HERE, 'stories')).filter((f) => !f.endsWith('.timeline.json')).map((f) => JSON.parse(read(`stories/${f}`)));
  const done = new Set([...readHistory(), ...readQueue(), ...made].map((h) => h.topic));
  let left = list.filter((t) => !done.has(t));
  if (!left.length) {
    const more = JSON.parse(await ask({ label: 'topics', schema: obj({ topics: { type: 'array', items: str } }), prompt: 'Ideas for short animated films that each teach engineers one real mechanism ' +
      'through a small human moment. Write 10 new ones in exactly this style, none that repeats a mechanism already used.\n\nUsed:\n' + [...new Set([...list, ...done])].filter(Boolean).join('\n') })).topics;
    left = more.filter((t) => !done.has(t));
  }
  // not always the first: an idea that cannot be written must not block every day after it
  return left[Math.floor(now / 864e5) % Math.min(5, left.length)];
}

if (process.argv[1] === fileURLToPath(import.meta.url)) {
  const topic = process.argv[2] || await nextStory();
  console.log(`story: ${topic}`);
  console.log((await writeStory(topic)).slug);
}
