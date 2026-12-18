import { mkdir, readFile, writeFile, readdir, rename, rm } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { createHash } from 'node:crypto';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { launchBrowser } from './audio_browser.mjs';
import { tracks } from '../shared/catalog.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const args = process.argv.slice(2);
const proof = args.includes('--proof');
const force = args.includes('--force');
const selected = args.find(arg => arg.startsWith('--tracks='))?.slice(9).split(',').map(Number);
const browser = String.raw`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`;
const url = 'http://127.0.0.1:4179/render.html';
if (!(await fetch(url)).ok) throw new Error('Start npm run dev before rendering');
const engineHash = sha(Buffer.concat(await Promise.all(['tools/render-browser.mjs', 'shared/pattern.mjs', 'shared/mix.mjs', 'shared/catalog.mjs', 'shared/identities.mjs', 'shared/phrasing.mjs', 'shared/score.mjs', 'package-lock.json'].map(path => readFile(join(root, path))))));

async function waitFor(check, label, seconds = 60) {
  const deadline = Date.now() + seconds * 1000;
  while (Date.now() < deadline) {
    const value = await check();
    if (value) return value;
    await delay(250);
  }
  throw new Error(`Timed out waiting for ${label}`);
}

async function render(track) {
  const folder = track ? join(root, track.folder) : join(root, 'production', 'proof');
  await mkdir(folder, { recursive: true });
  const scoreBytes = track ? await readFile(join(folder, 'score.json')) : null;
  const receiptPath = join(folder, 'render-receipt.json');
  const filename = track ? `${String(track.id).padStart(2, '0')} - ${track.title}.wav` : 'instrument-proof.wav';
  const finalPath = join(folder, filename);
  const sourceHash = scoreBytes ? sha(scoreBytes) : null;
  const bankHash = sha(await readFile(join(root, 'samples', 'manifest.json')));
  if (!force && existsSync(finalPath) && existsSync(receiptPath)) {
    const old = JSON.parse(await readFile(receiptPath, 'utf8'));
    if (old.score_sha256 === sourceHash && old.engine_sha256 === engineHash && old.bank_sha256 === bankHash
        && old.wav_sha256 === sha(await readFile(finalPath))) {
      console.log(`Retaining current ${filename}`); return;
    }
  }
  const staging = join(folder, `.render-${Date.now()}`);
  await mkdir(staging);
  const session = await launchBrowser(browser);
  try {
    await session.page.call('Browser.setDownloadBehavior', { behavior: 'allow', downloadPath: staging });
    await session.page.call('Page.navigate', { url });
    await waitFor(() => session.page.evaluate('window.renderReady'), 'local engine');
    const expression = `window.renderAlbumTrack(${track ? scoreBytes.toString('utf8') : 'window.proofScore()'}, ${JSON.stringify(filename)})`;
    const response = await session.page.call('Runtime.evaluate', {
      expression, awaitPromise: true, returnByValue: true, userGesture: true,
    }, 1800000);
    if (response.exceptionDetails) throw new Error(JSON.stringify(response.exceptionDetails));
    const result = response.result.value;
    await waitFor(async () => (await readdir(staging)).includes(filename), 'WAV download');
    const errors = session.page.events.filter(event => event.method === 'Runtime.exceptionThrown'
      || (event.method === 'Runtime.consoleAPICalled' && event.params.type === 'error')
      || event.method === 'Network.loadingFailed'
      || (event.method === 'Network.responseReceived' && event.params.response.status >= 400));
    if (errors.length) throw new Error(JSON.stringify(errors).slice(0, 6000));
    const output = await readFile(join(staging, filename));
    if (output.length !== result.frames * 4 + 44 || !result.events) throw new Error('Incomplete WAV download');
    await rename(join(staging, filename), finalPath);
    await writeFile(receiptPath, JSON.stringify({
      ...result, rendered_at: new Date().toISOString(), file: filename,
      score_sha256: sourceHash, engine_sha256: engineHash, bank_sha256: bankHash,
      wav_sha256: sha(output), engine: '@strudel/core1.2.6 + superdough1.3.0',
      render: 'Finite Strudel Haps through SuperDough, chunked48kHz stereo OfflineAudioContext; deterministic Web Audio room sends; no compressor/limiter.',
    }, null, 2) + '\n');
    console.log(`${filename}: ${result.seconds}s, ${result.events} events, peak ${result.peak.toFixed(4)}, RMS ${result.rms.toFixed(4)}`);
    await rm(staging, { recursive: true });
  } finally {
    await session.close();
  }
}

if (proof) await render(null);
else {
  const chosen = tracks.filter(track => !selected || selected.includes(track.id));
  if (!chosen.length || (selected && chosen.length !== selected.length)) throw new Error('Unknown track selection');
  for (const track of chosen) await render(track);
}
