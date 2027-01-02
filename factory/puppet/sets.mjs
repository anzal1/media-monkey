// sets.mjs dir: Claude dresses the monkey and builds a set for every scene of dir/story.json, as code. Each set is photographed,
// measured and put right, then an art director looks at all of them together. Leaves hero.py, scene-N.py and scene-N.report.json.
// Run it again and it carries on where it stopped.
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { execFileSync, spawn } from 'node:child_process';
import { ask, configureLLM, BudgetError } from '../llm.mjs';
const dir = process.argv[2], HERE = import.meta.dirname, guide = fs.readFileSync(path.join(HERE, 'maker.md'), 'utf8');
const spent = []; configureLLM({ onCall: (r) => spent.push(r) });
const file = (f) => path.join(dir, f), kept = (f) => (fs.existsSync(file(f)) ? fs.readFileSync(file(f), 'utf8') : ''), json = (f) => JSON.parse(kept(f) || 'null');
const t0 = Date.now(), log = (m) => console.log(`${((Date.now() - t0) / 1000).toFixed(0).padStart(4)}s  ${m}`);
const story = json('story.json'), tl = json('story.timeline.json'), N = story.scenes.length, from = tl.lines.map((l, i) => (i ? l.start - 0.12 : 0)), long = from.map((a, i) => (from[i + 1] ?? tl.duration) - a);
log(`"${story.hook}" in ${story.look.name}`); for (const [i, x] of story.scenes.entries()) console.log(`      ${i + 1}. ${x.say}`);

const code = (s) => (/```(?:python)?\n([\s\S]*?)```/.exec(s)?.[1] ?? s).trim() + '\n';
const EDITS = 'Answer only with corrections, at most fifteen, each in this form and nothing else. The old text is copied exactly and occurs once in the code (to add something, repeat the line it goes after):\n<<<<\nold text\n====\nnew text\n>>>>';
function patch(text, edits) {
  let n = 0;
  for (const [, a, b] of edits.matchAll(/<<<<\n([\s\S]*?)\n====\n([\s\S]*?)\n?>>>>/g)) if (a.trim() && text.split(a).length === 2) { text = text.replace(a, () => b); n++; }
  return [text, n];
}
const picture = (f) => ({ type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: fs.readFileSync(f).toString('base64') } });
// small corrections go to a cheaper model; if it cannot answer here, the one that builds the sets does them
const BUILDER = JSON.parse(fs.readFileSync(path.join(HERE, '../config.json'), 'utf8')).llm.set.model; let instead;
async function see(label, ...rest) {
  if (label !== 'reset' || instead) return show(label, instead && label === 'reset' ? BUILDER : undefined, ...rest);
  try { return await show(label, undefined, ...rest); } catch (e) {
    if (e instanceof BudgetError || /stopped early/.test(e.message)) throw e;
    log(`the cheaper model could not answer (${e.message.slice(0, 120)}), so ${BUILDER} does the corrections`); instead = true; return show(label, BUILDER, ...rest);
  }
}
/** Shows Claude pictures and asks for text back. On a laptop the local command line reads the pictures itself. */
async function show(label, model, prompt, images, schema) {
  if (!images.length) return ask({ label, model, batch: true, system: guide, prompt, schema });
  if (process.env.MEDIAMONKEY_LLM !== 'cli') return ask({ label, model, batch: true, system: guide, schema, prompt: [...images.flatMap((f, i) => [...(images.length > 1 ? [{ type: 'text', text: `Scene ${i + 1}` }] : []), picture(f)]), { type: 'text', text: prompt }] });
  const env = { ...process.env }, { model: usual, effort } = JSON.parse(fs.readFileSync(path.join(HERE, '../config.json'), 'utf8')).llm[label]; delete env.CLAUDECODE; delete env.ANTHROPIC_API_KEY;
  const r = await new Promise((ok, no) => { const c = spawn('claude', ['-p', '--output-format', 'json', '--model', model || usual, '--effort', effort, '--system-prompt', guide, '--tools', 'Read', '--allowedTools', 'Read', '--add-dir', path.resolve(dir), ...(schema ? ['--json-schema', JSON.stringify(schema)] : []), '--no-session-persistence', '--safe-mode'], { env, cwd: os.tmpdir(), timeout: 900_000 });
    let o = ''; c.stdout.on('data', (d) => { o += d; }); c.on('close', () => { try { ok(JSON.parse(o)); } catch { no(new Error(o.slice(0, 200))); } }); c.stdin.end(`First read the picture${images.length > 1 ? 's, one for each scene in order' : ''}: ${images.map((f) => path.resolve(f)).join(' , ')}\n\n${prompt}`); });
  for (const [m, u] of Object.entries(r.modelUsage || {})) spent.push({ label, model: m, output: u.outputTokens, usd: u.costUSD || 0 });
  return r.structured_output ? JSON.stringify(r.structured_output) : String(r.result || '');
}

