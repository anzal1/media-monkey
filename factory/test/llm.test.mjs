// No network: a fake client stands in for the SDK.
import { test, beforeEach } from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { execFileSync } from 'node:child_process';

const dir = fs.mkdtempSync(path.join(os.tmpdir(), 'mm-test-'));
process.env.MEDIAMONKEY_HISTORY = path.join(dir, 'history.json');
delete process.env.MEDIAMONKEY_LLM;
delete process.env.GITHUB_ACTIONS;

const { ask, configureLLM, costOf, worstCase, BudgetError, freshIdentity } = await import('../llm.mjs');
const { loadLedger, branchLedger, mergeLedger } = await import('../state.mjs');
const { writeScript, factCheck, validate, FactCheckError } = await import('../script.mjs');
const { supplyTopics } = await import('../topics.mjs');
const { writeScenes } = await import('../explainer/scenes.mjs');

const usage = { input_tokens: 1000, output_tokens: 500 };
const reply = (text, extra = {}) => ({ stop_reason: 'end_turn', content: [{ type: 'text', text }], usage, ...extra });
/** answer(body) returns a response or throws; every request is kept. */
function fake(answer) {
  const sent = [];
  return { sent, messages: { stream: (body) => ({ finalMessage: async () => { sent.push(body); return answer(body); } }) } };
}
let n = 0;
const open = { perRunUsd: 100, dailyUsd: 100, monthlyUsd: 100 };
const broke = { perRunUsd: 0.0001, dailyUsd: 100, monthlyUsd: 100 };
function use(client, budget = open) {
  // pass null to run under the caps in config.json
  configureLLM();
  configureLLM({ client, budget, ledger: path.join(dir, `ledger-${++n}.json`), runId: 'r1', sleep: async () => {} });
  return client;
}
beforeEach(() => configureLLM());

test('cost counts tokens, cache, searches and the long haiku rate', () => {
  const u = { input_tokens: 1e6, output_tokens: 1e6, cache_creation_input_tokens: 1e6,
    cache_read_input_tokens: 1e6, server_tool_use: { web_search_requests: 3 } };
  assert.equal(+costOf('claude-sonnet-5-6', u).toFixed(4), 14.63);
  assert.equal(+costOf('claude-opus-5-6', u).toFixed(4), 29.23);
  assert.equal(+costOf('claude-haiku-5-5', { input_tokens: 100_000, output_tokens: 1000 }).toFixed(6), 0.0105);
  assert.equal(+costOf('claude-haiku-5-5', { input_tokens: 200_000, output_tokens: 1000 }).toFixed(6), 0.1025);
  assert.throws(() => costOf('claude-mystery', u), BudgetError);
});

test('the cap blocks a call before it is sent, per run, day and month', async () => {
  for (const key of ['perRunUsd', 'dailyUsd', 'monthlyUsd']) {
    const c = use(fake(() => reply('hi')), { ...open, [key]: 0.0001 });
    await assert.rejects(ask({ label: 'scenes', prompt: 'x' }), BudgetError);
    assert.equal(c.sent.length, 0);
  }
  const c = use(fake(() => reply('hi')));
  await assert.rejects(ask({ label: 'scenes', prompt: 'x', model: 'claude-mystery' }), BudgetError);
  assert.equal(c.sent.length, 0);
});

test('calls are booked, retries included, and a dropped request books the ceiling', async () => {
  let calls = 0;
  use(fake(() => {
    if (++calls === 1) throw Object.assign(new Error('busy'), { status: 529 });
    if (calls === 3) throw new Error('socket hang up');
    return reply('hi');
  }));
  const rows = [];
  configureLLM({ onCall: (r) => rows.push(r) });
  assert.equal(await ask({ label: 'scenes', prompt: 'x' }), 'hi');
  await assert.rejects(ask({ label: 'scenes', prompt: 'x' }), /connection/);
  assert.equal(rows.length, 2);
  assert.ok(rows[1].usd > rows[0].usd);
});

test('a paused turn is resumed and each request is billed', async () => {
  const c = use(fake(() => (c.sent.length === 1
    ? reply('a', { stop_reason: 'pause_turn' }) : reply('b'))));
  const rows = [];
  configureLLM({ onCall: (r) => rows.push(r) });
  assert.equal(await ask({ label: 'factCheck', prompt: 'x', search: true }), 'ab');
  assert.equal(rows.length, 2);
  assert.equal(c.sent[1].messages.length, 2);
});

test('BudgetError escapes script retries, the fact check, the topic fallback and scene planning', async (t) => {
  t.mock.method(globalThis, 'fetch', async () => { throw new Error('the fallback ran'); });
  const c = use(fake(() => reply('CLEAN')), broke);
  const script = { hook: 'h', beats: [{ text: 't', source: 's', headline: 'h' }] };
  await assert.rejects(writeScript('topic', {}), BudgetError);
  await assert.rejects(factCheck(script), BudgetError);
  await assert.rejects(supplyTopics(1, { category: null }), BudgetError);
  await assert.rejects(writeScenes('topic', script, {}), BudgetError);
  await assert.rejects(writeScenes('topic', script, { theme: 'diorama' }), BudgetError);
  assert.equal(c.sent.length, 0);
  assert.equal(globalThis.fetch.mock.callCount(), 0);
});

