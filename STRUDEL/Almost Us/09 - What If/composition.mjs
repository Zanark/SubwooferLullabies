import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[8]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const bar = s.bar;
  const collapse = 90 * bar;
  const theme = ['C#3', 'D3', 'C#3', 'G#3', 'E3', 'D3', 'F#3', 'E3', 'C#3', 'B2', 'D3', 'C#3'];
  const themeBeats = [.5, .5, 2, 1, 1.5, .5, 1, 1, 1.5, .5, 2, 4];
  const themeWeight = [.91, 1.08, .85, 1.02, .89, 1.03, .95, .84, .92, .77, 1.04, .82];
  const falling = ['B3', 'A3', 'G#3', 'F#3', 'E3', 'D3', 'C#3', null];
  const fallingBeats = [1.5, .5, 2, 1.5, .5, 2, 4, 4];
  const treble = ['G#4', 'A4', 'G#4', 'E4', 'F#4', 'D4', 'E4', 'C#4'];
  const trebleBeats = [.75, .75, 2.5, 1, 1, 2, 3, 5];
  const bridge = ['E4', 'D4', 'C#4', 'B3', 'A3', 'G#3'];
  const bridgeBeats = [2.5, 1.5, 3, 1, 4, 4];
  const worlds = {
    minor: { root: 'C#2', fifth: 'G#2', voices: ['G#3', 'C#4', 'E4'] },
    neighbor: { root: 'D2', fifth: 'A2', voices: ['A3', 'D4', 'F#4'] },
    lower: { root: 'B1', fifth: 'F#2', voices: ['F#3', 'B3', 'D4'] },
    open: { root: 'A1', fifth: 'E2', voices: ['E3', 'A3', 'C#4'] },
    suspended: { root: 'G#1', fifth: 'F#2', voices: ['G#3', 'C#4', 'F#4'] },
  };
  const route = ['minor', 'minor', 'neighbor', 'minor', 'lower', 'open', 'suspended', 'minor'];
  const sing = (start, pitches, lengths, tag, end, quiet = false, tight = false) =>
    line('guitar', start, pitches, lengths, {
      gain: quiet ? .265 : .32, pan: .51, lpf: quiet ? 5900 : 7000,
      attack: .003, release: tight ? .065 : .085, gate: .60, tag,
      touch: lengths.map((length, i) => ({
        gain: (quiet ? .265 : .32) * (tag === 'hook' ? themeWeight[i]
          : pitches[i] === 'D3' ? 1.02 : i === pitches.length - 1 ? .80 : .92),
        gate: tight ? .58 : length >= 3 ? .79 : .60,
      })),
    }, end);
  const hook = (barIndex, scale = 1) =>
    sing(barIndex * bar, theme, themeBeats.map(length => length * scale),
      'hook', (barIndex + 4) * bar, false, scale < 1);
  const response = barIndex =>
    sing(barIndex * bar, falling, fallingBeats, 'falling-answer', (barIndex + 4) * bar);

  [
    [0, 8 * bar, 'The low neighbor',
      'A compact C#-D-C# nylon melody meets short three-plus-three-plus-two chord strums. The real D-natural neighbor is present from the first second.'],
    [8 * bar, 24 * bar, 'Deep strings, short silences',
      'Low statements alternate with independently falling answers. C#m-D-C#m opens onto Bm-A-G#sus4 without an even fingerpicked bed.'],
    [24 * bar, 40 * bar, 'Ask from the treble',
      'A contrasting upper-string question rises to A4, then falls through D natural. Dark lower strums stay short and separated.'],
    [40 * bar, 52 * bar, 'An interpretation left alone',
      'Brushes and snare leave. Sparse two-stroke chord punctuation, isolated bass and a slower descending guitar line leave actual gaps.'],
    [52 * bar, 68 * bar, 'Return to the low sentence',
      'The original minor-neighbor hook returns without changing instruments or borrowing the bright pop strum of the previous song.'],
    [68 * bar, 84 * bar, 'Less room between thoughts',
      'Two contracted three-bar statements gain one-bar answers. Falling four-bar phrases prevent the tightening from becoming a continuous run.'],
    [84 * bar, collapse, 'Remove the insistence',
      'The last full low hook is followed by a short descent. Fewer chord strokes and no snare begin the collapse before the remaining pulse cuts.'],
    [collapse, 174, 'Only the wood and the question',
      'Rhythm disappears; seven low nylon notes, two bass memories and one small C#-minor chord complete the ending. No inherited album quote appears.'],
  ].forEach(scene => s.scene(...scene));

  for (let n = 0; n < 90; n++) {
    const start = n * bar;
    const quiet = n >= 40 && n < 52;
    const withdrawing = n >= 84;
    const contractedBar = n >= 68 && n < 72 ? n - 68 : n >= 76 && n < 80 ? n - 76 : -1;
    const world = worlds[contractedBar >= 0
      ? ['neighbor', 'suspended', 'minor', 'minor'][contractedBar] : route[n % route.length]];
    const accents = quiet ? (n % 2 ? [3] : [0, 3]) : withdrawing && n % 2 ? [0, 3] : [0, 1.5, 3];
    accents.forEach((beat, i) => chord('guitar', start + beat * b, quiet ? .15 : .11,
      i % 2 ? [...world.voices].reverse() : world.voices, {
        gain: quiet ? .072 : [ .108, .083, .096 ][i],
        pan: .57, lpf: 5600, attack: .003, release: quiet ? .13 : .095,
        strum: .016, tag: 'three-three-two-strum', phrase: `strum-${n}-${i}`,
      }, collapse));

    const bassBeats = quiet ? (n % 2 ? [] : [0]) : [0, 2.5];
    bassBeats.forEach((beat, i) => note('bass', start + beat * b, quiet ? .48 : .30,
      i ? world.fifth : world.root, {
        gain: quiet ? .14 : i ? .15 : .18, pan: .48, lpf: 1150, attack: .014, release: .12,
        tag: 'low-rumba-support', phrase: `bass-${n}`,
      }, collapse));
    if (!quiet && n < 88) {
      (withdrawing ? [3] : [1.5, 3]).forEach((beat, i) => note('brush', start + beat * b + .018,
        .09, 'C4', {
          gain: i ? .048 : .041, pan: .43, lpf: 3600, attack: .008, release: .06,
          tag: 'soft-hand-accent', phrase: `brush-${n}`,
        }, collapse));
      if (n >= 8 && n % 2 === 1 && !withdrawing) {
        note('snare', start + 3 * b + .028, .08, 'C4', {
          gain: .038, pan: .49, lpf: 3000, attack: .005, release: .055,
          tag: 'quiet-rim', phrase: `rim-${n}`,
        }, collapse);
      }
    }
  }

  [0, 8, 16, 52, 84].forEach(n => hook(n));
  sing(60 * bar, ['C#3', 'D3', 'C#3', null, 'B2', 'G#2'], [.5, .5, 2, 5, 2, 6],
    'fragment-before-contraction', 64 * bar);
  [4, 12, 20, 56, 64, 72, 80].forEach(response);
  [24, 32].forEach(n => sing(n * bar, treble, trebleBeats,
    'treble-question', (n + 4) * bar));
  [28, 36].forEach(n => sing(n * bar,
    ['F#4', 'E4', 'D4', 'C#4', 'B3', 'A3', 'G#3', null],
    fallingBeats, 'treble-falling-answer', (n + 4) * bar));
  [40, 44, 48].forEach((n, i) => sing(n * bar,
    i === 1 ? ['F#4', 'E4', 'D4', 'C#4', 'A3', 'G#3'] : bridge,
    bridgeBeats, 'exposed-question', (n + 4) * bar, true));
  [68, 76].forEach(n => {
    hook(n, .75);
    sing((n + 3) * bar, ['E3', 'D3', 'C#3'], [1.5, .5, 2],
      'tightened-answer', (n + 4) * bar);
  });
  sing(88 * bar, ['E4', 'D4', 'C#4', 'B3', 'A3', 'G#3'],
    [1.5, .5, 1, 1, 2, 2], 'withdrawing-answer', collapse, true);

  sing(collapse, ['D3', 'C#3', 'G#2', 'F#3', 'E3', 'D3', 'C#3'],
    [2, 2, 3, 2, 2, 3, 4], 'last-low-sentence', 173, true);
  [[164, 'G#1'], [168.2, 'C#2']].forEach(([time, pitch], i) => note('bass', time, .45, pitch, {
    gain: .14, lpf: 1100, release: .18, tag: 'last-bass', phrase: `last-bass-${i}`,
  }, 172));
  chord('guitar', 172.5, .38, ['G#3', 'C#4'], {
    gain: .06, pan: .52, lpf: 5100, release: .40, strum: .024,
    tag: 'last-small-chord', phrase: 'last-small-chord',
  }, 174);

  s.notes.push(
    'Complete new C#-Phrygian nylon rumba: 132 quarter-note BPM,4/4,174 seconds. Only guitar,bass,brush,snare are scheduled.',
    'The first twelve-note theme is C#3 D3 C#3 G#3 E3 D3 F#3 E3 C#3 B2 D3 C#3. Quarter lengths:.5,.5,2,1,1.5,.5,1,1,1.5,.5,2,4. It starts at0s.',
    'Chord strokes at quarter offsets0,1.5,3 explicitly articulate3+3+2 eighths; short holds leave gaps. The upper notes within a stroke are a strum, not an even fingerpicking loop.',
    'The eight-bar harmonic route is C#m,C#m,D,C#m,Bm,A,G#sus4(no5),C#m. The suspended dominant omits D# so every pitched event remains inside C# Phrygian.',
    'Deep low-string hooks, independent stepwise falling answers, an upper G#-A question, a12-bar percussion-free bridge, contracted three-bar returns and a rhythm-free collapse make separate formal states.',
    'The hook is monophonic; no piano, kick, hats, synthetic pads, natural-A-minor inherited themes or bright high-register pop backbeat occur.',
  );
  s.notes.push('October13 edit: D-neighbor tension and C# resolutions receive distinct touch. The109.091s full theme becomes a low fragment and breath; contracted phrases begin over D, suspend, then find the C# root. The last chord loses a voice and weight so the final low sentence remains foreground.');
  s.events = s.events.filter(e => !(e.time >= 40 * bar && e.time < 48 * bar && e.instrument === 'bass'));
  line('guitar', 69 * bar, ['D4', 'C#4', null, 'G#3', 'E3'], [2, 2, 4, 2, 2],
    { gain: .15, gate: .62, release: .14, tag: 'cinematic-neighbor-echo' }, 72 * bar);
  shape(s, { name: 'Dread comes in unequal waves', quiet: [77, 87], peak: [126, 138], minimumDb: 10,
    points: [[0, 1.02], [14, 1.02], [23, .72], [41, .84], [50, 1.58], [65, 1.63],
      [72, .52], [77, .39], [89, .39], [96, .85], [113, 1.02],
      [126, 1.87], [140, 1.90], [152, .91], [163.63, .51], [174, .38]] });
  s.notes.push('Cinematic revision: a bass-free modal hollow separates two unequal waves. The first rises into the treble; the larger second stays rooted in low Phrygian pressure with a new D-C# echo, then the rhythm collapses instead of offering a triumphant release.');
  return s.finish();
}
