import test from 'node:test';
import assert from 'node:assert/strict';
import { Score, A, midi, COUNTER, COUNTER_LOWER } from '../shared/score.mjs';
import { scorePattern } from '../shared/pattern.mjs';
import { writer, shape } from '../shared/phrasing.mjs';
import { Pattern } from '@strudel/core/pattern.mjs';
import { Hap } from '@strudel/core/hap.mjs';
import { TimeSpan } from '@strudel/core/timespan.mjs';
import { tracks, landmarks } from '../shared/catalog.mjs';
import { identities } from '../shared/identities.mjs';
import { mixSettings } from '../shared/mix.mjs';
import { buildIdentityAudit, extractHookPhrases } from './identity_audit.mjs';
import { readFile } from 'node:fs/promises';
import { fileURLToPath } from 'node:url';
import { join } from 'node:path';

test('Pitch spelling and preserved counter-melody transposition', () => {
  assert.equal(midi('A4'), 69); assert.equal(midi('Bb4'), 70);
  assert.equal(midi('C#4'), 61);
  assert.deepEqual(COUNTER_LOWER.map(midi), COUNTER.map(note => midi(note) - 2));
  assert.throws(() => midi('Z4'));
});
test('Finite Haps preserve onsets across intersecting query windows', () => {
  const s = new Score({ bpm: 120, duration: 12 });
  s.note('guitar', 1, 3, 'A4').phrase('piano', 5, A, 1);
  const p = scorePattern(s.finish());
  assert.equal(p.queryArc(0, 6).filter(h => h.hasOnset()).length, 5);
  assert.equal(p.queryArc(1, 1.5).filter(h => h.hasOnset()).length, 0);
  assert.equal(p.queryArc(6, 12).length, 0);
  assert.equal(p.queryArc(0, 6).filter(h => h.hasOnset())[0].value.s, 'au_guitar_69');
});
test('Invalid notes, controls and arrangement bounds fail explicitly', () => {
  const s = new Score({ bpm: 72, duration: 10 });
  assert.throws(() => s.note('piano', 10, 1));
  assert.throws(() => s.note('no-such-instrument', 1, 1));
  assert.throws(() => s.note('piano', 1, 1, 'C4', { gain: NaN }));
  assert.throws(() => s.every(0, 10, 0, () => {}));
  assert.throws(() => s.scene(0, 11, 'invalid', ''));
});
test('Actual meter determines bar duration without changing quarter-note BPM', () => {
  for (const [meter, beats] of [['2/4', 2], ['3/4', 3], ['5/4', 5], ['6/8', 3], ['7/8', 3.5], ['12/8', 6], ['free', 4]]) {
    const score = new Score({ bpm: 120, duration: 20, meter });
    assert.equal(score.beat, .5);
    assert.equal(score.bar, beats * .5);
    assert.equal(score.finish().barBeats, beats);
  }
  assert.equal(new Score({ bpm: 120, duration: 20 }).bar, 2);
  for (const meter of ['', '0/4', '-3/4', '4/3', '6/0', '3', 'swing', '6/8 ']) {
    assert.throws(() => new Score({ bpm: 120, duration: 20, meter }), /Invalid meter/);
  }
});
test('Writer helper: quarter-beat lengths and rests preserve a complete invocation ID', () => {
  const score = new Score({ bpm: 120, duration: 20, meter: '7/8' });
  const w = writer(score);
  w.line('piano', 1, ['C4', null, 'Eb4', '~', 'G4'], [.5, 1, 1.5, .5, 1], { tag: 'hook', gate: .8 });
  assert.deepEqual(score.events.map(e => [e.time, e.duration, e.midi]), [[1, .2, 60], [1.75, .6, 63], [2.75, .4, 67]]);
  assert.ok(score.events.every(e => e.tag === 'hook' && e.phrase === 'hook:piano:1.00000'));
  w.line('piano', 7, ['C4', 'E4'], [1, 1], { tag: 'hook', phrase: 'explicit-return' });
  assert.ok(score.events.slice(3).every(e => e.phrase === 'explicit-return'));
});
test('Writer helper: direct envelopes clip to section boundaries while strums keep actual onsets', () => {
  const score = new Score({ bpm: 120, duration: 20 });
  const w = writer(score);
  w.note('piano', 7.6, 5, 'C4', { release: 1.2 }, 8);
  const clipped = score.events[0];
  assert.equal(clipped.duration, .22);
  assert.ok(Math.abs(clipped.release - .18) < 1e-6);
  assert.ok(Math.abs(clipped.time + clipped.duration + clipped.release - 8) < 1e-6);
  w.chord('guitar', 10, .5, ['C4', 'E4', 'G4'], { strum: .02, gain: .25, release: .1 }, 12);
  assert.deepEqual(score.events.slice(1).map(e => [e.time, e.midi]), [[10, 60], [10.02, 64], [10.04, 67]]);
  assert.ok(score.events.slice(1).every(e => e.gain === .25 && e.duration === .5 && e.release === .1));
});
test('Writer helper: invalid lengths, gates, envelopes, strums and section overflow throw explicitly', () => {
  const fresh = () => writer(new Score({ bpm: 120, duration: 10, title: 'Helper fixture' }));
  for (const [pitches, lengths] of [[[], []], [['C4'], [1, 1]], [['C4'], [0]], [['C4'], [NaN]]]) {
    assert.throws(() => fresh().line('piano', 1, pitches, lengths), /quarter-beat length/);
  }
  for (const gate of [0, -1, Infinity, NaN]) {
    assert.throws(() => fresh().line('piano', 1, ['C4'], [1], { gate }), /Invalid phrase gate/);
  }
  assert.throws(() => fresh().line('piano', 9, ['C4'], [3]), /phrase exceeds section/);
  for (const [time, hold, controls, end] of [[-1, 1, {}, 10], [10, 1, {}, 10], [1, 0, {}, 10],
    [1, 1, { release: -1 }, 10], [1, 1, { release: NaN }, 10], [1, 1, {}, 11]]) {
    assert.throws(() => fresh().note('piano', time, hold, 'C4', controls, end), /invalid piano envelope/);
  }
  for (const strum of [-.1, NaN, Infinity]) {
    assert.throws(() => fresh().chord('guitar', 1, 1, ['C4'], { strum }), /Invalid chord/);
  }
  assert.throws(() => fresh().chord('guitar', 1, 1, []), /Invalid chord/);
});