// the photographer: a few at a time, and the sets' code never sees this machine's keys
const MAC = `${os.homedir()}/Applications/Blender.app/Contents/MacOS/Blender`, blender = fs.existsSync(MAC); let busy = 0; const queue = [], MANY = Number(process.env.SHOOT || 2);
export async function shoot(i, photo) {
  if (busy >= MANY) await new Promise((r) => queue.push(r)); busy++;
  try {
    const args = ['check', path.resolve(dir), String(i + 1), ...(photo ? ['photo'] : [])], env = Object.fromEntries(['PATH', 'HOME', 'LANG', 'LD_LIBRARY_PATH', 'pythonLocation'].filter((k) => process.env[k]).map((k) => [k, process.env[k]]));
    fs.rmSync(file(`scene-${i + 1}.report.json`), { force: true });
    const out = await new Promise((r) => { const c = spawn('nice', blender ? [MAC, '-b', '--factory-startup', '-P', path.join(HERE, 'shoot.py'), '--', ...args] : ['python3', path.join(HERE, 'shoot.py'), ...args], { env, timeout: 900_000 }); let o = ''; c.stdout.on('data', (d) => { o += d; }); c.stderr.on('data', (d) => { o += d; }); c.on('close', () => r(o)); });
    const rep = json(`scene-${i + 1}.report.json`); if (!rep) throw new Error(`the photographer gave up on scene ${i + 1}: ${out.slice(-300)}`);      // the machine's fault, never a reason to correct the set
    if (!rep.error && !rep.blind) execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', file(`scene-${i + 1}-%d.png`), '-vf', 'scale=420:-2,tile=3x1:padding=6', '-frames:v', '1', '-q:v', '3', '-update', '1', file(`scene-${i + 1}.jpg`)]);
    log(`photo ${i + 1}: ${(out.match(/MEASURED \d+s/) || [''])[0].toLowerCase()}${rep.blind ? ', no picture' : ''}, ${rep.seconds} s in all`); return rep;
  } finally { busy--; queue.shift()?.(); }
}

const brief = `THE FILM\nWorld: ${story.look.name}. ${story.look.rules}\nColours: ${story.look.palette.join(', ')}\nThe hero's costume: ${story.hero}\nRunning object: ${story.prop}\n` + story.scenes.map((x, i) => `Scene ${i + 1}. Voice: "${x.say}" We see: ${x.see}`).join('\n');
const twice = async (what, f) => { try { return await f(); } catch (e) { if (e instanceof BudgetError) throw e; log(`${what}: ${e.message}, once more`); return f(); } };

