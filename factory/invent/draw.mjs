// draw.mjs dir: Claude draws the film in dir/story.json. The hero and the running object first, then every scene as
// code, each looked at and corrected. Leaves hero.json and scene-N.json. Run it again and it carries on where it stopped.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync, spawn } from 'node:child_process';
import { ask, configureLLM, BudgetError } from '../llm.mjs';
import { stills } from './shoot.mjs';
const dir = process.argv[2], HERE = import.meta.dirname, read = (f) => fs.readFileSync(path.join(HERE, f), 'utf8');
const spent = []; configureLLM({ onCall: (r) => spent.push(r) });
const artist = read('artist.md');
const save = (f, v) => fs.writeFileSync(path.join(dir, f), JSON.stringify(v, null, 1)), kept = (f) => fs.existsSync(path.join(dir, f)) && JSON.parse(fs.readFileSync(path.join(dir, f), 'utf8'));
const t0 = Date.now(), log = (m) => console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s  ${m}`);

const story = kept('story.json');
log(`"${story.hook}" in ${story.look.name}`); for (const [i, x] of story.scenes.entries()) console.log(`      ${i + 1}. ${x.say}`);

const part = (text, name) => { const m = new RegExp(`===${name}===\\n([\\s\\S]*?)(?=\\n===[A-Z]+===|$)`).exec(text); return (m?.[1] || '').replace(/^```\w*\n|\n```\s*$/g, '').trim(); };
const EDITS = 'Answer only with corrections, at most twelve, each in this form and nothing else, where the old text is copied exactly and occurs once (to add something, repeat the line it goes after):\n<<<<\nold text\n====\nnew text\n>>>>';
/** Applies Claude's corrections: each names text that occurs once, and what goes in its place. */
function patch(text, edits) {
  let n = 0;
  for (const [, a, b] of edits.matchAll(/<<<<\n([\s\S]*?)\n====\n([\s\S]*?)\n?>>>>/g)) if (a.trim() && text.split(a).length === 2) { text = text.replace(a, () => b); n++; }
  return [text, n];
}
const brief = `THE FILM\nLook: ${story.look.name}. ${story.look.rules}\nPalette: ${story.look.palette.join(', ')}\nHero: ${story.hero}\nRunning object: ${story.prop}\n` +
  story.scenes.map((x, i) => `Scene ${i + 1}. Voice: "${x.say}" We see: ${x.see}`).join('\n');
/** Shows Claude a picture and asks for text back. On a laptop the local command line reads the picture itself. */
async function see(label, prompt, image) {
  if (process.env.MEDIAMONKEY_LLM !== 'cli') return ask({ label, batch: true, system: artist, prompt: [{ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(image).toString('base64') } }, { type: 'text', text: prompt }] });
  const env = { ...process.env }, { model, effort } = JSON.parse(read('../config.json')).llm[label]; delete env.CLAUDECODE; delete env.ANTHROPIC_API_KEY;
  const r = await new Promise((ok, no) => { const c = spawn('claude', ['-p', '--output-format', 'json', '--model', model, '--effort', effort, '--system-prompt', artist, '--tools', 'Read', '--allowedTools', 'Read', '--add-dir', path.dirname(image), '--no-session-persistence', '--safe-mode'], { env, cwd: os.tmpdir(), timeout: 900_000 });
    let o = ''; c.stdout.on('data', (d) => { o += d; }); c.on('close', () => { try { ok(JSON.parse(o)); } catch { no(new Error(o.slice(0, 200))); } }); c.stdin.end(`First read the picture ${image}\n\n${prompt}`); });
  for (const [m, u] of Object.entries(r.modelUsage || {})) spent.push({ label, model: m, output: u.outputTokens, usd: u.costUSD || 0 });
  return String(r.result || '');
}
const tell = (label, prompt) => ask({ label, batch: true, system: artist, prompt });
/** Two goes at anything that can come back unusable. */
const twice = async (what, f) => { try { return await f(); } catch (e) { if (e instanceof BudgetError) throw e; log(`${what}: ${e.message}, once more`); return f(); } };
const sheet = (name, n) => { execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', `${name}-%d.jpg`, '-vf', `tile=${n}x1:padding=8`, '-frames:v', '1', '-update', '1', `${name}.jpg`]); return path.resolve(`${name}.jpg`); };

// 1. the hero and the running object, drawn once so every scene agrees
const film = kept('hero.json') || await twice('hero', async () => {
  const want = `${brief}\n\nDraw the two things that appear in every scene, in this look. Answer with exactly three parts:\n===DEFS===\nshared gradients, patterns and clip paths, ids starting with f-\n===HERO===\n` +
    'the hero as the content of a <g>: feet at 0,0, about 420 tall and up to 320 wide. It has to be loved at first sight and be funny standing still: a small, soft, round monkey with the proportions of a toddler. The head is almost half of the height, the body a little pear, arms and legs short and thick, hands like mittens with a thumb. Never lean, muscled, hunched or realistic, never in strict profile: the face is seen from the front turned slightly right, both big eyes visible, pale face patch, ears out to the sides. One strong costume idea that changes the silhouette. ' +
    'Every joint is a <g> with a class and a data-pivot: body, head (all of the face and hat inside it), eyes, pupils (inside eyes), lids (closed lids, drawn over the eyes, opacity 0), brow, mouth, mouth-o (an open round mouth on the same spot, opacity 0), mouth-sad (opacity 0), arm-l and arm-r (from the shoulder), fore-l and fore-r (inside their arm, from the elbow, hand included), grip-l and grip-r (an empty <g transform="translate(x y)"></g> in each palm, inside fore-l and fore-r, where held things go), leg-l, leg-r, tail, and any loose cloth as cloth. ' +
    'The arms are wide apart from the face: at rest they hang beside the body, and a raised arm passes outside the ear.\n===PROP===\nthe running object as the content of a <g>: centred on 0,0, about 260 across';
  const test = (f) => ({ defs: '', layers: `<g data-depth="0"><rect x="-200" y="-200" width="1500" height="2400" fill="${story.look.palette.at(-1)}"/><g data-use="hero" transform="translate(540 1050) scale(2)"/><g data-use="prop" transform="translate(540 1500) scale(1.6)"/><g data-use="prop" data-in=".hero .grip-r" transform="scale(.35)"/></g>`, motion: 'set(".hero .arm-r",{r:-130*p});set(".hero .fore-r",{r:-30*p});set(".hero .head",{r:10*p});set(".hero .lids",{o:p>.8?1:0})' });
  const get = (x) => ({ defs: part(x, 'DEFS'), hero: part(x, 'HERO'), prop: part(x, 'PROP') });
  let f = get(await tell('hero', want)), name = path.join(dir, 'hero');
  const bad = await stills(f, test(f), 2, [0, 1, 2], name); log(`hero drawn${bad.length ? `: ${bad.join('; ')}` : ''}`);
  if (!f.hero || !f.prop) throw new Error('the hero came back empty');
  const now = `===DEFS===\n${f.defs}\n===HERO===\n${f.hero}\n===PROP===\n${f.prop}`;
  const fix = await see('correct', `${want}\n\nThis is what you drew: the hero at rest, then with the right arm raised and head tilted, then higher and with eyes shut, a small copy of the running object in the right hand; the object itself is below.${bad.length ? ` Problems found: ${bad.join('; ')}.` : ''} Look hard, as an art director: is it a character people would love, are the joints attached, is the face clear at thumb size, does it belong to the look? ${EDITS}\n\n${now}`, sheet(name, 3));
  const [text, fixes] = patch(now, fix), g = get(text); if (fixes && g.hero && g.prop && !(await stills(g, test(g), 2, [0, 1, 2], name)).length) { f = g; sheet(name, 3); }
  save('hero.json', f); log(`hero: ${fixes} corrections`); return f;
});
if (process.env.ONLY === 'hero') process.exit(0);

// 2. every scene at once
const lens = kept('story.timeline.json')?.lines.map((l, i, a) => +((a[i + 1]?.start ?? kept('story.timeline.json').duration) - (i ? l.start : 0)).toFixed(3)) || story.scenes.map((x) => x.say.split(' ').length * 0.36 + 0.8);
const words = kept('story.timeline.json')?.lines;
const notes = kept('notes.json') || {};      // what look.mjs saw in the finished film, by scene
async function scene(x, i) {
  const d = lens[i], file = `scene-${i + 1}.json`, name = path.join(dir, `scene-${i + 1}`), old = kept(file), note = notes[i + 1]; if (old && !note) return old;
  const when = words?.[i].words ? ` Words land at: ${words[i].words.map(([w, a]) => `${w} ${(a - (i ? words[i].start : 0)).toFixed(2)}`).join(', ')}.` : '';
  const want = `${brief}\n\nThe hero drawing you can place with data-use="hero" (parts you can move: ${[...new Set([...film.hero.matchAll(/class="([^"]+)"/g)].flatMap((m) => m[1].split(' ')))].map((c) => '.hero .' + c).join(', ')}), feet at 0,0, about 420 tall:\n${film.hero.slice(0, 9000)}\nThe running object is data-use="prop", centred on 0,0, about 260 across. To put anything in a hand, write <g data-in=".hero .grip-r" transform="scale(.4)">...</g> (or data-use="prop" data-in=".hero .grip-r"): it then moves with the hand. Arms turn at the shoulder (.arm-r, minus is up and outwards to the right; .arm-l, plus is up and outwards to the left) and bend at the elbow (.fore-r, .fore-l). Change the face by fading .mouth, .mouth-o and .mouth-sad, and look at things by moving .pupils a few units. Give the hero a different pose in every scene, and a reaction on the word that matters. Shared ids: ${[...film.defs.matchAll(/id="([^"]+)"/g)].map((m) => m[1]).join(', ')}.\n\n` +
    `Draw scene ${i + 1}, ${d.toFixed(2)} seconds long. Voice: "${x.say}"${when}\nWe see: ${x.see}\nMotion: ${x.move}\n\nAnswer with exactly four parts and nothing else:\n===DEFS===\ngradients, clips and symbols for this scene, ids starting with s${i + 1}-\n===LAYERS===\n<g data-depth="0.05">...</g> from far (0) to near (1.4)\n===CAMERA===\nJSON {"from":{"x":0,"y":0,"zoom":1},"to":{"x":60,"y":-20,"zoom":1.12}}, x and y in pixels up to 140, zoom 1 to 1.3\n===MOTION===\nthe JavaScript body of the function of t, d, p\n\nBuild LAYERS in this order and spend at least 12,000 characters on it: the far plane with its light; a middle plane that is a real place with a dozen particular things; the big thing of the scene, drawn from thirty or more shapes with light and shadow; the ground down to the bottom edge with its own pattern; the hero, posed and reacting, with a cast shadow; something dark and close at an edge; then small life (steam, birds, dust, a cat minding its own business).`;
  const get = (s) => { let camera = {}; try { camera = JSON.parse(part(s, 'CAMERA')); } catch { /* a still camera */ } return { defs: part(s, 'DEFS'), layers: part(s, 'LAYERS'), camera, motion: part(s, 'MOTION') }; };
  const at = [Math.min(0.5, d * 0.15), d * 0.5, d * 0.95];
  let best = old || get(await tell('scene', want)); if (!best.layers) throw new Error('no picture came back'); let bad = await stills(film, best, d, at, name); if (best.layers.length < 9000 && !old) log(`scene ${i + 1} is thin: ${best.layers.length}`);
  log(`scene ${i + 1} drawn${bad.length ? `: ${bad.join('; ')}` : ''}`);
  for (let n = 0; (note && !n) || (bad.length && n < 3); n++) {      // look.mjs asks for the corrections, seeing the whole film; here only what is broken
    if (!bad.length || fs.existsSync(`${name}-0.jpg`)) {
      const now = `===DEFS===\n${best.defs}\n===LAYERS===\n${best.layers}\n===CAMERA===\n${JSON.stringify(best.camera)}\n===MOTION===\n${best.motion}`;
      const ask2 = `${want}\n\nThe picture shows your scene at ${at.map((a) => a.toFixed(1) + ' s').join(', ')}.${[...bad, note].filter(Boolean).length ? ` Problems found: ${[...bad, note].filter(Boolean).join('; ')}.` : ''} Put those right first, without breaking what works. Then enrich whatever is still thin. ${EDITS}\n\n${now}`;
      const [text, fixes] = patch(now, fs.existsSync(`${name}-0.jpg`) ? await see('correct', ask2, sheet(name, 3)) : await tell('correct', ask2)), next = fixes ? get(text) : {}; log(`scene ${i + 1}: ${fixes} corrections`);
      if (next.layers) { for (const k of [0, 1, 2]) if (fs.existsSync(`${name}-${k}.jpg`)) fs.copyFileSync(`${name}-${k}.jpg`, `${name}.before-${k}.jpg`); const b = await stills(film, next, d, at, name); if (!b.length || bad.length) { best = next; bad = b; } else await stills(film, best, d, at, name); }
    }
  }
  if (fs.existsSync(`${name}-2.jpg`)) sheet(name, 3);
  if (bad.length) throw new Error(`still broken: ${bad.join('; ')}`);
  log(`scene ${i + 1} done${bad.length ? `, still: ${bad.join('; ')}` : ''}`); save(file, best); return best;
}
const ends = await Promise.allSettled(story.scenes.map((x, i) => twice(`scene ${i + 1}`, () => scene(x, i))));
const usd = spent.reduce((a, r) => a + r.usd, 0); save(`cost-${Date.now()}.json`, spent); log(`${spent.length} calls, ${spent.reduce((a, r) => a + (r.output || 0), 0)} tokens written, $${usd.toFixed(2)}`);
for (const [i, e] of ends.entries()) if (e.status === 'rejected') { console.error(`scene ${i + 1}: ${e.reason.message}`); process.exitCode = 1; }