test('Writer touch preserves default behavior, rest indexing and section-bound envelopes', () => {
  const make = () => new Score({ bpm: 120, duration: 10 });
  const original = make(), unchanged = make(), shaped = make();
  const pitches = ['C4', null, 'E4', '~', 'G4'], lengths = [1, 1, 1, 1, 1];
  const options = { gain: .3, gate: .8, release: .1, phrase: 'same-onsets' };
  writer(original).line('piano', 1, pitches, lengths, options);
  writer(unchanged).line('piano', 1, pitches, lengths, { ...options, touch: [{}, {}, {}, {}, {}] });
  assert.deepEqual(unchanged.events, original.events);
  writer(shaped).line('piano', 1, pitches, lengths, { ...options,
    touch: [{ gain: .2 }, { gain: .9 }, { gain: .4, gate: .6, attack: .02, release: .07, pan: .7, lpf: 3000 },
      {}, { gate: 2, release: 1 }] }, 3.5);
  assert.deepEqual(shaped.events.map(e => [e.time, e.midi, e.phrase]),
    original.events.map(e => [e.time, e.midi, e.phrase]));
  assert.deepEqual(shaped.events.map(e => e.gain), [.2, .4, .3]);
  assert.deepEqual(['duration', 'attack', 'release', 'pan', 'lpf'].map(k => shaped.events[1][k]),
    [.3, .02, .07, .7, 3000]);
  const last = shaped.events.at(-1);
  assert.equal(last.duration, .275);
  assert.equal(last.release, .225);
  assert.equal(last.time + last.duration + last.release, 3.5);
  assert.ok(shaped.events.every(e => !('touch' in e) && !('gate' in e)));
});
test('Writer touch rejects malformed or nonfinite controls before emitting notes', () => {
  const invalid = [null, {}, [], [{}], [null, {}], [[], {}], [{ pitch: 60 }, {}],
    [{ gain: NaN }, {}], [{ release: -1 }, {}], [{ attack: Infinity }, {}],
    [{ gate: 0 }, {}], [{ lpf: 0 }, {}], [{ pan: 1.1 }, {}], [{}, { gain: '0.3' }]];
  for (const touch of invalid) {
    const s = new Score({ bpm: 120, duration: 10 });
    assert.throws(() => writer(s).line('piano', 1, ['C4', null], [1, 1], { touch }), /touch/);
    assert.deepEqual(s.events, []);
  }
});

