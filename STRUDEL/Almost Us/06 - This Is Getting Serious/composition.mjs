import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

export default function compose() {
  const s = new Score(tracks[5]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const subject = ['A4', null, 'D5', 'C#5', 'D5', 'F5', 'E5', null, 'C#5', 'D5', 'A4'];
  const subjectBeats = [.75, .25, .5, .5, 1, 1, 1, .5, .5, 1, 1];
  const right = { gain: .325, pan: .49, lpf: 6700, attack: .003, release: .075, gate: .61 };
  const subjectWeight = [.77, 1, 1.06, 1.01, .85, 1.08, .89, 1, .96, .92, .79];
  const harmony = {
    Dm: { root: 'D2', fifth: 'A2', octave: 'D3', upper: ['F3', 'A3', 'D4'] },
    DmC: { root: 'C3', fifth: 'A2', octave: 'C4', upper: ['F3', 'A3', 'D4'] },
    DmA: { root: 'A2', fifth: 'D3', octave: 'A3', upper: ['F3', 'A3', 'D4'] },
    Gm6: { root: 'G2', fifth: 'D3', octave: 'G3', upper: ['Bb3', 'D4', 'E4'] },
    A7: { root: 'A2', fifth: 'E3', octave: 'A3', upper: ['G3', 'C#4', 'E4'] },
    A9: { root: 'A2', fifth: 'E3', octave: 'A3', upper: ['G3', 'Bb3', 'C#4', 'E4'] },
    Bb: { root: 'Bb2', fifth: 'F3', octave: 'Bb3', upper: ['A3', 'D4', 'F4'] },
    Edim: { root: 'E2', fifth: 'Bb2', octave: 'E3', upper: ['G3', 'Bb3', 'C#4'] },
    F: { root: 'F2', fifth: 'C3', octave: 'F3', upper: ['A3', 'C4', 'E4'] },
  };
  const hook = (time, end, gain = .33, octaves = true) => {
    line('piano', time, subject, subjectBeats, { ...right, gain, tag: 'hook',
      touch: subjectWeight.map((weight, i) => ({
        gain: gain * weight, gate: i === 3 || i === 8 ? .66 : i === 4 || i === 9 ? .56 : .61,
      })) }, end);
    if (octaves) {
      [[0, 'A3'], [1, 'D4'], [3, 'F4']].forEach(([offset, pitch]) => {
        note('piano', time + offset * b, .14, pitch,
          { gain: .089, pan: .48, attack: .003, release: .075, lpf: 5800, tag: 'hook-harmony' }, end);
      });
    }
  };
  const piano = (time, pitches, beats, end, options = {}) => {
    line('piano', time, pitches, beats, { ...right, tag: 'piano-development',
      touch: beats.map((length, i) => ({ gain: (options.gain ?? right.gain)
        * (i === pitches.length - 1 ? .84 : length <= .5 ? .85 : 1) })), ...options }, end);
  };
  const bow = (instrument, time, pitches, beats, end, gain = .155) => {
    line(instrument, time, pitches, beats,
      { gain, pan: instrument === 'cello' ? .39 : .63, lpf: 3700, attack: .10,
        release: .30, gate: .65, tag: `${instrument}-answer` }, end);
  };
  const tango = (start, end, changes, style = 'subject') => {
    changes.forEach((name, bar) => {
      const at = start + bar * s.bar;
      const h = harmony[name];
      const suspended = style === 'suspended';
      const full = style === 'reprise';
      // Augmented habanera: dotted quarter, eighth, quarter, quarter (3+1+2+2 eighths).
      const offsets = suspended ? [0, 3] : [0, 1.5, 2, 3];
      const pitches = suspended ? [h.root, h.fifth] : [h.root, h.fifth, h.octave, h.fifth];
      const holds = suspended ? [1.65, .48] : [1.28, .28, .70, .64];
      offsets.forEach((offset, i) => {
        note('piano', at + offset * b, holds[i] * b, pitches[i],
          { gain: suspended ? .135 : full ? .174 : .157, pan: .47, attack: .003,
            release: .075, lpf: 4400, tag: suspended ? 'suspended-bass' : 'habanera-bass' }, end);
      });
      if (suspended) {
        if (bar % 2 === 0) chord('piano', at + .5 * b, 1.25, h.upper,
          { gain: .07, pan: .51, attack: .003, release: .28, strum: 0, tag: 'suspended-chord' }, end);
        return;
      }
      const accents = style === 'development' && bar % 2 ? [.5, 2.75] : [.75, 2.5];
      accents.forEach((offset, i) => {
        if (start === 140 && bar === 11 && i === 0) return;
        chord('piano', at + offset * b, i ? .12 : .17, h.upper,
          { gain: full ? .087 : .075, pan: .52, attack: .003, release: .075, strum: .002,
            lpf: 6100, tag: 'clipped-tango-chord' }, end);
      });
      if (full || bar % 4 === 0) note('piano', at, .24, h.octave,
        { gain: .079, pan: .47, attack: .003, release: .075, lpf: 5100, tag: 'bass-octave-accent' }, end);
    });
  };

  s.scene(0, 16, 'Subject / a thought with an edge',
    'A clipped piano theme leaves deliberate rests around C-sharp. The lower hand states a dotted habanera; short cello and string replies close the sentence.');
  s.scene(16, 40, 'Conversation / possible futures',
    'Dm, Gm6, Bbmaj7 and A7-flat-nine support short hypothetical questions, with bowed answers only between the piano statements.');
  s.scene(40, 64, 'Development / moving the accent',
    'Offbeat piano chords shift against the unchanged habanera; the right hand develops a new upper contour and touches E diminished.');
  s.scene(64, 88, 'Subject / saying it plainly',
    'The compact theme returns with selected octave accents. Cello and strings answer separately rather than making a constant pad.');
  s.scene(88, 112, 'Suspended middle / leave it unanswered',
    'The habanera breaks into two isolated bass placements. Longer piano suspensions and small bowed replies soften the question without becoming a waltz.');
  s.scene(112, 140, 'Reprise / facing the question',
    'The dotted bass returns; D minor, Gm6 and A7-flat-nine sharpen the subject while new piano continuations keep the passage moving.');
  s.scene(140, 164, 'Decision / still only a possibility',
    'A restrained stronger piano reprise opens toward Bb, contracts through E diminished and resolves C-sharp to D.');
  s.scene(164, 180, 'Coda / no promise invented',
    'One final subject, a low cello reply and spaced piano chords settle on D minor. The narrator can ask about a future without declaring one agreed.');

  tango(0, 16, ['Dm', 'A9', 'Gm6', 'A7', 'Dm', 'Bb', 'Edim', 'A9']);
  hook(.05, 16);
  piano(4.5, ['Bb4', 'A4', null, 'G4', 'E4', 'F4', 'A4'],
    [.5, .5, .5, 1, .5, 1, 2], 16);
  hook(8.05, 16, .325);
  bow('cello', 12.3, ['F3', 'E3', 'C#3', 'D3'], [1.5, .5, 1, 2], 16);
  bow('strings', 15, ['A3', 'Bb3'], [.5, 1], 16, .12);

  tango(16, 40, ['Bb', 'Gm6', 'Dm', 'A9', 'DmC', 'Gm6', 'Edim', 'A9', 'Dm', 'Bb', 'Gm6', 'A7']);
  piano(16.15, ['Bb4', 'A4', 'G4', 'E4', 'F4', 'A4'], [.5, .5, 1, 1, .5, 2.5], 40);
  hook(20.05, 40);
  bow('cello', 24.3, ['A3', 'G3', 'E3', 'F3'], [1, 1, 1, 2], 40);
  piano(26.8, ['E5', null, 'G5', 'F5', 'E5', 'C#5', 'D5'],
    [1, .5, .5, 1, 1, 1, 3], 40, { gain: .315 });
  hook(32.05, 40, .335);
  bow('cello', 36.1, ['D3', 'F3', 'G3', 'E3', 'C#3'], [2, 1.5, 1, 1, 1.5], 40);

  tango(40, 64, ['Dm', 'F', 'Gm6', 'Edim', 'A9', 'DmA', 'Bb', 'Gm6', 'Edim', 'A7', 'Dm', 'A9'], 'development');
  piano(40.375, ['D5', 'F5', 'G5', 'E5', 'C#5', 'D5', 'Bb4', 'A4'],
    [.5, .5, 1.5, .5, 1, .5, 1, 2.5], 64, { gain: .335 });
  bow('cello', 45, ['E3', 'G3', 'Bb3', 'A3'], [1, 1, 1, 2], 64);
  bow('strings', 48, ['C#4', 'D4'], [1, 2], 64, .14);
  piano(49.5, ['A4', 'C#5', null, 'E5', 'G5', 'F5', 'E5', 'D5', 'C#5'],
    [1, .5, .5, 1.5, .5, 2, 1, 2, 3], 64, { gain: .32 });
  hook(56.05, 64, .335);
  piano(60.6, ['E5', 'F5', 'C#5', 'A4'], [1, .5, .5, 3], 64);

  tango(64, 88, ['Dm', 'A9', 'Bb', 'Gm6', 'Dm', 'A7', 'Gm6', 'Edim', 'DmA', 'A9', 'Bb', 'A7'], 'reprise');
  hook(64.05, 88, .34);
  bow('strings', 68.4, ['D4', 'F4', 'E4'], [2, 1, 2], 88, .145);
  hook(72.05, 88, .33);
  bow('cello', 76.3, ['Bb3', 'A3', 'G3', 'E3'], [1, 1, 1, 2], 88, .16);
  hook(80.05, 88, .34);
  bow('cello', 84.3, ['F3', 'G3', 'E3', 'C#3'], [1, 1, 1, 2], 88);

  tango(88, 112, ['Dm', 'DmC', 'Bb', 'Gm6', 'DmA', 'A7', 'Bb', 'Gm6', 'Edim', 'A7', 'A9', 'A7'], 'suspended');
  piano(88, ['D5', 'A4', 'Bb4', 'G4', 'E4'], [2, 2, 1, 1, 2], 112,
    { gain: .29, release: .20, gate: .64 });
  bow('cello', 92.2, ['D3', 'F3', 'E3'], [2, 2, 2], 112, .145);
  piano(96.05, ['C#5', null, 'D5', null], [1, 3, 1, 3], 112,
    { tag: 'suspended-subject-fragment', release: .12,
      touch: [{ gain: .28, gate: .63 }, {}, { gain: .22, gate: .55 }, {}] });
  bow('strings', 100.2, ['Bb3', 'A3', 'G3'], [2, 1.5, 2.5], 112, .13);
  piano(104.25, ['F5', 'E5', 'C#5', 'E5', null, 'D5'], [2, 1, 2, 2, 2, 3], 112,
    { gain: .295, release: .18, gate: .65 });
  bow('cello', 110.2, ['E3', 'C#3'], [1.5, 1.5], 112, .145);

  tango(112, 140, ['Dm', 'A9', 'Gm6', 'A7', 'Bb', 'Gm6', 'Edim', 'A9',
    'Dm', 'A7', 'Bb', 'Gm6', 'Edim', 'A9'], 'reprise');
  hook(112.05, 140, .34);
  bow('cello', 116.3, ['D3', 'F3', 'A3', 'G3'], [1.5, .5, 1, 2], 140, .165);
  piano(120.2, ['Bb4', 'D5', 'F5', null, 'E5', 'C#5', 'D5', 'A4'],
    [1, .5, 1.5, .5, .5, 1, 2, 2], 140, { gain: .335 });
  hook(128.05, 140, .34);
  bow('strings', 132.25, ['F4', 'E4', 'D4', 'C#4'], [1.5, .5, 1, 2], 140, .15);
  piano(136.25, ['G5', 'F5', 'E5', 'C#5', 'D5'], [1, .5, .5, 1, 3], 140);

  tango(140, 164, ['Dm', 'A9', 'Bb', 'Gm6', 'Edim', 'A7', 'Dm', 'DmC', 'Bb', 'Gm6', 'A7', 'Dm'], 'reprise');
  hook(140.05, 164, .34);
  piano(144.2, ['F5', 'A5', 'G5', 'F5', 'E5', 'C#5', 'D5'],
    [.5, 1.5, .5, .5, 1, 1, 3], 164, { gain: .335 });
  bow('strings', 148.5, ['Bb4', 'A4', 'G4'], [1, 1, 1], 164, .135);
  hook(152.05, 164, .34);
  bow('cello', 156.4, ['Bb3', 'A3', 'F3', 'E3'], [1, 1, 1, 2], 164, .16);
  piano(160.1, ['G5', 'E5', 'C#5', 'D5', 'A4'], [1, .5, 2.5, 1, 1], 164,
    { touch: [{ gain: .29 }, { gain: .27 }, { gain: .32 }, { gain: .30 }, { gain: .25 }] });

  tango(164, 172, ['Dm', 'A9', 'Gm6', 'A7']);
  hook(164.05, 172, .315, false);
  bow('cello', 168.3, ['F3', 'E3', 'C#3', 'D3'], [1.5, 1.5, 1, 2], 172, .15);
  piano(172.15, ['Bb4', 'A4', 'G4', 'C#5', 'D5'], [1, .5, .5, 2, 2], 180,
    { gain: .30, release: .10, gate: .57 });
  [[172, 'Gm6'], [174, 'A9'], [176, 'DmA']].forEach(([time, name]) => {
    const h = harmony[name];
    note('piano', time, .7, h.root,
      { gain: .145, pan: .48, attack: .003, release: .20, tag: 'cadence-bass' }, 180);
    chord('piano', time + .375, .23, h.upper,
      { gain: .073, pan: .52, attack: .003, release: .18, strum: 0, tag: 'cadence-chord' }, 180);
  });
  chord('piano', 178.1, .65, ['D3', 'F3', 'A3', 'D4'],
    { gain: .087, pan: .49, attack: .003, release: .75, strum: .003, tag: 'final-D-minor' }, 180);
  note('piano', 178.1, .7, 'D5',
    { gain: .275, pan: .49, attack: .003, release: .8, tag: 'final-tonic' }, 180);

  s.notes.push(
    'Fully rebuilt as a restrained D-minor chamber tango: 4/4, 120 quarter-note BPM, 180 seconds, eight contiguous scenes. Piano is foreground; there is no guitar, drum kit or separate bass instrument.',
    'Hook slots: A4,rest,D5,C#5,D5,F5,E5,rest,C#5,D5,A4; quarter-beat lengths .75,.25,.5,.5,1,1,1,.5,.5,1,1. Clipped lower-octave accents are tagged hook-harmony, never hook.',
    'Habanera bass onsets within each bar are 0,1.5,2,3 quarter beats: the dotted-quarter/eighth/quarter/quarter pattern, not four even walking notes. The suspended 88-112s middle intentionally fragments it.',
    'Harmonic-minor C# resolves into D; Dm, Gm6, A7(b9), Bbmaj7 and E diminished carry the development. The exposed middle, displaced accents and short bowed answers are distinct from the surrounding songs.',
    'Cello and strings use recorded section sources as intermittent replies, not a live-chamber claim or constant wash. All hooks have a single piano melody phrase; no inherited album themes are imported.',
    'Marriage, family and a shared future remain narrator questions. Scheduling validation does not establish listening approval or subjective tango feel; the parent still needs to inspect the recorded balance.'
  );
  s.notes.push('October13 edit: individual clipped subject stress, a C# / rest / D fragment instead of the96.05 full theme, and an exposed A7-to-Dm cadence at162 with the right-hand D at162.1. The112.05 full return remains intact; no blanket legato.');
  s.events = s.events.filter(e => !(e.time >= 92 && e.time < 104 && e.tag === 'suspended-chord'));
  line('cello', 140, ['D3', 'A3', 'Bb3', 'G3', 'E3', 'A3', 'D3', 'C3'],
    [4, 4, 4, 4, 4, 4, 4, 4],
    { gain: .19, gate: .82, attack: .10, release: .22, tag: 'cinematic-tango-counterline' }, 156);
  line('strings', 152, ['F4', 'E4', 'D4', 'C#4', 'D4'], [3, 1, 3, 1, 4],
    { gain: .16, gate: .83, attack: .085, release: .16, tag: 'cinematic-suspension-answer' }, 160);
  shape(s, { name: 'Two confrontations separated by doubt', quiet: [93, 103], peak: [144, 156], minimumDb: 9,
    points: [[0, .84], [22, .84], [40, 1.03], [63, 1.30], [80, 1.50], [87, .75],
      [92, .42], [105, .42], [112, .88], [133, 1.30], [144, 1.80], [157, 1.85],
      [164, .85], [174, .66], [180, .53]] });
  s.notes.push('Cinematic revision: the first confrontation is interrupted by a near-bare suspended middle. A newly continuous cello counterline and delayed upper suspension make the second confrontation broader, before a dry, smaller D-minor decision.');
  return s.finish();
}
