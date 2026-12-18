import { Score } from '../shared/score.mjs';
import { landmarks, tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[9]);
  const { note, line, chord } = writer(s);
  const silence = landmarks[10].silence;
  const theme = ['Ab4', 'Eb5', 'C5', 'Bb4', 'Db5', 'C5', 'Ab4', 'G4', 'Bb4', 'Eb4', 'F4', 'Ab4'];
  const themeSeconds = [.72, .46, 1.35, .58, .84, 1.52, .64, .91, 1.68, .73, 1.26, 1.94];
  const themeWeight = [.88, 1.07, .94, .82, 1.02, .89, .91, .78, 1.01, .81, .93, .85];
  const highArchWeight = [.78, .84, .98, 1.13, 1.02, .94, .87, .80, .85, .76];
  const reply = ['G4', 'Bb4', 'Db5', 'C5', 'Bb4', 'Ab4', 'Eb4', 'F4'];
  const replySeconds = [.9, .58, 1.18, .72, .96, 1.14, .68, 1.55];
  const voicings = {
    home: ['C3', 'G3', 'Bb3', 'Eb4'],
    relative: ['Ab3', 'C4', 'Eb4', 'G4'],
    open: ['F3', 'Ab3', 'C4'],
    intimate: ['Db3', 'F3', 'Ab3', 'C4'],
    dominant: ['Db3', 'G3', 'C4'],
    borrowed: ['Fb3', 'Ab3', 'Bb3'],
  };

  const sing = (start, pitches, seconds, tag, end, gain = .295) =>
    line('piano', start, pitches, seconds.map(length => length / s.beat), {
      gain, pan: .52, lpf: 6700, attack: .004, release: .13, gate: .67, tag,
      touch: seconds.map((length, i) => ({
        gain: gain * (tag === 'hook' ? themeWeight[i] : tag === 'wide-last-thought' ? highArchWeight[i]
          : i === pitches.length - 1 ? .82 : length < .8 ? .85 : .96),
        gate: length < .7 ? .72 : .88,
        release: i === pitches.length - 1 ? .20 : length < .7 ? .09 : .13,
      })),
    }, end);
  const hook = (start, scale, end, gain = .295) =>
    sing(start, theme, themeSeconds.map(length => length * scale), 'hook', end, gain);

  [
    [0, 19, 'An answer in one voice',
      'A wide Ab-major chord and independent bass make room for the new twelve-note melody. Unequal note lengths replace a bar-locked accompaniment loop.'],
    [19, 40, 'Say it with more space',
      'The theme returns at23.4s with a longer breath; bass and upper chords arrive on different authored clocks.'],
    [40, 62, 'The sentence opens',
      'A separately written answer grows through F5 and folds back. Fm9,Dbmaj7 and Bbm9 move toward an Eb13 punctuation.'],
    [62, 83, 'A borrowed shade',
      'Db minor-six introduces Fb against the falling inner register. Melody continues while lower notes and chord placements thin unevenly.'],
    [83, 105, 'Recognize the decision',
      'The original Ab-Eb-C-Bb theme returns at85.2s, slightly more compact, before another independently paced reply.'],
    [105, 128, 'A wider last thought',
      'One high G5 arrival is supported by broad voicings, not a repeated arpeggio. The response settles through F and Db.'],
    [128, 148, 'The familiar phrase without insistence',
      'A final complete theme follows the borrowed-minor color and dominant. Its cadence is new, not a truncated quote from another song.'],
    [148, silence, 'Release the last chord',
      'The melody resolves onto Ab; a small, widely voiced final chord and bass release before153s.'],
    [silence, 156, 'Three seconds left unplayed',
      'No source onset, hold or release enters this interval. Exact master/reverb silence is the parent mix responsibility.'],
  ].forEach(scene => s.scene(...scene));

  hook(.18, 1, 13.1);
  sing(14.1, reply, replySeconds, 'lyrical-answer', 22.1);
  hook(23.4, 1.06, 37.1);
  sing(38.2, ['Bb4', 'Db5', 'C5', 'Ab4', 'F4', 'G4', 'Bb4', 'Eb4'],
    [1.16, .72, 1.52, .85, 1.34, .79, 1.61, 1.25], 'second-answer', 48);
  sing(49.2, ['C5', 'Eb5', 'F5', 'Eb5', 'Db5', 'Bb4', 'C5', 'Ab4', 'G4', 'Eb4'],
    [1.2, .62, 1.74, .81, 1.13, 1.88, .76, 1.35, 1.64, 1.7], 'opening-arch', 62.2, .31);
  sing(64, ['Ab4', 'Bb4', 'Ab4', 'Fb4', 'Eb4', 'Db4', 'Fb4', 'Ab4', 'G4'],
    [.8, 1.42, .68, 1.24, 1.75, .82, 1.55, 1.18, 2.04], 'borrowed-minor-answer', 75.8, .28);
  sing(77.1, ['F4', 'Ab4', 'Bb4', 'G4', 'F4', 'Eb4'],
    [.62, .87, 1.26, .66, .97, 1.62], 'turn-toward-home', 83.3, .285);
  hook(85.2, .97, 97.8);
  sing(99.1, ['G4', 'Bb4', 'Eb5', 'Db5', 'C5', 'Ab4', 'F4', 'Eb4'],
    [1.14, .68, 1.5, .88, 1.16, 1.48, .92, 1.65], 'return-answer', 108.8);
  sing(110.2, ['Ab4', 'C5', 'Eb5', 'G5', 'F5', 'Eb5', 'Db5', 'C5', 'Bb4', 'Ab4'],
    [.91, .73, 1.35, .68, 1.62, .94, 1.48, .77, 1.15, 1.89], 'wide-last-thought', 122.1, .31);
  sing(123.4, ['F4', 'G4', 'Bb4', 'Ab4', 'Eb4', 'Db4'],
    [.73, .62, 1.47, .86, 1.36, 1.91], 'settling-answer', 130.6, .28);
  sing(132.2, theme, themeSeconds.map((length, i) => length + (i === 11 ? .15 : 0)),
    'hook', 145.05, .28);
  sing(145.1, ['Bb4', 'Ab4', 'G4', 'Eb4', 'Ab4'],
    [.7, .82, 1.04, 1.32, 2.8], 'private-cadence', silence, .275);

  // These placements are not generated from bars or a reusable accompaniment figure.
  const punctuation = [
    [.03, 'home', 1.25, .022], [3.2, 'relative', .95, .009], [6.72, 'open', 1.12, .018],
    [9.85, 'dominant', .70, 0], [12.85, 'intimate', .65, .014], [15.44, 'dominant', .90, .008],
    [18.73, 'home', 1.05, .020], [22.22, 'relative', .80, 0], [25.08, 'home', 1.40, .012],
    [28.9, 'open', .96, .018], [32.63, 'intimate', .88, .006], [35.75, 'dominant', .70, 0],
    [38.85, 'relative', 1.10, .014], [42.02, 'open', 1.28, .023], [45.48, 'dominant', 1.05, .007],
    [48.92, 'home', 1.20, .010], [52.31, 'relative', .90, 0], [55.65, 'intimate', 1.35, .016],
    [59.57, 'dominant', 1.08, .008], [64.08, 'borrowed', .85, .019], [66.42, 'borrowed', 1.25, 0],
    [69.93, 'intimate', .80, .012], [73.11, 'dominant', .95, .018], [76.29, 'relative', .72, .006],
    [79.63, 'dominant', 1.10, 0], [82.66, 'home', .90, .023], [85.08, 'home', 1.32, .010],
    [90.08, 'relative', 1.04, .016], [93.44, 'open', .85, 0], [97, 'intimate', .68, .007],
    [100.67, 'dominant', 1.10, .019], [104.84, 'home', 1.05, .012], [108.24, 'relative', .78, 0],
    [111.68, 'open', 1.25, .020], [115.46, 'intimate', 1.08, .008], [118.52, 'dominant', .95, .016],
    [121.97, 'home', .90, 0], [125.49, 'relative', 1.18, .014], [128.81, 'borrowed', 1.06, .022],
    [131.82, 'dominant', .70, .006], [135.61, 'home', 1.20, 0], [138.52, 'relative', .95, .018],
    [141.69, 'intimate', .82, .010], [147.82, 'home', .72, 0],
    [150.18, 'home', 1.30, .023],
  ];
  punctuation.forEach(([time, harmony, hold, strum], i) => chord('piano', time, hold, voicings[harmony], {
    gain: harmony === 'borrowed' ? .076 : i === punctuation.length - 1 ? .070 : .086,
    pan: .46, lpf: 5400, attack: .005, release: i === punctuation.length - 1 ? .60 : .35,
    strum, tag: 'voiced-punctuation', phrase: `nocturne-chord-${i}`,
  }, silence));

  const bass = [
    [.18, 'Ab2', 1.15], [2.1, 'Eb3', .62], [4.05, 'F2', .90], [6.1, 'C3', .74],
    [8.4, 'Db3', 1.20], [10.78, 'Eb2', .86], [13.52, 'Bb2', .72], [16.87, 'Eb3', 1.05],
    [20.8, 'Ab2', 1.30], [23.72, 'C3', .80], [27.35, 'Ab2', 1.10], [30.7, 'Db3', .94],
    [34.4, 'Bb2', .70], [37.1, 'Eb3', .85], [40.2, 'F2', 1.20], [43.56, 'Db3', .73],
    [47.16, 'Eb2', .96], [50.42, 'Ab2', 1.15], [53.48, 'F3', .67], [57.08, 'Bb2', 1.12],
    [60.76, 'Eb3', .80], [64, 'Db3', 1.25], [67.68, 'Ab2', .72], [71.28, 'Bb2', .91],
    [74.46, 'Eb3', .69], [77.71, 'F2', 1.05], [81.15, 'Eb2', .82], [85.2, 'Ab2', 1.35],
    [88.14, 'Eb3', .73], [91.84, 'F2', .95], [95.1, 'Db3', .80], [98.64, 'Bb2', .68],
    [102.93, 'Eb3', 1.10], [106.31, 'Ab2', .83], [109.7, 'F2', 1.15], [113.8, 'Db3', .74],
    [116.83, 'Bb2', .94], [120.19, 'Eb3', .72], [123.63, 'Ab2', 1.10], [126.91, 'F2', .85],
    [130.45, 'Db3', .67], [133.55, 'Eb3', .96], [136.88, 'Ab2', 1.20], [140.12, 'F2', .82],
    [143.51, 'Bb2', .74], [146.35, 'Eb3', .93], [148.57, 'Ab2', .69], [150.12, 'Ab2', 1.05],
  ];
  bass.forEach(([time, pitch, hold], i) => note('piano', time, hold, pitch, {
    gain: i === bass.length - 1 ? .145 : .16, pan: .44, lpf: 4600, attack: .005,
    release: i === bass.length - 1 ? .65 : .28,
    tag: 'independent-piano-bass', phrase: `nocturne-bass-${i}`,
  }, silence));

  s.notes.push(
    'Complete new Ab-major rubato nocturne:156 seconds, nominal88 quarter-note BPM, free meter. Piano is the only instrument; accompaniment times are authored in seconds, not generated from bars.',
    'The first theme is Ab4 Eb5 C5 Bb4 Db5 C5 Ab4 G4 Bb4 Eb4 F4 Ab4, beginning0.18s. Its unequal onset spacings in seconds are.72,.46,1.35,.58,.84,1.52,.64,.91,1.68,.73,1.26,1.94.',
    'The complete theme returns at23.4 and85.2s with timing scales1.06 and.97. The132.2s return preserves opening timing and lengthens its last arrival by.15s rather than accelerating the whole thought.',
    'Widely voiced Abmaj9,Fm9,Dbmaj7,Bbm9,Eb13 and borrowed Dbm6 punctuation sits above separately placed piano bass. No repeated left-hand arpeggio, drum groove,7/8 ostinato or imported A quote occurs.',
    'Nine contiguous scenes include the final breathing release and153-156s source silence. The last chord begins150.18s and its final source tail ends152.149s; the parent mix supplies the exact153s master/reverb mute.',
    'All performance claims here describe written notes and scheduling only; no actual solo player, listening approval or acoustic recording session is implied.',
  );
  s.notes.push('October13 edit: individually weighted melody and a shaped G5 arch; bass meets melody at.18,64 and85.2 while chord attacks intentionally anticipate or follow. The last full theme breathes at opening speed, and one late chord punctuation is removed.153-156 silence and final source releases stay protected.');
  s.events = s.events.filter(e => !(e.tag === 'voiced-punctuation' && e.time >= 64 && e.time < 74));
  for (const [time, pitches] of [[111.8, ['F2', 'C3', 'Ab3']], [113.89, ['Ab2', 'Eb3', 'C4']],
    [115.6, ['Db3', 'Ab3', 'F4']], [118.5, ['Eb2', 'Bb2', 'Db4']], [121.8, ['Ab2', 'Eb3', 'C4']]]) {
    chord('piano', time, 1.05, pitches,
      { gain: .125, release: .48, strum: .027, tag: 'cinematic-nocturne-resonance' }, 125);
  }
  shape(s, { name: 'One solitary pianist finally speaks fully', quiet: [65, 74], peak: [112, 121], minimumDb: 10,
    points: [[0, .76], [20, .76], [38, .88], [54, 1.16], [61, .75],
      [65, .40], [75, .40], [84, .75], [99, .96], [108, 1.30], [114, 2],
      [121, 1.86], [128, .90], [137, .69], [148, .48], [156, .42]] });
  s.notes.push('Cinematic revision: the borrowed-minor passage loses upper chord punctuation, leaving melody and low piano. New widely spaced resonance supports the sole G5 climax; no strings are needed. The final familiar theme is much smaller, and the protected three-second silence remains.');
  return s.finish();
}
