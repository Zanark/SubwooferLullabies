import { Score } from '../shared/score.mjs';
import { tracks } from '../shared/catalog.mjs';
import { writer, shape } from '../shared/phrasing.mjs';

const THEME = ['D5', 'Eb5', 'D5', 'Bb4', 'A4', 'G4', 'Bb4', 'C5', 'F#4', 'G4', 'A4', 'G4'];
const THEME_BEATS = [2.5, .5, 3, 1.5, .5, 4, 2, 1, 1, 2, 1.5, 4.5];
const REPLY = ['D4', 'Eb4', 'D4', 'Bb3', 'A3', 'C4', 'Bb3', 'G3'];
const REPLY_BEATS = [2, 1, 3, 1.5, .5, 3, 3, 4];
const HARMONY = {
  gm: { root: 'G2', shell: ['Bb3', 'D4'], inner: ['A3', 'Bb3'] },
  eb: { root: 'Eb3', shell: ['G3', 'D4'], inner: ['F3', 'G3'] },
  cm: { root: 'C3', shell: ['Eb3', 'A3'], inner: ['D4', 'Eb4'] },
  d7: { root: 'D3', shell: ['C4', 'F#4'], inner: ['G3', 'F#3'] },
  bb: { root: 'D3', shell: ['Bb3', 'F4'], inner: ['C4', 'D4'] },
  fs: { root: 'F#3', shell: ['C4', 'D4'], inner: ['G3', 'F#3'] },
  gf: { root: 'F3', shell: ['G3', 'Bb3'], inner: ['A3', 'Bb3'] },
  ebB: { root: 'Bb2', shell: ['G3', 'D4'], inner: ['F3', 'Eb3'] },
};
const HOME = ['gm', 'gm', 'eb', 'eb', 'cm', 'd7', 'gm', 'bb'];

