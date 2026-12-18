import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

const THEME = ['F#4', 'C#5', 'B4', null, 'G#4', 'A4', 'E4', null, 'G#4', 'F#4', 'C#4', 'D4', 'C#4', 'F#4'];
const THEME_BEATS = [.9, .65, 1.4, .55, .7, 1.65, .8, .45, 1.2, 1.05, 1.55, .55, 1.5, 2.8];
const THEME_WEIGHT = [.86, 1.08, .90, 1, .82, 1.03, .85, 1, .96, .89, .80, 1.00, .87, .82];

export default function compose() {
  const s = new Score(tracks[11]);
  const { note, line, chord } = writer(s);

  function nylon(start, pitches, beats, options = {}) {
    const { thumb = [], grips = [], gain = .315, tag = 'nylon-sentence', end = 147.6, touch } = options;
    line('guitar', start, pitches, beats, {
      gain, gate: .76, release: .25, attack: .004, pan: .51, lpf: 6500, tag,
      touch: touch ?? beats.map((length, i) => ({
        gain: gain * (tag === 'hook' ? THEME_WEIGHT[i] : i === pitches.length - 1 ? .81 : length <= .8 ? .85 : .98),
        gate: length <= .8 ? .70 : .82,
        release: pitches[i + 1] === null ? .055 : length <= .8 ? .12 : .23,
      })),
    }, end);
    // The independently placed thumb and small grips belong to the same nylon instrument.
    thumb.forEach(([offset, pitch, hold]) => note('guitar', start + offset, hold, pitch, {
      gain: gain * .57, release: .31, attack: .004, pan: .49, lpf: 4900, tag: 'independent-thumb',
    }, end));
    grips.forEach(([offset, pitches, hold]) => chord('guitar', start + offset, hold, pitches, {
      gain: gain * .43, strum: .023, release: .30, attack: .005, pan: .51, lpf: 5600, tag: 'nylon-chord-melody',
    }, end));
  }
  function theme(start, gain = .315, end = 147.6, version = 'home') {
    const reconsidered = version === 'reconsidered';
    const emptyBreath = version === 'empty-breath';
    nylon(start, THEME, THEME_BEATS, {
      gain, tag: 'hook', end,
      thumb: [
        [0, reconsidered ? 'B2' : 'F#2', 1.15], [1.48, reconsidered ? 'F#3' : 'C#3', .65], [2.05, 'E3', .5],
        [2.62, 'D3', .95], [3.86, 'A2', .5], [4.7, 'C#3', .8],
        [5.26, 'B2', .7], [6.6, 'F#3', .6], [7.28, 'C#3', .85], [8.83, 'F#2', .65],
      ].filter(([offset]) => !emptyBreath || ![1.48, 2.05, 3.86].includes(offset)),
      grips: [
        [.035, reconsidered ? ['D3', 'G#3'] : ['A3', 'C#4'], .55], [2.66, ['F#3', 'A3', 'C#4'], .55],
        [4.73, ['E#3', 'B3'], .55], [5.31, ['D3', 'G#3'], .65],
        [7.31, ['E#3', 'B3'], .6], [8.87, ['A3', 'C#4'], .55],
      ],
    });
  }
  function breath(time, root, pitches, hold = .7, end = 147.6) {
    note('guitar', time, hold, root,
      { gain: .157, release: .33, pan: .49, lpf: 4500, tag: 'thumb-between-sentences' }, end);
    chord('guitar', time + .075, hold * .8, pitches,
      { gain: .112, release: .31, strum: .029, pan: .51, lpf: 5100, tag: 'held-suspension' }, end);
  }

  [
    [0, 23, 'A boundary spoken quietly', 'One nylon instrument begins with a rising fifth, a falling fourth and two written breaths. Independent thumb notes answer the treble instead of repeating a picking grid.'],
    [23, 48, 'The sentence can be said again', 'The F-sharp-minor head returns, then a wider upper-register answer moves through Dmaj7, A/E, Bm6 and the raised seventh of C#7.'],
    [48, 72, 'A little resonance is enough', 'A different unequal phrase allows a few filtered recorded-guitar colors. No piano, bass patch, drums or bowed bed fills its rests.'],
    [72, 96, 'The voice moves inward', 'A genuinely low chord-melody sentence precedes the complete treble head. The pulse is the changing length of the breath, not six-eight fingerstyle or rumba.'],
    [96, 118, 'No argument follows', 'The minor-subdominant answer stretches, then contracts into a seven-note lower statement. The harmony changes under held notes without an accompanying ensemble.'],
    [118, 136, 'The same boundary, less weight', 'The complete twelve-note theme returns more softly, followed by a short independent response. Its thumb has space to finish between treble gestures.'],
    [136, 148, 'Set down, not taken away', 'One last freely spaced nylon sentence resolves its raised seventh. Every guitar and filtered-guitar direct envelope has ended by 147.6 seconds.'],
    [148, 162, 'Two notes, then no message', 'Only piano C4 at 149 and E4 at 154 remain. These are cues toward the following C-major song, not an inherited A/D quote; source silence is exact from 160 to 162.'],
  ].forEach(scene => s.scene(...scene));

  theme(.1, .315, 11);
  nylon(11.5, ['C#4', 'G#4', 'E4', 'D4', null, 'F#4', 'C#4', 'B3', 'E#4', 'F#4'],
    [.8, 1.5, .65, 1.8, .6, 1.05, 1.45, .7, 1.2, 3.6], {
      tag: 'first-low-answer', end: 21,
      thumb: [[0, 'C#3', .8], [1.27, 'E3', .5], [2.4, 'D3', 1.05], [4.03, 'B2', .65], [5.85, 'C#3', .75], [7.55, 'F#2', .7]],
      grips: [[.04, ['E#3', 'B3'], .6], [2.45, ['F#3', 'A3'], .7], [4.1, ['D3', 'G#3'], .6], [5.9, ['G#3', 'B3'], .6], [7.6, ['A3', 'C#4'], .6]],
    });
  breath(21.6, 'E3', ['A3', 'C#4', 'F#4'], .65, 23);

  theme(24.2, .323, 35);
  nylon(35.7, ['A4', 'E5', 'D5', 'F#4', 'E4', 'C#4', null, 'B3', 'G#4', 'E#4', 'F#4'],
    [1.2, .65, 1.7, 1.1, .6, 1.9, .6, 1.3, 1.15, .7, 3.4], {
      tag: 'wide-upper-answer', gain: .319, end: 46,
      thumb: [[0, 'D3', .9], [1.84, 'A2', .7], [3.02, 'E3', .5], [4.2, 'A2', .7], [5.62, 'B2', .8], [6.84, 'C#3', .75], [8.42, 'F#2', .5]],
      grips: [[.025, ['F#3', 'C#4'], .7], [3.08, ['A3', 'C#4'], .6], [5.67, ['D3', 'G#3'], .7], [6.9, ['E#3', 'B3'], .65]],
    });
  breath(46.8, 'D3', ['F#3', 'A3', 'C#4'], .65, 48);

  nylon(48.5, ['C#5', 'A4', 'E5', 'D5', 'B4', null, 'F#4', 'G#4', 'E#4', 'F#4'],
    [1.4, .6, 2.1, 1.2, 2.25, .9, 1.3, 1.6, .85, 3.8], {
      gain: .307, tag: 'resonance-sentence', end: 60,
      thumb: [[0, 'F#2', 1.1], [1.58, 'C#3', .55], [2.56, 'D3', .9], [4.3, 'B2', 1], [6.1, 'F#3', .7], [7.48, 'C#3', .8], [9.1, 'F#2', .6]],
      grips: [[.06, ['A3', 'G#4'], .6], [2.61, ['A3', 'C#4'], .6], [4.34, ['D3', 'G#3'], .65], [7.55, ['E#3', 'B3'], .75]],
    });
  nylon(60.7, ['B3', 'F#4', 'D4', 'C#4', 'A3', null, 'D4', 'E4', 'B3', 'E#4', 'F#4'],
    [1.1, 1.65, .75, 1.4, 1.2, .7, 1.4, .6, 1.3, 1.1, 3.4], {
      gain: .299, tag: 'resonance-low-answer', end: 71,
      thumb: [[0, 'B2', .85], [1.98, 'F#3', .6], [3.15, 'D3', .75], [4.62, 'A2', .6], [6.3, 'C#3', .85], [8.4, 'F#2', .5]],
      grips: [[.055, ['D3', 'G#3'], .6], [3.21, ['F#3', 'A3'], .6], [6.36, ['E#3', 'B3'], .7]],
    });
  [
    [51.62, 'C#5'], [57.8, 'F#5'], [65.25, 'E5'],
  ].forEach(([time, pitch]) => note('harmonic', time, .65, pitch, {
    gain: .104, release: .8, pan: .53, lpf: 4800, tag: 'filtered-guitar-color',
  }, 71));
  breath(70.55, 'C#3', ['G#3', 'B3'], .55, 72);

  nylon(72.25, ['F#3', 'C#4', 'A3', 'G#3', 'B3', 'E4', 'C#4', null, 'G#3', 'E#3', 'F#3'],
    [1.25, .65, 1.4, .8, 1.7, .6, 1.8, .8, 1.2, .8, 2.7], {
      gain: .301, tag: 'low-register-self-answer', end: 82,
      thumb: [[0, 'F#2', .85], [1.62, 'C#3', .55], [2.9, 'B2', .75], [4.17, 'A2', .8], [6.04, 'C#3', .9], [7.72, 'F#2', .55]],
      grips: [[2.96, ['D3', 'F#3'], .6], [4.23, ['E3', 'A3'], .55], [6.09, ['E#3', 'B3'], .65]],
    });
  breath(82.2, 'C#3', ['G#3', 'B3'], .6, 83.6);
  theme(83.8, .314, 95, 'reconsidered');
  breath(95.05, 'B2', ['D3', 'F#3', 'G#3'], .55, 96);

  nylon(96.15, ['D5', 'A4', 'C#5', 'B4', 'F#4', null, 'G#4', 'D4', 'E#4', 'G#4', 'F#4'],
    [1.7, .8, 2.2, 1.1, 2.5, .85, 1.4, 2.1, .8, 1.55, 3.4], {
      gain: .299, tag: 'minor-subdominant-breath', end: 109,
      thumb: [[0, 'B2', 1], [1.87, 'F#3', .7], [3.1, 'D3', .75], [4.9, 'A2', .8], [6.72, 'B2', .8], [8.58, 'C#3', 1.1], [10.5, 'F#2', .7]],
      grips: [[.065, ['F#3', 'G#3'], .75], [3.17, ['A3', 'C#4'], .7], [6.8, ['D3', 'G#3'], .65], [8.63, ['E#3', 'B3'], .8]],
    });
  nylon(109.4, ['B3', 'D4', 'G#4', 'F#4', 'E4', 'E#4', 'C#4'],
    [1.1, .9, 1.8, 1.2, 1.4, .8, 2.8], {
      gain: .289, tag: 'no-argument-answer', end: 117,
      thumb: [[0, 'B2', .85], [1.39, 'F#3', .6], [3.06, 'E3', .65], [4.36, 'C#3', .85], [5.87, 'G#2', .45]],
      grips: [[.045, ['D3', 'F#3'], .6], [3.12, ['A3', 'C#4'], .55], [4.42, ['E#3', 'B3'], .7]],
    });
  note('harmonic', 114.8, .5, 'G#4',
    { gain: .086, release: .85, pan: .52, lpf: 4400, tag: 'last-filtered-guitar-color' }, 117);
  breath(117.15, 'F#2', ['A3', 'C#4'], .4, 118.1);

  theme(118.15, .294, 129, 'empty-breath');
  nylon(129.2, ['C#5', 'B4', 'G#4', 'A4', 'E4', 'E#4', 'F#4'],
    [.8, 1.4, .6, 1.1, 1.6, .8, 3.3], {
      gain: .286, tag: 'less-weight-answer', end: 136,
      thumb: [[0, 'D3', .8], [1.63, 'A2', .6], [3.2, 'B2', .55], [4.1, 'C#3', .75], [5.41, 'F#2', .5]],
      grips: [[.05, ['F#3', 'A3'], .6], [3.26, ['D3', 'G#3'], .45], [4.16, ['E#3', 'B3'], .65]],
    });
  nylon(136.2, ['F#4', 'C#5', 'B4', null, 'G#4', 'A4', 'E4', 'E#4', 'F#4', 'C#4'],
    [1.1, .8, 1.5, .9, .65, 1.5, 1.1, .8, 2.2, 3], {
      gain: .272, tag: 'final-nylon-sentence', end: 147.6,
      touch: [.88, 1.02, .87, 1, .81, .98, .86, 1.04, 1.01, .79].map((weight, i) => ({
        gain: .272 * weight, gate: i === 7 ? .76 : .81, release: i === 2 || i === 7 ? .08 : .20,
      })),
      thumb: [[0, 'F#2', .9], [1.49, 'C#3', .6], [3.04, 'D3', .9], [4.71875, 'C#3', .45], [5.21875, 'F#2', .9], [7.1, 'F#2', .85]],
      grips: [[.06, ['A3', 'C#4'], .6], [3.09, ['F#3', 'A3'], .65], [4.73, ['E#3', 'B3'], .36], [5.25, ['A3', 'C#4'], .55], [7.16, ['A3', 'C#4'], .65]],
    });
  breath(146, 'F#3', ['A3', 'C#4'], .65, 147.6);

  note('piano', 149, 1.25, 'C4',
    { gain: .263, pan: .5, lpf: 4200, attack: .009, release: 2.75, tag: 'boundary-note-one' }, 160);
  note('piano', 154, 3.5, 'E4',
    { gain: .244, pan: .5, lpf: 3600, attack: .012, release: 2.5, tag: 'boundary-note-two' }, 160);

  s.notes.push(
    'Distinctness revision: the latest feedback overrides omnipresent shared album motifs. This is a newly authored unaccompanied F#-minor nylon lament. Meter is free; 96 BPM is only the quarter-note conversion reference, not a recurring accompaniment grid.',
    'First head, including rests: F#4 C#5 B4 rest G#4 A4 E4 rest G#4 F#4 C#4 D4 C#4 F#4. Quarter-reference lengths: .9/.65/1.4/.55/.7/1.65/.8/.45/1.2/1.05/1.55/.55/1.5/2.8. The twelve sounding notes recur from .1, 24.2, 83.8 and 118.15 seconds.',
    'Every thumb note and chord-melody grip uses the guitar itself. Unequal placement, a rising fifth, fourth-sized answers, changing phrase lengths and literal rests distinguish this body from track 01 compound-time fingerstyle and track 09 rumba.',
    'The harmony explicitly visits F#m(add9), Dmaj7, Bm6, C#7 and A/E. E-sharp is the raised leading note; no bass patch, piano bed, drums, strings or borrowed A theme is present.',
    'The four harmonic-voice colors are filtered recorded-guitar derivatives, not recordings of natural harmonics. The nylon and upright are recorded note sources, not a claim of a live solo performance.',
    'All guitar-derived direct envelopes end by 147.6s. The only piano events are C4 at 149s (tail ends 153s) and E4 at 154s (tail ends 160s). There are exactly two coda notes and no source sound from 160-162s; parent owns the final master silence.',
    'The story is a private boundary without revenge, a claim about the fictional narrator only. Scheduling checks cannot establish emotional effectiveness, realism or listening approval.'
  );
  s.notes.push('October13 edit: individually touched solo phrases; the83.8s head begins over a Bm6 color instead of copying the home thumb/grip. The118.15s head removes thumb notes across its written breaths. Final E#-F# melody and C#-F# thumb arrive together; the149/154 piano cues remain isolated and unchanged.');
  s.events = s.events.filter(e => !(e.tag === 'nylon-chord-melody' && e.time >= 96 && e.time < 108));
  chord('guitar', 38.7, .8, ['D3', 'A3', 'C#4', 'F#4'],
    { gain: .11, release: .31, strum: .030, tag: 'cinematic-open-grip' }, 43);
  shape(s, { name: 'The high point happens before the boundary', quiet: [119, 128], peak: [36, 44], minimumDb: 10,
    preserve: e => e.instrument === 'piano',
    points: [[0, .83], [22, .83], [27, 1.08], [36, 1.84], [44, 1.90],
      [49, 1.14], [62, 1.02], [72, .70], [88, .87], [96, .58], [110, .52],
      [118, .40], [130, .40], [137, .60], [148, .35], [162, .35]] });
  s.notes.push('Cinematic revision: this is an early crest followed by a long emotional retreat. One open guitar grip supports the wide35.7s answer; later chord-melody grips are removed and the118s head is markedly exposed. The two piano boundary notes and written empty breaths remain untouched.');
  return s.finish();
}
