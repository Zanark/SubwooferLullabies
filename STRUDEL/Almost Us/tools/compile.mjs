import { readFile, writeFile, mkdir } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { tracks, landmarks } from '../shared/catalog.mjs';
import { revision, revisionBasis } from '../shared/identities.mjs';
import { scorePattern } from '../shared/pattern.mjs';
import { mixSettings } from '../shared/mix.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const sha = value => createHash('sha256').update(value).digest('hex');
const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const clock = seconds => `${Math.floor(seconds / 60)}:${String(Math.round(seconds % 60)).padStart(2, '0')}`;
const optional = process.argv.find(arg => arg.startsWith('--tracks='))?.slice(9).split(',').map(Number);
const instrumentSource = 'Recorded CC0 nylon-string acoustic guitar, Kawai upright piano and quiet bowed cello/viola/violin sections; original Rhodes, bass, percussion and room textures. Individual origins, processing and credits are recorded in samples/manifest.json.';

function strudelSource(score) {
  const rows = score.events.map(event =>
    `  [${[event.time, event.duration, `'au_${event.instrument}_${event.midi}'`, event.gain, event.pan, event.lpf, event.attack, event.release].join(',')}],`);
  return `// ${String(score.id).padStart(2, '0')} - ${score.title}
// Almost Us | ${score.identity.style} | ${score.identity.key} | ${score.meter} | ${score.bpm} quarter-note BPM | ${clock(score.duration)}
// Original finite score. Start the local sample server with npm run dev.
// Editable higher-level arrangement: composition.mjs. Master space automation: shared/mix.mjs.
// All onsets are explicit. Silence after the written form is intentional; transport does not loop it.
await samples('http://127.0.0.1:4179/samples/strudel.json');
setcpm(${score.bpm} / 4);
const albumCps = ${score.bpm} / 240;
// Seconds, held seconds, local sample, gain, pan, lowpassHz, attackSeconds, releaseSeconds.
const albumEvents = [
${rows.join('\n')}
];
const albumHaps = albumEvents.map(([t,d,s,gain,pan,lpf,attack,release]) => {
  const whole = new TimeSpan(t*albumCps,(t+d)*albumCps);
  return new Hap(whole,whole,{s,gain,pan,lpf,attack,decay:0,sustain:1,release,clip:1,orbit:1});
});
const albumPattern = new Pattern(state => albumHaps.flatMap(hap => {
  const part = hap.whole.intersection(state.span);
  return part ? [new Hap(hap.whole,part,hap.value)] : [];
}));
albumPattern
`;
}

function scenePage(score) {
  return `<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>${escape(score.title)} - production notes</title><style>
:root{color-scheme:dark;font:17px/1.7 system-ui;background:#13181d;color:#e9e4da}body{max-width:880px;margin:48px auto;padding:0 24px}h1{font-weight:400;color:${score.color}}a{color:#bbd6cf}article{border-left:2px solid ${score.color};padding:4px 20px;margin:24px 0}small{color:#b6b8ba}code{overflow-wrap:anywhere}
</style><body><a href="../index.html">Almost Us / album</a><h1>${String(score.id).padStart(2, '0')} / ${escape(score.title)}</h1>
<p>${escape(score.act)} &middot; ${clock(score.duration)} &middot; ${score.bpm} quarter-note BPM &middot; ${escape(score.meter)} &middot; instrumental</p>
<h2>${escape(score.identity.style)}</h2><p>${escape(score.identity.key)} / foreground: ${escape(score.identity.lead)}.</p>
<p>${escape(score.identity.rhythm)} ${escape(score.identity.harmony)}</p>
<a href="cover.png"><img src="cover.jpg" alt="${escape(score.title)} cover artwork" width="1600" height="1600" style="width:min(100%,640px);height:auto;display:block"></a>
${score.scenes.map(scene => `<article><small>${clock(scene.start)} - ${clock(scene.end)}</small><h2>${escape(scene.name)}</h2><p>${escape(scene.detail)}</p></article>`).join('')}
<h2>Arrangement decisions</h2>${score.notes.map(note => `<p>${escape(typeof note === 'string' ? note : JSON.stringify(note))}</p>`).join('')}
<h2>Editable sources</h2><p><a href="composition.mjs">Composition</a> / <a href="song.strudel">Strudel score</a> / <a href="score.json">Exact event timeline</a> / <a href="render-receipt.json">Render provenance</a></p>
<p>${escape(instrumentSource)} These are newly authored sample-based arrangements, not recordings of someone performing each complete song. The room tone is synthesized. Mastering uses deterministic short/long room sends, stereo-width automation and a low-cut filter, without a compressor or limiter. Natural acoustic plucks may decay before their written envelope ends.</p>
<p>Romantic recorded nylon guitar, upright piano and bowed sections have different roles across the album. This revision replaces the rejected shared guitar/piano arrangement template with independent song bodies. No chiptune, chip leads, bitcrushing or arcade effects.</p>
<p>This is the narrator's internal story; the music makes no claims about another person's feelings or private life. Emotional listening acceptance has not been measured.</p></body></html>\n`;
}

