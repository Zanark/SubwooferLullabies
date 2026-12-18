import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { dirname, isAbsolute, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';

const UNPITCHED = new Set(['kick', 'snare', 'hat', 'brush', 'room', 'noise']);
const BACKGROUND = new Set(['room', 'noise']);
const BINS = 24;
const EPS = 1e-4;
const round = x => +x.toFixed(6);
const sum = xs => xs.reduce((a, b) => a + b, 0);
const mean = xs => xs.length ? sum(xs) / xs.length : 0;
const normalize = xs => sum(xs) > 0 ? xs.map(x => x / sum(xs)) : xs.map(() => 0);
const overlap = (a, b) => sum(a.map((x, i) => Math.min(x, b[i])));
const median = xs => [...xs].sort((a, b) => a - b)[Math.floor(xs.length / 2)];
const difference = xs => xs.slice(1).map((x, i) => x - xs[i]);
const pc = n => ((n % 12) + 12) % 12;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');

export const identityThresholds = Object.freeze({
  minimumThemeNotes: 8,
  minimumPhraseCoverage: .8,
  nearMelodyPitchAgreement: .875,
  nearMelodyIntervalError: .75,
  nearMelodyRhythmLogError: .12,
  copiedBodyWindowCoverage: .65,
  bodyPitchClassOverlap: .94,
  bodyOnsetAccentOverlap: .94,
  bodyRoleOverlap: .94,
  bodyDensityRatio: .85,
  strictHarmonicTimelineOverlap: .97,
});

function validate(score) {
  const prefix = `Track ${score?.id ?? '(missing id)'}`;
  if (score?.id === undefined || !Number.isFinite(score.duration) || score.duration <= 20
      || !Number.isFinite(score.bpm) || score.bpm <= 0 || !Array.isArray(score.events) || !score.events.length) {
    throw new Error(`${prefix}: requires id, positive BPM, duration >20s and nonempty events`);
  }
  for (const [i, e] of score.events.entries()) {
    if (!['time', 'duration', 'midi', 'gain', 'release'].every(k => Number.isFinite(e[k]))
        || e.time < 0 || e.time >= score.duration || e.duration <= 0 || e.release < 0 || e.gain < 0
        || !Number.isInteger(e.midi) || typeof e.instrument !== 'string' || !e.instrument) {
      throw new Error(`${prefix}: invalid timing/pitch/gain/instrument at event ${i}`);
    }
  }
  if (score.beat !== undefined && (!Number.isFinite(score.beat) || Math.abs(score.beat - 60 / score.bpm) > EPS)) {
    throw new Error(`${prefix}: beat disagrees with quarter-note BPM`);
  }
  const meter = score.meter ?? '4/4';
  const match = /^([1-9]\d*)\/(2|4|8|16)$/.exec(meter);
  if (meter !== 'free' && !match) throw new Error(`${prefix}: invalid meter ${meter}`);
  const barBeats = meter === 'free' ? 4 : +match[1] * 4 / +match[2];
  if (score.barBeats !== undefined && (!Number.isFinite(score.barBeats) || Math.abs(score.barBeats - barBeats) > EPS)) {
    throw new Error(`${prefix}: barBeats disagrees with meter`);
  }
  return { beat: 60 / score.bpm, barBeats, meter,
    meterBasis: score.meter === undefined ? 'legacy 4/4 assumption (meter absent)'
      : meter === 'free' ? 'four-quarter analysis grid only; not a claim of metered performance' : 'score meter' };
}

function phrase(events, beat, key, inferred = false) {
  const pitches = events.map(e => e.midi);
  const intervals = difference(pitches);
  const ioi = difference(events.map(e => e.time / beat));
  return {
    phrase: key, instrument: events[0].instrument, start: events[0].time,
    end: Math.max(...events.map(e => e.time + e.duration)), noteCount: events.length,
    inferred, monophonic: ioi.every(x => x > EPS), pitches, intervals,
    contour: intervals.map(Math.sign), ioiQuarterBeats: ioi.map(round),
    ioiRelative: ioi.map(x => round(x / (mean(ioi) || 1))),
    eventWeight: sum(events.map(e => e.duration * e.gain ** 2)),
  };
}

// Phrase IDs can be reused by copied passes. A rest separating invocations starts a new run.
export function extractHookPhrases(score) {
  const beat = 60 / score.bpm;
  const groups = new Map();
  const hooks = score.events.filter(e => e.tag === 'hook' && !UNPITCHED.has(e.instrument) && e.gain > 0)
    .sort((a, b) => a.time - b.time || a.midi - b.midi);
  for (const e of hooks) {
    const key = `${e.instrument}\0${e.phrase ?? '(untitled)'}`;
    if (!groups.has(key)) groups.set(key, []);
    groups.get(key).push(e);
  }
  const result = [];
  for (const [key, events] of groups) {
    let run = [];
    const flush = () => {
      if (run.length) result.push(phrase(run, beat, key.split('\0')[1], !run[0].phrase));
      run = [];
    };
    for (const e of events) {
      const last = run.at(-1);
      if (last && e.time - last.time > Math.max(4 * beat, last.duration + 2 * beat) + EPS) flush();
      run.push(e);
    }
    flush();
  }
  return result.sort((a, b) => a.start - b.start);
}

function compareMelody(a, b) {
  const n = Math.min(a.noteCount, b.noteCount);
  if (n < identityThresholds.minimumThemeNotes || n / Math.max(a.noteCount, b.noteCount) < .8
      || !a.monophonic || !b.monophonic) return null;
  let best = null;
  for (let ai = 0; ai <= a.noteCount - n; ai++) {
    for (let bi = 0; bi <= b.noteCount - n; bi++) {
      const ap = a.pitches.slice(ai, ai + n), bp = b.pitches.slice(bi, bi + n);
      const transposition = median(bp.map((x, i) => x - ap[i]));
      const agreement = mean(ap.map((x, i) => +(bp[i] - x === transposition)));
      const ia = difference(ap), ib = difference(bp);
      const intervalError = mean(ia.map((x, i) => Math.min(12, Math.abs(x - ib[i]))));
      const ar = a.ioiQuarterBeats.slice(ai, ai + n - 1), br = b.ioiQuarterBeats.slice(bi, bi + n - 1);
      const rhythmError = mean(ar.map((x, i) => Math.abs(Math.log((x / mean(ar)) / (br[i] / mean(br))))));
      const evidence = { noteCount: n, offsets: [ai, bi], transpositionSemitones: transposition,
        pitchAgreement: round(agreement), intervalMeanAbsoluteError: round(intervalError),
        contourAgreement: round(mean(ia.map((x, i) => +(Math.sign(x) === Math.sign(ib[i]))))),
        rhythmMeanAbsoluteLogRatio: round(rhythmError),
        intervals: [ia, ib], relativeIOIs: [ar.map(x => round(x / mean(ar))), br.map(x => round(x / mean(br)))],
        starts: [a.start, b.start], instruments: [a.instrument, b.instrument], phrases: [a.phrase, b.phrase],
        informative: new Set(ap.map(pc)).size >= 4 && new Set(ia).size >= 3 };
      if (!best || agreement > best.pitchAgreement
          || (agreement === best.pitchAgreement && rhythmError < best.rhythmMeanAbsoluteLogRatio)) best = evidence;
    }
  }
  return best;
}

const melodyDuplicate = m => m && m.informative && (
  m.pitchAgreement === 1 || (m.pitchAgreement >= identityThresholds.nearMelodyPitchAgreement
    && m.intervalMeanAbsoluteError <= identityThresholds.nearMelodyIntervalError
    && m.rhythmMeanAbsoluteLogRatio <= identityThresholds.nearMelodyRhythmLogError));

function occupiedSeconds(events, start, end) {
  let total = 0, right = start;
  for (const e of events) {
    const a = Math.max(start, e.time), b = Math.min(end, e.time + e.duration + e.release);
    if (b > Math.max(a, right)) total += b - Math.max(a, right);
    right = Math.max(right, b);
  }
  return total;
}

function observe(score) {
  const timing = validate(score);
  const start = 8, end = score.duration - 12, span = end - start;
  const all = [...score.events].sort((a, b) => a.time - b.time || a.midi - b.midi);
  const body = all.filter(e => e.time >= start && e.time < end && !BACKGROUND.has(e.instrument) && e.gain > 0);
  if (!body.length) throw new Error(`Track ${score.id}: no positive-gain body events in [8,duration-12)`);
  const byInstrument = new Map();
  for (const e of body) {
    if (!byInstrument.has(e.instrument)) byInstrument.set(e.instrument, []);
    byInstrument.get(e.instrument).push(e);
  }
  const pitchClass = Array(12).fill(0), counts = Array(12).fill(0);
  const onsets = Array(BINS).fill(0), accents = Array(BINS).fill(0);
  const harmonicTimeline = Array.from({ length: 16 }, () => Array(12).fill(0));
  const roles = {};
  for (const e of body) {
    const held = Math.min(e.duration, end - e.time);
    const weight = held * e.gain ** 2;
    const bin = Math.floor(((e.time / timing.beat / timing.barBeats) % 1) * BINS + 1e-6) % BINS;
    onsets[bin]++;
    accents[bin] += e.gain ** 2;
    if (!UNPITCHED.has(e.instrument)) {
      pitchClass[pc(e.midi)] += weight;
      counts[pc(e.midi)]++;
      harmonicTimeline[Math.min(15, Math.floor((e.time - start) / span * 16))][pc(e.midi)] += weight;
    }
  }
  const totalWeight = sum(body.map(e => Math.min(e.duration, end - e.time) * e.gain ** 2));
  const totalHeld = sum(body.map(e => Math.min(e.duration, end - e.time)));
  for (const [instrument, events] of byInstrument) {
    const held = sum(events.map(e => Math.min(e.duration, end - e.time)));
    const weight = sum(events.map(e => Math.min(e.duration, end - e.time) * e.gain ** 2));
    const hooks = events.filter(e => e.tag === 'hook');
    roles[instrument] = {
      onsets: events.length, onsetShare: round(events.length / body.length),
      heldSeconds: round(held), durationShare: round(held / totalHeld),
      occupiedFractionIncludingRelease: round(occupiedSeconds(events, start, end) / span),
      meanGain: round(mean(events.map(e => e.gain))), gainDurationWeight: round(weight),
      gainDurationShare: round(weight / totalWeight),
      medianMidi: median(events.map(e => e.midi)), hookOnsets: hooks.length,
      hookGainDurationWeight: round(sum(hooks.map(e => e.duration * e.gain ** 2))),
    };
  }
  // Untagged onset windows make a cosmetic new hook insufficient to hide a copied body.
  const windows = [];
  for (const [instrument, events] of byInstrument) {
    if (UNPITCHED.has(instrument)) continue;
    const attacks = [];
    for (const e of events) {
      const last = attacks.at(-1);
      if (last && e.time - last.at(-1).time <= timing.beat * .075) last.push(e);
      else attacks.push([e]);
    }
    for (let i = 0; i + 8 <= attacks.length; i++) {
      const chunk = attacks.slice(i, i + 8);
      const times = chunk.map(es => es[0].time), iois = difference(times);
      if (Math.max(...iois) > timing.beat * 4 + EPS) continue;
      const pitches = chunk.map(es => Math.max(...es.map(e => e.midi)));
      const relative = pitches.map(p => p - pitches[0]);
      const shapes = chunk.map(es => [...new Set(es.map(e => e.midi - Math.max(...es.map(n => n.midi))))].sort((a, b) => a - b));
      const rhythm = iois.map(x => Math.round(x / mean(iois) * 20));
      windows.push({ key: JSON.stringify([relative, shapes, rhythm]), instrument,
        start: times[0], pitches, ioiQuarterBeats: iois.map(x => round(x / timing.beat)) });
    }
  }
  const phrases = extractHookPhrases(score);
  const usable = phrases.filter(p => p.noteCount >= 8 && p.monophonic);
  const repeatedThemes = usable.filter(p => usable.some(q => q !== p && q.start >= start
    && q.start < end && melodyDuplicate(compareMelody(p, q))));
  return {
    report: {
      id: score.id, title: score.title ?? String(score.id), scoreRevision: score.revision ?? null,
      score_sha256: null,
      sourceMetadataPresent: Boolean(score.identity), bpm: score.bpm, ...timing,
      bodyWindowSeconds: [start, end], bodyEventCount: body.length,
      pitchClassCounts: counts, pitchClassGainDurationDistribution: normalize(pitchClass).map(round),
      naturalNoteEventFraction: round(sum([0, 2, 4, 5, 7, 9, 11].map(i => counts[i])) / Math.max(1, sum(counts))),
      instrumentRoles: roles, withinBarOnsetDistribution: normalize(onsets).map(round),
      withinBarAccentDistribution: normalize(accents).map(round), onsetProfileBins: BINS,
      harmonicTimeline: harmonicTimeline.map(frame => normalize(frame).map(round)),
      bodyOnsetsPerQuarterBeat: round(body.length / (span / timing.beat)),
      hookPhrases: phrases, repeatedThemeStarts: repeatedThemes.map(p => p.start),
      bodyWindowFingerprintCount: windows.length,
      measurements: 'Scheduled events only: gain²×held-duration is a role proxy, not heard loudness; occupancy includes release, not room convolution.',
    },
    windows, repeatedThemes,
  };
}

function rotate(a, n) { return a.map((_, i) => a[(i + n) % 12]); }
function compareBodies(a, b) {
  const ar = a.report, br = b.report;
  const pcOverlaps = Array.from({ length: 12 }, (_, shift) =>
    overlap(ar.pitchClassGainDurationDistribution, rotate(br.pitchClassGainDurationDistribution, shift)));
  const shift = pcOverlaps.indexOf(Math.max(...pcOverlaps));
  const roleKeys = [...new Set([...Object.keys(ar.instrumentRoles), ...Object.keys(br.instrumentRoles)])];
  const roleOverlap = field => sum(roleKeys.map(k => Math.min(ar.instrumentRoles[k]?.[field] ?? 0, br.instrumentRoles[k]?.[field] ?? 0)));
  const indexA = new Map(a.windows.map(w => [w.key, w]));
  const indexB = new Map(b.windows.map(w => [w.key, w]));
  const matchesA = a.windows.filter(w => indexB.has(w.key));
  const matchesB = b.windows.filter(w => indexA.has(w.key));
  const onsetOverlap = overlap(ar.withinBarOnsetDistribution, br.withinBarOnsetDistribution);
  const accentOverlap = overlap(ar.withinBarAccentDistribution, br.withinBarAccentDistribution);
  const timeline = mean(ar.harmonicTimeline.map((frame, i) => overlap(frame, rotate(br.harmonicTimeline[i], shift))));
  const coverage = [matchesA.length / Math.max(1, a.windows.length), matchesB.length / Math.max(1, b.windows.length)];
  const role = Math.min(roleOverlap('onsetShare'), roleOverlap('durationShare'), roleOverlap('gainDurationShare'));
  const density = Math.min(ar.bodyOnsetsPerQuarterBeat, br.bodyOnsetsPerQuarterBeat)
    / Math.max(ar.bodyOnsetsPerQuarterBeat, br.bodyOnsetsPerQuarterBeat);
  const duplicate = Math.max(...pcOverlaps) >= .94 && Math.min(onsetOverlap, accentOverlap) >= .94
    && role >= .94 && density >= .85
    && (Math.min(...coverage) >= .65 || (timeline >= .97 && role >= .97
      && Math.min(onsetOverlap, accentOverlap) >= .98 && density >= .9));
  return {
    duplicate, absolutePitchClassOverlap: round(pcOverlaps[0]),
    transpositionAlignedPitchClassOverlap: round(Math.max(...pcOverlaps)), pitchClassShift: shift,
    onsetProfileOverlap: round(onsetOverlap), accentProfileOverlap: round(accentOverlap),
    instrumentRoleOverlap: round(role), onsetDensityRatio: round(density),
    harmonicTimelineOverlap: round(timeline), sharedEightOnsetWindowCoverage: coverage.map(round),
    sharedWindowExamples: matchesA.slice(0, 3).map(w => {
      const other = indexB.get(w.key);
      return { starts: [w.start, other.start], instruments: [w.instrument, other.instrument],
        pitches: [w.pitches, other.pitches], ioiQuarterBeats: [w.ioiQuarterBeats, other.ioiQuarterBeats] };
    }),
  };
}

/** Pure event analysis. legacy=true reports old material without imposing new hook/phrase-ID rules. */
export function buildIdentityAudit(scores, { legacy = false } = {}) {
  if (!Array.isArray(scores) || !scores.length) throw new Error('Identity audit requires a nonempty array of scores');
  if (new Set(scores.map(s => s.id)).size !== scores.length) throw new Error('Identity audit: duplicate track IDs');
  const observed = scores.map(observe), failures = [], pairs = [];
  if (!legacy) {
    for (const track of observed) {
      const t = track.report, first = t.hookPhrases[0];
      if (!first || first.noteCount < 8 || !first.monophonic || first.start > 6) {
        failures.push({ code: 'invalid-first-hook', tracks: [t.id],
          evidence: first ?? null, message: 'First actual hook invocation must be a monophonic 8+note phrase starting by 6s.' });
      }
      if (!track.repeatedThemes.some(p => p.start >= 20) || !track.repeatedThemes.some(p => p.start >= 80)) {
        failures.push({ code: 'missing-body-theme-returns', tracks: [t.id],
          evidence: t.repeatedThemeStarts, message: 'An actual 8+note theme must recur in the body after 20s and after 80s; tags alone are insufficient.' });
      }
    }
  }
  for (let i = 0; i < observed.length; i++) {
    for (let j = i + 1; j < observed.length; j++) {
      const a = observed[i], b = observed[j], ids = [a.report.id, b.report.id];
      const themesA = a.repeatedThemes, themesB = b.repeatedThemes;
      let closest = null, duplicate = null;
      for (const pa of themesA) for (const pb of themesB) {
        const m = compareMelody(pa, pb);
        if (m && (!closest || m.pitchAgreement > closest.pitchAgreement
            || (m.pitchAgreement === closest.pitchAgreement
              && m.rhythmMeanAbsoluteLogRatio < closest.rhythmMeanAbsoluteLogRatio))) closest = m;
        if (melodyDuplicate(m) && (!duplicate || m.pitchAgreement > duplicate.pitchAgreement)) duplicate = m;
      }
      const body = compareBodies(a, b), codes = [];
      if (duplicate) {
        codes.push('duplicate-main-theme');
        failures.push({ code: codes.at(-1), tracks: ids, evidence: duplicate,
          message: 'Repeated core themes have identical or near-identical transposition-normalized melody.' });
      }
      if (body.duplicate) {
        codes.push('duplicate-core-arrangement');
        failures.push({ code: codes.at(-1), tracks: ids, evidence: body,
          message: 'Core material jointly matches pitch-class use, onset/accent pattern, instrument roles and copied sequences or harmonic timeline.' });
      }
      pairs.push({ tracks: ids, status: codes.length ? 'fail' : 'pass', failures: codes,
        closestRepeatedTheme: closest, body });
    }
  }
  return {
    revision: 'observed-identity-v1', status: failures.length ? 'fail' : 'pass', failures,
    tracks: observed.map(t => t.report), pairs, thresholds: identityThresholds,
    method: {
      transitions: 'Ignore body onsets before 8s and in the last 12s. Opening themes still count if repeated into the body.',
      melody: 'Compare complete 8+note invocations with >=80% length coverage, transposition-normalized pitches/intervals/contours and mean-normalized quarter-beat IOIs. Exact informative repeated melodies fail even with rewritten rhythm; near matches require <=0.12 mean absolute log rhythm ratio.',
      body: 'All positive-gain body notes, regardless of tags/style labels. 24-bin bar-phase onsets/accents, 12 pitch classes, 16 relative-time harmonic frames, per-instrument duration/gain roles and untagged eight-onset fingerprints.',
      legacy: legacy ? 'Missing identity/phrase metadata is not a failure. Hook runs are inferred by instrument and time gaps; body features do not need tags. New 8+note/early-return requirements are not retroactively imposed.' : false,
      thresholdRationale: 'Conservative regression gates, not a diversity score: >=7/8 aligned pitches plus small interval/rhythm error for near themes; body rejection requires >=94% overlap in several independent event features plus >=65% shared windows or a >=97% harmonic timeline. Ordinary short cells and harmony alone do not fail.',
    },
    caveat: 'Event-derived regression evidence, not heard-audio analysis or proof of subjective distinctness. Shared diatonic notes, ordinary harmony and short transition echoes are permitted. Passing requires listening review and does not guarantee user approval.',
  };
}

async function loadAlbum(root) {
  const albumPath = join(root, 'album.json');
  let album;
  try { album = JSON.parse(await readFile(albumPath, 'utf8')); }
  catch (error) { throw new Error(`Cannot read album ${albumPath}: ${error.message}`); }
  if (!Array.isArray(album.tracks) || album.tracks.length !== 13) throw new Error(`${albumPath}: expected thirteen tracks`);
  const scores = [], hashes = [];
  for (const track of album.tracks) {
    const path = join(root, track.folder, 'score.json');
    try {
      const bytes = await readFile(path), score = JSON.parse(bytes.toString('utf8'));
      if (score.id !== track.id) throw new Error('score ID differs from album track');
      scores.push(score);
      hashes.push({ id: score.id, path, score_sha256: sha(bytes) });
    } catch (error) { throw new Error(`Cannot analyze score ${path}: ${error.message}`); }
  }
  return { album, scores, hashes };
}

function bindScoreBytes(audit, files) {
  const hashes = new Map(files.map(file => [file.id, file.score_sha256]));
  for (const track of audit.tracks) {
    const hash = hashes.get(track.id);
    if (typeof hash !== 'string' || !/^[a-f0-9]{64}$/.test(hash)) {
      throw new Error(`Missing score-byte SHA256 binding for track ${track.id}`);
    }
    track.score_sha256 = hash;
  }
  audit.scoreFiles = files;
}

async function main() {
  const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
  const args = process.argv.slice(2);
  if (args.some(arg => !arg.startsWith('--baseline=')) || args.length > 1) {
    throw new Error('Usage: node tools\\identity_audit.mjs [--baseline=ABSOLUTE_ARCHIVE_PATH]');
  }
  const current = await loadAlbum(root);
  const audit = buildIdentityAudit(current.scores);
  audit.albumRevision = current.album.revision;
  bindScoreBytes(audit, current.hashes);
  audit.generatedAt = new Date().toISOString();
  if (args.length) {
    const baselinePath = args[0].slice('--baseline='.length);
    if (!isAbsolute(baselinePath)) throw new Error('--baseline must be an absolute archive directory');
    const before = await loadAlbum(baselinePath);
    const baseline = buildIdentityAudit(before.scores, { legacy: true });
    bindScoreBytes(baseline, before.hashes);
    audit.baseline = { path: baselinePath, albumRevision: before.album.revision,
      scoreFiles: before.hashes, audit: baseline,
      beforeAfterPairs: audit.pairs.map(pair => {
        const previous = baseline.pairs.find(p => p.tracks.join(',') === pair.tracks.join(','));
        if (!previous) throw new Error(`Baseline missing pair ${pair.tracks.join('/')}`);
        return { tracks: pair.tracks, before: previous.status, after: pair.status,
          pitchClassOverlap: [previous.body.absolutePitchClassOverlap, pair.body.absolutePitchClassOverlap],
          roleOverlap: [previous.body.instrumentRoleOverlap, pair.body.instrumentRoleOverlap],
          sharedWindowCoverage: [previous.body.sharedEightOnsetWindowCoverage, pair.body.sharedEightOnsetWindowCoverage] };
      }) };
  }
  const path = join(root, 'production', 'song-identity-audit.json');
  await mkdir(dirname(path), { recursive: true });
  await writeFile(path, `${JSON.stringify(audit, null, 2)}\n`);
  console.log(`${audit.status.toUpperCase()}: ${audit.tracks.length} tracks, ${audit.pairs.length} pairs, ${audit.failures.length} violations; ${path}`);
  for (const failure of audit.failures) console.error(`${failure.tracks.join('/')}: ${failure.code}: ${failure.message}`);
  if (audit.status !== 'pass') process.exitCode = 1;
}

if (process.argv[1] && resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  main().catch(error => { console.error(error.stack); process.exitCode = 1; });
}
