/*
 * beat.mjs <queue.json> <history.json>: prints "post" when a film should be sent off now, else why not.
 * beat.mjs film <queue.json> <runs.json>: prints "film" when the next puppet film should be started, else why not.
 * runs.json is what gh run list says about puppet.yml, newest first.
 * GitHub's timers can go quiet for hours, so heartbeat.yml asks this every twenty minutes or so.
 */
import fs from 'node:fs';
import { pathToFileURL } from 'node:url';
import { nextPost } from './world/post-state.mjs';

const SOON_MS = 40 * 60e3;   // longer than one beat, so no slot falls between two

export function beat(queue, history, now = new Date()) {
  const n = nextPost(queue, history, now);
  if (!n.slug) return n.why;
  return new Date(n.slot) - now <= SOON_MS ? 'post' : `${n.slug} waits for ${n.slot}`;
}

const ENOUGH = 6, APART_MS = 3 * 36e5;   // films waiting; and from one start to the next, so a film that fails is not tried all day

export function nextFilm(queue, runs, now = new Date()) {
  const waiting = queue.filter((q) => q.kind === 'puppet').length, last = runs.map((r) => Date.parse(r.createdAt)).sort((a, b) => b - a)[0];
  if (waiting >= ENOUGH) return `${waiting} puppet films waiting, enough for now`;
  if (runs.some((r) => r.status !== 'completed')) return 'a puppet film is being made';
  return last && now - last < APART_MS ? 'the last puppet film was started less than three hours ago' : 'film';
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const ask = process.argv[2] === 'film' ? nextFilm : beat, [a, b] = process.argv.slice(ask === nextFilm ? 3 : 2).map((f) => JSON.parse(fs.readFileSync(f, 'utf8')));
  console.log(ask(a, b));
}