function identityFixture(id, { pitches = [60, 64, 67, 65, 69, 62, 66, 60],
  lengths = [1, .5, 1.5, 1, 1, .5, 1.5, 1], instrument = 'piano', transpose = 0, scale = 1 } = {}) {
  const events = [];
  for (const start of [1, 24, 60, 96, 130]) {
    let time = start;
    pitches.forEach((pitch, i) => {
      events.push({ instrument, midi: pitch + transpose, time: time * scale, duration: lengths[i] * .4 * scale,
        release: .1 * scale, gain: .4, pan: .5, attack: .01, lpf: 6000, tag: 'hook', phrase: `theme:${start}` });
      time += lengths[i] * .5;
    });
  }
  return { id, title: `Fixture ${id}`, bpm: 120 / scale, beat: .5 * scale, duration: 160 * scale,
    meter: '4/4', barBeats: 4, events };
}

test('Identity fixture: exact, transposed, tempo-scaled and near-clone themes fail', () => {
  for (const options of [{}, { transpose: 5 }, { scale: 1.25 }, { transpose: -3, scale: 1.2 },
    { pitches: [60, 64, 67, 65, 70, 62, 66, 60] }]) {
    const audit = buildIdentityAudit([identityFixture(1), identityFixture(2, options)]);
    assert.equal(audit.status, 'fail');
    assert.ok(audit.failures.some(f => f.code === 'duplicate-main-theme'), JSON.stringify(options));
  }
});
test('Identity fixture: independent themes and ordinary shared four-note cells pass', () => {
  for (const instrument of ['piano', 'cello']) {
    const audit = buildIdentityAudit([identityFixture(1),
      identityFixture(2, { pitches: [60, 64, 67, 65, 58, 63, 61, 70],
        lengths: [.5, 1.5, .5, 2, .5, 1, 2, .5], instrument })]);
    assert.equal(audit.status, 'pass', JSON.stringify(audit.failures));
  }
});
test('Identity fixture: small shared transition echoes do not replace independent core themes', () => {
  const a = identityFixture(1);
  const b = identityFixture(2, { pitches: [61, 68, 63, 60, 66, 70, 65, 62],
    lengths: [.5, 1.5, .5, 2, .5, 1, 2, .5] });
  b.events.splice(0, 8, ...a.events.slice(0, 8).map(e => ({ ...e })));
  b.events.push(...a.events.slice(0, 8).map(e => ({ ...e, time: e.time + 148, phrase: 'ending-echo' })));
  const audit = buildIdentityAudit([a, b]);
  assert.equal(audit.status, 'pass', JSON.stringify(audit.failures));
});
test('Identity fixture: style labels and cosmetic four-note tags cannot hide copied body material', () => {
  const original = identityFixture(1);
  const disguised = identityFixture(2);
  disguised.identity = { style: 'Entirely different', key: 'Invented', lead: 'cello' };
  disguised.events.forEach(e => { e.tag = 'unrelated-label'; e.phrase = `disguise:${e.time}`; });
  for (let i = 0; i < 4; i++) disguised.events.push({ ...disguised.events[i], time: 2 + i * .2,
    midi: [61, 68, 70, 63][i], tag: 'hook', phrase: 'cosmetic' });
  const audit = buildIdentityAudit([original, disguised]);
  assert.ok(audit.failures.some(f => f.code === 'duplicate-core-arrangement'));
  assert.ok(audit.failures.some(f => f.code === 'invalid-first-hook'));
  const labelsOnly = identityFixture(2);
  labelsOnly.identity = disguised.identity;
  assert.ok(buildIdentityAudit([original, labelsOnly]).failures.some(f => f.code === 'duplicate-main-theme'));
});
test('Identity fixture: a unique eight-note hook cannot launder an otherwise copied song', () => {
  const original = identityFixture(1), disguised = identityFixture(2);
  original.events.forEach(e => { e.tag = 'body'; });
  disguised.events.forEach(e => { e.tag = 'body'; });
  const extra = identityFixture(3, { pitches: [61, 70, 68, 64, 66, 59, 62, 72] });
  disguised.events.push(...extra.events.filter(e => e.time < 8));
  assert.ok(buildIdentityAudit([original, disguised]).failures.some(f => f.code === 'duplicate-core-arrangement'));
});
test('Identity fixture: repeated relative phrase IDs split at invocation gaps, including all four 08 passes', () => {
  const score = identityFixture(8);
  score.events = [15, 45, 75, 105].flatMap(start => score.events.slice(0, 8)
    .map(e => ({ ...e, time: e.time - 1 + start, phrase: 'same-relative-id' })));
  const phrases = extractHookPhrases(score);
  assert.deepEqual(phrases.map(p => p.start), [15, 45, 75, 105]);
  assert.deepEqual(phrases.map(p => p.noteCount), [8, 8, 8, 8]);
});
test('Identity fixture: all thirteen tracks yield exactly 78 pairs; legacy omissions are explicit, not creative failures', () => {
  const audit = buildIdentityAudit(Array.from({ length: 13 }, (_, i) => identityFixture(i + 1)));
  assert.equal(audit.pairs.length, 78);
  assert.ok(audit.tracks.every(track => track.score_sha256 === null), 'Pure object analysis must not fabricate source-byte hashes');
  const legacy = identityFixture(1);
  delete legacy.meter; delete legacy.barBeats;
  legacy.events.forEach(e => { delete e.phrase; delete e.tag; });
  const old = buildIdentityAudit([legacy], { legacy: true });
  assert.equal(old.status, 'pass');
  assert.match(old.tracks[0].meterBasis, /legacy/);
  assert.ok(old.tracks[0].bodyWindowFingerprintCount > 0);
  const broken = identityFixture(1);
  broken.events[0].gain = NaN;
  assert.throws(() => buildIdentityAudit([broken]), /Track 1: invalid.*event 0/);
});

