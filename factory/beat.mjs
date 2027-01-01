/*
 * beat.mjs <queue.json> <history.json>: prints "post" when a film should be sent off now, else why not.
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

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const [q, h] = process.argv.slice(2).map((f) => JSON.parse(fs.readFileSync(f, 'utf8')));
  console.log(beat(q, h));
}
