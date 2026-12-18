import { Score } from '../shared/score.mjs';
import { landmarks, tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[7]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const bar = s.bar;
  const question = ['B4', 'F#5', 'D5', 'A4', 'B4', 'E5', 'F#5', 'D5', 'B4', 'A4', 'D5', 'F#4'];
  const questionBeats = [1, .5, 2, .5, 1, 2, 1.5, .5, 1.5, 1, 1.5, 1];
  const answer = ['F#4', 'A4', 'E5', 'B4', 'D5', 'G4', 'F#4', 'B4'];
  const answerBeats = [1.5, 2, 1, 2.5, 2, .5, 1.5, 3];
  const questionWeight = [.97, 1.10, .92, .77, .89, 1.05, .98, .83, .88, .78, .94, .80];
  const answerWeight = [.90, 1.02, .84, 1.05, .94, .78, .87, .75];
  const worlds = {
    minor: { ground: ['B2', 'F#3', 'D3'], guitar: ['D3', 'F#3', 'B3'], root: 'B1', fifth: 'F#2' },
    green: { ground: ['B2', 'E3', 'G3'], guitar: ['E3', 'G3', 'B3'], root: 'B1', fifth: 'E2' },
    glass: { ground: ['B2', 'G3', 'F#3'], guitar: ['G3', 'B3', 'F#4'], root: 'B1', fifth: 'G2' },
    suspended: { ground: ['F#2', 'B3', 'E3'], guitar: ['F#3', 'B3', 'E4'], root: 'F#2', fifth: 'B2' },
  };
  const route = ['minor', 'minor', 'green', 'glass', 'minor', 'green', 'glass', 'suspended',
    'minor', 'glass', 'green', 'minor', 'glass', 'green', 'suspended', 'suspended'];

  const sing = (start, pitches, lengths, phrase, end, tag = 'hook') =>
    line('piano', start, pitches, lengths, {
      gain: .295, pan: .52, lpf: 6500, attack: .003, release: .075,
      gate: .58, tag, phrase,
      touch: lengths.map((length, i) => ({
        gain: .295 * (pitches.length === 12 ? questionWeight[i]
          : pitches.length === 8 ? answerWeight[i] : i === 0 ? .94 : .85),
        gate: tag === 'hook' ? (length <= .5 ? .46 : .62) : (length <= .5 ? .48 : .78),
        release: tag === 'hook' ? .075 : .10,
      })),
    }, end);

  const ground = (start, count, prefix, end, offset = 0) => {
    for (let n = 0; n < count; n++) {
      const world = worlds[route[(n + offset) % route.length]];
      // The long first group is three eighths; the other two are two eighths each.
      line('piano', start + n * bar, world.ground, [1.5, 1, 1], {
        gain: .112, pan: .45, lpf: 4900, attack: .004, release: .075,
        gate: .30, tag: 'three-two-two-ground', phrase: `${prefix}-ground-${n}`,
        touch: [{ gain: .122, gate: .34 }, { gain: .087, gate: .25 }, { gain: .104, gate: .29 }],
      }, end);
      if (n % 2 === 1) {
        line('piano', start + n * bar + .5 * b,
          n % 4 === 1 ? ['E4', 'D4'] : ['G4', 'E4'], [1, .75], {
            gain: .125, pan: .47, lpf: 5700, attack: .004, release: .07,
            gate: .45, tag: 'contrary-inner-voice', phrase: `${prefix}-counter-${n}`,
            touch: [{ gain: .11, gate: .42 }, { gain: .133, gate: .61 }],
          }, end);
      }
    }
  };

  const pianoPass = start => {
    const end = start + landmarks[8].passLength;
    // Relative IDs are deliberately identical between passes, never shared within a pass.
    ground(start, 16, 'seven', end);
    [0, 8].forEach(n => sing(start + n * bar, question, questionBeats, `seven-hook-${n}`, end));
    [4, 12].forEach(n => sing(start + n * bar, answer, answerBeats,
      `seven-answer-${n}`, end, 'falling-question'));
  };

  const support = (start, count, pass, end, offset = 0) => {
    for (let n = 0; n < count; n++) {
      const world = worlds[route[(n + offset) % route.length]];
      if (pass < 2) {
        [0, 1.5].forEach((beat, i) => note('bass', start + n * bar + beat * b, .28,
          i ? world.fifth : world.root, {
            gain: i ? .14 : n % 8 === 7 ? .205 : .18, pan: .5, lpf: 1250, attack: .014, release: .10,
            tag: 'support-to-subtract', phrase: `support-${start}-bass-${n}`,
          }, end));
      }
      if (pass === 0) {
        [.5, 2.5].forEach((beat, i) => chord('guitar', start + n * bar + beat * b + .018,
          .17, i ? [...world.guitar].reverse() : world.guitar, {
            gain: i ? .085 : .102, pan: .58, lpf: 5600, attack: .004, release: .11,
            strum: .014, tag: 'accompaniment-only', phrase: `support-${start}-guitar-${n}-${i}`,
          }, end));
      }
    }
  };

  [
    [0, 7.5, 'A question with an uneven step',
      'B-F#-D leaps above a low three-plus-two-plus-two piano ground. The full twelve-note subject starts immediately.'],
    [7.5, 15, 'Turn the question inward',
      'An independent falling answer and short inner-voice counterpoint establish the chamber texture before the four worlds.'],
    [15, 45, 'First world: held by company',
      'Sixteen exact seven-eighth bars: the piano subject and answering phrase have bass and quiet nylon chord punctuation.'],
    [45, 75, 'Second world: no guitar',
      'Every piano note and control repeats exactly. Only the bass remains outside the piano.'],
    [75, 105, 'Third world: no bass',
      'The unchanged angular subject, lower grouping and contrary inner notes now belong to piano alone.'],
    [105, 135, 'Fourth world: the intrusive note',
      'The identical piano world acquires only four separated MIDI61 inner notes. No other pitch, control or part changes.'],
    [135, 150, 'Ask beyond the experiment',
      'Piano continues its full question and falling answer over a reordered minor-pedal route, without a rhythm-section return.'],
    [150, 168, 'The question remains melodic',
      'One more complete statement leads into a changed answer and a compact upward-reaching tag. Touch stays present through the ending.'],
  ].forEach(scene => s.scene(...scene));

  ground(0, 8, 'intro', 15);
  support(0, 8, 0, 15);
  sing(0, question, questionBeats, 'intro-hook', 7.5);
  sing(7.5, answer, answerBeats, 'intro-answer', 15, 'falling-question');

  landmarks[8].passes.forEach((start, pass) => {
    const end = start + landmarks[8].passLength;
    pianoPass(start);
    support(start, 16, pass, end);
    if (pass === 3) {
      [2.5, 10, 17.5, 25].forEach((local, i) => note('piano', start + local, .24, 61, {
        gain: [.085, .11, .145, .10][i], pan: .47, lpf: 4000, attack: .008, release: .10,
        tag: 'intrusive-inner-note', phrase: `seven-intrusion-${i}`,
      }, end));
    }
  });

  ground(135, 8, 'coda', 150, 4);
  sing(135, question, questionBeats, 'coda-hook', 142.5);
  sing(142.5, answer, answerBeats, 'coda-answer', 150, 'falling-question');
  ground(150, 9, 'last', 168, 8);
  sing(150, question, questionBeats, 'last-hook', 157.5);
  sing(157.5, ['F#4', 'A4', 'E5', 'B4', 'G5', 'E5', 'D5', 'B4'],
    answerBeats, 'last-answer', 165, 'falling-question');
  sing(165, ['D5', 'F#5', 'E5', 'B4'], [1.5, 1, 1, 2], 'last-reaching-tag', 168, 'question-tag');
  note('piano', 167.25, .35, 'B2', {
    gain: .14, pan: .45, lpf: 4400, release: .20, tag: 'last-pedal', phrase: 'last-pedal',
  }, 168);

  s.notes.push(
    'Complete new B-minor composition: 112 quarter-note BPM, true7/8, 168 seconds. A bar is1.875s; its lower accents occur at quarter offsets0,1.5,2.5 (3+2+2 eighths).',
    'The twelve-note subject is B4 F#5 D5 A4 B4 E5 F#5 D5 B4 A4 D5 F#4; quarter lengths are1,.5,2,.5,1,2,1.5,.5,1.5,1,1.5,1. Each statement spans four bars.',
    'Four30-second worlds begin15/45/75/105. The104-note piano template, including relative phrase IDs, repeats exactly; the last pass adds four MIDI61 notes only.',
    'MIDI61 is the requested added pitch; standard MIDI naming calls it C#4. No C# pitch is scheduled outside the fourth pass.',
    'Pass1 is piano+bass+guitar; pass2 is piano+bass; pass3/4 are piano only. Nylon plays quiet chord punctuation, never the melody. There are no drums or sustained synthetic layers.',
    'B-minor pentatonic questions, Em/B and Gmaj7/B color, and F#-B-E suspension replace the inherited natural-A-minor material. Intro and coda remain composed melody, not an early fade.',
  );
  s.notes.push('October13 edit: angular question, longer falling answer,3+2+2 ground and contrary voice have separate articulation/touch. The improved104-note piano template still repeats exactly in all four worlds. Offbeat nylon punctuation and bass arrivals clarify the removed companions; the four permitted C#4 intrusions have an authored weight arc.');
  for (const e of s.events) {
    if (e.instrument === 'bass') e.gain *= e.time < 45 ? 1.38 : 1.06;
    if (e.instrument === 'guitar') e.gain *= 1.45;
  }
  shape(s, { name: 'Identical thought, disappearing companions', quiet: [82, 88], peak: [32, 38], minimumDb: 2,
    mapTime: e => e.instrument === 'piano' && e.time >= 15 && e.time < 135
      ? +(15 + (e.time - 15) % 30).toFixed(5) : e.time,
    points: [[0, .80], [15, .60], [23, .44], [31, .94], [39, 1.35], [45, .60],
      [74, .60], [75, .60], [105, .60], [134, .60], [135, 1.12],
      [149, 1.12], [156, .73], [168, .44]] });
  s.notes.push('Cinematic revision: this is the deliberate subtractive exception, not a thirteenth crescendo. The same phrase-level dynamic arch repeats byte-identically in all four piano worlds; stronger first-world companions make their loss structural. The changed final answer reaches outward, then contracts. No extra notes enter the protected104-note experiment.');
  return s.finish();
}