const root = fileURLToPath(new URL('..', import.meta.url));
const AsyncFunction = Object.getPrototypeOf(async function () {}).constructor;
for (const track of tracks) {
  test(`${String(track.id).padStart(2, '0')}: standalone Strudel source preserves the complete compiled event stream`, async () => {
    const score = JSON.parse(await readFile(join(root, track.folder, 'score.json'), 'utf8'));
    const source = await readFile(join(root, track.folder, 'song.strudel'), 'utf8');
    let cpm;
    const pattern = await new AsyncFunction('Pattern', 'Hap', 'TimeSpan', 'samples', 'setcpm', `${source}\nreturn albumPattern;`)(
      Pattern, Hap, TimeSpan, async url => assert.equal(url, 'http://127.0.0.1:4179/samples/strudel.json'),
      value => { cpm = value; });
    assert.equal(cpm, track.bpm / 4);
    const end = track.duration * track.bpm / 240;
    const canonical = scorePattern(score).queryArc(0, end);
    const exported = pattern.queryArc(0, end);
    assert.equal(exported.length, score.events.length);
    assert.deepEqual(exported.map(h => h.value), canonical.map(h => h.value));
    assert.deepEqual(exported.map(h => [+h.whole.begin, +h.whole.end]), canonical.map(h => [+h.whole.begin, +h.whole.end]));
    assert.equal(pattern.queryArc(end, end + 8).length, 0);
  });
}

test('08 repeats the same piano world while subtracting its companions', async () => {
  const score = JSON.parse(await readFile(join(root, tracks[7].folder, 'score.json'), 'utf8'));
  const groups = Array.from({ length: 4 }, (_, pass) => {
    const start = landmarks[8].passes[pass];
    return score.events.filter(e => e.time >= start && e.time < start + landmarks[8].passLength);
  });
  assert.deepEqual(groups.map(events => [...new Set(events.map(e => e.instrument))].sort()),
    [['bass', 'guitar', 'piano'], ['bass', 'piano'], ['piano'], ['piano']]);
  const piano = (events, pass) => events.filter(e => e.instrument === 'piano' && !(pass === 3 && e.midi === 61))
    .map(({ time, phrase, tag, ...e }) => ({ ...e, time: +(time - landmarks[8].passes[pass]).toFixed(5) }));
  const first = piano(groups[0], 0);
  for (let i = 1; i < 4; i++) assert.deepEqual(piano(groups[i], i), first);
  assert.ok(first.length > 0);
  const intrusions = groups[3].filter(e => e.instrument === 'piano' && e.midi === 61);
  assert.ok(intrusions.length > 0, 'Fourth pass must add the requested C#4 pitch');
  assert.equal(score.events.filter(e => e.midi === 61).length, intrusions.length,
    'MIDI61 may occur only as the extra piano pitch in the fourth pass');
});

