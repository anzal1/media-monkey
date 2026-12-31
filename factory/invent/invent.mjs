// invent.mjs "idea" dir: a whole film from one idea. Claude writes it, invents a look, draws the hero and every
// scene as code, looks at its own pictures and corrects them. Leaves story.json and art.json in dir.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync, spawn } from 'node:child_process';
import { ask, configureLLM, costOf } from '../llm.mjs';
import { stills } from './shoot.mjs';
const [idea, dir] = process.argv.slice(2), HERE = import.meta.dirname, read = (f) => fs.readFileSync(path.join(HERE, f), 'utf8');
const MODEL = process.env.ARTIST || 'claude-opus-5-5', EFFORT = process.env.EFFORT || 'medium';
fs.mkdirSync(dir, { recursive: true });
const spent = []; configureLLM({ onCall: (r) => spent.push(r) });
const save = (f, v) => fs.writeFileSync(path.join(dir, f), JSON.stringify(v, null, 1)), kept = (f) => fs.existsSync(path.join(dir, f)) && JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const str = { type: 'string' }, obj = (p) => ({ type: 'object', properties: p, required: Object.keys(p), additionalProperties: false }), list = (items) => ({ type: 'array', items });
const t0 = Date.now(), log = (m) => console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s  ${m}`);

export const story = kept('story.json') || await (async () => {
  const s = JSON.parse(await ask({ label: 'story', model: MODEL, effort: 'high', maxTokens: 16000, system: read('writer.md'), prompt: `Write the film: ${idea}\n\n` +
    'Give `hook` (the words on screen for two seconds, 24 characters at most, capitals), `title` (60 at most), `caption` for the post (180 to 900 characters, short paragraphs with blank lines, ' +
    'the useful part spelled out, one honest question, no links or hashtags), 4 to 6 `tags` and `source` (a real public document and its https address).',
  schema: obj({ slug: str, hook: str, title: str, caption: str, tags: list(str), source: str, look: obj({ name: str, rules: str, palette: list(str) }), hero: str, prop: str, scenes: list(obj({ say: str, see: str, move: str })) }) }));
  save('story.json', s); return s;
})();
log(`"${story.hook}" in ${story.look.name}`); for (const [i, x] of story.scenes.entries()) console.log(`      ${i + 1}. ${x.say}`);
if (process.env.ONLY === 'story') process.exit(0);

const part = (text, name) => { const m = new RegExp(`===${name}===\\n([\\s\\S]*?)(?=\\n===[A-Z]+===|$)`).exec(text); return (m?.[1] || '').replace(/^```\w*\n|\n```\s*$/g, '').trim(); };
/** Applies Claude's corrections: each names text that occurs once, and what goes in its place. */
export function patch(text, edits) {
  let n = 0;
  for (const [, a, b] of edits.matchAll(/<<<<\n([\s\S]*?)\n====\n([\s\S]*?)\n?>>>>/g)) if (a.trim() && text.split(a).length === 2) { text = text.replace(a, () => b); n++; }
  return [text, n];
}
const brief = `THE FILM\nLook: ${story.look.name}. ${story.look.rules}\nPalette: ${story.look.palette.join(', ')}\nHero: ${story.hero}\nRunning object: ${story.prop}\n` +
  story.scenes.map((x, i) => `Scene ${i + 1}. Voice: "${x.say}" We see: ${x.see}`).join('\n');
/** Shows Claude a picture and asks for text back. */
async function see(prompt, image) {
  if (process.env.MEDIAMONKEY_LLM !== 'cli') return ask({ label: 'art', model: MODEL, effort: EFFORT, maxTokens: 24000, system: read('artist.md'), prompt: [{ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(image).toString('base64') } }, { type: 'text', text: prompt }] });
  const env = { ...process.env }; delete env.CLAUDECODE; delete env.ANTHROPIC_API_KEY;
  const r = await new Promise((ok, no) => { const c = spawn('claude', ['-p', '--output-format', 'json', '--model', MODEL, '--effort', EFFORT, '--system-prompt', read('artist.md'), '--tools', 'Read', '--allowedTools', 'Read', '--add-dir', path.dirname(image), '--no-session-persistence', '--safe-mode'], { env, cwd: os.tmpdir(), timeout: 900_000 });
    let o = ''; c.stdout.on('data', (d) => { o += d; }); c.on('close', () => { try { ok(JSON.parse(o)); } catch { no(new Error(o.slice(0, 200))); } }); c.stdin.end(`First read the picture ${image}\n\n${prompt}`); });
  for (const [m, u] of Object.entries(r.modelUsage || {})) spent.push({ label: 'look', model: m, output: u.outputTokens, usd: m.startsWith(MODEL) ? costOf(MODEL, { input_tokens: u.inputTokens, output_tokens: u.outputTokens, cache_creation_input_tokens: u.cacheCreationInputTokens, cache_read_input_tokens: u.cacheReadInputTokens }) : u.costUSD || 0 });
  return String(r.result || '');
}
const sheet = (name, n) => { execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', `${name}-%d.jpg`, '-vf', `tile=${n}x1:padding=8`, '-frames:v', '1', '-update', '1', `${name}.jpg`]); return path.resolve(`${name}.jpg`); };

// 1. the hero and the running object, drawn once so every scene agrees
const film = kept('hero.json') || await (async () => {
  const want = `${brief}\n\nDraw the two things that appear in every scene, in this look. Answer with exactly three parts:\n===DEFS===\nshared gradients, patterns and clip paths, ids starting with f-\n===HERO===\n` +
    'the hero as the content of a <g>: feet at 0,0, about 420 tall and up to 320 wide, facing slightly right, a real character with a readable silhouette, an expressive face with big eyes, and hands. Give the parts classes and a data-pivot at each joint: body, head (all of the face inside it), eyes, lids (closed lids, drawn over the eyes with opacity 0), mouth, brow, arm-l, arm-r, leg-l, leg-r, tail, and any loose cloth as cloth. Arms reach from the shoulder and hang naturally.\n===PROP===\nthe running object as the content of a <g>: centred on 0,0, about 260 across';
  const test = (f) => ({ defs: '', layers: `<g data-depth="0"><rect x="-200" y="-200" width="1500" height="2400" fill="${story.look.palette.at(-1)}"/><g data-use="hero" transform="translate(540 1050) scale(2)"/><g data-use="prop" transform="translate(540 1500) scale(1.6)"/></g>`, motion: 'set(".hero .arm-r",{r:-70*p});set(".hero .head",{r:10*p});set(".hero .lids",{o:p>.8?1:0})' });
  const get = (x) => ({ defs: part(x, 'DEFS'), hero: part(x, 'HERO'), prop: part(x, 'PROP') });
  let f = get(await ask({ label: 'art', model: MODEL, effort: EFFORT, maxTokens: 24000, system: read('artist.md'), prompt: want })), name = path.join(dir, 'hero');
  const bad = await stills(f, test(f), 2, [0, 1, 2], name); log(`hero drawn${bad.length ? `: ${bad.join('; ')}` : ''}`);
  const fix = await see(`${want}\n\nThis is what you drew: the hero at rest, then with the right arm raised and head tilted, then with eyes shut.${bad.length ? ` Problems found: ${bad.join('; ')}.` : ''} Look hard, as an art director: is it a character people would love, are the joints attached, is the face clear at thumb size, does it belong to the look? Answer with the three parts again, improved.\n\n===DEFS===\n${f.defs}\n===HERO===\n${f.hero}\n===PROP===\n${f.prop}`, sheet(name, 3));
  const g = get(fix); if (g.hero && g.prop && !(await stills(g, test(g), 2, [0, 1, 2], name)).length) { f = g; sheet(name, 3); }
  save('hero.json', f); log('hero corrected'); return f;
})();
if (process.env.ONLY === 'hero') process.exit(0);

// 2. every scene at once
const lens = kept('story.timeline.json')?.lines.map((l, i, a) => +((a[i + 1]?.start ?? kept('story.timeline.json').duration) - (i ? l.start : 0)).toFixed(3)) || story.scenes.map((x) => x.say.split(' ').length * 0.36 + 0.8);
const words = kept('story.timeline.json')?.lines;
async function scene(x, i) {
  const d = lens[i], file = `scene-${i + 1}.json`, name = path.join(dir, `scene-${i + 1}`), old = kept(file); if (old) return old;
  const when = words?.[i].words ? ` Words land at: ${words[i].words.map(([w, a]) => `${w} ${(a - (i ? words[i].start : 0)).toFixed(2)}`).join(', ')}.` : '';
  const want = `${brief}\n\nThe hero drawing you can place with data-use="hero" (parts you can move: ${[...new Set([...film.hero.matchAll(/class="([^"]+)"/g)].flatMap((m) => m[1].split(' ')))].map((c) => '.hero .' + c).join(', ')}), feet at 0,0, about 420 tall:\n${film.hero.slice(0, 9000)}\nThe running object is data-use="prop", centred on 0,0, about 260 across. Shared ids: ${[...film.defs.matchAll(/id="([^"]+)"/g)].map((m) => m[1]).join(', ')}.\n\n` +
    `Draw scene ${i + 1}, ${d.toFixed(2)} seconds long. Voice: "${x.say}"${when}\nWe see: ${x.see}\nMotion: ${x.move}\n\nAnswer with exactly four parts and nothing else:\n===DEFS===\ngradients, clips and symbols for this scene, ids starting with s${i + 1}-\n===LAYERS===\n<g data-depth="0.05">...</g> from far (0) to near (1.4)\n===CAMERA===\nJSON {"from":{"x":0,"y":0,"zoom":1},"to":{"x":60,"y":-20,"zoom":1.12}}, x and y in pixels up to 140, zoom 1 to 1.3\n===MOTION===\nthe JavaScript body of the function of t, d, p`;
  const get = (s) => { let camera = {}; try { camera = JSON.parse(part(s, 'CAMERA')); } catch { /* a still camera */ } return { defs: part(s, 'DEFS'), layers: part(s, 'LAYERS'), camera, motion: part(s, 'MOTION') }; };
  const at = [Math.min(0.5, d * 0.15), d * 0.5, d * 0.95];
  let best = get(await ask({ label: 'art', model: MODEL, effort: EFFORT, maxTokens: 24000, system: read('artist.md'), prompt: want })), bad = await stills(film, best, d, at, name);
  log(`scene ${i + 1} drawn${bad.length ? `: ${bad.join('; ')}` : ''}`);
  for (let n = 0; n < Number(process.env.ROUNDS ?? 1); n++) {
    if (!bad.length || fs.existsSync(`${name}-0.jpg`)) {
      const now = `===DEFS===\n${best.defs}\n===LAYERS===\n${best.layers}\n===CAMERA===\n${JSON.stringify(best.camera)}\n===MOTION===\n${best.motion}`;
      const ask2 = `${want}\n\nThe picture shows your scene at ${at.map((a) => a.toFixed(1) + ' s').join(', ')}.${bad.length ? ` Problems found: ${bad.join('; ')}.` : ''} Look at it as a hard art director seeing it on a phone. What is empty, stiff, unreadable, floating, cut off, wrongly scaled or badly lit? Is the joke clear with the sound off? Fix the worst things and enrich what is thin. Answer only with corrections, at most twelve, each in this form and nothing else, where the old text is copied exactly and occurs once:\n<<<<\nold text\n====\nnew text\n>>>>\n\n${now}`;
      const [text, fixes] = patch(now, fs.existsSync(`${name}-0.jpg`) ? await see(ask2, sheet(name, 3)) : await ask({ label: 'art', model: MODEL, effort: EFFORT, maxTokens: 24000, system: read('artist.md'), prompt: ask2 })), next = fixes ? get(text) : {}; log(`scene ${i + 1}: ${fixes} corrections`);
      if (next.layers) { for (const k of [0, 1, 2]) if (fs.existsSync(`${name}-${k}.jpg`)) fs.copyFileSync(`${name}-${k}.jpg`, `${name}.before-${k}.jpg`); const b = await stills(film, next, d, at, name); if (!b.length || bad.length) { best = next; bad = b; } else await stills(film, best, d, at, name); }
    }
  }
  if (fs.existsSync(`${name}-2.jpg`)) sheet(name, 3);
  log(`scene ${i + 1} done${bad.length ? `, still: ${bad.join('; ')}` : ''}`); save(file, best); return best;
}
const some = process.env.SCENES?.split(',').map(Number);
await Promise.all(story.scenes.map((x, i) => (some && !some.includes(i + 1) ? null : scene(x, i))?.catch((e) => log(`scene ${i + 1} failed: ${e.message}`))));
const usd = spent.reduce((a, r) => a + r.usd, 0); save(`cost-${Date.now()}.json`, spent); log(`${spent.length} calls, ${spent.reduce((a, r) => a + (r.output || 0), 0)} tokens written, $${usd.toFixed(2)}`);
