/*
 * post-state.mjs: what has this film already been posted to?
 *   check  <history.json> <slug>            prints ig=yes|no and yt=yes|no
 *   record <history.json> <slug> k=v [...]  adds or updates the film's entry
 */
import fs from 'node:fs';
import path from 'node:path';
const [cmd, file, slug, ...pairs] = process.argv.slice(2);
const all = JSON.parse(fs.readFileSync(file, 'utf8'));   // an unreadable history must stop the post, not look empty
const at = all.findIndex((h) => h.slug === slug);
if (cmd === 'check') {
  console.log(`ig=${all[at]?.igMediaId ? 'yes' : 'no'}\nyt=${all[at]?.ytVideoId ? 'yes' : 'no'}`);
} else if (cmd === 'record') {
  const s = JSON.parse(fs.readFileSync(path.join(import.meta.dirname, 'stories', `${slug}.json`), 'utf8'));
  const seen = Object.fromEntries(pairs.map((p) => p.split(/=(.*)/s).slice(0, 2)).filter(([, v]) => v));
  const entry = { slug, topic: s.topic, hook: s.hook, source: 'world', lang: 'en', ...all[at], ...seen };
  if (at < 0) all.push(entry); else all[at] = entry;
  fs.writeFileSync(file, JSON.stringify(all, null, 2) + '\n');
} else { console.error('usage: post-state.mjs check|record <history> <slug> [k=v ...]'); process.exit(2); }