test('no usable fact check means no script, after two tries and without rewriting', async () => {
  const words = 'cache '.repeat(30).trim();
  const beats = Array.from({ length: 10 }, (_, i) => ({ text: `b${i} ${words}`, headline: `Step ${i}.`, accent: [], source: 'docs' }));
  const good = { hook: 'Your key just expired.', beats, cta: 'save this', caption: 'c', keyword: 'key', hashtags: [] };
  const c = use(fake((body) => (body.tools ? reply('', { stop_reason: 'refusal', content: [] }) : reply(JSON.stringify(good)))));
  await assert.rejects(writeScript('t', {}), FactCheckError);
  assert.equal(c.sent.filter((b) => b.tools).length, 2);
});

test('a missing ledger is empty, an unreadable one or branch stops the run', async () => {
  assert.deepEqual(loadLedger(path.join(dir, 'none.json')), {});
  const bad = path.join(dir, 'bad.json');
  fs.writeFileSync(bad, '[1');
  assert.throws(() => loadLedger(bad));
  const c = use(fake(() => reply('hi')));
  configureLLM({ ledger: bad });
  await assert.rejects(ask({ label: 'scenes', prompt: 'x' }), BudgetError);
  assert.equal(c.sent.length, 0);

  const repo = path.join(dir, 'repo');
  const git = (...a) => execFileSync('git', ['-C', repo, '-c', 'user.name=t', '-c', 'user.email=t@t', ...a], { stdio: 'pipe' });
  fs.mkdirSync(repo);
  git('init', '-q');
  git('commit', '-q', '--allow-empty', '-m', 'x');
  assert.deepEqual(branchLedger({ ref: 'HEAD', cwd: repo }), {});
  assert.throws(() => branchLedger({ ref: 'origin/reels', cwd: repo }));
});

test('two runs merge instead of overwriting', () => {
  const row = (usd) => [{ date: '2026-01-01', usd }];
  const afterA = mergeLedger({ old: row(1) }, { old: row(1), a: row(2) }, 'a');
  const afterB = mergeLedger(afterA, { old: row(1), b: row(3) }, 'b');
  assert.deepEqual(Object.keys(afterB).sort(), ['a', 'b', 'old']);
  assert.deepEqual(mergeLedger(afterB, {}, 'c'), afterB);
});

test('a headline cut from the beat ends in one full stop', () => {
  const tail = 'Then it writes every batch of rows into temporary files on the disk and reads them all back later, one pass at a time, until the join is done and the rows are sent on.';
  const beats = Array.from({ length: 10 }, (_, i) => ({ text: `Postgres does not stop. ${i} ${tail}`, accent: [], source: 'docs' }));
  const s = validate({ hook: 'Your join just spilled.', beats, cta: 'save this', caption: 'c' }, 't', 'en', { lenientLength: true });
  assert.equal(s.beats[0].headline, 'Postgres does not stop.');
});

// Token counts measured with write-eval (Haiku, the largest seen), priced at the
// configured models. Each reply must fit its max_tokens and the real caps.
const MEASURED = {
  topics: { input_tokens: 30_000, output_tokens: 3000, server_tool_use: { web_search_requests: 2 } }, // assumed, not measured
  script: { cache_creation_input_tokens: 6000, output_tokens: 10_846 },
  factCheck: { input_tokens: 31_132, cache_creation_input_tokens: 7786, output_tokens: 4822, server_tool_use: { web_search_requests: 2 } },
  repair: { cache_creation_input_tokens: 9000, output_tokens: 10_846 },
  scenes: { cache_creation_input_tokens: 7945, output_tokens: 5451 },
};

test('a normal run at measured sizes stays inside the configured caps', async () => {
  for (const [jobs, max] of [
    [['topics', 'script', 'factCheck', 'scenes', 'scenes', 'scenes'], {}],
    // a series episode (no topic search) whose facts needed a repair
    [['script', 'factCheck', 'repair', 'scenes', 'scenes', 'scenes'], {}],
    // the biggest script seen, at medium effort, still fits its limit
    [['script'], { script: 32_799 }],
  ]) {
    let job;
    const c = use(fake((body) => {
      assert.ok((max[job] || MEASURED[job].output_tokens) < body.max_tokens, `${job} would be cut off`);
      return reply('ok', { usage: MEASURED[job] });
    }), null);
    for (job of jobs) await ask({ label: job, prompt: 'x'.repeat(20_000), search: ['topics', 'factCheck'].includes(job) });
    assert.equal(c.sent.length, jobs.length);
  }
});

test('a replaced headline is a whole short sentence, not a cut one', () => {
  const tail = 'It goes in with the pending order before the first charge call, and every later retry of that same payment sends exactly the same value again to the server.';
  const beats = Array.from({ length: 10 }, (_, i) => ({ text: `Mint the key when the action starts, ${i} times over. Then save it. ${tail}`, headline: 'Zookeeper mints it.', accent: [], source: 'docs' }));
  const s = validate({ hook: 'A customer pays twice.', beats, cta: 'save this', caption: 'c' }, 't', 'en', { lenientLength: true });
  assert.equal(s.beats[0].headline, 'Then save it.');
});

