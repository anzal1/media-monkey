/*
 * state.mjs — the channel's memory, kept on the reels branch at
 * state/history.json because out/ never survives a CI run.
 *
 * Two jobs write it (render records the topic, publish records the Instagram
 * id hours later), so nobody overwrites the file wholesale. Each writer takes
 * the copy currently on the branch and upserts only its own entry, keyed by
 * slug, which makes a retry after a lost push race safe to repeat.
 *
 * The API spend ledger lives beside it, at state/spend.json, keyed by run id:
 * { "<run>": [ {date, run, label, model, tokens..., usd} ] }. The repo is
 * public, so it holds nothing else.
 *
 *   node factory/state.mjs upsert <branchCopy> <localHistory> <slug> [k=v ...]
 *   node factory/state.mjs set    <branchCopy> <slug> k=v [k=v ...]
 *   node factory/state.mjs ledger-load <out>                    (after git fetch)
 *   node factory/state.mjs ledger-save <branchCopy> <local> <run>
 */
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';

export const ledgerFile = (override) => override || process.env.MEDIAMONKEY_LEDGER
  || path.join(path.dirname(fileURLToPath(import.meta.url)), '..', 'out', 'spend.json');

function parseLedger(text) {
  const v = JSON.parse(text);
  const ok = v && typeof v === 'object' && !Array.isArray(v) && Object.values(v).every((rows) =>
    Array.isArray(rows) && rows.every((r) => r && typeof r.date === 'string' && Number.isFinite(r.usd)));
  if (!ok) throw new Error('not a spend ledger');
  return v;
}

/** A missing file is an empty ledger (unless required); anything unreadable throws. */
export function loadLedger(file, { required = false } = {}) {
  let text;
  try { text = fs.readFileSync(file, 'utf8'); }
  catch (e) {
    if (e.code === 'ENOENT' && !required) return {};
    throw e;
  }
  return parseLedger(text);
}

/** The ledger on the reels branch. Throws if the branch cannot be read. */
export function branchLedger({ ref = 'origin/reels', cwd = process.cwd() } = {}) {
  const git = (...args) => execFileSync('git', args, { cwd, encoding: 'utf8', stdio: ['ignore', 'pipe', 'pipe'], maxBuffer: 1 << 26 });
  if (!git('ls-tree', ref, '--', 'state/spend.json').trim()) return {};
  return parseLedger(git('show', `${ref}:state/spend.json`));
}

/** This run's rows replace its own on the branch copy; other runs stay. */
export const mergeLedger = (branch, local, run) => (local[run] ? { ...branch, [run]: local[run] } : branch);

export function saveJson(file, value) {
  fs.mkdirSync(path.dirname(file), { recursive: true });
  fs.writeFileSync(`${file}.tmp`, JSON.stringify(value, null, 1) + '\n');
  fs.renameSync(`${file}.tmp`, file);
}

const read = (f) => { try { return JSON.parse(fs.readFileSync(f, 'utf8')); } catch { return []; } };
const kv = (pairs) => Object.fromEntries(pairs.filter((p) => p.includes('=')).map((p) => {
  const i = p.indexOf('=');
  const v = p.slice(i + 1);
  return [p.slice(0, i), v === '' ? null : v];
}));

function main([cmd, target, ...rest]) {
  if (cmd === 'begun') {      // a film was started: nobody takes its subject again, even if it never gets finished
    const { slug, topic, hook, lane } = JSON.parse(fs.readFileSync(rest[0], 'utf8')); saveJson(target, [...read(target).filter((x) => x.slug !== slug), { slug, topic, hook, lane }].slice(-60));
    return;
  }
  if (cmd === 'ledger-load') {
    const ledger = branchLedger();
    saveJson(target, ledger);
    console.log(`ledger: ${Object.keys(ledger).length} runs on the branch`);
    return;
  }
  if (cmd === 'ledger-save') {
    const [local, run] = rest;
    const merged = mergeLedger(loadLedger(target), loadLedger(local, { required: true }), run);
    if (Object.keys(merged).length) saveJson(target, merged);
    console.log(`ledger: saved run ${run} (${merged[run]?.length || 0} calls)`);
    return;
  }
  const state = read(target);
  if (cmd === 'upsert') {
    const [local, slug, ...pairs] = rest;
    const mine = read(local).filter((h) => h.slug === slug).pop();
    if (!mine) { console.error(`no entry for ${slug} in ${local}`); process.exit(1); }
    const entry = { ...mine, ...kv(pairs) };
    const i = state.findIndex((h) => h.slug === slug);
    if (i >= 0) state[i] = { ...state[i], ...entry }; else state.push(entry);
  } else if (cmd === 'set') {
    const [slug, ...pairs] = rest;
    const i = state.findIndex((h) => h.slug === slug);
    if (i < 0) { console.error(`no entry for ${slug} on the branch`); process.exit(1); }
    state[i] = { ...state[i], ...kv(pairs) };
  } else {
    console.error('usage: state.mjs upsert|set|ledger-load|ledger-save ...');
    process.exit(2);
  }
  fs.writeFileSync(target, JSON.stringify(state, null, 2) + '\n');
  console.log(`state: ${cmd} ${cmd === 'upsert' ? rest[1] : rest[0]} (${state.length} entries)`);
}

if (import.meta.url === `file://${process.argv[1]}`) main(process.argv.slice(2));
