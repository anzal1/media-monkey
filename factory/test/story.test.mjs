import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { spawnSync } from 'node:child_process';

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