test('Short forms introduce real hooks early and keep their returns through the song', async () => {
  for (const track of tracks) {
    const score = JSON.parse(await readFile(join(root, track.folder, 'score.json'), 'utf8'));
    assert.ok(track.duration >= 150 && track.duration <= 210);
    assert.equal(score.duration, track.duration);
    assert.equal(score.bpm, track.bpm);
    const hooks = extractHookPhrases(score);
    assert.ok(hooks.length && hooks[0].start <= 6 && hooks[0].noteCount >= 8 && hooks[0].monophonic,
      `${track.id}: early eight-note melodic phrase, not a tagged token`);
    assert.ok(hooks.some(e => e.start >= 20 && e.noteCount >= 8) && hooks.some(e => e.start >= 80 && e.noteCount >= 8),
      `${track.id}: full hook returns`);
    assert.ok(score.events.filter(e => e.instrument !== 'room' && e.time < 8).length >= 14, `${track.id}: opening motion`);
    assert.ok(score.scenes.length >= 6 && score.scenes.length <= 10);
    assert.equal(score.scenes[0].start, 0);
    assert.equal(score.scenes.at(-1).end, track.duration);
    for (let i = 1; i < score.scenes.length; i++) assert.equal(score.scenes[i - 1].end, score.scenes[i].start);
    for (const e of score.events) {
      assert.ok(['time', 'duration', 'gain', 'pan', 'lpf', 'attack', 'release', 'midi'].every(k => Number.isFinite(e[k])));
      assert.ok(e.time >= 0 && e.time < score.duration && e.duration > 0 && e.gain > 0
        && e.pan >= 0 && e.pan <= 1 && e.lpf > 0 && e.attack >= 0 && e.release >= 0, `${track.id}: valid event controls`);
    }
    const onsets = [...new Set([0, score.duration - 12, ...score.events.filter(e =>
      !['room', 'noise'].includes(e.instrument) && e.time < score.duration - 12).map(e => e.time)])].sort((a, b) => a - b);
    assert.ok(onsets.slice(1).every((t, i) => t - onsets[i] <= 4.0001), `${track.id}: no onset drought`);
  }
});
test('Observed cross-track identities reject melodic or combined body clones across all 78 pairs', async () => {
  const scores = await Promise.all(tracks.map(t => readFile(join(root, t.folder, 'score.json'), 'utf8').then(JSON.parse)));
  const audit = buildIdentityAudit(scores);
  assert.equal(audit.pairs.length, 78);
  assert.equal(audit.status, 'pass', JSON.stringify(audit.failures, null, 2));
});
test('Actual instrument events and foreground roles follow independent song domains', async () => {
  for (const track of tracks) {
    const score = JSON.parse(await readFile(join(root, track.folder, 'score.json'), 'utf8'));
    const expected = identities[track.id];
    assert.ok(score.events.every(e => expected.instruments.includes(e.instrument)), `${track.id}: forbidden instrument`);
    const observed = buildIdentityAudit([score]).tracks[0];
    const lead = observed.instrumentRoles[expected.lead];
    assert.ok(lead && lead.hookOnsets >= 16 && lead.gainDurationShare >= .1, `${track.id}: foreground must be actual notes`);
    const bodyHookWeight = Object.values(observed.instrumentRoles).reduce((s, r) => s + r.hookGainDurationWeight, 0);
    assert.ok(lead.hookGainDurationWeight >= bodyHookWeight * .55, `${track.id}: declared lead does not carry actual themes`);
    if (track.id === 13) assert.ok(lead.gainDurationWeight > (observed.instrumentRoles.guitar?.gainDurationWeight ?? 0),
      '13: piano, not guitar, is foreground');
  }
});

