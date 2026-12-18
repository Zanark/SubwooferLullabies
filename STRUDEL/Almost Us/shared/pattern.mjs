import { Pattern } from '@strudel/core/pattern.mjs';
import { Hap } from '@strudel/core/hap.mjs';
import { TimeSpan } from '@strudel/core/timespan.mjs';

export function eventValue(event) {
  return {
    s: `au_${event.instrument}_${event.midi}`, gain: event.gain, pan: event.pan,
    lpf: event.lpf, attack: event.attack, decay: 0, sustain: 1, release: event.release,
    clip: 1, orbit: 1,
  };
}

export function scorePattern(score) {
  const cps = score.bpm / 240;
  const haps = score.events.map(event => {
    const span = new TimeSpan(event.time * cps, (event.time + event.duration) * cps);
    return new Hap(span, span, eventValue(event), { tags: [event.tag ?? event.instrument] });
  });
  return new Pattern(state => haps.flatMap(hap => {
    const intersection = hap.whole.intersection(state.span);
    return intersection ? [new Hap(hap.whole, intersection, hap.value, hap.context)] : [];
  }));
}
