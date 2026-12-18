import { Score, midi } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[2]);
  const { note, line, chord } = writer(s);
  const b = s.beat, bar = s.bar;
  const headRoute = ['f6', 'd7', 'gm9', 'c13', 'bb', 'bdim', 'fa', 'c13'];
  const sections = [
    [0, 20, 'Three steps, then a smile', 'Tiny bell, immediate walking bass and a piano head with a fourth leap, E-F neighbor and swung pickups.', 'head', headRoute],
    [20, 45, 'The room seems lighter', 'A lower piano chorus moves through Bbmaj7 and Bdim7 before ii-V turns bring the head back.', 'verse',
      ['bb', 'bdim', 'fa', 'd7', 'gm9', 'c13', 'f6', 'c13', 'f6', 'd7', 'gm9', 'c13',
        'dm9', 'g7', 'gm9', 'c13', 'bb', 'bdim', 'fa', 'c13']],
    [45, 75, 'A buoyant interpretation', 'Long lyrical peaks alternate with clipped chromatic answers; three-quarter walking never becomes a backbeat.', 'bright', headRoute],
    [75, 90, 'Let the bass finish the sentence', 'A newly written36-note bass chorus leads; piano shells occur only every other bar with two short comments.', 'bass',
      ['gm9', 'c13', 'f6', 'd7', 'gm9', 'c13', 'fa', 'abdim', 'gm9', 'c13', 'f6', 'c13']],
    [90, 120, 'The head comes around again', 'The original piano theme returns, followed by a wide-register lyrical chorus and a different ii-V answer.', 'bright', headRoute],
    [120, 145, 'A less obvious reading', 'D-minor and G7 colors introduce descending chromatic piano language before the last four bars recover F.', 'verse',
      ['dm9', 'g7', 'gm9', 'c13', 'bb', 'bdim', 'fa', 'a7', 'dm9', 'g7', 'gm9', 'c13',
        'bb', 'bdim', 'fa', 'c13', 'f6', 'd7', 'gm9', 'c13']],
    [145, 165, 'The hopeful version', 'Head-out: two undoubled piano statements, lighter shells and the same unmistakable three-beat bass.', 'head', headRoute],
    [165, 180, 'An ordinary, lovely ending', 'A final head and bright reply lead to a short Gm-C-F turnaround and a held F, without a borrowed album quote.', 'out',
      ['f6', 'd7', 'gm9', 'c13', 'bb', 'bdim', 'fa', 'c13', 'gm9', 'c13', 'f6', 'f6']],
  ];
  sections.forEach(([start, end, name, detail]) => s.scene(start, end, name, detail));
  s.notes.push(
    'New F-major jazz waltz in3/4 at144 quarter BPM: bass attacks all three quarters while piano pickups use explicit2:1 swing lengths.',
    'The head opens C5-F5-E5-F5, alternates broad intervals with held lyrical notes, and turns through F# over D7 into Gm9-C13.',
    'F6-D7-Gm9-C13 and Bbmaj7-Bdim7-F/A support two different piano choruses and a bass-led75-90s break.',
    'Piano is the sole principal melodic lead; there is no guitar, kick, snare, string pad or inherited A3 motif.',
    'The sole bell event is a tiny F6 before0.1s, not a copied notification. The title remains a hopeful interpretation, not evidence of mutual feelings.',
    'Eight contiguous scenes end at180s. User listening acceptance and rendered peak headroom are unknown.'
  );

  const colors = {
    f6: { shell: ['A3', 'D4'], root: 'F2', third: 'A2', fifth: 'C3' },
    d7: { shell: ['F#3', 'C4'], root: 'D2', third: 'F#2', fifth: 'A2' },
    gm9: { shell: ['Bb3', 'F4'], root: 'G2', third: 'Bb2', fifth: 'D3' },
    c13: { shell: ['E3', 'Bb3', 'D4'], root: 'C3', third: 'E3', fifth: 'G2' },
    bb: { shell: ['A3', 'D4'], root: 'Bb2', third: 'D3', fifth: 'F3' },
    bdim: { shell: ['Ab3', 'D4', 'F4'], root: 'B2', third: 'D3', fifth: 'F3' },
    fa: { shell: ['C4', 'D4'], root: 'A2', third: 'C3', fifth: 'F3' },
    a7: { shell: ['G3', 'C#4'], root: 'A2', third: 'C#3', fifth: 'E3' },
    dm9: { shell: ['F3', 'C4', 'E4'], root: 'D3', third: 'F3', fifth: 'A2' },
    g7: { shell: ['B3', 'F4'], root: 'G2', third: 'B2', fifth: 'D3' },
    abdim: { shell: ['B3', 'F4'], root: 'Ab2', third: 'B2', fifth: 'D3' },
  };
  const bassChorus = [
    'G2', 'Bb2', 'D3', 'C3', 'E3', 'Bb2', 'F2', 'A2', 'C3', 'F#2', 'A2', 'C3',
    'G2', 'A2', 'Bb2', 'C3', 'B2', 'Bb2', 'A2', 'C3', 'E3', 'Ab2', 'B2', 'D3',
    'G2', 'Bb2', 'D3', 'C3', 'E3', 'G3', 'F3', 'E3', 'D3', 'C3', 'B2', 'C3',
  ];
  const bassTouch = [
    .98, .85, 1.04, .91, .96, .78, .89, .84, .97, .91, 1.02, .80,
    .93, .88, 1.03, .96, .85, .79, .91, .98, 1.12, .86, .94, .82,
    .92, .87, 1.01, .94, 1.04, 1.10, 1.00, .90, .84, .82, .75, .94,
  ];
  note('bell', .035, .065, 'F6', { gain: .038, release: .17, tag: 'one-small-glint' }, 1);
  for (const [start, end, , , mode, route] of sections) {
    const bars = Math.round((end - start) / bar);
    for (let i = 0; i < bars; i++) {
      const time = start + i * bar, color = colors[route[i % route.length]];
      const next = colors[route[(i + 1) % route.length]];
      const walk = mode === 'bass' ? bassChorus.slice(i * 3, i * 3 + 3)
        : [color.root, i % 2 ? color.fifth : color.third,
          i % 4 === 3 ? next.root : i % 4 === 1 ? color.fifth : midi(next.root) + (i % 4 === 2 ? 1 : -1)];
      walk.forEach((pitch, beat) => note('bass', time + beat * b, .69 * b, pitch,
        { gain: mode === 'bass' ? .195 * bassTouch[i * 3 + beat] : beat === 0 ? .172 : .155,
          attack: .006, release: .065, tag: mode === 'bass' ? 'bass-chorus' : 'three-quarter-walk' }, end));
      if (mode !== 'bass' || i % 2 === 0) {
        chord('piano', time + b, .62 * b, color.shell,
          { gain: mode === 'bass' ? .052 : .078, strum: 0, release: .11, tag: 'waltz-shell' }, end);
      }
      if ((mode === 'bright' || mode === 'out') && i % 2 === 1) {
        chord('piano', time + 2 * b, .42 * b, color.shell.slice(0, 2),
          { gain: .069, strum: 0, release: .085, tag: 'third-beat-answer' }, end);
      }
      (mode === 'bass' ? [0] : [0, 2]).forEach((beat, j) =>
        note('brush', time + beat * b, .10, 'C4',
          { gain: j ? .036 : .044, release: .065, tag: 'three-beat-brush' }, end));
      if (mode === 'bright' && i % 4 === 3) {
        note('brush', time + (2 + 2 / 3) * b, .075, 'C4',
          { gain: .035, release: .045, tag: 'swung-brush-pickup' }, end);
      }
    }
  }

  const head = {
    pitches: ['C5', 'F5', 'E5', 'F5', 'D5', 'C5', 'F#4', 'A4', 'G4', 'Bb4', 'A4'],
    lengths: [2 / 3, 1 / 3, 1 / 3, 5 / 3, 1, 1, 2 / 3, 1 / 3, 2, 1, 2.5],
    weights: [.82, 1.06, .77, 1.03, .93, .85, .97, .80, 1.02, .90, .84],
  };
  const turnaround = { pitches: ['A4', 'F#4', 'G4', 'E4', null],
    lengths: [2.5, 2.5, 3, 2, 1.5], weights: [.92, 1.02, 1.06, .85, 1] };
  const reply = {
    pitches: ['D5', 'F5', 'A5', 'G5', 'F5', 'D5', 'Ab4', 'B4', 'C5', 'E5'],
    lengths: [1.5, 2 / 3, 1 / 3, 1, 1, 1, 2 / 3, 1 / 3, 2, 3],
  };
  const verse = {
    pitches: ['F4', 'Bb4', 'A4', 'Ab4', 'A4', 'C5', 'E5', 'D5', 'F#4', 'G4'],
    lengths: [1, 1.5, 2 / 3, 1 / 3, 1, 2 / 3, 1 / 3, 2, 1, 3],
  };
  const turn = {
    pitches: ['A4', 'C5', 'E5', 'F5', 'F#5', 'G5', 'E5', 'D5', 'B4', 'Bb4', 'A4'],
    lengths: [2 / 3, 1 / 3, 1, 2 / 3, 1 / 3, 1.5, 2 / 3, 1 / 3, 1, 2, 3],
  };
  const lyrical = {
    pitches: ['C5', 'A5', 'G5', 'E5', 'F5', 'D5', 'Bb4', 'C5'],
    lengths: [1, 2.5, .5, 1, 2, 1, 1, 2.5],
  };
  const development = {
    pitches: ['F5', 'Eb5', 'D5', 'B4', 'C5', 'A4', 'F#4', 'G4', 'E4', 'F4'],
    lengths: [1, 2 / 3, 1 / 3, 1, 1.5, 1, 2 / 3, 1 / 3, 2, 3],
  };
  const ending = {
    pitches: ['Bb4', 'A4', 'G4', 'E4', 'G4', 'C5', 'A4', 'F4'],
    lengths: [1, .5, .5, 1, 1, 1.5, 2, 4],
  };
  const put = (scene, offset, phrase, tag = 'piano-chorus', gain = .305) =>
    line('piano', sections[scene][0] + offset * bar + .5 * b, phrase.pitches, phrase.lengths,
      { gain, tag, gate: .84, release: .10, pan: .48,
        touch: phrase.lengths.map((length, i) => ({
          gain: gain * (phrase.weights?.[i] ?? (length < .5 ? .77 : length >= 2 ? 1.04 : .93)),
          gate: length < .5 ? .63 : .87,
        })) }, sections[scene][1]);
  [
    [0, 0, head, 'hook', .335], [0, 4, reply], [0, 8, head, 'hook', .33], [0, 12, lyrical],
    [1, 0, verse], [1, 4, turn], [1, 8, head, 'hook', .33], [1, 12, development], [1, 16, reply],
    [2, 0, head, 'hook', .345], [2, 4, lyrical], [2, 8, turn], [2, 12, reply],
    [2, 16, head, 'hook', .335], [2, 20, development],
    [4, 0, head, 'hook', .34], [4, 4, reply], [4, 8, lyrical], [4, 12, turn],
    [4, 16, head, 'hook', .335], [4, 20, lyrical],
    [5, 0, development], [5, 4, verse], [5, 8, turn], [5, 12, reply], [5, 16, turnaround, 'turnaround-before-head-out', .30],
    [6, 0, head, 'hook', .335], [6, 4, reply], [6, 8, head, 'hook', .33], [6, 12, lyrical],
    [7, 0, head, 'hook', .335], [7, 4, reply], [7, 8, ending, 'short-cadence', .30],
  ].forEach(args => put(...args));
  line('piano', 78.75 + 2 * b, ['F#4', 'A4', 'G4'], [2 / 3, 1 / 3, 2],
    { gain: .15, gate: .64, release: .08, tag: 'bass-chorus-comment' }, 90);
  line('piano', 88.75 + b, ['Bb4', 'A4'], [2 / 3, 1 / 3],
    { gain: .145, gate: .65, release: .08, tag: 'bass-chorus-comment' }, 90);
  chord('piano', 179, .58, ['A3', 'C4', 'D4'],
    { gain: .072, release: .24, strum: .009, tag: 'last-sixth' }, 180);
  s.notes.push('October13 edit: swung head stress and light neighbors; three explicitly shaped bass-chorus sentences with reduced piano competition; selected diatonic/common-tone walking approaches. The140.208s full head is replaced by a harmony-directed turnaround and breath before145s.');
  s.events = s.events.filter(e => !(e.instrument === 'brush' && e.time >= 75 && e.time < 90));
  for (const [time, pitches] of [[94, ['F3', 'A3', 'D4']], [99, ['G3', 'Bb3', 'F4']],
    [104, ['Bb3', 'D4', 'A4']], [109, ['A3', 'C4', 'F4']], [114, ['E3', 'Bb3', 'D4']]]) {
    chord('piano', time, .8, pitches,
      { gain: .115, release: .30, strum: .009, tag: 'cinematic-waltz-bloom' }, 120);
  }
  shape(s, { name: 'Bright opening, bass-only valley, renewed joy', quiet: [77, 87], peak: [98, 115], minimumDb: 7,
    points: [[0, 1.18], [18, 1.18], [23, .72], [41, .78], [50, 1.35], [70, 1.42],
      [75, .48], [89, .48], [95, 1.75], [115, 1.80], [122, .80], [140, .82],
      [150, 1.42], [165, 1.30], [173, .86], [180, .68]] });
  s.notes.push('Cinematic revision: a bright opening falls into a truly kit-free bass solo, then the piano returns with fresh resonant chord punctuation. The central restored dance is larger than the head-out; joy does not require louder drums.');
  return s.finish();
}
