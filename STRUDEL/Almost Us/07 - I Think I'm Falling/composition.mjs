import { Score } from '../shared/score.mjs';
import { tracks, landmarks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[6]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const { breakdownStart, soloEnd, returnStart, returnEnd } = landmarks[7];
  const refrain = ['D5', 'B4', 'G5', 'F#5', 'E5', 'D5', 'B4', 'D5', 'E5', 'G5', 'F#5', 'G5'];
  const refrainBeats = [1, .5, 1.5, .5, .5, 2, 1, 1, 1.5, .5, 2, 4];
  const lowerVoice = ['B4', 'G4', 'D5', 'D5', 'C5', 'B4', 'G4', 'A4', 'C5', 'E5', 'D5', 'E5'];
  const lead = { gain: .335, pan: .55, lpf: 8100, attack: .003, release: .07, gate: .66 };
  const refrainWeight = [.88, .77, 1.07, .85, .81, .96, .84, .91, 1.02, 1.05, .88, .93];
  const clockHarmony = new Map();
  const harmony = {
    G: { root: 'G2', fifth: 'D3', approach: 'A2', strings: ['G2', 'D3', 'G3', 'B3', 'D4', 'G4'], piano: ['B3', 'D4', 'A4'] },
    DF: { root: 'F#2', fifth: 'A2', approach: 'F#2', strings: ['F#2', 'A2', 'D3', 'A3', 'D4', 'F#4'], piano: ['A3', 'D4', 'F#4'] },
    Em: { root: 'E2', fifth: 'B2', approach: 'D3', strings: ['E2', 'B2', 'E3', 'G3', 'B3', 'E4'], piano: ['G3', 'B3', 'D4'] },
    C: { root: 'C3', fifth: 'G2', approach: 'B2', strings: ['C3', 'G3', 'C4', 'E4', 'G4'], piano: ['E3', 'G3', 'D4'] },
    Am: { root: 'A2', fifth: 'E3', approach: 'C3', strings: ['A2', 'E3', 'G3', 'C4', 'E4'], piano: ['G3', 'C4', 'E4'] },
    D: { root: 'D3', fifth: 'A2', approach: 'F#2', strings: ['D3', 'A3', 'D4', 'F#4', 'A4'], piano: ['A3', 'C4', 'F#4'] },
    Ds: { root: 'D3', fifth: 'A2', approach: 'D3', strings: ['D3', 'A3', 'D4', 'G4', 'A4'], piano: ['A3', 'D4', 'G4'] },
    Bm: { root: 'B2', fifth: 'F#3', approach: 'A2', strings: ['B2', 'F#3', 'A3', 'D4', 'F#4'], piano: ['A3', 'D4', 'F#4'] },
    GB: { root: 'B2', fifth: 'D3', approach: 'C3', strings: ['B2', 'D3', 'G3', 'B3', 'D4', 'G4'], piano: ['B3', 'D4', 'G4'] },
  };
  const hook = (time, end, gain = .335, doubled = true) => {
    line('guitar', time, refrain, refrainBeats, { ...lead, gain, tag: 'hook',
      touch: refrainWeight.map((weight, i) => ({
        gain: gain * weight, gate: [2, 9, 11].includes(i) ? .76 : .62,
      })) }, end);
    if (doubled) line('guitar', time, lowerVoice.map((pitch, i) => [2, 9, 11].includes(i) ? null : pitch), refrainBeats,
      { ...lead, gain: .105, pan: .57, tag: 'hook-harmony' }, end);
  };
  const melody = (time, pitches, beats, end, options = {}) => {
    line('guitar', time, pitches, beats, { ...lead, gain: .305, tag: 'nylon-melody',
      touch: beats.map((length, i) => ({ gain: (options.gain ?? .305)
        * (length <= .5 ? .81 : i === pitches.length - 1 ? .88 : 1) })), ...options }, end);
  };
  const stroke = (time, h, up, strength, end, spare = false, broad = false) => {
    const pitches = up ? h.strings.slice(-3).reverse() : spare ? h.strings.slice(-3) : h.strings;
    chord('guitar', time, (broad ? .73 : up ? .26 : .31) * b, pitches,
      { gain: strength, pan: .61, lpf: 6800, attack: .003, release: broad ? .14 : .095,
        strum: up ? .009 : .011, tag: up ? 'upstroke' : 'downstroke' }, end);
  };
  const foundation = (start, end, changes, style) => {
    const full = style === 'chorus' || style === 'return';
    const bare = style === 'bare';
    const rebuilding = style === 'rebuild';
    const coda = style === 'coda';
    const origin = start < breakdownStart ? 0 : start >= returnStart ? returnStart : start;
    const tailEnd = start < breakdownStart ? breakdownStart : end;
    const inside = (time, margin = .08) => time >= start - .00001 && time + margin < end;
    let change = 0;
    for (let bar = Math.floor((start - origin) / s.bar + .000001), at = origin + bar * s.bar;
      at < end - .12; at = origin + ++bar * s.bar) {
      const key = `${origin}:${bar}`;
      if (!clockHarmony.has(key)) clockHarmony.set(key, harmony[changes[change++ % changes.length]]);
      const h = clockHarmony.get(key);
      const strokes = bare ? [[0, false], [2, true]]
        : coda ? [[0, false], [1.5, true], [3, false]]
          : full || style === 'lift' ? [[0, false], [1, false], [1.5, true], [2.5, true], [3, false], [3.5, true]]
            : [[0, false], [1, false], [1.5, true], [3, false], [3.5, true]];
      strokes.forEach(([offset, up]) => {
        const time = at + offset * b;
        if (!inside(time, .075)) return;
        const gain = bare ? .063 : coda ? .067 : full ? (up ? .070 : .084) : (up ? .061 : .074);
        stroke(time, h, up, gain, tailEnd, bare, offset === 0);
      });
      if (style === 'return' && bar >= 8 && bar % 2 === 0 && inside(at + .5 * b, .075)) {
        stroke(at + .5 * b, h, true, .066, tailEnd);
      }
      if (bare || rebuilding) continue;

      const bassOffsets = full ? [0, 2, 3.5] : coda ? [0] : [0, 2.5];
      bassOffsets.forEach((offset, i) => {
        const time = at + offset * b;
        if (!inside(time, .09)) return;
        note('bass', time, (i === 0 ? 1.1 : .55) * b, i === 0 ? h.root : i === 1 ? h.fifth : h.approach,
          { gain: full ? (i === 0 ? .188 : .165) : .155, pan: .5, lpf: 1400, attack: .015,
            release: .13, tag: 'pop-bass' }, tailEnd);
      });
      if (bar % 2 === 0 && inside(at, .12)) {
        chord('piano', at, (full ? 1.5 : 1) * b, h.piano,
          { gain: full ? .083 : .072, pan: .4, lpf: 6000, attack: .003, release: .24,
            strum: .002, tag: 'sparse-piano-support' }, tailEnd);
      }
      if (coda) continue;
      const kicks = full ? [0, 2] : [0];
      kicks.forEach(offset => {
        const time = at + offset * b;
        if (!inside(time)) return;
        note('kick', time, .055, 'C4',
          { gain: full ? .081 : .052, pan: .5, attack: .001, release: .05, lpf: 1750, tag: 'warm-kick' }, tailEnd);
      });
      [1, 3].forEach(offset => {
        const time = at + offset * b;
        if (!inside(time)) return;
        note(full || style === 'lift' ? 'snare' : 'brush', time, .06, 'C4',
          { gain: full ? (style === 'return' ? .082 : .074) : style === 'lift' ? .06 : .05,
            pan: .47, attack: .004, release: .07, lpf: 4100, tag: 'warm-backbeat' }, tailEnd);
      });
      if (full && bar % 2 && inside(at + 3.5 * b)) {
        note('brush', at + 3.5 * b, .07, 'C4',
          { gain: .046, pan: .43, attack: .01, release: .075, lpf: 4500, tag: 'brush-pickup' }, tailEnd);
      }
    }
  };

  s.scene(0, 16, 'Refrain / the day opens',
    'A high nylon melody leaps from B4 to G5 and resolves through F-sharp; lower double stops and audible down/up chord strokes make an immediate G-major refrain.');
  s.scene(16, 44, 'Verse / a lighter ordinary day',
    'The guitar sings a lower, separately written verse over open strums and brushes. Sparse piano chords support rather than answer every phrase.');
  s.scene(44, 60, 'Lift / let the thought rise',
    'Bm7, Am7 and suspended D open the register and strengthen the backbeat without strings or busy hats.');
  s.scene(60, 88, 'Chorus / I think I am falling',
    'G, D/F-sharp, Em and C carry the double-stop refrain; full down/up strums and warm kick/snare distinguish the chorus from the verse.');
  s.scene(88, breakdownStart, 'Turn / noticing the good part',
    'A changing bass route and a shorter guitar sentence approach the exact 112-second boundary. Every earlier non-guitar envelope is bounded there.');
  s.scene(breakdownStart, soloEnd, 'Breakdown / only the guitar',
    'Exactly 112-118 seconds has only quiet guitar chords and a stripped melody. No non-guitar onset or authored release tail crosses into this scene.');
  s.scene(soloEnd, returnStart, 'Rebuild / one part at a time',
    'Piano chord support enters at 118 seconds, bass at 130, and percussion stays absent until 136. There are no strings at any point.');
  s.scene(returnStart, returnEnd, 'Full return / let the good part be good',
    'Forty seconds of full open-strum pop restore the high double stops, moving bass, kick and snare. A later upper answer changes the register without importing another song’s theme.');
  s.scene(returnEnd, s.meta.duration, 'Coda / the feeling is mine',
    'The kit leaves at 176, the refrain loses its lower double stops, and a short G-add-nine cadence ends the song without declaring the feeling mutual.');

  foundation(0, 16, ['G', 'DF', 'Em', 'C', 'Am', 'D', 'G', 'Ds'], 'opening');
  hook(.08, 16);
  melody(8.25, ['E5', 'D5', 'B4', 'A4', 'F#4', 'A4', 'B4', 'D5'],
    [1, .5, .5, 2, 1, .5, .5, 2], 16);
  melody(12.4, ['B4', 'A4', 'G4', 'F#4', 'A4'], [.5, .5, 1, 1, 2], 16);

  foundation(16, 44, ['G', 'Bm', 'C', 'GB', 'Am', 'Em', 'C', 'D'], 'verse');
  melody(16.12, ['B4', 'D5', 'A4', null, 'G4', 'B4', 'D5', 'E5'],
    [1, 1, .5, .5, 1, 1.5, .5, 2], 44);
  melody(21.2, ['F#4', 'A4', 'B4', 'D5', 'C5', 'B4', 'A4'],
    [1, .5, 1.5, 1, .5, .5, 3], 44);
  hook(28, 44, .32, false);
  melody(36.3, ['E5', 'D5', 'B4', 'G4', 'A4', 'C5', 'B4', 'A4'],
    [1.5, .5, 1, 1, .5, .5, 1, 2], 44);
  melody(40.8, ['G4', 'B4', 'D5', 'F#5'], [.5, .5, 1, 2], 44);

  foundation(44, 60, ['Bm', 'Am', 'C', 'D', 'Em', 'Am', 'Ds', 'D'], 'lift');
  melody(44.1, ['F#4', 'B4', 'A4', 'C5', 'B4', 'D5', 'F#5'],
    [1, .5, .5, 1.5, .5, 2, 2], 60, { gain: .32 });
  melody(49, ['E5', 'G5', 'F#5', 'D5', 'C5', 'A4'], [1, 1, .5, .5, 1, 2], 60, { gain: .325 });
  melody(53.1, ['B4', 'C5', 'D5', null, 'A4', 'D5', 'F#5'],
    [.5, .5, 2, 1, 1, 1, 2], 60, { gain: .325 });
  chord('guitar', 58.7, .4, ['D4', 'A4', 'D5', 'F#5'],
    { gain: .089, pan: .56, attack: .003, release: .15, strum: .012, tag: 'chorus-pickup-chord' }, 60);

  foundation(60, 88, ['G', 'DF', 'Em', 'C', 'G', 'DF', 'Am', 'Ds', 'G', 'DF', 'Em', 'C', 'Am', 'D', 'G'], 'chorus');
  hook(60.08, 88, .345);
  melody(60 + 16 * b + .08, ['B4', 'D5', 'G5', 'F#5', 'D5', 'E5', 'D5'],
    [.5, 1.5, .5, .5, 1, 1, 3], 88, { gain: .33 });
  melody(60 + 24 * b + .08, ['C5', 'E5', 'D5', 'A4', 'B4', 'D5'],
    [1, .5, 1.5, 1, 1, 3], 88, { gain: .325 });
  hook(60 + 32 * b + .08, 88, .345);
  melody(60 + 48 * b + .08, ['E5', 'C5', 'A4', 'D5', 'F#5', 'D5'],
    [1, .5, .5, 1, 2, 3], 88, { gain: .32 });

  foundation(88, breakdownStart, ['C', 'GB', 'Am', 'D', 'G', 'DF', 'Em', 'C', 'Am', 'Ds', 'D', 'G', 'C'], 'verse');
  melody(88.1, ['E5', 'D5', 'B4', 'A4', 'C5', 'B4'], [1.5, .5, 1, 1, 1, 3], breakdownStart);
  hook(94, breakdownStart, .325, false);
  melody(102.15, ['B4', 'D5', 'E5', 'D5', 'B4', 'A4', 'G4'],
    [1, .5, 1.5, .5, .5, 1, 3], breakdownStart);
  melody(107, ['A4', 'C5', 'B4', 'G4', 'D5'], [1, .5, .5, 2, 3], breakdownStart,
    { gain: .285, release: .10, gate: .56 });

  foundation(breakdownStart, soloEnd, ['G', 'DF', 'Em', 'C'], 'bare');
  melody(breakdownStart, ['D5', 'B4', 'G5', 'F#5', 'E5', 'D5', 'B4', 'G4'],
    [1, 1, 2, 1, 1, 2, 2, 2], soloEnd,
    { gain: .265, gate: .64, release: .12, tag: 'exposed-refrain-fragment' });

  foundation(soloEnd, returnStart, ['C', 'G', 'Am', 'Em', 'C', 'GB', 'Am', 'D', 'Ds', 'D'], 'rebuild');
  [[118, 'C'], [122, 'G'], [126, 'Am'], [130, 'D'], [134, 'Ds']].forEach(([time, name]) => {
    chord('piano', time, 1.1, harmony[name].piano,
      { gain: time < 130 ? .07 : .08, pan: .4, attack: .003, release: .3, strum: .003,
        tag: 'piano-return' }, returnStart);
  });
  melody(118.1, ['E5', 'D5', 'B4', 'A4', 'G4', 'B4'],
    [1.5, .5, 2, 1, 1, 2], returnStart, { gain: .28 });
  melody(123.2, ['C5', 'E5', 'D5', 'B4', 'A4', 'C5'],
    [1, 1, 1.5, .5, 2, 2], returnStart, { gain: .295 });
  melody(128.4, ['B4', 'D5', 'F#5', 'E5', 'D5', 'A4'],
    [1, .5, 1.5, 1, 1, 2], returnStart, { gain: .31 });
  [['D3', 130], ['A2', 131.5], ['D3', 133], ['F#2', 134.5]].forEach(([pitch, time]) => {
    note('bass', time, .55, pitch,
      { gain: .16, pan: .5, attack: .015, release: .15, lpf: 1300, tag: 'bass-return' }, returnStart);
  });
  melody(132.5, ['C5', 'D5', 'F#5', null, 'D5'], [.5, .5, 2, 1, 2], returnStart,
    { gain: .32, tag: 'full-return-pickup' });

  foundation(returnStart, returnEnd,
    ['G', 'DF', 'Em', 'C', 'G', 'DF', 'Am', 'D', 'G', 'DF', 'Em', 'C',
      'GB', 'C', 'Am', 'Ds', 'G', 'DF', 'Em', 'C', 'D'], 'return');
  hook(returnStart + .08, returnEnd, .35);
  melody(returnStart + 16 * b + .08, ['B4', 'D5', 'G5', 'A5', 'G5', 'F#5', 'E5', 'D5'],
    [1, .5, 1.5, .5, .5, 1, 1, 2], returnEnd, { gain: .335 });
  melody(returnStart + 24 * b + .08, ['C5', 'E5', 'D5', 'B4', 'A4', 'D5'], [1, .5, 1.5, 1, 1, 3], returnEnd,
    { gain: .33 });
  hook(returnStart + 32 * b + .08, returnEnd, .35);
  melody(returnStart + 48 * b + .08, ['G5', 'B5', 'A5', 'G5', 'F#5', 'E5', 'D5'],
    [1, .5, .5, 1.5, .5, 2, 2], returnEnd, { gain: .33 });
  melody(returnStart + 56 * b + .08, ['E5', 'C5', 'A4', 'D5', 'F#5'],
    [1, .5, .5, 2, 4], returnEnd, { gain: .325 });
  hook(returnStart + 64 * b + .08, returnEnd, .345);
  melody(returnStart + 80 * b + .08, ['A5', 'F#5'], [1, 1], returnEnd, { gain: .31 });

  foundation(returnEnd, 189.5, ['C', 'GB', 'Am', 'D', 'G', 'C', 'G'], 'coda');
  hook(176.05, 189.5, .30, false);
  melody(184.2, ['E5', 'D5', 'B4', 'A4', 'G4'], [1, .5, .5, 1, 3], 189.5,
    { gain: .285, release: .10, gate: .56 });
  chord('guitar', 189.6, 1.2, ['G2', 'D3', 'G3', 'B3', 'D4', 'A4'],
    { gain: .075, pan: .58, attack: .003, release: .75, strum: .018, tag: 'last-Gadd9' }, 192);
  note('guitar', 190.05, 1, 'G5',
    { gain: .275, pan: .55, attack: .003, release: .65, tag: 'last-tonic' }, 192);

  const highArrivals = s.events.filter(e => e.tag === 'hook' && e.midi === 79).map(e => e.time);
  s.events = s.events.filter(e => !(['upstroke', 'downstroke'].includes(e.tag) && e.midi >= 67
    && highArrivals.some(time => Math.abs(e.time - time) < .13)));

  s.notes.push(
    'Fully rebuilt in G major, 4/4, 124 quarter-note BPM, 192 seconds. Nine contiguous scenes retain the exact browser chapter at 112 seconds.',
    'Hook pitches: D5 B4 G5 F#5 E5 D5 B4 D5 E5 G5 F#5 G5; quarter-beat lengths 1,.5,1.5,.5,.5,2,1,1,1.5,.5,2,4. The B4-to-G5 leap and held upper answer are newly authored, not the old counter.',
    'Each hook is one monophonic nylon lead phrase. Simultaneous lower notes have their own hook-harmony tag and phrase IDs. Full guitar chords sweep low-to-high for downstrokes and high-to-low for upstrokes.',
    'Chorus strokes fall at beats 0,1,1.5,2.5,3,3.5: down/down/up/up/down/up. This is not a fingerpicked eighth-note bed or the low-register three-plus-three-plus-two rumba of another song.',
    'Only guitar, piano, bass, kick, snare and brush. No strings or hats. Piano remains sparse chord support; the guitar owns all themes.',
    '112-118s: guitar only, with all earlier non-guitar envelopes bounded at 112. Piano enters at exactly118, bass130, drums136; no percussion onset or authored tail in112-136. Room-return muting belongs to the parent mix.',
    'The full136-176s return increases chord-stroke density, bass movement, double stops and real kick/snare support rather than using compression or limiting. No rendered-loudness or listening approval is claimed.',
    'Acoustic samples are scheduled performances, not a claimed live band. This joyful narration describes a feeling, not independently verified mutual commitment.'
  );
  s.notes.push('October13 edit: ordinary0-112 accompaniment stays on one clock, followed by explicitly elastic112/118/136 entries and one136-based return/coda clock. Chord harmony is retained across split bars. Upper strum notes and lower doubles leave selected G5 arrivals open; the early A5 answer is lowered so later A5/B5 has a distinct role. Every hook has authored touch.');
  s.events = s.events.filter(e => !(e.instrument === 'piano' && e.time >= 88 && e.time < 112));
  line('piano', 155.7, ['E4', 'G4', 'A4', null, 'G4', 'F#4', 'E4', 'D4'],
    [2, 2, 3, 1, 2, 2, 2, 4],
    { gain: .19, gate: .78, release: .24, tag: 'cinematic-open-sky-answer' }, 166);
  shape(s, { name: 'Lift, drop, patient rebuild, open sky', quiet: [112, 118], peak: [156, 169], minimumDb: 11,
    points: [[0, .95], [15, 1], [20, .67], [41, .70], [59, 1.18], [66, 1.38], [84, 1.40],
      [90, .80], [106, .64], [112, .42], [118, .42], [130, .75], [136, 1.10],
      [150, 1.60], [157, 1.92], [170, 1.90], [176, .90], [190, .60], [192, .50]] });
  s.notes.push('Cinematic revision: piano vacates the approach to the dry guitar break. The136s return is only the start of a twenty-second rebuild; a new lower piano answer sits beneath the late high-guitar apex. Drums are not the climax mechanism; the coda gives the full band back its space.');
  return s.finish();
}
