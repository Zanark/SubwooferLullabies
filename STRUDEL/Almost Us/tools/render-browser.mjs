import { superdough, samples, setAudioContext, setSuperdoughAudioController, initAudio,
  resetGlobalEffects, setLogger } from 'superdough';
import { SuperdoughAudioController } from 'superdough/superdoughoutput.mjs';
import { scorePattern } from '../shared/pattern.mjs';
import { Score, A } from '../shared/score.mjs';
import { connectMix } from '../shared/mix.mjs';

const RATE = 48000;
const status = document.getElementById('status');
window.renderErrors = [];
setLogger((message, type) => {
  if (type === 'error' || /error|could not|took too long|skip hap/i.test(String(message))) {
    window.renderErrors.push(String(message));
  }
});

function wav(buffer) {
  const count = buffer.length;
  const output = new ArrayBuffer(44 + count * 4);
  const view = new DataView(output);
  const text = (offset, value) => [...value].forEach((char, i) => view.setUint8(offset + i, char.charCodeAt(0)));
  text(0, 'RIFF'); view.setUint32(4, output.byteLength - 8, true); text(8, 'WAVE'); text(12, 'fmt ');
  view.setUint32(16, 16, true); view.setUint16(20, 1, true); view.setUint16(22, 2, true);
  view.setUint32(24, RATE, true); view.setUint32(28, RATE * 4, true); view.setUint16(32, 4, true);
  view.setUint16(34, 16, true); text(36, 'data'); view.setUint32(40, count * 4, true);
  let peak = 0, energy = 0, nonfinite = 0;
  const channels = [buffer.getChannelData(0), buffer.getChannelData(1)];
  for (let i = 0; i < count; i++) {
    for (let c = 0; c < 2; c++) {
      const x = channels[c][i];
      if (!Number.isFinite(x)) nonfinite++;
      peak = Math.max(peak, Math.abs(x)); energy += x * x;
      view.setInt16(44 + i * 4 + c * 2, Math.round(Math.max(-1, Math.min(1, x)) * 32767), true);
    }
  }
  if (nonfinite || peak >= .999 || peak < 1e-5) throw new Error(`Invalid render: peak=${peak}, nonfinite=${nonfinite}`);
  return { output, metrics: { peak, rms: Math.sqrt(energy / (count * 2)), frames: count, sampleRate: RATE, nonfinite } };
}

window.renderAlbumTrack = async function (score, filename) {
  window.renderErrors = [];
  const context = new OfflineAudioContext(2, Math.round(score.duration * RATE), RATE);
  setAudioContext(context);
  const controller = new SuperdoughAudioController(context);
  setSuperdoughAudioController(controller);
  await initAudio({ maxPolyphony: 512, disableWorklets: true });
  connectMix(context, controller.output.destinationGain, score);
  const response = await fetch('/samples/strudel.json');
  if (!response.ok) throw new Error(`Sample map HTTP ${response.status}`);
  await samples(await response.json(), `${location.origin}/samples/`);
  const cps = score.bpm / 240;
  const pattern = scorePattern(score);
  const allHaps = pattern.queryArc(0, score.duration * cps).filter(h => h.hasOnset());
  if (allHaps.length !== score.events.length) throw new Error(`Lost events ${allHaps.length}/${score.events.length}`);
  // Suspend ahead of each boundary: bounded live voices, fully awaited sample decoding, no deadline drops.
  const chunk = 6;
  let promise;
  let scheduled = 0;
  for (let start = 0; start < score.duration; start += chunk) {
    const end = Math.min(start + chunk, score.duration);
    const haps = pattern.queryArc(start * cps, end * cps).filter(h => h.hasOnset());
    for (const hap of haps) {
      await superdough(hap.value, +hap.whole.begin / cps, +hap.duration / cps, cps, +hap.whole.begin);
      scheduled++;
    }
    const pause = end < score.duration ? context.suspend(end - .1) : null;
    if (!promise) promise = context.startRendering();
    else await context.resume();
    if (pause) await pause;
    status.textContent = `Rendering ${score.title}: ${end.toFixed(0)} / ${score.duration}s`;
  }
  const buffer = await promise;
  if (scheduled !== score.events.length || window.renderErrors.length) {
    throw new Error(`Scheduling failed: ${scheduled}/${score.events.length}; ${window.renderErrors.join('; ')}`);
  }
  const { output, metrics } = wav(buffer);
  const url = URL.createObjectURL(new Blob([output], { type: 'audio/wav' }));
  const link = document.createElement('a'); link.href = url; link.download = filename; link.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
  resetGlobalEffects(); setSuperdoughAudioController(null); setAudioContext(null);
  window.renderResult = { ...metrics, events: scheduled, title: score.title, seconds: score.duration };
  status.textContent = `Rendered ${score.title}`;
  return window.renderResult;
};

window.proofScore = () => {
  const score = new Score({ id: 0, title: 'Acoustic pulse, piano response and compact tail proof', bpm: 108, duration: 48 });
  const chords = [['A3', 'C4', 'E4', 'B4'], ['F3', 'A3', 'C4', 'E4'], ['G3', 'C4', 'E4', 'B4'], ['D3', 'F3', 'A3', 'E4']];
  for (let bar = 0; bar < 16; bar++) {
    const start = bar * score.bar, chord = chords[bar % 4];
    for (let step = 0; step < 8; step++) {
      score.note(bar < 8 ? 'guitar' : 'piano', start + step * score.beat / 2, score.beat * .4, chord[[0, 2, 1, 3, 0, 2, 3, 1][step]],
        { gain: step % 2 ? .12 : .16, release: .3, tag: 'picking' });
    }
    score.note('bass', start, .35, ['A2', 'F2', 'G2', 'D2'][bar % 4], { gain: .15, release: .2 });
    for (const beat of [1, 3]) score.note('brush', start + beat * score.beat, .15, 60, { gain: .09, release: .15 });
  }
  for (const start of [1, 9, 18, 27]) score.phrase(start < 16 ? 'piano' : 'guitar', start, A, score.beat * .75, { gain: .3, release: .45 });
  score.note('cello', 18, 3, 'A2', { gain: .12, release: .8 });
  score.chord('strings', 26, 3, ['A3', 'C4', 'E4'], { gain: .055, release: .8 });
  ['C3', 'G3', 'B3', 'E4'].forEach((note, index) =>
    score.note('rhodes', 36, [4, 3, 2, 1][index], note, { gain: .15, release: 8 }));
  score.note('bass', 36, 4, 'C2', { gain: .18, release: 8 });
  return score.finish();
};
window.renderReady = true;
status.textContent = 'Local Strudel runtime ready.';
