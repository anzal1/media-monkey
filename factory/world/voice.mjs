// voice.mjs story.json out_dir: one wav per line, plus timeline.json with where each line starts.
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import { synthSegments } from '../tts.mjs';
const [file, out] = process.argv.slice(2);
const story = JSON.parse(fs.readFileSync(file, 'utf8'));
if (story.shots) story.lines = story.shots.map((x, i) => ({ id: `s${i + 1}`, say: x.say, after: x.after }));   // one line to a shot
fs.mkdirSync(out, { recursive: true });
const made = await synthSegments(story.lines.map((l) => ({ id: l.id, text: l.say })), out, { voice: story.voice || undefined, speed: story.speed });
let t = story.lead ?? 0.3;
const lines = story.lines.map((l, i) => {
  // Kokoro pads every line with silence; cut it so the pictures land on the words
  const raw = made[i].file, wav = path.join(out, `${l.id}.cut.wav`);
  const trim = 'silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.03';
  execFileSync('ffmpeg', ['-v', 'error', '-y', '-i', raw, '-af', `${trim},areverse,${trim},areverse`, '-ar', '48000', '-c:a', 'pcm_s16le', wav]);
  const dur = Number(execFileSync('ffprobe', ['-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', wav]));
  const row = { id: l.id, say: l.say, wav: path.basename(wav), start: +t.toFixed(3), end: +(t + dur).toFixed(3) };
  t += dur + (l.after ?? 0.3);
  return row;
});
const timeline = JSON.stringify({ duration: +t.toFixed(3), lines }, null, 1);
fs.writeFileSync(path.join(out, 'timeline.json'), timeline);
fs.writeFileSync(file.replace(/\.json$/, '.timeline.json'), timeline);  // the renderers cut to this
const py = process.platform === 'darwin' ? ['uv', 'run', '-q', '--no-project', '--with', 'mlx-whisper', 'python'] : ['python3'];
execFileSync(py[0], [...py.slice(1), path.join(import.meta.dirname, 'words.py'), file.replace(/\.json$/, '.timeline.json'), out], { stdio: 'inherit' });   // when each word is said
for (const l of lines) console.log(l.id.padEnd(8), l.start, l.end, l.wav);
console.log('total', t.toFixed(2));