// 1. his costume and the running object, made once so every scene agrees
const stand = `ground(40, 40, mat('wood')); ground(40, 24, mat('plaster', '#7f9496')).at(0, 7, 8).turn(90)\np = prop().at(2.2, -.3, 0)\nq = prop().size(.5)\nhero.hold(q, 'right', at=(0, -.2, 0)).right([(0, 'offer')]).turn([(0, -25), (1.5, 0), (3, 30)]).look('us')\nsky('interior', .3); light(50, 40, 1); light(-150, 30, .6, 'day'); mood = 'day'\ncamera = Lens([dict(t=0, look=(.6, 0, 1.9), high=5.6, turn=-8, up=8), dict(t=d, look=(.6, 0, 1.9), high=5.6, turn=8, up=8)])\n`;
const wardrobe = kept('hero.py') || await twice('costume', async () => {
  const want = `${brief}\n\nMake his costume and the running object. Answer with one block of code and nothing else, in this shape:\ntuft = False   # False when something covers the top of his head\ndef dress(h):\n    h.wear(thing, 'head')   # as many as you need, 'head' or 'body'\ndef prop():\n    ...\n    return group(...)\n\n` +
    "For 'head' the origin is the middle of his head, which is a ball 1.64 wide (x), 1.5 deep (y) and 1.5 tall (z), so its top is at z .75. His eyes are at z .12, y -.75, his brows at z .48, his ears stick out at x .9 and -.9. A hat sits from about z .45 up and must be wider than the head there (radius .85 or more), or it vanishes inside the wool; it never covers brows or eyes. For 'body' the origin is the ground between his feet: shoulders at z 1.46, neck at z 1.75 with a radius of .55, widest at z .8 with a radius of .7, and the front of the belly at y -.62. Keep his arms free. " +
    "Ready made, and good: scarf('#colour') for 'body', beanie('#colour') for 'head'. Use at least one thing you make yourself.\nprop() stands on z = 0 with its middle over the origin, 1 to 2.4 tall, made with care from ten or more parts, for it is seen very close. It is called several times, so it takes nothing and returns a fresh one.";
  fs.writeFileSync(file('hero.py'), code(await see('dress', want, [])));
  const old = { s: kept('scene-1.py'), r: kept('scene-1.report.json') }; let now = kept('hero.py'), rep;
  for (let n = 0; n < 4; n++) {
    fs.writeFileSync(file('hero.py'), now); fs.writeFileSync(file('scene-1.py'), stand); rep = await shoot(0, true); log(`costume made${rep.error ? `: ${rep.error}` : ''}`);
    if (!rep.error) fs.copyFileSync(file('scene-1.jpg'), file('hero.jpg'));
    if (!rep.error && n) break;
    const [next, k] = patch(now, await see('reset', `${want}\n\n${rep.error ? `Your code does not run: ${rep.error}.` : 'The picture shows him from three sides, with the running object beside him and a half-size one in his hand. Look hard, as the puppet maker: does the costume sit on him and not float or sink, can you see his whole face, does it read at thumb size, is the object recognisable at once and lovely?'} ${EDITS}\n\n${now}`, rep.error ? [] : [file('hero.jpg')])); log(`costume: ${k} corrections`); if (!k && !rep.error) break; now = next;
  }
  for (const x of ['scene-1.py', 'scene-1.report.json']) fs.rmSync(file(x), { force: true });
  if (old.s) fs.writeFileSync(file('scene-1.py'), old.s);
  if (rep.error) { fs.rmSync(file('hero.py')); throw new Error(rep.error); }
  return kept('hero.py');
});
if (process.env.ONLY === 'hero') process.exit(0);

// 2. every set at once
const fine = (rep) => !rep.error && !rep.bad.length;
async function set(i, note) {
  const x = story.scenes[i], name = `scene-${i + 1}.py`, d = long[i]; if (kept(name) && json(`scene-${i + 1}.report.json`)?.ev !== undefined && kept(`scene-${i + 1}.jpg`) && !note) return;
  const words = tl.lines[i].words ? ` Words land at: ${tl.lines[i].words.map(([w, a]) => `${w} ${(a - from[i]).toFixed(2)}`).join(', ')}.` : '';
  const want = `${brief}\n\nHis costume and prop() are made, like this:\n${wardrobe}\n\nBuild scene ${i + 1} of ${N}, ${d.toFixed(2)} seconds long. Voice: "${x.say}"${words}\nWe see: ${x.see}\nMotion: ${x.move}\n\nAnswer with one block of code and nothing else. Build in this order: the floor and the place behind, the big thing of the scene from many parts, the crowd of small particular things around it, something large and close at one edge, what moves, the hero's acting on the words, the light, the camera.`;
  const had = !note && kept(name); let now = kept(name) || code(await see('set', want, [])), best = null, rep = null;
  for (let n = 0; n < 5; n++) {
    fs.writeFileSync(file(name), now); rep = (n || !note) ? await shoot(i) : json(`scene-${i + 1}.report.json`); if (n || !note) log(`set ${i + 1}: ${rep.error || `${rep.things} things in ${rep.seconds} s${rep.bad.length ? `, ${rep.bad.join('; ')}` : ', all in order'}`}`);
    if (!rep.error && (!best || rep.bad.length <= best.rep.bad.length)) best = { now, rep };
    if ((n || had) && fine(rep)) break;
    const why = rep.error ? `Your code does not run: ${rep.error}.` : `${rep.blind ? 'No picture was taken yet, because measuring already shows faults.' : 'The picture shows your set at the start, the middle and the end.'} Measured: ${rep.say.join('. ')}.\nWhere each thing landed, by the line of your code that made it (the picture is 1080 wide and 1920 tall, x from the left, y from the top; for a loop, the largest of them):\n${(rep.chart || []).join('\n')}\n${rep.unseen?.length ? `Never in the picture at all, so wasted or in the wrong place: lines ${rep.unseen.join(', ')}.\n` : ''}${rep.bad.length ? ` Wrong: ${rep.bad.join('; ')}.` : ''}${note && !n ? ` The art director says: ${note}.` : ''} Look hard. Would a stranger believe it is a photograph of a real little set, is the joke clear in one glance without sound, is the thing the line is about plain to see and standing on something, is the place full, does anything float, cut through something else, or block the view? Use the numbers to work out where to move things and the camera. Put right what is wrong first, then make the weakest part better.`;
    const [next, k] = patch(now, await see('reset', `${want}\n\n${why} ${EDITS}\n\n${now}`, rep.error || rep.blind ? [] : [file(`scene-${i + 1}.jpg`)])); log(`set ${i + 1}: ${k} corrections`);
    if (!k) { if (fine(rep)) break; continue; } now = next;
  }
  if (!best) throw new Error(rep.error);
  if (best.now !== now || rep.error || rep.blind) { fs.writeFileSync(file(name), best.now); rep = await shoot(i, true); }
  if (rep.error) throw new Error(rep.error);
  if (rep.bad.length) log(`set ${i + 1} kept with: ${rep.bad.join('; ')}`);
}
// a set that was good enough to be judged is never lost: when a correction fails, the earlier one stays
async function better(i, note) {
  const names = ['py', 'report.json', 'jpg'].map((x) => file(`scene-${i + 1}.${x}`)), was = names.map((f) => fs.readFileSync(f));
  try { await set(i, note); } catch (e) { if (e instanceof BudgetError) throw e; names.forEach((f, k) => fs.writeFileSync(f, was[k])); log(`set ${i + 1}: ${e.message}, so the earlier one stays`); }
}
const all = async (notes) => { const ends = await Promise.allSettled(story.scenes.map((_, i) => (notes && !notes[i + 1] ? null : (notes ? better(i, notes[i + 1]) : twice(`set ${i + 1}`, () => set(i)))))); const bad = ends.map((e, i) => e.status === 'rejected' && `set ${i + 1}: ${e.reason.message}`).filter(Boolean); if (bad.length) throw new Error(bad.join('\n')); };