test('All mix automation fits revised forms and protected solos clear previous direct tails', async () => {
  for (const track of tracks) {
    const mix = mixSettings[track.id];
    for (const row of mix.changes ?? []) assert.ok(row[0] + .3 < track.duration);
    for (const row of mix.closingLowpass ?? []) assert.ok(row[0] < track.duration);
    if (mix.silence) assert.ok(mix.silence < track.duration);
    if (mix.dry) {
      const [start, end] = mix.dry;
      assert.ok(0 < start && start < end && end < track.duration);
      const score = JSON.parse(await readFile(join(root, track.folder, 'score.json'), 'utf8'));
      const soloInstrument = track.id === 7 ? 'guitar' : 'piano';
      assert.ok(score.events.filter(e => start <= e.time && e.time < end).every(e => e.instrument === soloInstrument));
      assert.ok(score.events.filter(e => e.time < start && e.instrument !== soloInstrument)
        .every(e => e.time + e.duration + e.release <= start + .0001), `${track.id}: direct tails into solo`);
    }
  }
  assert.equal(mixSettings[10].silence, landmarks[10].silence);
  assert.equal(mixSettings[12].silence, landmarks[12].silence);
  const closing = mixSettings[13].closingLowpass;
  assert.equal(closing[0][0], landmarks[13].finalChord);
  assert.ok(closing.slice(1).every((row, i) => row[1] < closing[i][1]), '13: progressively closing lowpass');
});

const near = (a, b, tolerance = .00003) => Math.abs(a - b) < tolerance;
const scoreFor = async id => JSON.parse(await readFile(join(root, tracks[id - 1].folder, 'score.json'), 'utf8'));
const endOf = e => e.time + e.duration + e.release;

test('Cinematic shape preserves timing, internal stress and explicit protected notes', () => {
  const score = new Score({ bpm: 120, duration: 10 });
  score.note('piano', 0, 1, 'C4', { gain: .2 });
  score.note('piano', 5, 1, 'E4', { gain: .3 });
  score.note('piano', 8, 1, 'G4', { gain: .4, tag: 'protected' });
  const before = structuredClone(score.events);
  shape(score, { name: 'fixture', points: [[0, .5], [10, 2]], quiet: [0, 2], peak: [5, 7],
    minimumDb: 3, preserve: e => e.tag === 'protected' });
  assert.equal(score.events[0].gain, .1);
  assert.equal(score.events[1].gain, .3);
  assert.deepEqual(score.events[2], before[2]);
  assert.deepEqual(score.events.map(e => [e.time, e.duration, e.release, e.midi]),
    before.map(e => [e.time, e.duration, e.release, e.midi]));
  assert.equal(score.finish().cinematic.name, 'fixture');
});
test('Cinematic shape rejects invalid curves and mapped clocks before mutating events', () => {
  for (const invalid of [
    { points: [[0, 0], [10, 2]] }, { points: [[0, 1], [0, 2], [10, 1]] },
    { points: [[1, 1], [10, 2]] }, { quiet: [2, 1] }, { peak: [8, 11] },
    { minimumDb: NaN }, { mapTime: () => NaN },
  ]) {
    const score = new Score({ bpm: 120, duration: 10 });
    score.note('piano', 1, 1);
    const before = structuredClone(score.events);
    assert.throws(() => shape(score, { name: 'fixture', points: [[0, .5], [10, 2]],
      quiet: [0, 2], peak: [6, 8], minimumDb: 3, ...invalid }), RangeError);
    assert.deepEqual(score.events, before);
  }
});
test('Every cinematic track declares distinct non-silent contrast windows and actual arrangement edits', async () => {
  const names = new Set(), plans = new Set();
  for (const track of tracks) {
    const s = await scoreFor(track.id);
    const c = s.cinematic;
    assert.ok(c && c.minimumDb >= 2);
    names.add(c.name); plans.add(JSON.stringify(c.points));
    for (const [start, end] of [c.quiet, c.peak]) {
      assert.ok(end - start >= 6);
      assert.ok(s.events.some(e => e.time >= start && e.time < end && e.gain > 0));
    }
    if (track.id !== 8) assert.ok(s.events.some(e => e.tag?.startsWith('cinematic-')));
  }
  assert.equal(names.size, 13);
  assert.equal(plans.size, 13);
});

