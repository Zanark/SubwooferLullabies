import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

const THEME = ['G4', 'E4', 'F4', 'B4', 'C5', 'G4', 'E4', 'D4', 'F4', 'E4', 'C4'];
const THEME_BEATS = [1.5, .5, 1, .5, 2.5, 1, 1, 2, 1.5, .5, 4];
const HARMONY = {
  c: { root: 'C2', walk: 'B1', block: ['E3', 'G3', 'A3'], inner: ['E3', 'G3'], strum: ['C3', 'G3', 'A3', 'E4'], bow: 'G4' },
  f: { root: 'F2', walk: 'E2', block: ['E3', 'G3', 'A3', 'C4'], inner: ['G3', 'A3'], strum: ['F3', 'A3', 'C4', 'G4'], bow: 'A4' },
  ce: { root: 'E2', walk: 'D2', block: ['G3', 'A3', 'C4'], inner: ['G3', 'B3'], strum: ['E3', 'G3', 'C4', 'E4'], bow: 'G4' },
  dm: { root: 'D2', walk: 'C2', block: ['F3', 'A3', 'C4', 'E4'], inner: ['F3', 'A3', 'D4'], strum: ['D3', 'A3', 'C4', 'F4'], bow: 'F4' },
  g: { root: 'G2', walk: 'F2', block: ['F3', 'A3', 'B3', 'E4'], inner: ['F3', 'G3', 'B3'], strum: ['G3', 'B3', 'E4'], bow: 'B3' },
  fm: { root: 'F2', walk: 'Eb2', block: ['Ab3', 'C4', 'D4'], inner: ['Ab3', 'C4', 'F4'], strum: ['F3', 'Ab3', 'C4', 'D4'], bow: 'Ab4' },
  c9: { root: 'C2', walk: 'G1', block: ['E3', 'G3', 'D4'], inner: ['E3', 'G3', 'C4'], strum: ['C3', 'G3', 'D4', 'E4'], bow: 'E4' },
};
const HOME = ['c', 'f', 'ce', 'dm', 'g', 'fm', 'c9', 'c'];

