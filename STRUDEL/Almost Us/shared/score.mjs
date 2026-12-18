export const A = ['A4', 'C5', 'D5', 'E5'];
export const A2 = [...A, 'G5'];
export const A3 = [...A, 'A5'];
export const B_CALL = ['C4', 'E4', 'G4'];
export const B_RESPONSE = ['B3', 'D4', 'G4'];
export const COUNTER = ['E5', 'G5', 'A5', 'G5', 'E5', 'D5', 'C5', 'D5'];
export const COUNTER_LOWER = ['D5', 'F5', 'G5', 'F5', 'D5', 'C5', 'Bb4', 'C5'];
export const COUNTER_BEATS = [1.5, .5, 2, 1, 1, 1, 1, 4];
export const OPENING = [
  ['A3', 'C4', 'E4', 'B4'],
  ['F3', 'A3', 'C4', 'E4'],
  ['G3', 'C4', 'E4', 'B4'],
  ['D3', 'F3', 'A3', 'E4'],
];

export const TIMBRES = {
  piano: { gain: 0.31, pan: 0.48, lpf: 8000, attack: 0.003, release: 0.65 },
  rhodes: { gain: 0.24, pan: 0.43, lpf: 5200, attack: 0.006, release: 0.8 },
  guitar: { gain: 0.34, pan: 0.57, lpf: 8000, attack: 0.003, release: 0.52 },
  harmonic: { gain: 0.23, pan: 0.60, lpf: 8600, attack: 0.003, release: 2.8 },
  reverse: { gain: 0.14, pan: 0.38, lpf: 3900, attack: 0.25, release: 0.9 },
  bass: { gain: 0.30, pan: 0.5, lpf: 1400, attack: 0.015, release: 0.35 },
  sub: { gain: 0.16, pan: 0.5, lpf: 280, attack: 0.4, release: 2.5 },
  pad: { gain: 0.13, pan: 0.5, lpf: 2800, attack: 1.5, release: 3.4 },
  strings: { gain: 0.14, pan: 0.35, lpf: 3900, attack: 0.9, release: 2.6 },
  cello: { gain: 0.22, pan: 0.4, lpf: 2400, attack: 0.3, release: 1.3 },
  bell: { gain: 0.14, pan: 0.66, lpf: 9000, attack: 0.003, release: 1.8 },
  kick: { gain: 0.23, pan: 0.5, lpf: 2200, attack: 0.001, release: 0.06 },
  snare: { gain: 0.10, pan: 0.47, lpf: 4300, attack: 0.001, release: 0.08 },
  hat: { gain: 0.07, pan: 0.63, lpf: 6900, attack: 0.001, release: 0.03 },
  brush: { gain: 0.085, pan: 0.40, lpf: 5100, attack: 0.01, release: 0.10 },
  room: { gain: 0.022, pan: 0.5, lpf: 2900, attack: 1.8, release: 2.5 },
  noise: { gain: 0.018, pan: 0.5, lpf: 2100, attack: 0.8, release: 1.5 },
};
export const UNPITCHED = new Set(['kick', 'snare', 'hat', 'brush', 'room', 'noise']);
export function midi(note) {
  if (typeof note === 'number' && Number.isInteger(note)) return note;
  const match = /^([A-Ga-g])([#b]?)(-?\d)$/.exec(note);
  if (!match) throw new Error(`Invalid note: ${note}`);
  return 12 * (Number(match[3]) + 1) + { C: 0, D: 2, E: 4, F: 5, G: 7, A: 9, B: 11 }[match[1].toUpperCase()]
    + (match[2] === '#' ? 1 : match[2] === 'b' ? -1 : 0);
}
export const transpose = (notes, semitones) => notes.map(note => midi(note) + semitones);

export class Score {
  constructor(meta) {
    this.meta = { ...meta };
    this.events = [];
    this.scenes = [];
    this.notes = [];
    this.beat = 60 / meta.bpm;
    const meter = meta.meter ?? '4/4';
    const match = /^([1-9]\d*)\/(2|4|8|16)$/.exec(meter);
    if (meter !== 'free' && !match) throw new Error(`Invalid meter ${meter}`);
    this.barBeats = meter === 'free' ? 4 : Number(match[1]) * 4 / Number(match[2]);
    this.bar = this.beat * this.barBeats;
    if (!Number.isFinite(meta.duration) || meta.duration <= 0 || !Number.isFinite(meta.bpm) || meta.bpm <= 0) {
      throw new Error('Score requires positive duration and BPM');
    }
  }
  scene(start, end, name, detail) {
    if (!(start >= 0 && end > start && end <= this.meta.duration)) throw new Error(`Invalid scene ${name}`);
    this.scenes.push({ start, end, name, detail });
    return this;
  }
  note(instrument, time, duration, pitch = 'C4', options = {}) {
    if (!TIMBRES[instrument]) throw new Error(`Unknown instrument ${instrument}`);
    if (![time, duration].every(Number.isFinite) || time < 0 || time >= this.meta.duration || duration <= 0) {
      throw new Error(`Invalid event ${instrument} at ${time} for ${duration}`);
    }
    const merged = { ...TIMBRES[instrument], ...options };
    const value = UNPITCHED.has(instrument) ? 60 : midi(pitch);
    if (value < 24 || value > 96) throw new Error(`Note outside supported range ${value}`);
    for (const name of ['gain', 'pan', 'lpf', 'attack', 'release']) {
      if (!Number.isFinite(merged[name])) throw new Error(`Invalid ${name}`);
    }
    if (merged.pan < 0 || merged.pan > 1 || merged.gain < 0 || merged.release < 0) throw new Error('Invalid control range');
    this.events.push({ time: +time.toFixed(5), duration: +Math.min(duration, this.meta.duration - time).toFixed(5),
      instrument, midi: value, ...merged });
    return this;
  }
  chord(instrument, time, duration, notes, options = {}) {
    const { strum = 0.018, ...controls } = options;
    notes.forEach((pitch, i) => this.note(instrument, time + i * strum, duration, pitch, controls));
    return this;
  }
  phrase(instrument, time, notes, step = this.beat, options = {}) {
    const { gate = 0.8, durations, ...controls } = options;
    let offset = 0;
    notes.forEach((pitch, i) => {
      const length = durations?.[i] ?? step;
      if (pitch !== null && pitch !== '~') this.note(instrument, time + offset, length * gate, pitch, controls);
      offset += length;
    });
    return this;
  }
  every(start, end, step, callback) {
    if (!(step > 0 && end <= this.meta.duration && start >= 0)) throw new Error('Invalid repetition');
    let index = 0;
    for (let time = start; time < end - 1e-6; time = start + ++index * step) callback(time, index, this);
    return this;
  }
  room(start, end, gain = 0.022) {
    this.every(start, end, 8, time => this.note('room', time, Math.min(8.2, end - time), 'C4',
      { gain, release: Math.min(1, this.meta.duration - end), tag: 'room-tone' }));
    return this;
  }
  finish() {
    this.events.sort((a, b) => a.time - b.time || a.midi - b.midi);
    return { ...this.meta, beat: this.beat, barBeats: this.barBeats,
      events: this.events, scenes: this.scenes, notes: this.notes };
  }
}
