import { readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';
import { createRequire } from 'node:module';
import vm from 'node:vm';
import { tracks } from '../shared/catalog.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const sha = data => createHash('sha256').update(data).digest('hex');
const selected = process.argv.find(arg => arg.startsWith('--tracks='))?.slice(9).split(',').map(Number);
const context = vm.createContext({});
vm.runInContext(await readFile(createRequire(import.meta.url).resolve('lamejs/lame.all.js'), 'utf8'), context);
const { Mp3Encoder } = context.lamejs;
const encoderHash = sha(Buffer.concat(await Promise.all(['tools/encode.mjs', 'package-lock.json'].map(path => readFile(join(root, path))))));
const syncsafe = size => Buffer.from([(size >>> 21) & 127, (size >>> 14) & 127, (size >>> 7) & 127, size & 127]);
function tag(track) {
  const frames = Object.entries({
    TIT2: track.title, TALB: 'Almost Us', TRCK: `${track.id}/13`,
    TCON: 'Acoustic instrumental / romance', TPE2: 'Almost Us', TSSE: 'LAME (lamejs1.2.1)',
  }).map(([id, text]) => {
    const data = Buffer.concat([Buffer.from([3]), Buffer.from(text, 'utf8')]);
    return Buffer.concat([Buffer.from(id), syncsafe(data.length), Buffer.from([0, 0]), data]);
  });
  const body = Buffer.concat(frames);
  return Buffer.concat([Buffer.from('ID3'), Buffer.from([4, 0, 0]), syncsafe(body.length), body]);
}
for (const track of tracks.filter(t => !selected || selected.includes(t.id))) {
  const folder = join(root, track.folder);
  const stem = `${String(track.id).padStart(2, '0')} - ${track.title}`;
  const receipt = JSON.parse(await readFile(join(folder, 'render-receipt.json'), 'utf8'));
  const bytes = await readFile(join(folder, `${stem}.wav`));
  if (sha(bytes) !== receipt.wav_sha256 || bytes.toString('ascii', 0, 4) !== 'RIFF'
      || bytes.readUInt16LE(22) !== 2 || bytes.readUInt32LE(24) !== 48000 || bytes.readUInt16LE(34) !== 16
      || bytes.readUInt32LE(40) !== bytes.length - 44) throw new Error(`Unexpected WAV ${track.title}`);
  const out = join(folder, `${stem}.mp3`);
  const receiptPath = join(folder, 'mp3-receipt.json');
  if (existsSync(out) && existsSync(receiptPath)) {
    const old = JSON.parse(await readFile(receiptPath, 'utf8'));
    if (old.wav_sha256 === receipt.wav_sha256 && old.encoder_sha256 === encoderHash && old.mp3_sha256 === sha(await readFile(out))) {
      console.log(`Retaining current ${stem}.mp3`); continue;
    }
  }
  const encoder = new Mp3Encoder(2, 48000, 192);
  const left = new Int16Array(1152), right = new Int16Array(1152);
  const chunks = [tag(track)];
  for (let frame = 0; frame < receipt.frames; frame += 1152) {
    const count = Math.min(1152, receipt.frames - frame);
    for (let i = 0; i < count; i++) {
      left[i] = bytes.readInt16LE(44 + (frame + i) * 4);
      right[i] = bytes.readInt16LE(46 + (frame + i) * 4);
    }
    const encoded = encoder.encodeBuffer(left.subarray(0, count), right.subarray(0, count));
    if (encoded.length) chunks.push(Buffer.from(encoded));
  }
  const tail = encoder.flush();
  if (tail.length) chunks.push(Buffer.from(tail));
  const output = Buffer.concat(chunks);
  if (output.length < track.duration * 10000) throw new Error('MP3 unexpectedly short');
  await writeFile(out, output);
  await writeFile(receiptPath, JSON.stringify({
    file: `${stem}.mp3`, encoder: 'lamejs1.2.1', kbps: 192, sampleRate: 48000, channels: 2,
    wav_sha256: receipt.wav_sha256, mp3_sha256: sha(output), bytes: output.length,
    created: new Date().toISOString(), gapless: false, encoder_sha256: encoderHash, album: 'Almost Us',
    note: 'Full-length derivative; MP3 encoder delay/padding applies. WAV is the exact-time master.',
  }, null, 2) + '\n');
  console.log(`${stem}.mp3: ${(output.length / 1024 / 1024).toFixed(2)}MiB`);
}