export default function compose() {
  const s = new Score(tracks[12]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const bar = s.bar;
  const clockHarmony = new Map();
  const themeWeight = [.84, .78, .93, 1.04, 1.08, .93, .84, .80, .95, .84, .88];

  function melody(start, pitches, beats, options = {}, end = 186) {
    line('piano', start, pitches, beats, {
      gain: .311, gate: .77, release: .31, attack: .005,
      pan: .49, lpf: 7200, tag: 'piano-sentence',
      touch: beats.map((length, i) => ({
        gain: (options.gain ?? .311) * (options.tag === 'hook' ? themeWeight[i]
          : options.tag === 'new-c-major-final-cadence' ? [.88, 1.06, .85, .93, .78, .91, .83][i]
            : i === pitches.length - 1 ? .86 : length <= .5 ? .80 : .97),
        gate: length <= .5 ? .62 : .86,
        release: length <= .5 ? .13 : .26,
      })), ...options,
    }, end);
  }
  function theme(start, gain = .311, end = 186) {
    melody(start, THEME, THEME_BEATS, { gain, tag: 'hook' }, end);
  }
  function answer(start, end, gain = .293) {
    melody(start, ['B4', 'A4', 'G4', 'Ab4', 'G4', 'F4', 'E4'],
      [1, .5, .5, 2, 1, 1, 2], { gain, tag: 'plagal-answer' }, end);
  }

  function soul(start, end, route, options = {}) {
    const { weight = .125, bass = .173, brush = .043, strings = false,
      guitar = true, brushFrom = start, lean = false } = options;
    const origin = start < 140 ? 0 : 148;
    const tailEnd = start < 140 ? 139.6 : 179.4;
    const emitNote = (instrument, time, hold, pitch, controls) => {
      if (time >= start - .00001 && time < end - .09) note(instrument, time, hold, pitch, controls, tailEnd);
    };
    const emitChord = (instrument, time, hold, pitches, controls) => {
      if (time >= start - .00001 && time < end - .09) chord(instrument, time, hold, pitches, controls, tailEnd);
    };
    let change = 0;
    for (let measure = Math.floor((start - origin) / bar + .000001);
      origin + measure * bar < end - .09; measure++) {
      const t = origin + measure * bar;
      const key = `${origin}:${measure}`;
      if (!clockHarmony.has(key)) clockHarmony.set(key, HARMONY[route[change++ % route.length]]);
      const h = clockHarmony.get(key);
      const foreshadow = h === HARMONY.fm;
      emitChord('piano', t, b * (lean ? 1.5 : 1.8), foreshadow ? h.block.slice(0, 2) : h.block, {
        gain: weight * (foreshadow ? .68 : 1), strum: .004, release: .33, pan: .47, lpf: 6200, tag: 'weighted-piano-block',
      });
      emitChord('piano', t + 1.75 * b, b * .78, foreshadow ? ['C4'] : h.inner, {
        gain: weight * .73, strum: .005, release: .24, pan: .48, lpf: 5700, tag: 'inner-voice-response',
      });
      if (!lean && measure % 2 === 1) {
        emitChord('piano', t + 3.25 * b, b * .36, foreshadow ? ['C4'] : h.inner.slice(0, 2), {
          gain: weight * .67, strum: .004, release: .22, pan: .47, tag: 'quiet-chord-pickup',
        });
      }
      emitNote('bass', t + .015, 1.45 * b, h.root, {
        gain: bass, release: .25, lpf: 1100, tag: 'grounded-root',
      });
      emitNote('bass', t + 3 * b, .55 * b, h.walk, {
        gain: bass * .81, release: .22, lpf: 970, tag: 'bass-walk-down',
      });
      if (brush && t + 2 * b >= brushFrom) {
        emitNote('brush', t + 2 * b + .014, .13, 'C4', {
          gain: brush * (measure % 2 ? .9 : 1), release: .09, lpf: 3300, pan: .43,
          tag: 'half-time-brush',
        });
      }
      if (guitar && !foreshadow && measure % 4 === 2) {
        emitChord('guitar', t + 3.2 * b, .42, h.strum, {
          gain: .085, strum: .021, release: .30, pan: .62, lpf: 4700, tag: 'sparse-nylon-strum',
        });
      }
      if (strings && measure % 8 === 4) {
        emitNote('strings', t + .08, 5 * b, h.bow, {
          gain: .049, attack: .48, release: .62, pan: .35, lpf: 3300, tag: 'occasional-bowed-support',
        });
      }
    }
  }

  [
    [0, 24, 'Weight on the floor', 'A new lyrical upright hook begins above close C6 blocks. Low bass walks and one restrained brush stroke per bar establish half time; nylon contributes only occasional whole strokes.'],
    [24, 52, 'An ordinary day opens', 'The piano head returns, then a lower verse answer moves within the chords. No inherited opening progression, guitar fingerpicking or album A quote is required.'],
    [52, 80, 'Warmth without a promise', 'Fmaj9 and the borrowed Fm6 color a more open piano sentence. A few bowed sustains add warmth without turning the song into an anthem.'],
    [80, 108, 'Enough room for the present', 'The complete head returns with its own G-E-F-B-C opening, then plagal replies turn gently back to C. The melody stays on piano.'],
    [108, 140, 'A little less accompaniment', 'Lower piano sentences and leaner blocks reduce the weight. All pre-solo non-piano direct tails are bounded below 140 seconds.'],
    [140, 148, 'The piano does not need an answer', 'Only upright piano is heard in the authored sources: a newly C-major-themed sentence, low C6 and F/F-minor inner voices. No shared A motif is quoted.'],
    [148, 170, 'The room returns', 'Weighted piano, bass walk-downs, sparse nylon strums and half-time brush return at an ordinary scale. The head comes back without a victory gesture.'],
    [170, 186, 'Fullness can remain quiet', 'A last head gives way to F-Ab-G-E-D-B-C. The borrowed minor subdominant resolves to a new C-major melodic cadence; all moving voices clear the final chord.'],
    [186, 198, 'One C major seventh', 'Exactly simultaneous Rhodes C3/G3/B3/E4 hold 4/3/2/1 seconds with 8-second releases; bass C2 holds 4 plus 8. No event starts after 186 seconds.'],
  ].forEach(scene => s.scene(...scene));

  soul(0, 24, HOME, { weight: .126, bass: .166, brush: .036, brushFrom: 8 });
  soul(24, 52, ['ce', 'dm', 'f', 'c', 'dm', 'g', 'fm', 'c9'],
    { weight: .13, bass: .176, brush: .044 });
  soul(52, 80, ['f', 'f', 'ce', 'dm', 'g', 'fm', 'c9', 'c'],
    { weight: .137, bass: .182, brush: .048, strings: true });
  soul(80, 108, HOME, { weight: .131, bass: .177, brush: .044, strings: true });
  soul(108, 139.6, ['ce', 'dm', 'f', 'fm', 'c9', 'dm', 'g', 'c'],
    { weight: .112, bass: .147, brush: .029, lean: true });
  soul(148, 170, HOME, { weight: .124, bass: .165, brush: .039, strings: true });
  soul(170, 179.4, ['f', 'ce', 'dm', 'g'], {
    weight: .108, bass: .142, brush: .028, lean: true, guitar: false,
  });

  theme(.12, .315, 10);
  answer(10.1, 16, .299);
  melody(17.2, ['E4', 'G4', 'A4', 'G4', 'F4', 'D4', 'E4'], [1.5, .5, 1, 2, 1, 1, 3],
    { gain: .294, tag: 'first-ordinary-day-answer' }, 23.8);
  theme(24.12, .315, 34);
  melody(35.4, ['E4', 'C4', 'D4', 'G4', 'F4', 'E4', 'B3', 'D4', 'C4'],
    [1, .5, 1.5, 2, 1, 1, 1.5, .5, 3],
    { gain: .3, tag: 'low-verse-sentence' }, 43);
  melody(44.2, ['F4', 'A4', 'G4', 'E4', 'Ab4', 'G4', 'F4', 'E4'],
    [1, 1, 2, 1, 1.5, .5, 1, 4], { gain: .303, tag: 'verse-plagal-turn' }, 51.8);
  melody(52.12, ['G4', 'A4', 'C5', 'B4', 'D5', 'C5', 'A4', 'G4', 'Ab4', 'G4', 'E4'],
    [1.5, .5, 1, .5, 2.5, 1, 1, 2, 1.5, .5, 4],
    { gain: .322, tag: 'open-plagal-development' }, 62);
  melody(63.2, ['E5', 'D5', 'C5', 'A4', 'G4', 'F4', 'Ab4', 'G4', 'E4'],
    [1.5, .5, 2, 1, 1, 1.5, .5, 1, 3],
    { gain: .314, tag: 'warmth-falling-answer' }, 71);
  melody(72.1, ['F4', 'E4', 'D4', 'B3', 'D4', 'G4', 'E4'], [2, 1, 1.5, .5, 1, 1, 3],
    { gain: .294, tag: 'small-dominant-turn' }, 79.5);
  theme(80.12, .317, 90);
  answer(90.1, 96);
  melody(97, ['C5', 'B4', 'G4', 'E4', 'F4', 'Ab4', 'G4', 'E4'],
    [1, 1, 1.5, .5, 2, 1, 1, 3], { gain: .302, tag: 'present-tense-answer' }, 104.5);
  chord('piano', 105.1, .85, ['F3', 'A3', 'D4'],
    { gain: .123, release: .39, strum: .007, tag: 'verse-breath' }, 108);
  melody(108.12, ['E4', 'C4', 'D4', 'G4', 'F4', 'E4', 'D4', 'B3', 'C4'],
    [1.5, .5, 2, 1, 3, 1, 2, 1, 4], { gain: .29, tag: 'lower-daylight' }, 118);
  melody(120.1, ['A4', 'F4', 'E4', 'D4', 'Ab4', 'G4', 'E4', 'D4', 'C4'],
    [2, 1, 1.5, .5, 2, 1, 1, 1, 4], { gain: .284, tag: 'quiet-plagal-verse' }, 128.5);
  melody(132.1, ['G4', 'F4', 'E4', 'Ab4', 'G4', 'D4', 'B3', 'C4'],
    [1, .5, 1.5, 2, 1, 1, 1, 4], { gain: .281, tag: 'approach-to-piano-alone' }, 139.6);

  melody(140, ['G4', 'E4', 'F4', 'B4', 'C5', 'G4', 'E4', 'D4', 'C4'],
    [1, .5, 1, .5, 2, 1.5, 1, .5, 4],
    { gain: .301, pan: .5, lpf: 6600, release: .34, tag: 'piano-alone-new-c-major' }, 148);
  [
    [140, ['C3', 'E3', 'G3', 'A3'], 1.2],
    [142, ['F3', 'A3', 'C4'], 1],
    [144.5, ['Ab3', 'C4', 'D4'], 1],
    [146.5, ['E3', 'G3', 'C4'], .55],
  ].forEach(([time, pitches, hold]) => chord('piano', time, hold, pitches,
    { gain: .119, strum: .007, release: .38, pan: .5, tag: 'piano-alone-inner-voices' }, 148));

  theme(148.12, .308, 158);
  answer(159.4, 165);
  melody(166.1, ['F4', 'E4', 'D4', 'C4'], [1, .5, .5, 3],
    { gain: .279, tag: 'return-breath' }, 170);
  theme(170.1, .293, 179.4);
  melody(179.8, ['F4', 'Ab4', 'G4', 'E4', 'D4', 'B3', 'C4'], [1, .5, .5, 1.5, .5, 1, 3],
    { gain: .277, release: .42, lpf: 5600, tag: 'new-c-major-final-cadence' }, 185.4);
  chord('guitar', 180.3, .7, ['F3', 'Ab3', 'C4', 'D4'],
    { gain: .078, strum: .025, release: .4, pan: .6, lpf: 4300, tag: 'last-minor-plagal-strum' }, 182);
  [[179.7, 'F2'], [181, 'E2'], [182, 'D2'], [183.6, 'G1']].forEach(([time, pitch]) =>
    note('bass', time, .65, pitch, { gain: .131, release: .3, lpf: 900, tag: 'last-bass-walk' }, 185.4));
  chord('piano', 184.3, .4, ['C3', 'E3', 'G3'],
    { gain: .096, strum: .006, release: .5, lpf: 4700, tag: 'last-piano-resolution' }, 185.4);

  // These exact finite envelopes must retain all eight release seconds, without helper tail clipping.
  [
    ['C3', 4, .125, .46, 1700],
    ['G3', 3, .115, .53, 2200],
    ['B3', 2, .105, .48, 2600],
    ['E4', 1, .095, .56, 2900],
  ].forEach(([pitch, hold, gain, pan, lpf]) =>
    s.note('rhodes', 186, hold, pitch, {
      gain, pan, lpf, attack: .018, release: 8, tag: 'last-major7',
    }));
  s.note('bass', 186, 4, 'C2',
    { gain: .185, pan: .5, lpf: 420, attack: .08, release: 8, tag: 'last-root' });

  s.notes.push(
    'Distinctness revision: the latest rejection of song sameness overrides shared OPENING voicings, matching track-01 guitar controls and truncated album A quotations. This is grounded C-major piano soul/gospel in straight 4/4 at 108 quarter notes per minute, not compound-time soul, fingerstyle folk or a victory anthem.',
    'The eleven-note piano hook is G4 E4 F4 B4 C5 G4 E4 D4 F4 E4 C4. Quarter-beat lengths are 1.5/.5/1/.5/2.5/1/1/2/1.5/.5/4. Complete statements begin at .12, 24.12, 80.12, 148.12 and 170.1 seconds; each is a single separately identified melodic phrase.',
    'Weighted near-simultaneous piano blocks and inner-voice responses carry C6-Fmaj9-C/E-Dm9-G13-Fm6 routes. Bass has written descending approaches; brushes strike only the half-time third beat. Nylon plays sparse full-chord strokes, never a fingerpicked bed. Bowed support is occasional and quiet.',
    'From 140-148s the only instrument is piano; every earlier non-piano source envelope is bounded below 140s. The parent owns dry room returns. The exposed sentence and final F-Ab-G-E-D-B-C cadence are new C-major writing, not global motif obligations.',
    'The 186s ending is exact: Rhodes C3/G3/B3/E4 holds 4/3/2/1s, all release 8s, tagged last-major7. Bass C2 holds 4s and releases 8s through 198s, tagged last-root. There are no later onsets; parent supplies the closing low-pass and room-tail behavior.',
    'Recorded upright/nylon and occasional recorded bowed sections are combined with disclosed generated bass, brush and Rhodes support. This is authored sample-based music, not a live band or solo-section recording claim.',
    'The narrator finds grounded solitude, not proof of a real relationship or a promised listening response. Source tests establish structure and bounds, not beauty, perceived distinctness or user acceptance.'
  );
  s.notes.push('October13 edit: normal accompaniment stays on a0-based clock through139.6, then a148-based clock through the last metered passage, including partial bars. C6-to-Fmaj9 retains three inner notes; earlier minor-subdominants are thinner and softer before the exposed179.8s cadence. Individual melody touch replaces uniform statements; final Rhodes/bass envelopes and master bus are unchanged.');
  s.events = s.events.filter(e => !(e.time >= 108 && e.time < 140 && ['brush', 'guitar'].includes(e.instrument)));
  line('strings', 58.9, ['A4', 'G4', 'F4', 'E4'], [3, 3, 3, 4],
    { gain: .075, gate: .83, attack: .24, release: .30, tag: 'cinematic-small-warmth' }, 68);
  shape(s, { name: 'A modest daylight crest, then enough', quiet: [121, 129], peak: [56, 67], minimumDb: 6,
    preserve: e => e.time === 186,
    points: [[0, .74], [24, .83], [43, .95], [56, 1.40], [67, 1.46],
      [79, .90], [96, .85], [108, .63], [120, .48], [131, .48],
      [140, .61], [148, .80], [158, 1.04], [170, .78], [185, .53], [198, 1]] });
  s.notes.push('Cinematic revision: the album closes with a modest early daylight crest, not an epic finale. A quiet independent bowed descent colors the first lift; brush and nylon withdraw before the piano solo. The smaller return accepts the room as it is; the exact186s Rhodes/bass chord is unchanged.');
  return s.finish();
}
