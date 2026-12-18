import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[4]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const question = ['D3', 'A3', 'F#3', 'E3', 'C#4', 'B3', 'A3', 'G3', 'E4', 'D4'];
  const questionBeats = [1.5, 1.5, 2, 3, 2, 1.5, 1.5, 2, 1.5, 3.5];
  const bowed = { gain: .325, pan: .43, lpf: 4100, attack: .085, release: .30, gate: .66 };
  const nylon = { gain: .235, pan: .61, lpf: 6700, attack: .003, release: .13, gate: .68 };
  const questionWeight = [.86, 1.03, .91, .99, 1.08, .94, .88, .83, 1.05, .85];
  const bowTouch = (beats, gain, weights) => beats.map((length, i) => ({
    gain: gain * (weights?.[i] ?? (i === 0 ? .90 : i === beats.length - 1 ? .85 : length >= 3 ? 1.04 : .96)),
    gate: length >= 3 ? .88 : length >= 2 ? .82 : .76,
    release: length >= 3 ? .18 : length >= 2 ? .17 : .15,
  }));
  const voicings = {
    D: ['D3', 'A3', 'C#4', 'F#4'],
    D9: ['D3', 'F#3', 'C#4', 'E4'],
    Bm: ['B2', 'F#3', 'A3', 'D4'],
    Bm9: ['B2', 'A3', 'C#4', 'F#4'],
    G: ['G3', 'B3', 'D4', 'F#4'],
    Em: ['E3', 'G3', 'B3', 'F#4'],
    A: ['A2', 'G3', 'C#4', 'E4'],
    Asus: ['A2', 'G3', 'D4', 'E4'],
    Fm: ['F#3', 'A3', 'C#4', 'E4'],
  };
  const hook = (time, end, open = false, gain = .325) => {
    line('cello', time, open
      ? ['D3', 'A3', 'F#3', 'E3', 'C#4', 'B3', 'D4', 'C#4', 'E4', 'D4']
      : question, questionBeats, { ...bowed, gain, tag: 'hook',
        touch: bowTouch(questionBeats, gain, questionWeight) }, end);
  };
  const cello = (time, pitches, beats, end, options = {}) => {
    line('cello', time, pitches, beats,
      { ...bowed, gain: .305, tag: 'cello-sentence',
        touch: bowTouch(beats, options.gain ?? .305), ...options }, end);
  };
  const answer = (time, pitches, beats, end, options = {}) => {
    line('guitar', time, pitches, beats,
      { ...nylon, tag: 'guitar-answer', ...options }, end);
  };
  const conversation = (start, end, changes, exposed = false) => {
    changes.forEach(([first, second], bar) => {
      const at = start + bar * s.bar;
      const low = voicings[first];
      const high = voicings[second].slice(1);
      // A broad three-beat statement, then a lighter two-beat reply: never an eighth-note picking bed.
      chord('guitar', at, (exposed ? 1.65 : 2.05) * b, exposed ? low.slice(1) : low,
        { gain: exposed ? .068 : .082, pan: .62, attack: .003, release: .28,
          strum: .014, lpf: 6000, tag: 'three-beat-chord' }, end);
      if (!(start === 78 && [1, 3, 6].includes(bar))) chord('guitar', at + 3 * b, 1.2 * b, [...high].reverse(),
        { gain: exposed ? .071 : .089, pan: .59, attack: .003, release: .27,
          strum: .019, lpf: 6500, tag: 'two-beat-answer' }, end);
    });
  };

  s.scene(0, 24, 'Question / room for the answer',
    'A foreground cello voice opens a four-bar D-major question. Nylon chords mark three beats, then two; the guitar answers only after the bowed arch.');
  s.scene(24, 48, 'Details / what made you smile',
    'The cello question returns over B-minor and G-major inner voices; short upper-guitar sentences occupy its breaths.');
  s.scene(48, 78, 'Longer thought / more than a detail',
    'The cello reaches E4, then unfolds a separately written descending arch. Dmaj9, F#m7 and Em9 change the direction of the dialogue.');
  s.scene(78, 102, 'Listening / an exposed duet',
    'Only three-note and two-beat nylon replies remain under an intimate cello restatement; there is no rhythm section to remove.');
  s.scene(102, 132, 'Understanding / two different sentences',
    'The original cello hook returns before a new low-to-high sentence; the guitar replies in its own register without taking over the hook.');
  s.scene(132, 156, 'Open question / a wider invitation',
    'A higher interior turn in the cello phrase meets changing D, Bm9, G and A-suspended voicings, still grouped three plus two.');
  s.scene(156, 174, 'Ordinary words / no need to rush',
    'The unaltered cello question comes back softly; a short guitar response and one bowed F-sharp leave room for the cadence.');
  s.scene(174, 184, 'Still listening / a small D-major ending',
    'The cello descends from E4 to D3, and a final nylon Dmaj9 answers. The invitation is the narrator’s, not proof of a mutual commitment.');

  conversation(0, 24, [
    ['D9', 'D'], ['Bm', 'Bm9'], ['G', 'G'], ['Em', 'Asus'],
    ['D', 'Fm'], ['Bm', 'Em'], ['G', 'A'], ['Asus', 'D9'],
  ]);
  hook(.06, 24);
  answer(12.15, ['F#4', 'E4', 'C#4', 'A3', 'B3'], [.5, 1, 1.5, 1, 1], 24);
  cello(15, ['B3', 'A3', 'F#3', 'E3', 'D3'], [3, 2, 2, 1.5, 1.5], 24);
  answer(21.15, ['E4', 'F#4', 'A4', 'G4'], [1, .5, 1, 1.5], 24);

  conversation(24, 48, [
    ['D9', 'D'], ['Bm', 'Bm9'], ['G', 'Em'], ['Em', 'Asus'],
    ['Fm', 'Bm'], ['Em', 'G'], ['G', 'A'], ['Asus', 'D'],
  ]);
  hook(24.06, 48);
  answer(36.2, ['C#4', 'F#4', 'E4', 'D4'], [1, 1, 1, 2], 48);
  cello(39, ['F#3', 'A3', 'C#4', 'B3', 'G3'], [2, 3, 1.5, 1.5, 2], 48);
  answer(45.1, ['B3', 'D4', 'F#4', 'E4'], [1, .5, 1, 2], 48);

  conversation(48, 78, [
    ['D9', 'D'], ['Bm9', 'Fm'], ['G', 'Em'], ['Em', 'Asus'],
    ['D', 'Fm'], ['Bm9', 'Bm'], ['G', 'Em'], ['A', 'Asus'],
    ['Fm', 'Em'], ['Asus', 'D9'],
  ]);
  hook(48.06, 78, true, .335);
  cello(60.15, ['A3', 'C#4', 'E4', 'D4', 'B3', 'G3', 'F#3', 'E3', 'F#3'],
    [2, 3, 2, 3, 2, 2, 2, 2, 2], 78, { gain: .33, gate: .73, release: .31 });
  answer(72.35, ['F#4', 'A4', 'E4', 'D4', 'C#4', 'E4'],
    [1, .5, 1.5, 1, 1, 2], 78, { gain: .245 });

  conversation(78, 102, [
    ['Bm', 'Fm'], ['G', 'Em'], ['D9', 'D'], ['Bm', 'Bm9'],
    ['G', 'Em'], ['Em', 'Asus'], ['Fm', 'G'], ['A', 'Asus'],
  ], true);
  answer(78.15, ['A4', 'F#4', 'E4', 'C#4'], [1.5, .5, 1, 1], 102, { gain: .215 });
  hook(84, 102, false, .305);
  cello(97.2, ['F#3', 'G3', 'A3'], [1.5, 1.5, 2], 102,
    { gain: .29, attack: .11, release: .30 });

  conversation(102, 132, [
    ['D9', 'D'], ['Bm', 'Bm9'], ['G', 'G'], ['Em', 'Asus'],
    ['Fm', 'Bm'], ['Em', 'A'], ['D', 'Fm'], ['Bm9', 'G'],
    ['Em', 'Asus'], ['A', 'D9'],
  ]);
  hook(102.06, 132);
  answer(114.2, ['D4', 'C#4', 'B3', 'A3'], [.5, 1.5, 1, 1], 132,
    { touch: [{ gain: .225 }, { gain: .242 }, { gain: .215 }, { gain: .195 }] });
  cello(117, ['D3', 'F#3', 'B3', 'A3', 'C#4', 'D4', 'B3', 'A3'],
    [2, 3, 2, 3, 2, 3, 2, 3], 132, { gain: .33, gate: .74, release: .30 });
  answer(129.2, ['G4', 'F#4', 'E4', 'C#4'], [1, .5, 1, 1.5], 132);

  conversation(132, 156, [
    ['D9', 'D'], ['Bm9', 'Fm'], ['G', 'D'], ['Em', 'Asus'],
    ['G', 'Fm'], ['Bm', 'Em'], ['G', 'A'], ['Asus', 'D9'],
  ]);
  hook(132.06, 156, true, .335);
  answer(144.3, ['F#4', 'A4', 'B4', 'A4', 'F#4'], [.5, 1, 1, .5, 2], 156,
    { gain: .245 });
  cello(148.2, ['E4', 'D4', 'B3', 'A3', 'G3', 'F#3'], [2, 3, 1.5, 1.5, 2, 2], 156);

  conversation(156, 174, [
    ['D9', 'D'], ['Bm', 'Bm9'], ['G', 'Em'], ['Em', 'Asus'],
    ['D', 'Fm'], ['G', 'A'],
  ], true);
  hook(156.06, 174, false, .31);
  answer(168.25, ['C#4', 'E4', 'F#4', 'D4'], [1, 1, 1, 2], 174, { gain: .22 });
  note('cello', 171.6, 1.35, 'F#3',
    { gain: .29, pan: .43, attack: .12, release: .4, lpf: 3500, tag: 'last-breath' }, 174);

  conversation(174, 183, [['G', 'Em'], ['A', 'D'], ['D9', 'D']], true);
  cello(174, ['E4', 'C#4', 'B3', 'A3', 'F#3', 'D3'],
    [1.5, 1.5, 2, 2, 1.5, 3.5], 183, { gain: .295 });
  chord('guitar', 181.8, 1.35, ['D3', 'A3', 'C#4', 'F#4', 'E4'],
    { gain: .072, pan: .6, attack: .003, release: .6, strum: .024, tag: 'last-Dmaj9' }, 184);
  note('cello', 182.1, 1.15, 'D3',
    { gain: .265, pan: .43, attack: .14, release: .55, lpf: 3500, tag: 'last-tonic' }, 184);

  s.notes.push(
    'Fully rebuilt in D major, 5/4, 100 quarter-note BPM, 184 seconds; eight contiguous scenes. The guitar articulates a three-beat chord and a two-beat answer, not a fingerpicked pop loop.',
    'Primary hook: D3 A3 F#3 E3 C#4 B3 A3 G3 E4 D4; quarter-beat lengths 1.5,1.5,2,3,2,1.5,1.5,2,1.5,3.5. The cello voice, never the guitar, owns every hook.',
    'Hook starts: 0.06,24.06,48.06,84,102.06,132.06,156.06 seconds. The 48/132-second forms open the interior contour; other cello sentences and guitar answers are separately authored.',
    'Only cello and nylon guitar. The cello voice uses a recorded cello-section source, not a claimed solo-cellist performance. Moving notes have length-aware0.15-0.18s releases; isolated cadential notes retain longer releases.',
    'No shared album-cell imports, piano, bass, percussion, pads or ambient filler. Score-level envelope checks are not listening approval; bowed balance and the audible three-plus-two feel still require the parent render.'
  );
  s.notes.push('October13 edit: long cello notes use .88 gate/.18 release while shorter transitions remain separate; every head has a distinct bow-weight map. Three scheduled guitar answers in78-102 are omitted, and the114.2 answer retains the cello D before descending away.');
  s.events = s.events.filter(e => !(e.time >= 84 && e.time < 96 && e.tag === 'three-beat-chord'));
  line('guitar', 136.8, ['F#4', 'E4', 'D4', null, 'B3', 'A3', 'G3', 'E4'],
    [2, 1, 2, 1, 2, 1, 2, 3],
    { gain: .14, gate: .73, release: .21, tag: 'cinematic-contrary-duet' }, 146);
  shape(s, { name: 'Two voices dare to speak together', quiet: [84, 95], peak: [133, 144], minimumDb: 8,
    points: [[0, .78], [24, .82], [48, .95], [64, 1.25], [76, .72], [83, .43],
      [99, .43], [104, .75], [121, 1.02], [134, 1.78], [145, 1.82], [153, 1.16],
      [159, .70], [174, .61], [184, .47]] });
  s.notes.push('Cinematic revision: the duet stays a duet. The listening passage loses whole guitar statements; at the late crest a new descending nylon counterline answers the ascending cello, then both retreat. Scale comes from counter-motion and withheld participation, not an added orchestra.');
  return s.finish();
}
