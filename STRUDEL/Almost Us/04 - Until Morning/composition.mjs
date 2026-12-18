import { Score } from '../shared/score.mjs';
import { tracks, landmarks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[3]);
  const { note, line, chord } = writer(s);
  const b = s.beat, bar = s.bar;
  const { quietStart, quietEnd } = landmarks[4];
  const after = n => quietEnd + n * bar;
  const sections = [
    [0, 8 * bar, 'The low voice in the room', 'A low piano head speaks over four compound pulses; held voicings replace all picked patterns.', 'close',
      ['bb9', 'eb', 'gm9', 'cm9', 'f13', 'bb9', 'ebm6', 'bbf']],
    [8 * bar, 16 * bar, 'There is time for the whole sentence', 'Longer piano answers and a borrowed-minor aside sit above sparse warm Rhodes.', 'verse',
      ['gm9', 'cm9', 'ebm6', 'f13', 'bb9', 'eb', 'cm9', 'f13']],
    [16 * bar, 24 * bar, 'Closer without getting louder', 'The original low-register head and an expanded lyrical reply carry a more articulated twelve-eighth groove.', 'lift',
      ['bb9', 'eb', 'gm9', 'cm9', 'bb9', 'eb', 'ebm6', 'f13']],
    [24 * bar, quietStart, 'The room grows smaller', 'Blue-third turns lead through Ebm6 and F13 while every bass and percussion tail is cleared before96s.', 'withdraw',
      ['ebm6', 'f13', 'ebm6', 'bbf']],
    [quietStart, quietEnd, 'Only this conversation', 'Exactly96-108s: an explicitly elastic piano/Rhodes parenthesis, prepared by a released groove and a blue-third pickup into108.', 'quiet',
      ['ebm6', 'ebm6', 'bbf', 'f13']],
    [quietEnd, after(8), 'The pulse finds us again', 'Bass and brushed/snare pulses return at108s beneath the intact head and a newly higher answer.', 'close',
      ['bb9', 'eb', 'gm9', 'cm9', 'd7', 'gm9', 'cm9', 'f13']],
    [after(8), after(16), 'The story changes the light', 'Abmaj7-Eb/G and a rising piano reply broaden the harmony; Rhodes remains support, never a lead.', 'lift',
      ['ab', 'ebg', 'gm9', 'cm9', 'bb9', 'eb', 'ebm6', 'f13']],
    [after(16), after(24), 'One more thing', 'A full head-out, descending answer and final borrowed-minor turn keep the conversation moving.', 'verse',
      ['bb9', 'eb', 'gm9', 'cm9', 'ebm6', 'f13', 'cm9', 'bbf']],
    [after(24), 204, 'The sentence settles', 'One compact last head, a downward piano reply and a warm held Bb end the song, not an ambient waiting section.', 'tag',
      ['bb9', 'eb', 'f13', 'bb9']],
  ];
  sections.forEach(([start, end, name, detail]) => s.scene(start, end, name, detail));
  s.notes.push(
    'New Bb-major12/8 after-hours soul at102 quarter BPM. Each bar has six quarter beats and four dotted-quarter pulses at0/1.5/3/4.5.',
    'Low/mid piano is the only lead: F3-Bb3-Ab3-F3, a breath, then Db4-D4-F4 supplies a blue-third rhetorical turn.',
    'Piano accompaniment uses held block/dyad voicings; occasional Rhodes colors never double the hook or become a synthetic lead.',
    'Bbmaj9-Ebmaj7-Gm9-Cm9-F13 is interrupted by Ebm6, D7 and Abmaj7/Eb-over-G colors; no guitar or arpeggio bed is present.',
    'Nine contiguous scenes include exact96/108s boundaries. Bass, brushes and snare have no onsets or direct tails inside that interval.',
    'Longer statements, short triplet-grid turns and a compact204s ending distinguish this from the jazz waltz and free piano tracks.',
    'User listening acceptance is unknown. No rendering, listening approval or measured no-clipping result is claimed by this score.'
  );

  const colors = {
    bb9: { piano: ['D3', 'A3'], rhodes: ['F4', 'A4', 'C5'], root: 'Bb2', fifth: 'F2' },
    eb: { piano: ['G3', 'D4'], rhodes: ['Bb4', 'D5', 'G4'], root: 'Eb2', fifth: 'Bb2' },
    gm9: { piano: ['Bb2', 'F3'], rhodes: ['A4', 'Bb4', 'D5'], root: 'G2', fifth: 'D3' },
    cm9: { piano: ['Eb3', 'Bb3'], rhodes: ['D4', 'G4', 'Bb4'], root: 'C3', fifth: 'G2' },
    f13: { piano: ['A2', 'Eb3'], rhodes: ['G4', 'A4', 'D5'], root: 'F2', fifth: 'C3' },
    ebm6: { piano: ['Gb3', 'C4'], rhodes: ['Bb3', 'Eb4', 'Gb4'], root: 'Eb2', fifth: 'Bb2' },
    bbf: { piano: ['Bb2', 'D3'], rhodes: ['A3', 'C4', 'F4'], root: 'F2', fifth: 'Bb2' },
    d7: { piano: ['F#3', 'C4'], rhodes: ['A4', 'C5', 'E5'], root: 'D2', fifth: 'A2' },
    ab: { piano: ['C3', 'G3'], rhodes: ['Bb3', 'Eb4', 'G4'], root: 'Ab2', fifth: 'Eb3' },
    ebg: { piano: ['Bb2', 'D3'], rhodes: ['F4', 'G4', 'Bb4'], root: 'G2', fifth: 'Bb2' },
  };
  for (const [start, end, , , mode, route] of sections) {
    if (mode === 'quiet') {
      [[96, 'ebm6', 1.8], [100.4, 'bbf', 1.25], [104.7, 'f13', 1.15]].forEach(([time, name, hold]) =>
        chord('piano', time, hold, colors[name].piano,
          { gain: .061, strum: 0, release: .23, tag: 'elastic-bridge-voicing' }, end));
      chord('rhodes', 98.15, 1.1, colors.ebm6.rhodes,
        { gain: .051, strum: 0, release: .30, lpf: 3000, tag: 'elastic-bridge-color' }, end);
      continue;
    }
    const grooveEnd = mode === 'tag' ? 202.8 : mode === 'withdraw' ? 94.6 : end;
    for (let i = 0, time = start; time < grooveEnd - .16; time = start + ++i * bar) {
      const color = colors[route[i % route.length]];
      chord('piano', time, (mode === 'quiet' ? 3.5 : 2.5) * b, color.piano,
        { gain: mode === 'quiet' ? .067 : .078, strum: 0, release: .24, tag: 'held-soul-voicing' }, grooveEnd);
      if (mode !== 'quiet' && i % 2 === 1 && time + 3 * b < grooveEnd - .16) {
        chord('piano', time + 3 * b, 1.35 * b, color.piano,
          { gain: .067, strum: 0, release: .18, tag: 'third-pulse-voicing' }, grooveEnd);
      }
      if (i % 2 === 0 && !(start === after(8) && [2, 6].includes(i))
          && time + 1.5 * b < grooveEnd - .16) {
        chord('rhodes', time + 1.5 * b, 2.4 * b, color.rhodes,
          { gain: mode === 'quiet' ? .058 : .065, strum: 0, release: .32, lpf: 3200,
            pan: .38, tag: 'warm-rhodes-color' }, grooveEnd);
      }
      if (mode === 'quiet') continue;
      [0, 3].forEach((offset, j) => {
        const onset = time + offset * b;
        if (onset >= grooveEnd - .14) return;
        note('bass', onset, 1.1 * b, j ? color.fifth : color.root,
          { gain: j ? .145 : .17, attack: .012, release: .15, tag: 'soul-ground' }, grooveEnd);
      });
      if (mode === 'lift' && i % 2 === 1 && time + 5 * b < grooveEnd - .14) {
        note('bass', time + 5 * b, .6 * b, color.root,
          { gain: .15, release: .10, tag: 'compound-bass-pickup' }, grooveEnd);
      }
      (mode === 'lift' ? [0, .5, 3, 3.5] : [0, 3]).forEach((offset, j) => {
        const onset = time + offset * b;
        if (onset >= grooveEnd - .14) return;
        note('brush', onset, .15, 'C4',
          { gain: j % 2 ? .035 : .041, release: .065, tag: 'compound-brush' }, grooveEnd);
      });
      (mode === 'withdraw' ? [1.5] : [1.5, 4.5]).forEach(offset => {
        const onset = time + offset * b;
        if (onset >= grooveEnd - .14) return;
        note('snare', onset, .105, 'C4',
          { gain: mode === 'lift' ? .052 : .043, release: .07, lpf: 3400, tag: 'second-and-fourth-compound-pulse' }, grooveEnd);
      });
    }
  }

  const head = {
    pitches: ['F3', 'Bb3', 'Ab3', 'F3', null, 'Db4', 'D4', 'F4', 'Eb4', 'D4', 'Bb3'],
    lengths: [1.5, 2, .5, .5, .5, .5, .5, 1.5, 1, 1.5, 2],
    weights: [.85, 1.03, .89, .80, 1, 1.09, .78, 1.12, .94, .87, .84],
  };
  const reply = {
    pitches: ['G3', 'Bb3', 'D4', 'F4', 'Eb4', null, 'C4', 'Bb3', 'A3', 'C4'],
    lengths: [1.5, 1.5, 2, .5, .5, .5, 1.5, 1, 1, 2],
  };
  const verse = {
    pitches: ['D4', 'Bb3', 'G3', null, 'A3', 'C4', 'Eb4', 'D4', 'Bb3'],
    lengths: [2, 1, 1.5, .5, 1.5, 1, 1.5, 1, 2],
  };
  const blueAnswer = {
    pitches: ['C4', 'Eb4', 'Gb4', 'F4', 'Eb4', 'Db4', 'C4', 'A3', 'Bb3'],
    lengths: [1.5, 1.5, 1, .5, 1.5, .5, 1.5, 1, 3],
  };
  const lift = {
    pitches: ['Bb3', 'D4', 'F4', 'G4', 'F4', null, 'Eb4', 'D4', 'C4', 'Bb3'],
    lengths: [1.5, 1, 2, .5, 1, .5, 1.5, 1, 1, 2],
  };
  const turn = {
    pitches: ['Ab3', 'G3', 'F3', 'Db4', 'D4', 'F4', 'Eb4', 'C4', 'Bb3'],
    lengths: [1.5, 1, 1.5, .5, .5, 2, 1.5, 1, 2.5],
  };
  const put = (scene, offset, phrase, tag = 'piano-sentence', gain = .30) =>
    line('piano', sections[scene][0] + offset * bar, phrase.pitches, phrase.lengths,
      { gain, tag, gate: .87, release: .18, pan: .49, lpf: 6400,
        touch: phrase.lengths.map((length, i) => ({
          gain: gain * (phrase.weights?.[i] ?? (length === .5 ? .82 : i === 0 ? .92 : 1)),
          gate: length === .5 ? .70 : .90,
          release: length === .5 ? .09 : .19,
        })) }, sections[scene][1]);
  [
    [0, 0, head, 'hook', .33], [0, 2, reply], [0, 4, verse], [0, 6, turn],
    [1, 0, verse], [1, 2, blueAnswer], [1, 4, head, 'hook', .32], [1, 6, reply],
    [2, 0, head, 'hook', .34], [2, 2, lift], [2, 4, head, 'hook', .33], [2, 6, blueAnswer],
    [3, 0, turn, 'bridge-approach', .29],
    [5, 0, head, 'hook', .33], [5, 2, reply], [5, 4, lift], [5, 6, verse],
    [6, 0, turn], [6, 2, lift], [6, 4, head, 'hook', .335], [6, 6, blueAnswer],
    [7, 0, head, 'hook', .33], [7, 2, reply], [7, 4, turn], [7, 6, blueAnswer],
    [8, 0, head, 'hook', .315],
  ].forEach(args => put(...args));
  line('piano', 26 * bar, ['Eb4', 'Db4', 'Bb3', 'Gb3'], [1.5, .5, 1, 2],
    { gain: .28, gate: .82, release: .18, tag: 'bridge-doorway' }, quietStart);
  note('piano', 95.5, .22, 'Bb3', { gain: .265, release: .15, tag: 'last-outside-word' }, quietStart);
  line('piano', quietStart, ['Gb3', 'Bb3', 'Db4', 'C4', 'Bb3', null, 'F3', 'Ab3', 'G3'],
    [1.5, 1.5, 1, .5, 1.5, .5, 1.5, 1, 3],
    { gain: .275, gate: .86, release: .22, tag: 'intimate-bridge' }, quietEnd);
  line('piano', 103.2, ['Eb4', 'D4', 'C4', 'A3', 'Bb3'], [1.5, .5, 1, 1, 2],
    { gain: .28, gate: .86, release: .2, tag: 'intimate-answer' }, quietEnd);
  line('piano', 107.2, ['Db4', 'D4'], [.5, .5],
    { gain: .285, gate: .76, release: .12, tag: 'blue-third-pickup',
      touch: [{ gain: .30, gate: .72 }, { gain: .235, gate: .81 }] }, quietEnd);
  line('piano', after(26), ['Eb4', 'D4', 'C4', 'A3', 'Bb3'], [.5, .5, 1, 1, 2],
    { gain: .30, gate: .86, release: .2, tag: 'last-downward-answer' }, 204);
  chord('rhodes', 202.9, .62, ['D4', 'F4', 'A4'],
    { gain: .062, release: .35, strum: 0, tag: 'last-warm-color' }, 204);
  note('bass', 203, .55, 'Bb2', { gain: .15, attack: .012, release: .25, tag: 'last-ground' }, 204);
  note('piano', 203.25, .55, 'Bb3', { gain: .295, release: .2, tag: 'last-word' }, 204);
  s.notes.push('October13 edit: low-head tension/resolution has individual touch; accompaniment releases by94.6 before the96-108 elastic piano/Rhodes parenthesis, with an authored re-entry pickup. Upper Rhodes is omitted under selected rising melody passages, not replaced with more layers.');
  s.events = s.events.filter(e => !(e.time >= 84 && e.time < 94.6 && e.instrument === 'rhodes'));
  for (let i = 0; i < 8; i += 2) {
    const time = after(8 + i), color = colors[sections[6][5][i]];
    chord('piano', time + .035, 2.5 * b, color.rhodes.slice(0, 2),
      { gain: .12, release: .45, strum: .018, tag: 'cinematic-upper-piano-light' }, after(16));
  }
  shape(s, { name: 'Long night, exposed conversation, dawn', quiet: [97, 105], peak: [143, 160], minimumDb: 10,
    points: [[0, .82], [25, .82], [48, .68], [66, 1.08], [82, 1.20], [94, .40],
      [107, .40], [110, .70], [130, 1], [143, 1.85], [160, 1.90], [170, .95],
      [189, .74], [204, .58]] });
  s.notes.push('Cinematic revision: Rhodes withdraws before the96-108s intimate scene. The return grows over thirty seconds into a high piano-lit dawn rather than jumping straight to full strength; the long final scene releases that weight.');
  return s.finish();
}
