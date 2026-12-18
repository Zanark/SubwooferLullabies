import { TIMBRES } from './score.mjs';

export function shape(score, { name, points, quiet, peak, minimumDb, mapTime = e => e.time,
  preserve = () => false }) {
  if (typeof name !== 'string' || !name || !Array.isArray(points) || points.length < 2
      || points[0][0] !== 0 || points.at(-1)[0] !== score.meta.duration
      || points.some(([time, gain], i) => !Number.isFinite(time) || !Number.isFinite(gain)
        || gain <= 0 || (i > 0 && time <= points[i - 1][0]))
      || !Number.isFinite(minimumDb) || minimumDb <= 0
      || [quiet, peak].some(window => !Array.isArray(window) || window.length !== 2
        || !window.every(Number.isFinite) || window[0] < 0 || window[1] <= window[0]
        || window[1] > score.meta.duration)) {
    throw new RangeError('Invalid cinematic dynamic plan');
  }
  const changes = score.events.map(event => {
    if (preserve(event)) return null;
    const time = mapTime(event);
    if (!Number.isFinite(time) || time < 0 || time > score.meta.duration) {
      throw new RangeError('Invalid cinematic mapped time');
    }
    let i = 1;
    while (i < points.length - 1 && time > points[i][0]) i++;
    const [start, a] = points[i - 1], [end, b] = points[i];
    const weight = a * (b / a) ** ((time - start) / (end - start));
    // Phrase weights remain intact; this is score-level dynamics, not master compression.
    return { gain: +(event.gain * weight).toFixed(8),
      lpf: +(event.lpf * Math.min(1.35, Math.max(.70, weight ** .25))).toFixed(5) };
  });
  score.events.forEach((event, i) => { if (changes[i]) Object.assign(event, changes[i]); });
  score.meta.cinematic = { name, points, quiet, peak, minimumDb,
    measurement: 'Unweighted PCM RMS in authored non-silent windows; not perceived quality or LUFS.' };
}

export function writer(score) {
  const note = (instrument, time, hold, pitch, controls = {}, end = score.meta.duration) => {
    const release = controls.release ?? TIMBRES[instrument]?.release;
    if (![time, hold, release, end].every(Number.isFinite) || time < 0 || hold <= 0
        || release < 0 || time >= end || end > score.meta.duration) {
      throw new RangeError(`${score.meta.title}: invalid ${instrument} envelope at ${time}`);
    }
    const tail = Math.min(release, (end - time) * .45);
    const duration = Math.min(hold, end - time - tail);
    if (duration < .00001) throw new RangeError(`${score.meta.title}: empty note envelope`);
    score.note(instrument, time, duration, pitch, { ...controls, release: tail });
  };
  const line = (instrument, start, pitches, lengths, options = {}, end = score.meta.duration) => {
    if (!pitches.length || pitches.length !== lengths.length
        || lengths.some(length => !Number.isFinite(length) || length <= 0)) {
      throw new RangeError(`${score.meta.title}: one positive quarter-beat length per pitch is required`);
    }
    const { gate = .82, touch, phrase = `${options.tag ?? 'line'}:${instrument}:${start.toFixed(5)}`, ...controls } = options;
    if (!Number.isFinite(gate) || gate <= 0) throw new RangeError('Invalid phrase gate');
    if (touch !== undefined) {
      if (!Array.isArray(touch) || touch.length !== pitches.length) {
        throw new RangeError('One touch object per phrase slot, including rests, is required');
      }
      for (const item of touch) {
        if (!item || typeof item !== 'object' || Array.isArray(item)
            || Object.entries(item).some(([key, value]) =>
              !['gain', 'gate', 'attack', 'release', 'pan', 'lpf'].includes(key)
              || !Number.isFinite(value) || value < 0
              || (['gate', 'lpf'].includes(key) && value === 0)
              || (key === 'pan' && value > 1))) {
          throw new RangeError('Invalid per-note touch controls');
        }
      }
    }
    let time = start;
    for (let i = 0; i < pitches.length; i++) {
      if (pitches[i] !== null && pitches[i] !== '~') {
        const { gate: noteGate = gate, ...noteControls } = touch?.[i] ?? {};
        note(instrument, time, lengths[i] * score.beat * noteGate, pitches[i],
          { ...controls, ...noteControls, phrase }, end);
      }
      time += lengths[i] * score.beat;
    }
    if (time > end + .00001) throw new RangeError(`${score.meta.title}: phrase exceeds section`);
  };
  const chord = (instrument, time, hold, pitches, options = {}, end = score.meta.duration) => {
    const { strum = .016, ...controls } = options;
    if (!Number.isFinite(strum) || strum < 0 || !pitches.length) throw new RangeError('Invalid chord');
    pitches.forEach((pitch, i) => note(instrument, time + i * strum, hold, pitch, controls, end));
  };
  return { note, line, chord };
}
