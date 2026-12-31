import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { nextPost, record } from '../world/post-state.mjs';
import { todaysSlot } from '../slot.mjs';
import { postText } from '../world/post-text.mjs';
import { textFaults } from '../world/story.mjs';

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

test('one film goes out a day, oldest first, and never the same one twice', () => {
  const queue = [{ slug: 'a' }, { slug: 'b' }];
  const old = [{ slug: 'x', source: 'world', publishedAt: '2026-12-29T07:30:00Z', igMediaId: '1', ytVideoId: '2' }];
  assert.equal(nextPost(queue, old, at('05:00:00')).slug, 'a');
  const today = [...old, { slug: 'a', source: 'world', publishedAt: '2026-12-30T07:30:00Z', igMediaId: '1', ytVideoId: '2' }];
  assert.deepEqual([nextPost(queue, today, at('08:00:00')).slug, nextPost(queue, today, at('08:00:00')).why], ['', 'already posted today']);
  assert.equal(nextPost(queue, today, new Date('2026-12-31T05:00:00Z')).slug, 'b', 'a stale queue entry is passed over');
  assert.equal(nextPost([], old, at('05:00:00')).why, 'the queue is empty');
});

test('a film that reached only YouTube is finished on Instagram the same day', () => {
  const h = record([], film, { ytVideoId: 'y', igMediaId: '', publishedAt: '2026-12-30T07:30:00Z' });
  assert.deepEqual(nextPost([{ slug: 'c' }], h, at('09:00:00')), { slug: 'b', ig: 'no', yt: 'yes', why: 'finishing today' });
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

test('a try that GitHub starts at any hour aims for 13:00 in India or leaves it to a later try', () => {
  const at = (t) => { const r = todaysSlot(new Date(`2027-01-01T${t}:00Z`)); return r.early ? 'early' : r.slot.toISOString(); };
  assert.equal(at('00:20'), 'early');
  for (const t of ['02:20', '07:10', '08:55']) assert.equal(at(t), '2027-01-01T07:30:00.000Z');
});
