// story.mjs dir ["idea"]: Claude finds its own idea, writes the film and invents a look nobody has seen from us.
// A second call checks the facts. Leaves dir/story.json and prints the slug on the last line.
import fs from 'node:fs';
import path from 'node:path';
import { ask } from '../llm.mjs';
import { factCheck } from '../script.mjs';
import { readHistory } from '../topics.mjs';
import { readQueue } from '../world/post-state.mjs';
import { textFaults } from '../world/story.mjs';

const str = { type: 'string' }, obj = (p) => ({ type: 'object', properties: p, required: Object.keys(p), additionalProperties: false }), list = (items) => ({ type: 'array', items });
const schema = obj({ topic: str, slug: str, hook: str, title: str, caption: str, tags: list(str), source: str,
  look: obj({ name: str, rules: str, palette: list(str) }), music: { type: 'string', enum: ['march', 'waltz', 'noir', 'musicbox', 'bossa', 'arcade'] }, hero: str, prop: str, scenes: list(obj({ say: str, see: str, move: str })) });

/** What the films are about. They take turns, so three in a day are three different kinds. */
export const LANES = {
  tech: 'a true story from the history of computers, software or machines where something small, silly or forgotten did something enormous',
  maths: 'a piece of maths that sounds like a lie and is true (chance, doubling, infinity, shuffling, shapes, queues, primes, averages that fool you), played out with everyday things',
  habit: 'a habit that people who build or use software will recognise in themselves or in one particular colleague, proved with true stories from other times and places',
  mind: 'a trick that the brain, the eye or a crowd plays on us every day, from a well established and repeated finding',
  machine: 'how something everyone uses without thinking really works, or why it is strange (AI that makes things up, maps, search, passwords, the cloud, lifts, barcodes, GPS, the internet under the sea)',
};
/** The kind we have gone longest without. */
export function nextLane(past) {
  const last = (k) => past.map((h) => h.lane).lastIndexOf(k); return Object.keys(LANES).reduce((a, b) => (last(b) < last(a) ? b : a));
}

/** What would make a film unusable, in words the writer can act on. */
export function faults(s) {
  const bad = textFaults(s), n = s.scenes.length, words = s.scenes.map((x) => x.say.trim().split(/\s+/).length), all = words.reduce((a, b) => a + b, 0);
  if (n < 6 || n > 7) bad.push(`${n} scenes, it needs 6 or 7`);
  if (all < 58 || all > 90) bad.push(`${all} spoken words, it needs 60 to 85`);
  if (words[0] > 10) bad.push('the first line is longer than nine words');
  if (words.some((w) => w > 20)) bad.push('a line is longer than 20 words');
  if (!s.hook || s.hook.length > 24) bad.push('the hook must be 1 to 24 characters');
  for (const [i, x] of s.scenes.entries()) if (/[\u2013\u2014()[\]{}*#_/\\<>]/.test(x.say)) bad.push(`line ${i + 1} has a symbol the voice cannot say`);
  if (s.look.palette.length < 4 || s.look.palette.some((c) => !/^#[0-9a-f]{6}$/i.test(c))) bad.push('the palette needs four or more colours like #0E5E6F');
  return bad;
}

const PUPPET = process.env.LOOK === 'puppet', read = (f) => fs.readFileSync(path.join(import.meta.dirname, f), 'utf8');
/** The writer's rules, with the look of the day at the end. */
export const rules = () => (PUPPET ? read('writer.md').split('## The look')[0] + read('../puppet/look.md') : read('writer.md'));

const PAUSE = (n) => Array.from({ length: n }, (_, i) => (i === n - 1 ? 1.3 : i === n - 3 ? 0.6 : 0.5));      // longest where it lands
export async function write(idea, { log = console.log } = {}) {
  const begun = process.env.MEDIAMONKEY_BEGUN, past = [...readHistory(), ...readQueue(), ...(begun && fs.existsSync(begun) ? JSON.parse(fs.readFileSync(begun, 'utf8')) : [])], taken = new Set(past.map((h) => h.slug)), looks = past.filter((h) => h.look).slice(-20).map((h) => h.look);
  const used = past.map((h) => h.topic).filter(Boolean).slice(-150);
  const lane = LANES[process.env.LANE] ? process.env.LANE : nextLane(past);
  const first = (idea ? `Write the film: ${idea}` : `This one is about ${LANES[lane]}.\n\nFind the idea yourself. Think of ten, each resting on facts you are sure of. Drop the ones everyone has already seen a video about, and the ones that are merely interesting. Write the one whose first line would stop a stranger, and that they would send to somebody without adding a word.`) +
    `\n\nAlready made, so find something else:\n${used.map((t) => `- ${t}`).join('\n') || '- nothing yet'}\n\nLooks already used, so invent one that could not be mistaken for any of them (${PUPPET ? 'another place, period, colour, costume, running object and music' : 'another medium, period, palette, hero and music'}):\n${looks.map((l) => `- ${l}`).join('\n') || '- none yet'}` +
    '\n\n`music` is the little band under the voice: a pompous march, a squeezebox waltz, sneaking noir jazz, a music box, a lazy bossa or an arcade machine. Take the one that makes the look funnier.\n\n`look.palette` is five or six colours written like #0E5E6F. Give `topic` (the idea in one plain line), `slug`, `hook` (the words on screen for two seconds, 24 characters at most, capitals), `title` (60 at most), `caption` for the post (180 to 900 characters, short paragraphs with blank lines, ' +
    'built from the facts already in the lines and at most one more, the useful part spelled out, one honest question, no links or hashtags), 4 to 6 `tags` and `source` (a real public document and its https address).';
  let last, note;
  for (let n = 1; n <= 4; n++) {
    const s = JSON.parse(await ask({ label: 'film', batch: true, schema, system: rules(),
      prompt: last ? `${first}\n\nThis is your draft:\n${JSON.stringify(last)}\n\nIt has problems:\n- ${note}\n\nFix them, keep everything that works, and return the whole film.` : first }));
    s.slug = s.slug.toLowerCase().replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 40); if (taken.has(s.slug)) s.slug = `${s.slug.slice(0, 36)}-${taken.size}`;
    last = s; const bad = faults(s);
    if (bad.length) { log(`  draft ${n}: ${bad.join('; ')}`); note = bad.join('\n- '); continue; }
    const wrong = await factCheck({ hook: s.hook, beats: [...s.scenes.map((x) => x.say), s.caption.replace(/\s+/g, ' ')].map((text) => ({ text, source: s.source })) }, { log });
    if (!wrong) { s.lane = lane; s.lines = s.scenes.map((x, i) => ({ id: `s${i + 1}`, say: x.say, after: PAUSE(s.scenes.length)[i] })); return s; }
    note = wrong.map((x) => `${+x.beat > s.scenes.length ? 'the caption' : +x.beat ? `line ${x.beat}` : 'the hook'} says "${x.claim}", which is wrong. True: ${x.fix}`).join('\n- '); log(`  draft ${n}: ${note}`);
  }
  throw new Error('no usable film after 4 drafts');
}

if (process.argv[1] === import.meta.filename) {
  const [dir, idea] = process.argv.slice(2); fs.mkdirSync(dir, { recursive: true });
  const s = await write(idea); fs.writeFileSync(path.join(dir, 'story.json'), JSON.stringify(s, null, 1) + '\n');
  console.log(`${s.lane}: "${s.hook}" in ${s.look.name}\n${s.scenes.map((x, i) => `  ${i + 1}. ${x.say}`).join('\n')}\n${s.slug}`);
}
