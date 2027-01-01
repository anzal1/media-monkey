/*
 * post-state.mjs: which finished film goes out next, and what has already been posted.
 *   next   <queue.json> <history.json> [day]       prints slug=, ig=yes|no, yt=yes|no, slot= and why=
 *   add    <queue.json> <post.json> [puppet]       puts a finished film at the end of the queue, a puppet film ahead of all flat ones
 *   record <queue.json> <history.json> <post.json> k=v [...]   saves the post ids, takes the film off the queue
 *   stale  <history.json>                          prints films posted over 3 days ago, their files can go
 * post.json is what post-text.mjs wrote beside the film: slug, topic, hook, title, tags.
 */
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
import { nextSlot } from '../slot.mjs';

const DAY = 864e5;
export const readQueue = (f = process.env.MEDIAMONKEY_QUEUE) => (f && fs.existsSync(f) ? JSON.parse(fs.readFileSync(f, 'utf8')) : []);
const whole = (h) => Boolean(h.igMediaId && h.ytVideoId);

/** The oldest film goes to the next free slot. A film that reached only one of the two places is finished first. */
export function nextPost(queue, history, now = new Date()) {
  const half = history.find((h) => h.source === 'world' && !whole(h) && now - new Date(h.publishedAt) < DAY);
  if (half) return { slug: half.slug, ig: half.igMediaId ? 'yes' : 'no', yt: half.ytVideoId ? 'yes' : 'no', slot: new Date(half.publishedAt).toISOString(), why: 'finishing' };
  const { slot, early } = nextSlot(history, now), none = { slug: '', ig: 'no', yt: 'no', slot: slot.toISOString() };
  const slug = queue.find((q) => !history.some((h) => h.slug === q.slug && (h.igMediaId || h.ytVideoId)))?.slug || '';
  if (!slug) return { ...none, why: 'the queue is empty' };
  return early ? { ...none, why: 'too early for the next slot' } : { ...none, slug, why: 'next in the queue' };
}

export function record(history, post, ids) {
  const seen = Object.fromEntries(Object.entries(ids).filter(([, v]) => v));
  const old = history.find((h) => h.slug === post.slug);
  const entry = { slug: post.slug, topic: post.topic, hook: post.hook, source: 'world', lang: 'en', ...(post.look ? { look: post.look, lane: post.lane } : {}), ...old, ...seen };
  return old ? history.map((h) => (h === old ? entry : h)) : [...history, entry];
}

export const stale = (history, now = new Date()) => history
  .filter((h) => h.source === 'world' && h.publishedAt && now - new Date(h.publishedAt) > 3 * DAY).map((h) => h.slug);

export function add(queue, post, kind) {
  const rest = queue.filter((q) => q.slug !== post.slug), flat = rest.findIndex((q) => q.kind !== 'puppet');
  rest.splice(kind === 'puppet' && flat >= 0 ? flat : rest.length, 0, { ...post, ...(kind ? { kind } : {}) }); return rest;
}

// an unreadable history must stop the post, not look empty; only a queue that does not exist yet is empty
const read = (f) => JSON.parse(fs.readFileSync(f, 'utf8'));

const write = (f, v) => fs.writeFileSync(f, JSON.stringify(v, null, 2) + '\n');

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const [cmd, a, b, c, ...pairs] = process.argv.slice(2);
  if (cmd === 'next') {
    console.log(Object.entries(nextPost(readQueue(a), read(b), c ? new Date(c) : undefined)).map(([k, v]) => `${k}=${v}`).join('\n'));
  } else if (cmd === 'add') {
    const { slug, topic, hook, look, lane } = read(b);
    write(a, add(readQueue(a), { slug, topic, hook, ...(look ? { look, lane } : {}), added: new Date().toISOString().slice(0, 10) }, c));
  } else if (cmd === 'record') {
    const post = read(c), ids = Object.fromEntries(pairs.map((p) => p.split(/=(.*)/s).slice(0, 2)));
    write(b, record(read(b), post, ids));
    write(a, readQueue(a).filter((q) => q.slug !== post.slug));
  } else if (cmd === 'stale') {
    console.log(stale(read(a)).join('\n'));
  } else { console.error('usage: post-state.mjs next|add|record|stale ...'); process.exit(2); }
}
