import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { add, nextPost, record } from '../world/post-state.mjs';
import { beat, nextFilm } from '../beat.mjs';
import { postText } from '../world/post-text.mjs';
import { textFaults } from '../world/story.mjs';
import { faults, nextLane, LANES } from '../invent/story.mjs';

const W = path.join(import.meta.dirname, '..', 'world');
const plan = (story) => {
  const f = path.join(fs.mkdtempSync(path.join(os.tmpdir(), 'story-')), 's.json');
  fs.writeFileSync(f, JSON.stringify(story));
  return spawnSync('python3', [path.join(W, 'plan.py'), f], { encoding: 'utf8' });
};
const good = () => JSON.parse(fs.readFileSync(path.join(W, 'stories', 'empty-backup.json'), 'utf8'));

test('a finished story passes the acting rules', () => {
  const r = plan(good());
  assert.equal(r.status, 0, r.stdout + r.stderr);
});

test('a story that cannot be acted is refused, in words the writer can use', () => {
  const s = good();
  s.shots[0].beats[0].on = 'rhinoceros';
  s.shots.at(-1).cards[0].lines[0].text = 'A LINE FAR TOO LONG FOR THE CARD';
  const r = plan(s);
  assert.notEqual(r.status, 0);
  assert.match(r.stdout, /shot 1:.*rhinoceros/);
  assert.match(r.stdout, new RegExp(`shot ${s.shots.length}:`));
});

const film = { slug: 'b', topic: 't', hook: 'H' };
const at = (h) => new Date(`2026-12-30T${h}Z`);

const went = (slug, t) => ({ slug, source: 'world', publishedAt: `2026-12-${t}:00.000Z`, igMediaId: '1', ytVideoId: '2' });

test('three films go out a day, oldest first, each slot once, and never the same film twice', () => {
  const queue = ['a', 'b', 'c', 'd'].map((slug) => ({ slug })), history = [went('x', '29T14:30')], got = [];
  for (let t = +at('00:10:00'); t < +new Date('2026-12-31T03:00:00Z'); t += 20 * 60e3) {      // a try every twenty minutes, all day
    const n = nextPost(queue, history, new Date(t));
    if (n.slug) { got.push(`${n.slug} ${n.slot.slice(11, 16)}`); history.push({ ...went(n.slug, '30T00:00'), publishedAt: n.slot }); }
  }
  assert.deepEqual(got, ['a 03:30', 'b 07:30', 'c 14:30', 'd 03:30'], 'the fourth is for tomorrow morning');
  assert.equal(nextPost([], history, at('05:00:00')).why, 'the queue is empty');
});

test('a late start still posts within two hours, later than that the slot is let go', () => {
  const q = [{ slug: 'a' }];
  assert.equal(nextPost(q, [], at('05:20:00')).slot, '2026-12-30T03:30:00.000Z');
  assert.equal(nextPost(q, [], at('05:40:00')).slot, '2026-12-30T07:30:00.000Z');
  assert.equal(nextPost(q, [went('x', '30T07:24')], at('08:00:00')).slug, '', 'a film posted by hand near a slot fills it');
});

test('a film that reached only YouTube is finished on Instagram before anything new', () => {
  const h = record([], film, { ytVideoId: 'y', igMediaId: '', publishedAt: '2026-12-30T07:30:00Z' });
  assert.deepEqual(nextPost([{ slug: 'c' }], h, at('09:00:00')), { slug: 'b', ig: 'no', yt: 'yes', slot: '2026-12-30T07:30:00.000Z', why: 'finishing' });
  const whole = record(h, film, { igMediaId: 'i' });
  assert.deepEqual([whole.length, whole[0].igMediaId, whole[0].ytVideoId], [1, 'i', 'y']);
});

test('the post text keeps the source for YouTube only, and only when it opens', () => {
  const s = { ...film, title: 'T', caption: 'One.\n\nTwo?', tags: ['Row Locks', '#sql'], source: 'Docs: https://example.org/a' };
  const t = postText(s);
  assert.equal(t.caption, 'One.\n\nTwo?\n\n#rowlocks #sql\n');
  assert.match(t.youtube, /Source: https:\/\/example\.org\/a\n$/);
  assert.equal(postText(s, { sourceWorks: false }).youtube, t.caption);
});