test('Expressive revision: all thirteen first themes have authored internal gain and unchanged tempos/forms', async () => {
  for (const track of tracks) {
    const s = await scoreFor(track.id);
    const first = s.events.find(e => e.tag === 'hook');
    const phrase = s.events.filter(e => e.tag === 'hook' && e.phrase === first.phrase && e.time < first.time + 20);
    assert.ok(new Set(phrase.map(e => e.gain)).size >= 5, `${track.id}: individual note weight`);
    assert.equal(s.duration, track.duration);
    assert.equal(s.bpm, track.bpm);
  }
});
test('Expressive01-04: development replaces redundant heads and the bass/quiet bridge have space', async () => {
  const [a, b, c, d] = await Promise.all([1, 2, 3, 4].map(scoreFor));
  assert.ok(a.events.some(e => e.tag === 'developed-refrain' && e.time >= 135 && e.time < 140));
  assert.ok(a.events.some(e => e.tag === 'doorway-resolution' && e.time === 156 && e.midi === 64));
  assert.equal(b.events.filter(e => e.tag === 'early-conversational-answer').length, 3);
  assert.ok(!b.events.some(e => e.tag === 'hook' && near(e.time, 9.375)));
  assert.equal(c.events.filter(e => e.tag === 'turnaround-before-head-out').length, 4);
  assert.ok(!c.events.some(e => e.tag === 'hook' && near(e.time, 140.20833)));
  assert.equal(c.events.filter(e => e.tag === 'bass-chorus-comment').length, 5);
  assert.ok(new Set(c.events.filter(e => e.tag === 'bass-chorus').map(e => e.gain)).size >= 8);
  assert.deepEqual([...new Set(d.events.filter(e => e.tag === 'elastic-bridge-voicing').map(e => e.time))],
    [96, 100.4, 104.7]);
  assert.equal(d.events.filter(e => e.tag === 'elastic-bridge-voicing').length, 6);
  assert.ok(d.events.filter(e => e.time < 96 && ['bass', 'brush', 'kick', 'snare'].includes(e.instrument))
    .every(e => endOf(e) <= 96));
});
test('Expressive05-06: connected long bows, omitted replies and suspended tango development', async () => {
  const a = await scoreFor(5), b = await scoreFor(6);
  const theme = a.events.filter(e => e.tag === 'hook' && e.time < 12);
  for (let i = 0; i < theme.length - 1; i++) {
    const slot = theme[i + 1].time - theme[i].time;
    if (slot > 1.7) assert.ok(theme[i + 1].time - endOf(theme[i]) < .04);
  }
  for (const time of [82.8, 88.8, 97.8]) {
    assert.ok(!a.events.some(e => e.tag === 'two-beat-answer' && near(e.time, time)));
  }
  assert.equal(a.events.find(e => e.tag === 'guitar-answer' && near(e.time, 114.2)).midi, 62);
  assert.deepEqual(b.events.filter(e => e.tag === 'suspended-subject-fragment').map(e => [e.time, e.midi]),
    [[96.05, 73], [98.05, 74]]);
  assert.ok(b.events.some(e => e.tag === 'hook' && near(e.time, 112.05)));
  assert.ok(b.events.some(e => e.tag === 'piano-development' && near(e.time, 162.1) && e.midi === 74));
  assert.ok(!b.events.some(e => e.tag === 'clipped-tango-chord' && e.time >= 162.3 && e.time < 162.5));
});
test('Expressive07: continuous drum clock, retained partial bars and exposed refrain arrivals', async () => {
  const s = await scoreFor(7), b = 60 / s.bpm;
  const kit = s.events.filter(e => ['warm-kick', 'warm-backbeat'].includes(e.tag));
  for (const e of kit) {
    const origin = e.time < 112 ? 0 : 136;
    assert.ok(near((e.time - origin) / b, Math.round((e.time - origin) / b)), `Off-grid kit ${e.time}`);
  }
  for (const boundary of [16, 44, 60, 88]) {
    const barStart = Math.ceil(boundary / (4 * b)) * 4 * b;
    assert.ok(kit.some(e => e.tag === 'warm-kick' && near(e.time, barStart)), `Missing downbeat after ${boundary}`);
  }
  const arrivals = s.events.filter(e => e.tag === 'hook' && e.midi === 79);
  for (const lead of arrivals) assert.ok(!s.events.some(e => ['downstroke', 'upstroke'].includes(e.tag)
    && e.midi >= 67 && Math.abs(e.time - lead.time) < .12998));
  assert.ok(!s.events.some(e => e.tag === 'nylon-melody' && e.time > 67 && e.time < 71 && e.midi === 81));
});
test('Expressive08-09: exact experiment plus developed modal contraction', async () => {
  const a = await scoreFor(8), b = await scoreFor(9);
  const intrusions = a.events.filter(e => e.tag === 'intrusive-inner-note');
  assert.deepEqual(intrusions.map(e => e.midi), [61, 61, 61, 61]);
  assert.equal(new Set(intrusions.map(e => e.gain)).size, 4);
  assert.equal(b.events.filter(e => e.tag === 'fragment-before-contraction').length, 5);
  assert.ok(!b.events.some(e => e.tag === 'hook' && near(e.time, 60 * 4 * 60 / 132)));
  for (const bar of [68, 76]) {
    const start = bar * 4 * 60 / 132;
    const low = b.events.find(e => e.tag === 'low-rumba-support' && near(e.time, start));
    assert.equal(low.midi, 38, 'D bass intensifies the Phrygian neighbor');
  }
});
test('Expressive10-11: deliberate arrivals and bounded bowed ornaments instead of long-tail piling', async () => {
  const a = await scoreFor(10), b = await scoreFor(11);
  for (const time of [.18, 64, 85.2]) assert.ok(a.events.some(e =>
    e.tag === 'independent-piano-bass' && near(e.time, time)));
  const final = a.events.filter(e => e.tag === 'hook' && e.time >= 132.2);
  assert.ok(near(final.at(-1).time, 142.89));
  assert.ok(endOf(final.at(-1)) > 144.8 && endOf(final.at(-1)) < 145.05);
  assert.ok(!a.events.some(e => e.tag === 'voiced-punctuation' && e.time >= 144.7 && e.time < 144.8));
  const theme = b.events.filter(e => e.tag === 'hook' && e.time < 12);
  assert.ok(theme[1].duration + theme[1].release < 60 / 126 * .5);
  assert.ok(theme[1].attack < .05);
  const line = b.events.filter(e => e.tag === 'descending-foundation');
  assert.ok(near(line[2].time, 52 + 3 * 60 / 126));
  assert.ok(near(line[3].time, 52 + 6 * 60 / 126));
});
test('Expressive12-13: genuine solo breaths, coherent final groove and unmodified ending envelopes', async () => {
  const a = await scoreFor(12), b = await scoreFor(13);
  for (const [start, end] of [[119.99375, 120.3375], [122.30625, 122.5875]]) {
    assert.ok(!a.events.some(e => e.time < end && endOf(e) > start), `Filled written breath ${start}`);
  }
  assert.equal(a.events.find(e => e.tag === 'independent-thumb' && near(e.time, 83.8)).midi, 47);
  assert.deepEqual(a.events.filter(e => e.instrument === 'piano').map(e => [e.time, e.midi]),
    [[149, 60], [154, 64]]);
  const roots = b.events.filter(e => e.tag === 'grounded-root');
  for (const e of roots) {
    const origin = e.time < 140 ? 0 : 148;
    assert.ok(near((e.time - origin - .015) / (4 * 60 / 108),
      Math.round((e.time - origin - .015) / (4 * 60 / 108))), `Off-grid root ${e.time}`);
  }
  assert.ok(b.events.some(e => e.tag === 'inner-voice-response' && e.time > 23 && e.time < 24),
    'Fractional last bar is not silently discarded');
  const chords = b.events.filter(e => e.tag === 'weighted-piano-block' && e.time < 5);
  const c = chords.filter(e => e.time < .1).map(e => e.midi);
  const f = chords.filter(e => e.time > 2.2 && e.time < 2.3).map(e => e.midi);
  assert.equal(c.filter(p => f.includes(p)).length, 3);
  assert.deepEqual(b.events.filter(e => e.tag === 'last-major7').map(e => [e.time, e.midi, e.duration, e.release]),
    [[186, 48, 4, 8], [186, 55, 3, 8], [186, 59, 2, 8], [186, 64, 1, 8]]);
});