test('a fact check that never searched does not count as clean', async () => {
  const c = use(fake(() => reply('CLEAN')));
  await assert.rejects(factCheck({ hook: 'h', beats: [{ text: 't', source: 's' }] }), FactCheckError);
  assert.equal(c.sent.length, 2);
});

test('on GitHub it signs in with the run\'s own identity; a key, or a laptop, skips that', async () => {
  const file = path.join(dir, 'identity');
  const env = { ANTHROPIC_FEDERATION_RULE_ID: 'r', ANTHROPIC_ORGANIZATION_ID: 'o', ANTHROPIC_IDENTITY_TOKEN_FILE: file,
    ACTIONS_ID_TOKEN_REQUEST_URL: 'https://gh.test/t?v=1', ACTIONS_ID_TOKEN_REQUEST_TOKEN: 'req' };
  const asked = [];
  const get = async (url, opts) => { asked.push([url, opts.headers.Authorization]); return { ok: true, status: 200, json: async () => ({ value: 'jwt' }) }; };
  assert.equal(await freshIdentity(env, get), true);
  assert.equal(fs.readFileSync(file, 'utf8'), 'jwt');
  assert.deepEqual(asked, [['https://gh.test/t?v=1&audience=https://api.anthropic.com', 'Bearer req']]);
  assert.equal(await freshIdentity({ ...env, ANTHROPIC_API_KEY: 'k' }, get), false);
  assert.equal(await freshIdentity({}, get), false);
  assert.equal(asked.length, 1);
  await assert.rejects(freshIdentity(env, async () => ({ ok: false, status: 403 })), /id-token: write/);
});

test('a picture is estimated by the picture, not by the length of its file', () => {
  const body = (size) => ({ max_tokens: 1000, messages: [{ role: 'user', content: [
    { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: 'x'.repeat(size) } }, { type: 'text', text: 'hi' }] }] });
  const m = 'claude-opus-5-5';
  assert.equal(worstCase(m, body(500_000), 0), worstCase(m, body(10), 0));
  assert.ok(worstCase(m, body(10), 0) > 5000 * 4 / 1e6);
});

test('a story that needs a rewrite fits inside the real caps', async () => {
  const HERE = path.dirname(new URL(import.meta.url).pathname);
  const world = (f) => fs.readFileSync(path.join(HERE, '../world', f), 'utf8');
  // what these calls really cost on GitHub, rounded up
  const cost = { story: { input_tokens: 2000, output_tokens: 7000, cache_creation_input_tokens: 5900 },
    factCheck: { input_tokens: 15_000, output_tokens: 300, server_tool_use: { web_search_requests: 1 } } };
  let label;
  use(fake(() => reply('CLEAN', { usage: cost[label] })), null);
  for (let draft = 1; draft <= 2; draft++) {
    label = 'story'; await ask({ label, system: world('writer.md') + world('stories/stampede.json'), prompt: 'x'.repeat(draft > 1 ? 5000 : 300) });
    label = 'factCheck'; await ask({ label, prompt: 'x'.repeat(3500), search: {} });
  }
});

test('questions asked together go as one half price batch, capped as a whole and booked only for what they cost', async () => {
  const batches = [];
  const c = { messages: { batches: {
    create: async ({ requests }) => { batches.push(requests); return { id: 'b1', processing_status: 'in_progress' }; },
    retrieve: async () => ({ id: 'b1', processing_status: 'ended' }),
    results: async function* () { for (const r of [...batches.at(-1)].reverse()) yield { custom_id: r.custom_id, result: r.params.messages[0].content === 'bad' ? { type: 'expired' } : { type: 'succeeded', message: reply(`re ${r.params.messages[0].content}`) } }; }.bind(null),
  } } };
  use(c); configureLLM({ gatherMs: 5 });
  const q = (prompt) => ask({ label: 'scenes', prompt, model: 'claude-opus-5-5', batch: true });
  const [a, b, x] = await Promise.allSettled([q('one'), q('two'), q('bad')]);
  assert.deepEqual([a.value, b.value, x.status], ['re one', 're two', 'rejected']);
  assert.equal(batches.length, 1);
  const rows = Object.values(JSON.parse(fs.readFileSync(path.join(dir, `ledger-${n}.json`), 'utf8'))).flat();
  assert.deepEqual(rows.map((r) => r.usd), [0.007, 0.007]);      // half of 1000 in and 500 out; the one that never ran costs nothing
  use(c, { ...open, perRunUsd: 0.5 }); configureLLM({ gatherMs: 5 });      // each fits alone, all seven together do not
  const many = await Promise.allSettled(Array.from({ length: 7 }, () => ask({ label: 'scene', prompt: 'x', batch: true })));
  assert.ok(many.every((r) => r.reason instanceof BudgetError)); assert.equal(batches.length, 1);
});
