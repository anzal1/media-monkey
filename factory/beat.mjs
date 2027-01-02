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

const ENOUGH = 6, HOUR = 36e5;   // films waiting
// From one start to the next: two films a day, which is what the monthly limit pays for. Sooner after one that failed.

export function nextFilm(queue, runs, now = new Date()) {
  const waiting = queue.filter((q) => q.kind === 'puppet').length, [last] = [...runs].sort((a, b) => Date.parse(b.createdAt) - Date.parse(a.createdAt)), apart = last?.conclusion === 'success' ? 11 : 3;
  if (waiting >= ENOUGH) return `${waiting} puppet films waiting, enough for now`;
  if (runs.some((r) => r.status !== 'completed')) return 'a puppet film is being made';
  return last && now - Date.parse(last.createdAt) < apart * HOUR ? `the last puppet film was started less than ${apart} hours ago` : 'film';
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const ask = process.argv[2] === 'film' ? nextFilm : beat, [a, b] = process.argv.slice(ask === nextFilm ? 3 : 2).map((f) => JSON.parse(fs.readFileSync(f, 'utf8')));
  console.log(ask(a, b));
}
