import { landmarks } from './catalog.mjs';

export const mixSettings = {
  0: { width: .75, short: .085, long: .018 },
  1: { width: .70, short: .055, long: .012 },
  2: { width: .82, short: .055, long: .008 },
  3: { width: .90, short: .10, long: .02 },
  4: { width: .78, short: .075, long: .032, changes: [[96, .64, .05, .014], [108, .86, .075, .035], [176, .72, .06, .02]] },
  5: { width: .86, short: .08, long: .04 },
  6: { width: .65, short: .065, long: .018 },
  7: { width: 1.03, short: .06, long: .02, changes: [[112, .73, .04, .008], [136, 1.12, .075, .025]],
    dry: [landmarks[7].breakdownStart, landmarks[7].soloEnd] },
  8: { width: .30, short: .03, long: .004 },
  9: { width: .63, short: .045, long: .012, changes: [[64, .73, .05, .018], [128, .61, .04, .012], [160, .40, .03, .006]] },
  10: { width: .60, short: .09, long: .032, silence: landmarks[10].silence },
  11: { width: .58, short: .08, long: .045, changes: [[48, .76, .08, .055], [96, .68, .075, .045],
    [132, 1.25, .10, .075], [172, .67, .07, .032], [188, .48, .06, .02]] },
  12: { width: .48, short: .035, long: .007, changes: [[96, .44, .03, .006], [128, .38, .025, .004], [148, .40, .055, .012]],
    silence: landmarks[12].silence },
  13: { width: .85, short: .075, long: .022, changes: [[32, .93, .08, .025], [104, 1.02, .085, .04],
    [140, .75, .065, .015], [148, .9, .085, .04], [186, .83, .07, .055]],
    dry: [landmarks[13].soloStart, landmarks[13].soloEnd], closingLowpass: [[186, 14800], [191, 5000], [195, 420], [197.5, 105]] },
};

function impulse(context, seconds, seed) {
  const buffer = context.createBuffer(2, Math.round(seconds * context.sampleRate), context.sampleRate);
  let state = seed;
  const random = () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state / 2147483648 - 1;
  };
  for (let channel = 0; channel < 2; channel++) {
    const data = buffer.getChannelData(channel);
    let smooth = 0;
    for (let i = 0; i < data.length; i++) {
      smooth = .72 * smooth + .28 * random();
      const t = i / context.sampleRate;
      data[i] = t < .019 ? 0 : smooth * Math.exp(-6.8 * t / seconds);
    }
    for (const [delay, gain] of [[.023, .9], [.037, .55], [.061, .36], [.089, .21]]) {
      data[Math.round((delay + channel * .0027) * context.sampleRate)] += gain;
    }
  }
  return buffer;
}

export function connectMix(context, source, score) {
  const config = mixSettings[score.id];
  if (!config) throw new Error(`No mix settings for track ${score.id}`);
  source.disconnect();
  const sum = context.createGain();
  source.connect(sum);
  const short = context.createConvolver(); short.buffer = impulse(context, 1.4, 9021);
  const long = context.createConvolver(); long.buffer = impulse(context, 6.4, 27318);
  const shortSend = context.createGain(); const longSend = context.createGain();
  const shortReturn = context.createGain(); const longReturn = context.createGain();
  source.connect(shortSend).connect(short).connect(shortReturn).connect(sum);
  source.connect(longSend).connect(long).connect(longReturn).connect(sum);
  if (config.dry) {
    const [start, end] = config.dry;
    for (const node of [shortReturn, longReturn]) {
      node.gain.setValueAtTime(1, start - .3);
      node.gain.linearRampToValueAtTime(0, start);
      node.gain.setValueAtTime(0, end);
      node.gain.linearRampToValueAtTime(1, end + .3);
    }
  }
  const split = context.createChannelSplitter(2);
  sum.connect(split);
  const merge = context.createChannelMerger(2);
  const same = [], cross = [];
  for (let channel = 0; channel < 2; channel++) {
    const a = context.createGain(), b = context.createGain();
    split.connect(a, channel); a.connect(merge, 0, channel);
    split.connect(b, channel); b.connect(merge, 0, 1 - channel);
    same.push(a); cross.push(b);
  }
  const positions = [[0, config.width, config.short, config.long], ...(config.changes ?? [])];
  for (const [index, [time, width, room, memory]] of positions.entries()) {
    const previous = positions[Math.max(0, index - 1)];
    const ramp = (param, value, before) => {
      if (time === 0) param.setValueAtTime(value, 0);
      else {
        param.setValueAtTime(before, time);
        param.linearRampToValueAtTime(value, time + .3);
      }
    };
    same.forEach(node => ramp(node.gain, (1 + width) / 2, (1 + previous[1]) / 2));
    cross.forEach(node => ramp(node.gain, (1 - width) / 2, (1 - previous[1]) / 2));
    ramp(shortSend.gain, room, previous[2]); ramp(longSend.gain, memory, previous[3]);
  }
  const highpass = context.createBiquadFilter(); highpass.type = 'highpass'; highpass.frequency.value = 25; highpass.Q.value = .5;
  const lowpass = context.createBiquadFilter(); lowpass.type = 'lowpass'; lowpass.frequency.value = 14800; lowpass.Q.value = .5;
  const master = context.createGain(); master.gain.value = .92;
  merge.connect(highpass).connect(lowpass).connect(master).connect(context.destination);
  const end = config.silence ?? score.duration;
  master.gain.setValueAtTime(.92, Math.max(0, end - (score.id === 2 ? .004 : .12)));
  master.gain.linearRampToValueAtTime(0, end);
  if (config.closingLowpass) {
    for (const [i, [time, hz]] of config.closingLowpass.entries()) {
      if (i === 0) lowpass.frequency.setValueAtTime(hz, time);
      else lowpass.frequency.exponentialRampToValueAtTime(hz, time);
    }
  }
}
