// post-text.mjs stories/x.json dir: the words that go out with a film.
// Writes x.json (title, tags, cover), x.txt (Instagram) and x.youtube.txt (the same plus the source).
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';

export function postText(s, { sourceWorks = true } = {}) {
  const tags = s.tags.map((t) => t.toLowerCase().replace(/^#/, '').trim()).filter(Boolean);
  const caption = `${s.caption.trim()}\n\n${tags.slice(0, 5).map((t) => '#' + t.replace(/[^a-z0-9]/g, '')).join(' ')}\n`;
  const url = /https?:\/\/[^\s)]+/.exec(s.source || '')?.[0];
  return {
    post: { slug: s.slug, topic: s.topic, hook: s.hook, title: s.title.trim(), descriptionFile: `${s.slug}.youtube.txt`, tags, coverMs: 1000, ...(s.lane ? { lane: s.lane } : {}), ...(s.look ? { look: `${s.look.name}; the hero: ${s.hero.slice(0, 160)}; music: ${s.music || 'march'}` } : {}) },
    caption,
    youtube: url && sourceWorks ? `${caption}\nSource: ${url}\n` : caption,
  };
}

async function opens(url) {
  try { return (await fetch(url, { redirect: 'follow', signal: AbortSignal.timeout(20_000) })).ok; } catch { return false; }
}

if (import.meta.url === pathToFileURL(process.argv[1] || '').href) {
  const [file, dir] = process.argv.slice(2);
  const s = JSON.parse(fs.readFileSync(file, 'utf8'));
  const url = /https?:\/\/[^\s)]+/.exec(s.source || '')?.[0];
  const works = Boolean(url) && await opens(url);
  if (!works) console.log(`the source link does not open, so it is left out: ${url}`);
  const t = postText(s, { sourceWorks: works });
  fs.mkdirSync(dir, { recursive: true });
  fs.writeFileSync(path.join(dir, `${s.slug}.json`), JSON.stringify(t.post, null, 2) + '\n');
  fs.writeFileSync(path.join(dir, `${s.slug}.txt`), t.caption);
  fs.writeFileSync(path.join(dir, `${s.slug}.youtube.txt`), t.youtube);
  console.log(`YouTube title: ${t.post.title}\n\n${t.youtube}`);
}
