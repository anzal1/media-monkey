// The one place the factory talks to Claude. Every caller goes through ask(),
// so the spending cap and the spend ledger cannot be walked around.
// On GitHub it signs in without a key: the run proves who it is with its own
// short-lived GitHub token (workload identity). On a laptop it uses
// ANTHROPIC_API_KEY from the environment or .env, never a flag, never printed.
//
// MEDIAMONKEY_LLM=cli answers through the local `claude -p` instead (no key,
// used by factory/eval/). No cap and no ledger file there: it spends the
// owner's plan, not API money.

import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { spawn } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import Anthropic from '@anthropic-ai/sdk';
import { loadLedger, ledgerFile, saveJson } from './state.mjs';

const HERE = path.dirname(fileURLToPath(import.meta.url));
const ROOT = path.resolve(HERE, '..');
const CONFIG = JSON.parse(fs.readFileSync(path.join(HERE, 'config.json'), 'utf8'));
export const DEFAULT_MODEL = 'claude-sonnet-5-6';

let loaded = false;
export function loadEnv() {
  if (loaded) return;
  loaded = true;
  const file = path.join(ROOT, '.env');
  if (!fs.existsSync(file)) return;
  for (const line of fs.readFileSync(file, 'utf8').split('\n')) {
    const m = /^\s*([A-Z0-9_]+)\s*=\s*(.*)\s*$/.exec(line);
    if (!m) continue;
    const val = m[2].replace(/^["']|["']$/g, '');
    if (!process.env[m[1]]) process.env[m[1]] = val;
  }
}

/** The run must stop and post nothing. No retry loop or fallback may catch it. */
export class BudgetError extends Error {
  constructor(message) { super(message); this.name = 'BudgetError'; }
}

// USD per million tokens. A model that is not here does not run.
const PRICES = {
  'claude-haiku-5-5': { in: 0.10, out: 0.50, read: 0.01, long: { over: 100_000, in: 0.50, out: 2.50, read: 0.05 } },
  'claude-sonnet-5-6': { in: 2, out: 10, read: 0.10 },
  'claude-sonnet-5-5': { in: 2, out: 10, read: 0.10 },
  'claude-opus-5-6': { in: 4, out: 20, read: 0.20 },
  'claude-opus-5-5': { in: 4, out: 20, read: 0.20 },
};
const SEARCH_USD = 10 / 1000;

function priceOf(model, promptTokens) {
  const p = PRICES[model];
  if (!p) throw new BudgetError(`no price for model "${model}", refusing to run it`);
  return p.long && promptTokens > p.long.over ? p.long : p;
}

/** Token and search counts from an API usage object. */
function countsOf(u = {}) {
  return {
    input: u.input_tokens || 0,
    output: u.output_tokens || 0,
    cacheWrite: u.cache_creation_input_tokens || 0,
    cacheRead: u.cache_read_input_tokens || 0,
    searches: u.server_tool_use?.web_search_requests || 0,
  };
}

export function costOf(model, usage) {
  const c = countsOf(usage);
  const p = priceOf(model, c.input + c.cacheWrite + c.cacheRead);
  return (c.input * p.in + c.cacheWrite * p.in * 1.25 + c.cacheRead * p.read + c.output * p.out) / 1e6
    + c.searches * SEARCH_USD;
}

// A generous ceiling for one request: two bytes a token for what we send, a
// full max_tokens back, and every allowed search both billed and read.
// A picture is billed by its size in pixels, never by its bytes: under 5,000 tokens at the largest.
const TOKENS_PER_SEARCH = 30_000;
const TOKENS_PER_IMAGE = 6000;
export function worstCase(model, body, maxSearches) {
  let images = 0;
  const text = JSON.stringify(body, (k, v) => (v?.type === 'image' ? (images++, 'image') : v));
  const input = Math.ceil(Buffer.byteLength(text) / 2) + images * TOKENS_PER_IMAGE + 2000 + maxSearches * TOKENS_PER_SEARCH;
  const p = priceOf(model, input);
  return (input * p.in * 1.25 + body.max_tokens * p.out) / 1e6 + maxSearches * SEARCH_USD;
}

let settings = {};
/** Tests and the eval swap the client, caps, ledger or model here. No argument resets. */
export function configureLLM(next) { settings = next ? { ...settings, ...next } : {}; }

const localRun = `local-${Date.now().toString(36)}-${process.pid}`;
const runId = () => settings.runId || process.env.MEDIAMONKEY_RUN_ID || localRun;
const today = () => new Date().toISOString().slice(0, 10);

function readLedger(file) {
  try { return loadLedger(file, { required: Boolean(process.env.GITHUB_ACTIONS) }); }
  catch (e) { throw new BudgetError(`cannot read the spend ledger: ${e.message}`); }
}

/** Is there room today and this month for something that costs about this much? Asked before starting, so nothing stops halfway. */
export function room(usd) {
  try { checkBudget(ledgerFile(settings.ledger), usd, 'a whole film'); return true; } catch (e) { console.log(e.message); return false; }
}

function checkBudget(file, estimate, label) {
  const budget = settings.budget || CONFIG.budget;
  const ledger = readLedger(file);
  const all = Object.values(ledger).flat();
  const sum = (rows) => rows.reduce((a, r) => a + r.usd, 0);
  const day = today();
  for (const [name, spent, cap] of [
    ['run', sum(ledger[runId()] || []), budget?.perRunUsd],
    ['day', sum(all.filter((r) => r.date === day)), budget?.dailyUsd],
    ['month', sum(all.filter((r) => r.date.startsWith(day.slice(0, 7)))), budget?.monthlyUsd],
  ]) {
    if (!(spent + estimate <= cap)) {
      throw new BudgetError(`${name} budget: spent $${spent.toFixed(3)} + up to $${estimate.toFixed(3)} ` +
        `for "${label}" would pass the $${cap} cap`);
    }
  }
}

function record(file, entry, { quiet } = {}) {
  const row = { date: today(), run: runId(), ...entry, usd: +entry.usd.toFixed(6) };
  if (!quiet) settings.onCall?.(row);
  if (!file) return;
  const ledger = readLedger(file);
  (ledger[row.run] ||= []).push(row);
  try { saveJson(file, ledger); }
  catch (e) { throw new BudgetError(`cannot write the spend ledger: ${e.message}`); }
}

/** True when this run can sign in with its own GitHub identity. */
export function keyless(env = process.env) {
  return Boolean(env.ANTHROPIC_FEDERATION_RULE_ID && env.ANTHROPIC_ORGANIZATION_ID
    && env.ANTHROPIC_IDENTITY_TOKEN_FILE && env.ACTIONS_ID_TOKEN_REQUEST_URL);
}

/** GitHub's token lasts about five minutes, so write a new one before each request. */
export async function freshIdentity(env = process.env, get = fetch) {
  if (env.ANTHROPIC_API_KEY || !keyless(env)) return false;
  const res = await get(`${env.ACTIONS_ID_TOKEN_REQUEST_URL}&audience=https://api.anthropic.com`,
    { headers: { Authorization: `Bearer ${env.ACTIONS_ID_TOKEN_REQUEST_TOKEN}` } });
  const token = res.ok && (await res.json()).value;
  if (!token) throw new Error(`GitHub gave no identity token (${res.status}): the job needs "id-token: write"`);
  fs.writeFileSync(env.ANTHROPIC_IDENTITY_TOKEN_FILE, token, { mode: 0o600 });
  return true;
}

let realClient = null;
function client() {
  if (settings.client) return settings.client;
  if (!realClient) {
    loadEnv();
    const key = process.env.ANTHROPIC_API_KEY;
    // an unset GitHub secret arrives as "", which must not count as a key
    if (!key) delete process.env.ANTHROPIC_API_KEY;
    if (!key && !keyless()) throw new Error('No Claude sign-in: set ANTHROPIC_API_KEY in mediamonkey/.env, or the ANTHROPIC_* identity variables on GitHub');
    // no SDK retries: a retry must pass the budget check like any other call
    realClient = new Anthropic({ ...(key ? { apiKey: key } : {}), maxRetries: 0, timeout: 300_000 });
  }
  return realClient;
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
const RETRIABLE = new Set([429, 500, 502, 503, 529]);

/** One request, budget checked before and billed after. */
async function send(body, label, maxSearches) {
  const file = ledgerFile(settings.ledger);
  const api = client();
  if (api === realClient) await freshIdentity();
  for (let tries = 1; ; tries++) {
    const estimate = worstCase(body.model, body, maxSearches);
    checkBudget(file, estimate, label);
    let res;
    try {
      res = await api.messages.stream(body).finalMessage();
    } catch (e) {
      // an HTTP error status bills nothing; a dropped or timed out request
      // may have been billed in full, so book the ceiling
      if (!e.status) record(file, { label: `${label} (no usage, ceiling)`, model: body.model, ...countsOf(), usd: estimate });
      if (RETRIABLE.has(e.status) && tries < 3) { await (settings.sleep || sleep)(tries * 5000); continue; }
      throw new Error(`claude ${e.status || 'connection'}: ${String(e.message).slice(0, 300)}`);
    }
    record(file, { label, model: body.model, ...countsOf(res.usage), usd: costOf(body.model, res.usage) });
    return res;
  }
}

// ---------- the overnight queue: the same answers at half price, usually within the hour ----------
const BATCH = 0.5, GATHER_MS = 15_000, POLL_MS = 20_000;
let waiting = [], gathering = null;

/** Questions asked close together travel as one batch. */
function sendBatched(body, label) {
  return new Promise((resolve, reject) => {
    waiting.push({ body, label, resolve, reject });
    clearTimeout(gathering);
    gathering = setTimeout(() => { const jobs = waiting; waiting = []; runBatch(jobs).catch((e) => jobs.forEach((j) => j.reject(e))); }, settings.gatherMs ?? GATHER_MS);
  });
}

async function runBatch(jobs) {
  const file = ledgerFile(settings.ledger), api = client(), nap = settings.sleep || sleep;
  const sign = () => (api === realClient ? freshIdentity() : null);
  const costs = jobs.map((j) => worstCase(j.body.model, j.body, 0) * BATCH), most = costs.reduce((a, b) => a + b, 0);
  checkBudget(file, most, jobs.map((j) => j.label).join(', '));
  await sign();
  // booked in full before it is sent, and replaced by the real cost when the answers arrive
  const open = `open batch ${Date.now().toString(36)}`;
  record(file, { label: open, model: jobs[0].body.model, ...countsOf(), usd: most }, { quiet: true });
  let batch;
  for (let tries = 1; !batch; tries++) {
    try { batch = await api.messages.batches.create({ requests: jobs.map((j, i) => ({ custom_id: `q${i}`, params: j.body })) }); }
    catch (e) {
      if (RETRIABLE.has(e.status) && tries < 4) { await nap(tries * 10_000); await sign(); continue; }
      if (e.status) forget(file, open);      // refused, so nothing was billed
      throw new Error(`claude batch ${e.status || 'connection'}: ${String(e.message).slice(0, 300)}`);
    }
  }
  for (let missed = 0; batch.processing_status !== 'ended';) {
    await nap(POLL_MS);
    try { await sign(); batch = await api.messages.batches.retrieve(batch.id); missed = 0; }
    catch (e) { if (++missed > 15) throw new Error(`claude batch ${batch.id} cannot be read: ${e.message}`); }
  }
  const got = new Map();
  for (let tries = 1; got.size < jobs.length; tries++) {
    try { await sign(); for await (const r of await api.messages.batches.results(batch.id)) got.set(r.custom_id, r.result); break; }
    catch (e) { if (tries === 5) throw new Error(`claude batch ${batch.id} gave no results: ${e.message}`); await nap(POLL_MS); }
  }
  forget(file, open);
  jobs.forEach((j, i) => {
    const r = got.get(`q${i}`);
    if (r?.type === 'succeeded') {
      record(file, { label: j.label, model: j.body.model, batch: true, ...countsOf(r.message.usage), usd: costOf(j.body.model, r.message.usage) * BATCH });
      j.resolve(r.message);
    } else j.reject(new Error(`claude batch: "${j.label}" ${r?.type || 'missing'} ${JSON.stringify(r?.error?.error?.message || r?.error || '').slice(0, 200)}`));
  });
}

function forget(file, label) {
  const ledger = readLedger(file), rows = ledger[runId()];
  if (rows) { ledger[runId()] = rows.filter((r) => r.label !== label); saveJson(file, ledger); }
}

/** Text blocks split by citations join back up; a tool call in between is a line break. */
function textOf(content) {
  let out = '';
  for (const b of content) {
    if (b.type === 'text') out += b.text;
    else if (out && !out.endsWith('\n')) out += '\n';
  }
  return out.trim();
}

async function askApi({ label, prompt, system, schema, search, maxTokens, effort, model, batch }) {
  const maxUses = search ? search.maxUses : 0;
  const messages = [{ role: 'user', content: prompt }];
  let used = 0;
  let container;
  let text = [];
  for (let turn = 0; turn < 5; turn++) {
    const left = Math.max(1, maxUses - used);
    const body = {
      model,
      max_tokens: maxTokens,
      messages: [...messages],
      ...(system ? { system: [{ type: 'text', text: system, ...(batch ? {} : { cache_control: { type: 'ephemeral' } }) }] } : {}),
      output_config: { effort, ...(schema ? { format: { type: 'json_schema', schema } } : {}) },
      // direct calls only: predictable billing and the same on every model
      ...(search ? { tools: [{ type: 'web_search_20260318', name: 'web_search', max_uses: left, allowed_callers: ['direct'] }] } : {}),
      ...(container ? { container } : {}),
    };
    const res = batch ? await sendBatched(body, label) : await send(body, label, search ? left : 0);
    used += res.usage?.server_tool_use?.web_search_requests || 0;
    container = res.container?.id || container;
    text = text.concat(res.content);
    if (res.stop_reason === 'pause_turn') {
      messages.push({ role: 'assistant', content: res.content });
      continue;
    }
    if (res.stop_reason !== 'end_turn' && res.stop_reason !== 'stop_sequence') {
      throw new Error(`claude stopped early (${res.stop_reason}) on "${label}"`);
    }
    const out = textOf(text);
    if (!out) throw new Error(`claude returned no text on "${label}"`);
    if (search?.required && !used) throw new Error(`claude answered "${label}" without searching`);
    return out;
  }
  throw new Error(`claude kept pausing on "${label}"`);
}

function claude(args, input, env) {
  return new Promise((resolve, reject) => {
    const child = spawn('claude', args, { env, cwd: os.tmpdir(), timeout: Number(process.env.CLI_TIMEOUT || 600_000) });
    let out = '';
    let err = '';
    child.stdout.on('data', (d) => { out += d; });
    child.stderr.on('data', (d) => { err += d; });
    child.on('error', reject);
    child.on('close', (code) => {
      try { resolve(JSON.parse(out)); }
      catch { reject(new Error(`claude -p exit ${code}: ${(err || out).slice(0, 300)}`)); }
    });
    child.stdin.end(input);
  });
}

async function askCli({ label, prompt, system, schema, search, effort, model }) {
  priceOf(model, 0);
  const env = { ...process.env };
  delete env.CLAUDECODE;
  delete env.ANTHROPIC_API_KEY;
  const res = await claude([
    '-p', '--output-format', 'json', '--model', model, '--effort', effort,
    '--system-prompt', system || 'You are a helpful assistant. Do exactly what the message asks.',
    '--tools', search ? 'WebSearch' : '', ...(search ? ['--allowedTools', 'WebSearch'] : []),
    ...(schema ? ['--json-schema', JSON.stringify(schema)] : []),
    '--no-session-persistence', '--safe-mode',
  ], prompt, env);
  // modelUsage covers every model the CLI used, the search helper included.
  // It can answer with another model (an organisation restriction does that
  // silently), which would put one model's numbers under another's name.
  const served = Object.keys(res.modelUsage || {});
  if (served.length && !served.some((k) => k.startsWith(model))) {
    throw new BudgetError(`claude -p answered with ${served.join(', ')} instead of ${model}`);
  }
  for (const [name, u] of Object.entries(res.modelUsage || {})) {
    const usage = {
      input_tokens: u.inputTokens, output_tokens: u.outputTokens,
      cache_creation_input_tokens: u.cacheCreationInputTokens, cache_read_input_tokens: u.cacheReadInputTokens,
      server_tool_use: { web_search_requests: u.webSearchRequests },
    };
    const known = Object.keys(PRICES).find((k) => name.startsWith(k));
    record(null, {
      label, model: name, turns: res.num_turns, ...countsOf(usage),
      usd: known ? costOf(known, usage) : u.costUSD || 0,
    });
  }
  if (res.is_error) throw new Error(`claude -p failed on "${label}": ${String(res.result || res.subtype).slice(0, 300)}`);
  if (res.stop_reason === 'refusal' || res.stop_reason === 'max_tokens') {
    throw new Error(`claude stopped early (${res.stop_reason}) on "${label}"`);
  }
  if (search?.required && !Object.values(res.modelUsage || {}).some((u) => u.webSearchRequests)) {
    throw new Error(`claude answered "${label}" without searching`);
  }
  const out = res.structured_output ? JSON.stringify(res.structured_output) : String(res.result || '').trim();
  if (!out) throw new Error(`claude returned no text on "${label}"`);
  return out;
}

/**
 * One question to Claude.
 * @param {object} o
 * @param {string} o.label      job name; model, effort and maxTokens come from config llm.<label>
 * @param {string} o.prompt     user turn
 * @param {string} [o.system]   system prompt, cached
 * @param {object} [o.schema]   JSON schema the reply must match
 * @param {object|boolean} [o.search]  web search, { maxUses, required }; required fails an answer that never searched
 * @param {boolean} [o.batch]  half price, answered when Claude has room: minutes, sometimes an hour. Not with search.
 * @returns {Promise<string>} the model's text
 */
export async function ask(o) {
  const job = CONFIG.llm?.[o.label] || {};
  const call = {
    ...o,
    model: settings.model || o.model || job.model || DEFAULT_MODEL,
    effort: settings.effort?.[o.label] || o.effort || job.effort || 'medium',
    maxTokens: o.maxTokens || job.maxTokens || 8000,
    search: o.search ? { maxUses: o.search.maxUses || job.maxSearches || 3, required: Boolean(o.search.required) } : null,
  };
  return process.env.MEDIAMONKEY_LLM === 'cli' ? askCli(call) : askApi(call);
}