const result = [];
for (const track of tracks.filter(track => !optional || optional.includes(track.id))) {
  const folder = join(root, track.folder);
  const module = await import(pathToFileURL(join(folder, 'composition.mjs')).href);
  const score = module.default();
  if (score.id !== track.id || score.duration !== track.duration || score.bpm !== track.bpm) throw new Error(`Metadata changed for ${track.id}`);
  if (!score.scenes.length || !score.events.length) throw new Error(`Empty arrangement ${track.title}`);
  for (const event of score.events) {
    if (event.time < 0 || event.duration <= 0 || event.time >= score.duration) throw new Error('Invalid event bounds');
    if (score.id >= 10 && /^B(?:-|$)/i.test(event.tag ?? '')) throw new Error(`Connection motif returns in ${track.title}`);
  }
  const p = scorePattern(score);
  const haps = p.queryArc(0, score.duration * score.bpm / 240).filter(hap => hap.hasOnset());
  if (haps.length !== score.events.length) throw new Error(`Query lost events in ${track.title}`);
  if (p.queryArc(score.duration * score.bpm / 240, score.duration * score.bpm / 240 + 4).length) throw new Error('Arrangement repeats');
  score.mix = mixSettings[track.id];
  score.source_sha256 = sha(await readFile(join(folder, 'composition.mjs')));
  await writeFile(join(folder, 'score.json'), JSON.stringify(score, null, 2) + '\n');
  await writeFile(join(folder, 'song.strudel'), strudelSource(score));
  await writeFile(join(folder, 'production.html'), scenePage(score));
  const entry = { ...track, events: score.events.length, scenes: score.scenes,
    notes: score.notes, source_sha256: score.source_sha256, score_sha256: sha(JSON.stringify(score, null, 2) + '\n') };
  result.push(entry);
  console.log(`${track.folder}: ${clock(track.duration)}, ${score.scenes.length} scenes, ${score.events.length} events`);
}
if (!optional) {
  const duration = tracks.reduce((sum, track) => sum + track.duration, 0);
  if (tracks.some(t => t.duration < 150 || t.duration > 210)) throw new Error('Song outside approved2:30-3:30 form');
  await mkdir(join(root, 'production'), { recursive: true });
  await writeFile(join(root, 'album.json'), JSON.stringify({
    title: 'Almost Us', revision, duration, tracks: result, landmarks,
    revision_basis: revisionBasis,
    reference: 'ALMOST_US_SINGLE_AGENT_MASTER_BIBLE_60P.pdf (user-supplied creative brief)',
    instrument_source: instrumentSource,
    interpretations: {
      independence: 'The user rejected cross-song sameness. Universal A/B/counter repetitions and identical opening arrangements are no longer required; each song has its own melodic and harmonic identity.',
      transitions: 'Only brief connective gestures may overlap. Shared recorded-instrument provenance is not a shared accompaniment or melody.',
      self: 'Acoustic romance remains the palette, with different lead roles, meters, register, articulation and form instead of one guitar/piano template.',
      narrator: 'Fictional/artistic narrator; online fragments and imagined possibility, not an established relationship.',
    },
  }, null, 2) + '\n');
}
