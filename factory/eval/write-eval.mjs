#!/usr/bin/env node
// Script + fact check + scene spec for given topics on one model, no voice and
// no render. Answers through `claude -p` unless MEDIAMONKEY_LLM=api.
//
//   node factory/eval/write-eval.mjs --model claude-haiku-5-5 "topic" ["topic" ...]
//
// Without --model every job uses its model from config.json.
// Saves out/eval/<model>/<slug>/result.json. Costs are API list prices.

import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

process.env.MEDIAMONKEY_LLM ||= 'cli';
const { configureLLM } = await import('../llm.mjs');
const { writeScript, slugify } = await import('../script.mjs');
const { writeScenes, loadArt } = await import('../explainer/scenes.mjs');
const { saveJson } = await import('../state.mjs');

const ROOT = path.join(path.dirname(fileURLToPath(import.meta.url)), '..', '..');
const CONFIG = JSON.parse(fs.readFileSync(path.join(ROOT, 'factory', 'config.json'), 'utf8'));

const argv = process.argv.slice(2);
const at = argv.indexOf('--model');
const model = at >= 0 ? argv.splice(at, 2)[1] : 'config'; // 'config': each job on its own configured model
const eat = argv.indexOf('--script-effort');
const scriptEffort = eat >= 0 ? argv.splice(eat, 2)[1] : null;
if (!argv.length) throw new Error('usage: write-eval.mjs [--model <id>] "topic" ...');

for (const topic of argv) {
  const calls = [];
  const lines = [];
  const log = (s) => { lines.push(s); console.log(s); };
  configureLLM({ ...(model === 'config' ? {} : { model }), onCall: (r) => calls.push(r), ...(scriptEffort ? { effort: { script: scriptEffort } } : {}) });
  const t0 = Date.now();
  const out = { model, topic };
  try {
    out.script = await writeScript(topic, { log, length: 'deep' });
    out.scenes = await writeScenes(topic, out.script, {
      beatDurations: out.script.beats.map((b) => b.text.split(/\s+/).length / CONFIG.wordsPerSecond),
      episode: 'THE PROD MONKEY', handle: CONFIG.handle || '', theme: '', art: loadArt(), log,
    });
  } catch (e) {
    out.error = e.message;
    log(`  failed: ${e.message}`);
  }
  const total = (k) => calls.reduce((a, c) => a + c[k], 0);
  out.totals = {
    scriptAttempts: lines.filter((l) => /script attempt \d+ rejected|script ok on attempt/.test(l)).length,
    sceneFailures: lines.filter((l) => /scenes: .*failed/.test(l)).length,
    calls: calls.length, input: total('input'), output: total('output'), cacheRead: total('cacheRead'),
    cacheWrite: total('cacheWrite'), searches: total('searches'), usd: +total('usd').toFixed(4),
    seconds: Math.round((Date.now() - t0) / 1000),
  };
  out.calls = calls;
  out.log = lines;
  const file = path.join(ROOT, 'out', 'eval', scriptEffort ? `${model}-script-${scriptEffort}` : model, slugify(topic), 'result.json');
  saveJson(file, out);
  console.log(`saved ${file}\n${JSON.stringify(out.totals)}`);
}