export default function compose() {
  const s = new Score(tracks[10]);
  const { note, line, chord } = writer(s);
  const b = s.beat;
  const bar = s.bar;
  const clockHarmony = new Map();
  const themeWeight = [.92, 1.02, .87, .85, .77, .98, .89, .95, 1.04, .86, .91, .80];

  function bowed(start, pitches, beats, options = {}, end = 204) {
    const { instrument = 'strings', gain = .278, ...controls } = options;
    line(instrument, start, pitches, beats, {
      gain, gate: .83, attack: .12, release: .48,
      pan: instrument === 'cello' ? .43 : .56,
      lpf: instrument === 'cello' ? 3500 : 5900,
      touch: beats.map((length, i) => ({
        gain: gain * (controls.tag === 'hook' ? themeWeight[i]
          : controls.tag === 'years-at-once' ? [.86, .93, 1.10, .96, .83, 1.00, .91, .97, .87, .82, .78][i]
            : i === pitches.length - 1 ? .84 : length <= 1 ? .87 : 1),
        gate: length <= 1 ? .78 : .90,
        attack: Math.min(controls.attack ?? .12, length * b * .18),
        release: length <= 1 ? Math.min(.055, length * b * .18) : .18,
      })), ...controls,
    }, end);
  }
  function theme(start, gain = .278, end = 204, pan = .56) {
    bowed(start, THEME, THEME_BEATS, { gain, pan, tag: 'hook' }, end);
  }
  function reply(start, end, gain = .258) {
    bowed(start, REPLY, REPLY_BEATS,
      { instrument: 'cello', gain, attack: .10, release: .42, tag: 'cello-answer' }, end);
  }

  // Three separate quarter-note functions: ground, suspended middle voice, resolution.
  // This is bowed song accompaniment, not the walking bass/piano head of track 03.
  function movement(start, end, route, options = {}) {
    const { piano = .075, ground = .14, low = 'cello', peak = false, sparse = false } = options;
    const origin = start >= 52 ? 52 : 0;
    const emitNote = (instrument, time, hold, pitch, controls) => {
      if (time >= start - .00001 && time < end - .04) note(instrument, time, hold, pitch, controls, end);
    };
    const emitChord = (time, hold, pitches, controls) => {
      if (time >= start - .00001 && time < end - .04) chord('piano', time, hold, pitches, controls, end);
    };
    let change = 0;
    for (let measure = Math.floor((start - origin) / bar + .000001);
      origin + measure * bar < end - .04; measure++) {
      const t = origin + measure * bar;
      const key = `${origin}:${measure}`;
      if (!clockHarmony.has(key)) clockHarmony.set(key, HARMONY[route[change++ % route.length]]);
      const h = clockHarmony.get(key);
      emitNote(low, t, b * (sparse ? 2.2 : 1.85), h.root, {
        gain: low === 'piano' ? piano * 1.25 : ground,
        attack: low === 'cello' ? .16 : .006,
        release: low === 'cello' ? .48 : .36, pan: peak ? .31 : .45,
        lpf: low === 'cello' ? 3000 : 5200, tag: 'three-beat-ground',
      });
      emitChord(t + b, b * 1.35, h.shell, {
        gain: piano, strum: .009, release: .32, pan: peak ? .38 : .48,
        lpf: 5600, tag: 'held-middle-voice',
      });
      if (!sparse || measure % 2 === 0) {
        emitNote('piano', t + 2 * b, b * .78, h.inner[measure % 2], {
          gain: piano * .88, release: .28, pan: .49, lpf: 5400, tag: 'third-beat-resolution',
        });
      }
      if (peak && measure % 2 === 0) {
        emitNote('strings', t + .06, 4.6 * b, h.shell[0], {
          gain: .108, attack: .20, release: .66, pan: .23,
          lpf: 4300, tag: 'chamber-inner-sustain',
        });
        emitNote('piano', t + .018, 2.2 * b, h.shell[1], {
          gain: piano * .82, release: .44, pan: .64, tag: 'expanded-piano-resonance',
        });
      }
    }
  }

  [
    [0, 24, 'The future has a shape', 'A bowed D-Eb-D upper neighbor opens an eight-bar G-minor melody, with separate short-ornament articulation. Cello answers in its own register.'],
    [24, 52, 'Rooms that were never built', 'The complete string theme returns, then a different longer sentence leans through Cm6 and D7. No guitar, drum kit or inherited album counter is present.'],
    [52, 80, 'A descending foundation', 'G, F-sharp, F and E-flat move below a newly rising bowed line. Cello takes a low answer while piano replaces its grounding role.'],
    [80, 108, 'The imagined ordinary life', 'The original head returns before a quieter cello response and a short string question. This remains grief for an imagined future, not an accusation.'],
    [108, 132, 'A door held open', 'Longer suspensions and the dominant interrupt the home route. Piano and cello keep the three-beat motion small while the upper voice searches.'],
    [132, 172, 'All the years at once', 'Foreground strings become stronger and reach G5; cello answers at foreground level. Extra low bowed sustains and piano resonance make this fuller than the opening, without percussion.'],
    [172, 190, 'The rooms become a room', 'The additional bowed voice disappears. A smaller string sentence and exposed cello answer restore the scale of one imagined room.'],
    [190, 204, 'Leaving the light low', 'Brief bowed phrases rest between low piano dyads. The last G-minor/add-nine resonance is intimate rather than a final ensemble swell.'],
  ].forEach(scene => s.scene(...scene));

  movement(0, 11.8, HOME);
  movement(11.8, 24, ['eb', 'cm', 'd7', 'bb', 'gm', 'eb', 'cm', 'd7'], { low: 'piano', piano: .069 });
  movement(24, 36, HOME, { piano: .079 });
  movement(36, 52, ['cm', 'cm', 'eb', 'bb', 'd7', 'd7', 'gm', 'bb'], { piano: .079 });
  movement(52, 64, ['gm', 'fs', 'gf', 'eb', 'cm', 'ebB', 'd7', 'd7'], { piano: .079 });
  movement(64, 73.5, ['eb', 'cm', 'bb', 'd7', 'gm', 'gm'], { low: 'piano', piano: .071 });
  movement(73.5, 80, ['cm', 'eb', 'd7', 'd7'], { piano: .071 });
  movement(80, 92, HOME, { piano: .075 });
  movement(92, 102, ['eb', 'cm', 'bb', 'd7', 'gm', 'eb'], { low: 'piano', piano: .069 });
  movement(102, 108, ['cm', 'cm', 'd7', 'd7'], { piano: .071 });
  movement(108, 117.4, ['cm', 'cm', 'ebB', 'ebB', 'd7', 'd7'], { piano: .067, ground: .12, sparse: true });
  movement(117.4, 127, ['bb', 'eb', 'cm', 'd7', 'd7', 'gm'], { low: 'piano', piano: .067 });
  movement(127, 132, ['cm', 'd7', 'd7'], { piano: .077 });
  movement(132, 155.6, [...HOME, 'eb', 'eb', 'cm', 'bb', 'cm', 'd7', 'gm', 'gm'],
    { piano: .106, ground: .18, peak: true });
  movement(155.6, 164.4, ['eb', 'cm', 'bb', 'd7', 'gm', 'gm'],
    { piano: .10, low: 'piano', peak: true });
  movement(164.4, 172, ['cm', 'eb', 'd7', 'd7', 'gm'], { piano: .10, ground: .175, peak: true });
  movement(172, 183.8, ['gm', 'bb', 'eb', 'eb', 'cm', 'd7', 'gm', 'gm'],
    { piano: .061, ground: .112, sparse: true });
  movement(183.8, 190, ['eb', 'cm', 'd7', 'gm'], { piano: .059, low: 'piano', sparse: true });

  theme(.18, .278, 12);
  reply(12.15, 23.5);
  theme(24.18, .285, 36);
  bowed(37.1, ['Eb5', 'D5', 'C5', 'Bb4', 'A4', 'Bb4', 'D5', 'C5', 'A4', 'F#4', 'G4'],
    [3, 1, 2, 2.5, .5, 3, 3, 2, 1, 1, 5], { tag: 'unbuilt-rooms' }, 51);
  bowed(52, ['G4', 'D5', 'Eb5', 'F5', 'Eb5', 'D5', 'C5', 'Bb4', 'A4', 'F#4', 'G4'],
    [1.5, 1.5, 3, 3, 1, 2, 2, 1, 3, 1, 5], { gain: .286, tag: 'descending-foundation' }, 64);
  reply(64.3, 73.5, .269);
  bowed(74, ['A4', 'Bb4', 'D5', 'C5', 'A4', 'F#4'], [1, 1, 2, 1, 1, 3],
    { gain: .266, tag: 'unfinished-question' }, 79.5);
  theme(80.18, .284, 92);
  reply(92.2, 102);
  bowed(102.1, ['C5', 'Bb4', 'A4', 'F#4', 'G4'], [3, 1, 2, 1, 4],
    { gain: .268, tag: 'ordinary-life-question' }, 108);
  bowed(108.1, ['A4', 'G4', 'Eb4', 'D4', 'F#4', 'A4'], [4, 2, 3, 2, 3, 4],
    { gain: .261, attack: .17, release: .56, tag: 'door-suspensions' }, 117.4);
  bowed(117.55, ['F4', 'Eb4', 'D4', 'C4', 'Bb3', 'A3', 'F#3', 'D3'],
    [2, 1, 3, 1.5, .5, 3, 3, 4],
    { instrument: 'cello', gain: .263, tag: 'door-lower-answer' }, 127);
  bowed(127.1, ['Eb5', 'D5', 'C5', 'A4', 'F#4'], [2, 1, 2, 1, 3],
    { gain: .283, tag: 'dominant-before-expansion' }, 132);

  theme(132.15, .332, 144, .67);
  bowed(144.2, ['D5', 'Eb5', 'G5', 'F5', 'Eb5', 'D5', 'C5', 'Eb5', 'D5', 'C5', 'Bb4'],
    [2, 1, 3, 1.5, .5, 4, 2, 1, 1, 2, 6],
    { gain: .335, pan: .68, attack: .10, release: .62, tag: 'years-at-once' }, 155.7);
  reply(155.75, 164.4, .302);
  bowed(164.5, ['C5', 'Eb5', 'D5', 'A4', 'Bb4', 'F#4', 'G4'], [2, 1, 3, 1, 2, 1, 5],
    { gain: .321, pan: .64, attack: .10, release: .64, tag: 'unwritten-years-cadence' }, 172);

  bowed(172.2, ['D5', 'Eb5', 'D5', 'Bb4', 'G4', 'A4', 'F#4', 'G4'], [3, 1, 3, 3, 2, 2, 1, 6],
    { gain: .254, pan: .54, attack: .16, release: .51, tag: 'small-room-restatement' }, 183);
  bowed(184, ['D4', 'C4', 'Bb3', 'A3', 'G3'], [2, 1, 2, 1, 4],
    { instrument: 'cello', gain: .247, attack: .15, tag: 'last-cello-answer' }, 189.5);
  bowed(190.15, ['Bb4', 'A4', 'G4', 'D4', 'Eb4', 'D4', 'G4', 'G4'],
    [2, 1, 2, 1, 1, 1, 2, 3],
    { gain: .244, attack: .18, release: .62, tag: 'intimate-bowed-cadence' }, 197);
  [
    [190, ['G2', 'D3'], 1.6], [192.5, ['Eb3', 'Bb3'], 1.3],
    [195, ['C3', 'A3'], 1.1], [197.3, ['D3', 'F#3'], 1],
    [200, ['G2', 'D3'], 1.6], [201.45, ['Bb3', 'A4'], .8],
  ].forEach(([time, pitches, hold]) => chord('piano', time, hold, pitches,
    { gain: .072, strum: .017, release: .78, lpf: 4700, tag: 'last-piano-breath' }, 204));
  note('cello', 197.75, 1.1, 'D3',
    { gain: .24, attack: .18, release: .64, pan: .44, tag: 'last-dominant' }, 200);
  note('strings', 200.4, 1.7, 'G4',
    { gain: .243, attack: .20, release: .84, pan: .53, lpf: 4400, tag: 'last-bowed-tonic' }, 204);

  s.notes.push(
    'Distinctness revision: the latest rejection of near-identical song bodies overrides the old requirement to lower track 07 or repeat an album A theme. This is a new G-minor bowed chamber song in actual 3/4 at 126 quarter notes per minute, not a transposition of either track 07 or the F-major piano waltz.',
    'The twelve-note head is D5 Eb5 D5 Bb4 A4 G4 Bb4 C5 F#4 G4 A4 G4; quarter-beat lengths are 2.5/.5/3/1.5/.5/4/2/1/1/2/1.5/4.5. Its complete statements begin at .18, 24.18, 80.18 and 132.15 seconds; cello has a separate eight-note answer.',
    'Gm(add9), Ebmaj7, Cm6, D7 and Bb/D are voiced through sustained shells, three-beat middle-voice motion and a G-F#-F-Eb bass detour. Piano does not carry the foreground melody; no guitar, bass patch or drum kit is used.',
    'Strings and cello are recorded quiet ensemble/section sources, not live solo performances. Short ornaments have bounded fast attacks and short releases; longer moving notes retain small overlaps rather than stacking0.48s tails. Isolated final notes retain wider releases.',
    'The 132-172s climax adds independent low bowed sustains, louder foreground writing, more piano resonance and wider source placement. The parent owns final stereo-width automation and audio verification; source density is not an aesthetic verdict.',
    'The fiction mourns an imagined shared future without making claims about the user or another real person. The ending contracts to piano and brief bowed breaths.'
  );
  s.notes.push('October13 edit: explicit neighbor/arrival touch and length-aware bow articulation; continuous accompaniment clocks0-52 and52-190, with the52-second counter-motion deliberately establishing the latter. Eb/F rises align with F#/F bass descent; the final dominant prepares132 and G5 is the shaped apex.172 remains the contraction, not another swell.');
  s.events = s.events.filter(e => !(e.time >= 108 && e.time < 117.4 && e.tag === 'held-middle-voice'));
  line('cello', 144.2, ['Eb3', 'D3', 'C3', 'Bb2', 'A2', 'D3', 'G2'],
    [3, 3, 3, 3, 3, 3, 6],
    { gain: .205, gate: .86, attack: .14, release: .22, pan: .38,
      tag: 'cinematic-descending-years' }, 155.7);
  chord('piano', 148.48571, 1.3, ['Eb3', 'Bb3', 'D4', 'G4'],
    { gain: .145, release: .46, strum: .018, tag: 'cinematic-elegy-resonance' }, 155.7);
  shape(s, { name: 'Suspended grief, a chamber crest, a single room', quiet: [109, 116], peak: [145, 155], minimumDb: 11,
    points: [[0, .65], [24, .73], [46, .92], [59, 1.18], [76, .72], [92, .78],
      [103, .58], [109, .38], [117, .40], [126, .80], [132, 1.16],
      [145, 1.92], [155, 2], [165, 1.60], [172, .73], [188, .48], [204, .35]] });
  s.notes.push('Cinematic revision: piano falls away under the door suspension. The132s reprise climbs toward144-155 rather than starting at maximum; a new descending cello line opposes the soaring strings. The last thirty-two seconds are a genuine aftermath, not another full-weight restatement.');
  return s.finish();
}