// 3. the art director sees them side by side, before the slow and expensive photography
const o = (p) => ({ type: 'object', properties: p, required: Object.keys(p), additionalProperties: false });
const schema = o({ problems: { type: 'array', items: o({ scene: { type: 'integer' }, what: { type: 'string' }, grade: { type: 'string', enum: ['broken', 'weak', 'taste'] } }) } });
async function judge(n) {
  const last = n > 0;
  const { problems } = JSON.parse(await see('look', `${brief}\n\nThose are all ${N} sets of this film, three moments of each. You are its art director, and hard to please. The title is added later over the top of scene 1, and captions between 72 and 81 percent of the way down every picture. Say what to change, at most three things a scene, each an exact instruction to the maker (which thing, where to, how big, which colour, when). Grade each:\n` +
    'broken: an ordinary viewer would think the video is faulty or look away. His face hidden or cut off, a thing floating or cutting through another, a picture nobody could make sense of, writing that cannot be read or spills off its object, a bare or nearly empty set, something that reads as a weapon or as offensive, or a name, place, date or number in the picture that the film does not give.\n' +
    'weak: it works but is not good enough. The joke unclear with the sound off, nothing changing between the three moments, the main thing small or dull, flat light, two scenes that look alike, things that look like computer boxes and not like real objects.\ntaste: anything smaller. A scene that is right needs no entry.' + (last ? '\nThese have been corrected already and are photographed next. Grade broken only what an ordinary viewer would notice within two seconds on a phone and take for a fault.' : ''), story.scenes.map((_, i) => file(`scene-${i + 1}.jpg`)), schema));
  const notes = {}; for (const p of problems) { log(`${p.grade}: scene ${p.scene}: ${p.what}`); if (p.grade === 'broken' || (p.grade === 'weak' && (n < 1 || problems.some((q) => q.scene === p.scene && q.grade === 'broken')))) notes[p.scene] = [notes[p.scene], p.what].filter(Boolean).join('; '); } return notes;
}
try {
  await all();
  // two rounds: after that the changes stop making it better
  for (let n = json('looked.json')?.n || 0; n < 2 && !json('looked.json')?.done; n++) { const notes = await judge(n); if (!Object.keys(notes).length) { fs.writeFileSync(file('looked.json'), JSON.stringify({ n, done: true })); break; } fs.writeFileSync(file('looked.json'), JSON.stringify({ n: n + 1 })); await all(notes); }
} catch (e) { console.error(e.message); process.exitCode = 1; }
log(`${spent.length} answers, ${spent.reduce((a, r) => a + (r.output || 0), 0)} tokens written, $${spent.reduce((a, r) => a + r.usd, 0).toFixed(2)}`);
