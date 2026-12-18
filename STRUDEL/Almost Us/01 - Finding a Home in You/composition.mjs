import { Score } from '../shared/score.mjs';
import { tracks, landmarks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[0]);
  const { note, line, chord } = writer(s);
  const b = s.beat, bar = s.bar, at = n => n * bar;
  const coda = landmarks[1].guitarCoda;
  const sections = [
    [0, at(12), 'A small leap across the room', 'The nylon head leaps B3-G4 and returns; thumb and treble articulate two dotted-quarter pulses.', 'open',
      ['em', 'cm', 'am6', 'b7', 'em', 'b7']],
    [at(12), at(28), 'The answer takes its time', 'A lower answering verse, mobile bass and occasional three-note piano punctuation.', 'verse',
      ['em', 'gd', 'cm', 'am6', 'em', 'cm', 'fs', 'b7']],
    [at(28), at(44), 'The question becomes a refrain', 'More open treble pinches, a broader guitar answer and the original leaping head.', 'lift',
      ['em', 'cm', 'am6', 'b7', 'em', 'gd', 'cm', 'b7']],
    [at(44), at(56), 'A shadow in the doorway', 'F-sharp half-diminished and altered B7 darken a lower, chromatically inflected guitar middle.', 'dark',
      ['fs', 'b7b9', 'em', 'gd', 'am6', 'b7b9']],
    [at(56), at(72), 'Still worth asking', 'The head returns with a clearer G arrival and receding answer; the next sentence reaches B4 without handing the lead to piano.', 'lift',
      ['em', 'cm', 'am6', 'b7', 'cm', 'gd', 'am6', 'b7']],
    [at(72), at(84), 'Less certain, more present', 'Longer lower-register phrases and fewer treble notes expose the two-pulse lilt.', 'verse',
      ['cm', 'gd', 'am6', 'em', 'fs', 'b7']],
    [at(84), coda, 'One last look', 'A fragmented continuation precedes the last complete head; a D-sharp doorway resolves on the guitar-only coda.', 'lift',
      ['em', 'cm', 'am6', 'b7', 'em', 'cm', 'b7']],
    [coda, 168, 'Only the strings remember', 'Bare measured nylon, one harmonic and an E-minor added-ninth ending; no rhythm-section tail.', 'coda',
      ['em', 'cm', 'b7', 'em']],
  ];
  sections.forEach(([start, end, name, detail]) => s.scene(start, end, name, detail));
  s.notes.push(
    'Entirely new E-minor6/8 writing at112 quarter BPM: six eighths group3+3, not a straight backbeat.',
    'Guitar remains the melodic lead. B3-G4-F#4-E4 opens a leaping/returning head; piano offers only sparse background answers.',
    'Em(add9)-Cmaj7-Am6-B7 frames the refrain; F# half-diminished, B7(b9) and G/D distinguish the dark middle.',
    'Eight contiguous scenes develop the head, lower verse, darker middle and measured guitar-only156-168s coda.',
    'Guitar and harmonic are the only instruments from156s; no drums, global album motifs or free-solo accompaniment template are used.',
    'This source revision has not received user listening acceptance; scheduling validation is not a listening or clipping assessment.'
  );

  const colors = {
    em: { voice: ['E3', 'B3', 'G3', 'F#4'], root: 'E2', fifth: 'B2' },
    cm: { voice: ['C3', 'G3', 'E4', 'B3'], root: 'C3', fifth: 'G2' },
    am6: { voice: ['A2', 'E3', 'C4', 'F#3'], root: 'A2', fifth: 'E3' },
    b7: { voice: ['B2', 'F#3', 'A3', 'D#4'], root: 'B2', fifth: 'F#2' },
    gd: { voice: ['D3', 'G3', 'B3', 'D4'], root: 'D2', fifth: 'A2' },
    fs: { voice: ['F#3', 'A3', 'C4', 'E4'], root: 'F#2', fifth: 'C3' },
    b7b9: { voice: ['B2', 'A3', 'D#4', 'C4'], root: 'B2', fifth: 'F#2' },
  };
  const picking = {
    open: [[0, 0, .13], [1, 1, .095], [1.5, 2, .12], [2.5, 3, .09]],
    verse: [[0, 0, .125], [.5, 1, .09], [1.5, 2, .12], [2.5, 1, .09]],
    lift: [[0, 0, .13], [1, 1, .1], [1.5, 2, .13], [2, 3, .095]],
    dark: [[0, 0, .12], [1.5, 1, .105], [2.5, 2, .09]],
    coda: [[0, 0, .115], [1.5, 1, .095], [2.5, 2, .075]],
  };
  for (const [start, end, , , mode, route] of sections) {
    for (let i = 0, time = start; time < end - .12; time = start + ++i * bar) {
      const color = colors[route[Math.floor(i / 2) % route.length]];
      for (const [offset, index, gain] of picking[mode]) {
        if (start === at(72) && i % 2 === 0 && ![0, 1.5].includes(offset)) continue;
        const onset = time + offset * b;
        if (onset >= end - .10) continue;
        note('guitar', onset, (offset === 0 ? .9 : .52) * b, color.voice[index],
          { gain, release: .16, pan: .57, tag: mode === 'coda' ? 'bare-thumb' : 'compound-fingerstyle' }, end);
      }
      if (mode === 'lift' && i % 4 === 2 && time + 1.5 * b < end - .1) {
        note('guitar', time + 1.5 * b, .7 * b, color.voice[1],
          { gain: .08, release: .18, tag: 'treble-pinch' }, end);
      }
      if (mode !== 'coda') {
        note('bass', time, 1.05 * b, color.root,
          { gain: mode === 'dark' ? .145 : .165, release: .12, attack: .009, tag: 'first-compound-pulse' }, end);
        if ((mode === 'lift' || mode === 'verse' || i % 2 === 1) && time + 1.5 * b < end - .1) {
          note('bass', time + 1.5 * b, .8 * b, color.fifth,
            { gain: .145, release: .11, attack: .008, tag: 'second-compound-pulse' }, end);
        }
      }
    }
  }

  const head = {
    pitches: ['B3', 'G4', 'F#4', 'E4', null, 'B3', 'D4', 'G4', 'F#4', 'E4', 'B3', 'E4'],
    lengths: [.5, 1, .5, 1, .5, .5, 1, 1.5, .5, .5, 1, 3],
    weights: [.82, 1.09, .87, .97, 1, .75, .94, 1.04, .84, .96, .83, .91],
  };
  const reflectiveHead = { ...head,
    weights: [.77, 1.12, .88, .93, 1, .72, .89, 1.01, .81, .88, .79, .87] };
  const continuation = {
    pitches: ['B3', 'G4', 'F#4', 'E4', null, 'D4', 'G4', 'E4', 'C4', 'B3'],
    lengths: [.5, 1, .5, 1, 1, 1, 1, 1, 2, 3],
    weights: [.78, 1.04, .85, .91, 1, .81, .99, .88, .90, .83],
  };
  const answer = {
    pitches: ['E4', 'A4', 'G4', 'F#4', 'C4', 'E4', 'D#4', 'F#4', 'B3'],
    lengths: [1, 1.5, .5, 1, 1.5, 1, .5, 1.5, 3],
  };
  const verse = {
    pitches: ['G3', 'B3', 'E4', 'D4', 'B3', null, 'D4', 'F#4', 'E4', 'B3'],
    lengths: [1, .5, 1.5, 1, 1.5, .5, 1, .5, 1.5, 2.5],
  };
  const higher = {
    pitches: ['G4', 'B4', 'A4', 'G4', 'E4', 'F#4', 'D4', 'B3', 'E4'],
    lengths: [1.5, 1, .5, 1.5, 1, .5, 1.5, 1, 3],
  };
  const falling = {
    pitches: ['E4', 'B3', 'D4', 'G4', 'F#4', 'E4', 'C4', 'B3', 'D#4'],
    lengths: [1.5, 1, .5, 1.5, .5, 1.5, 1, 1, 3],
  };
  const shadow = {
    pitches: ['C4', 'F#4', 'E4', 'C4', 'B3', 'D#4', 'C4', 'A3', 'F#3', 'B3'],
    lengths: [1.5, .5, 1, 1.5, .5, 1, .5, 1.5, 1, 2.5],
  };
  const darkerReply = {
    pitches: ['G3', 'D4', 'B3', 'A3', 'F#3', 'A3', 'C4', 'D#4', 'F#4'],
    lengths: [1.5, 1, .5, 1.5, 1.5, .5, 1, 1, 3],
  };
  const sing = (start, end, phrase, tag = 'answer', gain = .30) =>
    line('guitar', start, phrase.pitches, phrase.lengths,
      { tag, gain, gate: .82, release: .13, pan: .57,
        touch: phrase.lengths.map((length, i) => ({
          gain: gain * (phrase.weights?.[i] ?? (length <= .5 ? .84 : i === 0 ? .95 : 1)),
          gate: length <= .5 ? .70 : i === phrase.lengths.length - 1 ? .78 : .86,
        })) }, end);
  const put = (scene, offset, phrase, tag, gain) =>
    sing(sections[scene][0] + offset * bar + .5 * b, sections[scene][1], phrase, tag, gain);
  [
    [0, 0, head, 'hook', .33], [0, 4, answer], [0, 8, verse],
    [1, 0, verse], [1, 4, falling], [1, 8, head, 'hook', .32], [1, 12, answer],
    [2, 0, head, 'hook', .34], [2, 4, higher], [2, 8, head, 'hook', .33], [2, 12, answer],
    [3, 0, shadow, 'bridge', .29], [3, 4, darkerReply, 'bridge', .28], [3, 8, shadow, 'bridge', .30],
    [4, 0, reflectiveHead, 'hook', .335], [4, 4, answer], [4, 8, higher], [4, 12, head, 'hook', .33],
    [5, 0, falling], [5, 4, verse], [5, 8, darkerReply, 'development', .29],
    [6, 0, continuation, 'developed-refrain', .32], [6, 4, falling], [6, 8, reflectiveHead, 'hook', .32],
    [7, 0, head, 'hook', .285],
  ].forEach(args => put(...args));
  [
    [0, 7, ['E4', 'F#4', 'B3']], [1, 7, ['G4', 'E4', 'B3']],
    [2, 7, ['B4', 'A4', 'F#4']], [3, 11, ['C4', 'D#4', 'B3']],
    [4, 7, ['E4', 'G4', 'F#4']], [5, 7, ['C4', 'E4', 'B3']],
    [6, 7, ['F#4', 'E4', 'D#4']],
  ].forEach(([scene, offset, pitches]) => line('piano',
    sections[scene][0] + offset * bar, pitches, [.5, .5, 1.5],
    { gain: .145, gate: .72, release: .18, pan: .40, tag: 'distant-piano-answer' }, sections[scene][1]));
  line('guitar', at(96), ['D#4', 'F#4', 'D#4'], [1, .5, .5],
    { gain: .29, gate: .76, release: .16, tag: 'coda-doorway' }, coda);
  note('guitar', coda, .16, 'E4', { gain: .27, release: .09, tag: 'doorway-resolution' }, 168);
  line('guitar', 163, ['G4', 'F#4', 'B3', 'E4'], [.5, 1, 1.5, 2],
    { gain: .28, gate: .80, release: .32, tag: 'coda-answer' }, 168);
  note('harmonic', 164.8, .35, 'B4', { gain: .085, release: .8, tag: 'one-natural-harmonic' }, 168);
  chord('guitar', 166.25, .85, ['E3', 'B3', 'F#4'],
    { gain: .085, release: .55, strum: .028, tag: 'added-ninth-window' }, 168);
  s.notes.push('October13 edit: individual head accents, a reconsidered90s return, fragmented135s continuation, thinner lower verse and an explicit D#-E coda arrival. No BPM, instrumentation, sample or master-bus change.');
  s.events = s.events.filter(e => !(e.instrument === 'bass' && e.time >= at(44) && e.time < at(52)));
  for (let i = 4; i < 16; i += 2) {
    const time = at(56 + i), color = colors[sections[4][5][Math.floor(i / 2)]];
    chord('piano', time + .03, 2.2 * b, color.voice.slice(1),
      { gain: .105 + .004 * i, release: .38, strum: .013, tag: 'cinematic-open-window' }, at(72));
  }
  shape(s, { name: 'A doorway opens after the shadow', quiet: [74, 84], peak: [101, 112], minimumDb: 8,
    points: [[0, .70], [18, .70], [44, .95], [65, 1.18], [71, .48], [86, .48],
      [91, .85], [103, 1.85], [114, 1.8], [120, .8], [136, 1], [151, 1.25], [156, .56], [168, .44]] });
  s.notes.push('Cinematic revision: the dark middle loses bass, not merely volume. Piano voicings gradually open behind the high guitar answer at96-114s; a single broad crest gives way to a small guitar-only coda. No copied anime material.');
  return s.finish();
}