test('captions with dashes, stock phrases or no question are sent back', () => {
  const s = { title: 'T', tags: ['a', 'b', 'c', 'd'], source: 'Docs: https://example.org', caption: good().caption };
  assert.deepEqual(textFaults(s), []);
  assert.equal(textFaults({ ...s, caption: s.caption.replace(/\?/g, '.') + ' This is a game changer \u2014 really.' }).length, 3);
});

test('an invented film is sent back for the faults that would show', () => {
  const s = { title: 'T', hook: 'TEMPORARY. SINCE 1728.', tags: ['a', 'b', 'c', 'd'], source: 'Docs: https://example.org', caption: good().caption,
    look: { palette: ['#0E5E6F', '#F2EAD3', '#C8102E', '#101820'] }, scenes: Array.from({ length: 6 }, (_, i) => ({ say: i ? 'A plain line with ten words in it for the voice.' : 'This ladder is temporary.' })) };
  s.scenes[5].say += ' And a few more words.';
  assert.deepEqual(faults(s), []);
  assert.equal(faults({ ...s, hook: 'A HOOK THAT IS MUCH TOO LONG', scenes: s.scenes.slice(1) }).length, 3);
});

test('the kinds of film take turns', () => {
  const past = [{ slug: 'old one' }], got = Object.keys(LANES).map(() => { const lane = nextLane(past); past.push({ lane }); return lane; });
  assert.deepEqual(got, Object.keys(LANES)); assert.equal(nextLane(past), got[0]);
});

test('puppet films go out before flat ones, and one is started only when it is needed', () => {
  let q = [{ slug: 'flat' }]; for (const s of ['p1', 'p2']) q = add(q, { slug: s }, 'puppet'); q = add(q, { slug: 'flat 2' });
  assert.deepEqual(q.map((x) => x.slug), ['p1', 'p2', 'flat', 'flat 2']);
  const now = new Date('2027-01-02T12:00:00Z'), ran = (h, status = 'completed') => ({ status, createdAt: new Date(now - h * 36e5).toISOString() });
  assert.equal(nextFilm(q, [], {}, now), 'film'); assert.equal(nextFilm(q, [ran(4)], {}, now), 'film');
  const good = (h) => ({ ...ran(h), conclusion: 'success' }); assert.notEqual(nextFilm(q, [good(10)], {}, now), 'film'); assert.equal(nextFilm(q, [good(12)], {}, now), 'film');
  for (const runs of [[ran(1)], [ran(5, 'in_progress')]]) assert.notEqual(nextFilm(q, runs, {}, now), 'film');
  const spend = { r: [{ date: '2027-01-02', usd: 8.1 }] };   // 2 Jan: a run that found no money counted as a film, and the next waited 11 hours
  assert.match(nextFilm(q, [], spend, now), /no money/); assert.equal(nextFilm(q, [], spend, new Date('2027-01-03T00:10:00Z')), 'film');
  assert.equal(nextPost([{ slug: 'f' }], [], new Date('2027-01-02T09:30:00Z')).slug, '', 'a slot five hours off is not given away yet');
  assert.notEqual(nextFilm(Array(6).fill({ kind: 'puppet' }), [], {}, now), 'film');
});

test('a beat every 20 to 35 minutes never lets a slot go by', () => {   // 1 Jan: GitHub's timers went quiet and one was missed
  for (const every of [20, 35]) for (let from = 0; from < every; from += 5) {
    const q = Array.from({ length: 9 }, (_, i) => ({ slug: `f${i}` })), history = [], first = Date.parse('2026-12-30T00:00:00Z') + from * 60e3;
    for (let t = first; t < first + 2 * 864e5; t += every * 60e3) {
      const now = new Date(t); if (beat(q, history, now) !== 'post') continue;
      const n = nextPost(q, history, now); assert.ok(Date.parse(n.slot) >= t, 'sent off before its time, not after'); history.push({ slug: n.slug, source: 'world', igMediaId: '1', ytVideoId: '1', publishedAt: n.slot });
    }
    assert.equal(history.length, 6);
  }
});
