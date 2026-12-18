import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[1]);
  const { note, line, chord } = writer(s);
  const b = s.beat, bar = s.bar, at = n => n * bar;
  const sections = [
    [0, at(16), 'A thought arrives before the beat', 'A clipped C-sharp/G-sharp piano head over two-bar bossa anticipation, not picked guitar.', 'light',
      ['a69', 'csm', 'fsm9', 'e13', 'a69', 'csm', 'bm7', 'e13']],
    [at(16), at(40), 'Look up, look away', 'Longer piano sentences answer the short head; Dmaj7 and secondary dominants extend the conversation.', 'verse',
      ['dm7', 'cs7', 'fsm9', 'b7', 'bm7', 'e13', 'a69', 'e13']],
    [at(40), at(64), 'A little too often', 'The head returns at full piano weight while nylon voicings anticipate each new two-bar cell.', 'refrain',
      ['a69', 'csm', 'fsm9', 'fs7', 'bm7', 'e13', 'dm7', 'e13']],
    [at(64), at(80), 'Try not to answer', 'Stop-time: one dry ensemble punctuation per four bars; piano supplies the intervening motion.', 'stop',
      ['fsm9', 'cs7', 'dm7', 'b7', 'bm7', 'e13', 'a69', 'e7b9']],
    [at(80), at(104), 'The small smile comes back', 'The bossa resumes, the original head is intact, and its answer is carried higher rather than doubled.', 'refrain',
      ['a69', 'csm', 'fsm9', 'e13', 'dm7', 'cs7', 'bm7', 'e13']],
    [at(104), at(128), 'Not quite an admission', 'A falling piano counter-sentence, fewer chord tones and a B7-to-E turn change the density.', 'verse',
      ['dm7', 'cs7', 'fsm9', 'b7', 'bm7', 'e13', 'a69', 'e13']],
    [at(128), at(144), 'The habit has its own rhythm', 'A concise head-out and a displaced reply settle back into the two-beat bass, without a fade.', 'light',
      ['a69', 'csm', 'fsm9', 'e13', 'dm7', 'cs7', 'bm7', 'e13']],
    [at(144), 174, 'Caught before the next word', 'One final refrain fragment, then an unresolved live-level E-dominant gesture cuts exactly at174s.', 'tag',
      ['a69', 'csm', 'bm7', 'e13']],
  ];
  sections.forEach(([start, end, name, detail]) => s.scene(start, end, name, detail));
  s.notes.push(
    'New A-major2/4 intimate bossa at104 quarter BPM. Piano alone carries the recurring melodic head.',
    'The head begins C#5-G#4, leaves a half-quarter rest, and answers B4-A4-E5-C#5; its syncopated contour is not an album-wide motif.',
    'Nylon plays compact simultaneous chord voicings with an anticipated next harmony on beat3.5 of each four-quarter/two-bar cell; it never supplies a rolling arpeggio.',
    'Root/fifth bass and soft brushes support A6/9-C#m7-F#m9-Bm7-E13, with Dmaj7, C#7, F#7 and B7 detours.',
    'Eight contiguous scenes include a dry stop-time middle and an unfinished174s hard stop. No kick, snare, hat or synthetic lead is used.',
    'User acceptance and rendered headroom remain unverified; this is an authored score, not a claim that the user has heard or approved it.'
  );

  const colors = {
    a69: { voice: ['C#3', 'F#3', 'B3', 'E4'], root: 'A2', fifth: 'E3' },
    csm: { voice: ['G#3', 'B3', 'E4'], root: 'C#3', fifth: 'G#2' },
    fsm9: { voice: ['A3', 'C#4', 'E4', 'G#4'], root: 'F#2', fifth: 'C#3' },
    bm7: { voice: ['A3', 'D4', 'F#4'], root: 'B2', fifth: 'F#3' },
    e13: { voice: ['G#3', 'C#4', 'D4'], root: 'E2', fifth: 'B2' },
    dm7: { voice: ['F#3', 'A3', 'C#4'], root: 'D3', fifth: 'A2' },
    cs7: { voice: ['G#3', 'B3', 'D4', 'F4'], root: 'C#3', fifth: 'G#2' },
    fs7: { voice: ['A#3', 'C#4', 'E4'], root: 'F#2', fifth: 'C#3' },
    b7: { voice: ['A3', 'D#4', 'F#4'], root: 'B2', fifth: 'F#3' },
    e7b9: { voice: ['G#3', 'D4', 'F4'], root: 'E2', fifth: 'B2' },
  };
  for (const [start, end, , , mode, route] of sections) {
    const grooveEnd = mode === 'tag' ? 172.7 : end;
    for (let i = 0, time = start; time < grooveEnd - .14; time = start + ++i * 2 * bar) {
      const current = colors[route[i % route.length]];
      const next = colors[route[(i + 1) % route.length]];
      if (mode === 'stop') {
        if (i % 2) continue;
        chord('guitar', time, .28 * b, current.voice,
          { gain: .083, strum: .007, release: .09, tag: 'stop-time-chord' }, end);
        note('bass', time, .6 * b, current.root,
          { gain: .17, release: .10, attack: .006, tag: 'stop-time-root' }, end);
        note('brush', time, .12, 'C4', { gain: .045, release: .07, tag: 'stop-time-breath' }, end);
        continue;
      }
      const hits = mode === 'verse' ? [0, 1.5, 3.5] : [0, 1.5, 2.5, 3.5];
      for (const offset of hits) {
        const onset = time + offset * b;
        if (onset >= grooveEnd - .12) continue;
        const color = offset === 3.5 ? next : current;
        const voicing = start === at(104) && color === colors.cs7 ? ['B3', 'F4']
          : start === at(104) && color === colors.fsm9 ? ['A3', 'F#4']
            : mode === 'light' && i % 2 ? color.voice.slice(0, 3) : color.voice;
        chord('guitar', onset, (offset === 3.5 ? .5 : .38) * b, voicing,
          { gain: offset === 3.5 ? .086 : .075, strum: .006, release: .075,
            tag: offset === 3.5 ? 'anticipated-next-chord' : 'nylon-bossa-comp' }, grooveEnd);
      }
      [0, 1, 2, 3].forEach((offset, j) => {
        const onset = time + offset * b;
        if (onset >= grooveEnd - .12) return;
        note('bass', onset, .58 * b, j % 2 ? current.fifth : current.root,
          { gain: j % 2 ? .145 : .17, attack: .008, release: .10, tag: 'bossa-root-fifth' }, grooveEnd);
      });
      (mode === 'verse' ? [.5, 2, 3.5] : [.5, 1.5, 2, 3.5]).forEach((offset, j) => {
        const onset = time + offset * b;
        if (onset >= grooveEnd - .12) return;
        note('brush', onset, .11, 'C4',
          { gain: j % 2 ? .042 : .036, release: .055, pan: .42, tag: 'bossa-brush' }, grooveEnd);
      });
    }
  }

  const head = {
    pitches: ['C#5', 'G#4', null, 'B4', 'A4', 'E5', 'C#5', null, 'D#5', 'B4', 'G#4'],
    lengths: [.75, .25, .5, .75, .75, .5, 1, .25, .5, .5, 2],
    weights: [1.02, .76, 1, .88, .96, .87, 1.06, 1, .86, .91, .80],
  };
  const shortAnswer = { pitches: ['C#5', 'B4', 'A4', null], lengths: [.75, .25, 1, 2],
    weights: [.94, .78, 1.03, 1] };
  const answer = {
    pitches: ['A4', 'G#4', 'C#5', 'E5', null, 'F#5', 'E5', 'D5', 'B4'],
    lengths: [.5, .25, .75, 1.5, .25, .75, .5, 1.25, 2],
  };
  const verse = {
    pitches: ['F#4', 'A4', 'C#5', 'B4', 'G#4', null, 'A#4', 'D#5', 'C#5', 'B4'],
    lengths: [1, .5, .75, .25, 1.5, .25, .5, .5, .5, 2],
  };
  const descending = {
    pitches: ['F#5', 'E5', 'C#5', null, 'D5', 'A4', 'G#4', 'F#4', 'B4'],
    lengths: [1, .25, 1.25, .5, .75, .5, .5, 1, 2],
  };
  const highAnswer = {
    pitches: ['E5', 'G#5', 'F#5', 'E5', 'C#5', null, 'D5', 'F#5', 'E5'],
    lengths: [.75, .25, 1.5, .5, .75, .25, .75, 1, 2],
  };
  const stopQuestion = {
    pitches: [null, 'C#4', 'F#4', 'A4', null, 'G#4', 'F4', 'G#4', 'B4'],
    lengths: [.5, .5, .75, 1, .75, .5, .5, 1.25, 2],
  };
  const stopAnswer = {
    pitches: [null, 'F#4', 'D5', 'C#5', 'A4', null, 'D#5', 'C#5', 'B4'],
    lengths: [.5, .75, 1.25, .25, 1, .5, .75, .75, 2],
  };
  const put = (scene, offset, phrase, tag = 'piano-answer', gain = .305) =>
    line('piano', sections[scene][0] + offset * bar + .25 * b, phrase.pitches, phrase.lengths,
      { tag, gain, gate: .74, release: .11, pan: .47,
        touch: phrase.lengths.map((length, i) => ({
          gain: gain * (phrase.weights?.[i] ?? (length <= .5 ? .82 : i === 0 ? .91 : 1)),
          gate: length <= .5 ? .59 : sections[scene][4] === 'refrain' ? .90 : .72,
          release: length <= .5 ? .075 : sections[scene][4] === 'refrain' ? .14 : .10,
        })) }, sections[scene][1]);
  [
    [0, 0, head, 'hook', .33], [0, 4, answer], [0, 8, shortAnswer, 'early-conversational-answer', .31], [0, 12, descending],
    [1, 0, verse], [1, 4, answer], [1, 8, head, 'hook', .325], [1, 12, descending],
    [1, 16, verse], [1, 20, answer],
    [2, 0, head, 'hook', .34], [2, 4, highAnswer], [2, 8, verse], [2, 12, descending],
    [2, 16, head, 'hook', .335], [2, 20, answer],
    [3, 0, stopQuestion, 'stop-time-question', .29], [3, 4, stopAnswer, 'stop-time-answer', .29],
    [3, 8, stopQuestion, 'stop-time-question', .30], [3, 12, stopAnswer, 'stop-time-answer', .30],
    [4, 0, head, 'hook', .335], [4, 4, highAnswer], [4, 8, descending], [4, 12, verse],
    [4, 16, head, 'hook', .33], [4, 20, answer],
    [5, 0, descending], [5, 4, verse], [5, 8, head, 'hook', .325], [5, 12, answer],
    [5, 16, descending], [5, 20, highAnswer],
    [6, 0, head, 'hook', .33], [6, 4, answer], [6, 8, head, 'hook', .33], [6, 12, descending],
    [7, 0, head, 'hook', .33],
  ].forEach(args => put(...args));
  line('piano', 171, ['D5', 'C#5', 'B4', 'F#4'], [.5, .25, .75, 1],
    { gain: .31, gate: .76, release: .1, tag: 'unfinished-thought' }, 173);
  chord('guitar', 173, 1, ['G#3', 'C#4', 'D4'],
    { gain: .077, strum: 0, release: 0, tag: 'hard-stop' }, 174);
  note('bass', 173.25, .75, 'E2', { gain: .17, release: 0, attack: .008, tag: 'hard-stop' }, 174);
  note('brush', 173.42, .14, 'C4', { gain: .041, release: .06, tag: 'last-brush' }, 174);
  note('piano', 173.72, .28, 'G#4', { gain: .33, release: 0, tag: 'hard-stop' }, 174);
  s.notes.push('October13 edit: the9.375s head becomes a three-note answer and real melodic space; refrain long notes connect while pickups stay clipped. A lean B/F-to-A/F# inner-voice move makes the late C#7-to-F#m arrival explicit.');
  s.events = s.events.filter(e => !(e.time >= at(64) && e.time < at(80) && e.instrument === 'brush'));
  for (let i = 0; i < 8; i += 2) {
    const time = at(128) + i * 2 * bar, color = colors[sections[6][5][i % 8]];
    note('piano', time, .7, color.root,
      { gain: .145, release: .24, tag: 'cinematic-low-register-answer' }, at(144));
  }
  shape(s, { name: 'Terraced confidence with a dry interruption', quiet: [78, 89], peak: [149, 161], minimumDb: 9,
    points: [[0, .72], [18, .72], [20, .90], [44, .90], [47, 1.18], [71, 1.18],
      [75, .40], [90, .40], [94, 1.50], [116, 1.50], [121, .86], [144, .86],
      [149, 1.80], [164, 1.80], [167, 1.02], [174, .92]] });
  s.notes.push('Cinematic revision: three increasingly confident terraces surround a percussion-free stop-time low. Lower piano answers join only the last terrace; the dominant tag remains unresolved instead of becoming a generic triumphant finale.');
  return s.finish();
}
