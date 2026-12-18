import { readFile, writeFile } from 'node:fs/promises';
import { existsSync } from 'node:fs';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { createHash } from 'node:crypto';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const album = JSON.parse(await readFile(join(root, 'album.json'), 'utf8'));
const audit = JSON.parse(await readFile(join(root, 'production', 'audio-audit.json'), 'utf8'));
const identityBytes = await readFile(join(root, 'production', 'song-identity-audit.json'));
const identity = JSON.parse(identityBytes.toString('utf8'));
const cinematicBytes = await readFile(join(root, 'production', 'cinematic-audit.json'));
const cinematic = JSON.parse(cinematicBytes.toString('utf8'));
if (cinematic.status !== 'pass' || cinematic.errors.length || cinematic.revision !== album.revision
    || cinematic.tracks.length !== 13 || new Set(cinematic.tracks.map(t => t.id)).size !== 13) {
  throw new Error('A complete current cinematic contrast audit is required');
}
const escape = value => String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');
const clock = seconds => `${Math.floor(seconds / 60)}:${String(Math.round(seconds % 60)).padStart(2, '0')}`;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const bankHash = sha(await readFile(join(root, 'samples', 'manifest.json')));
const encoderHash = sha(Buffer.concat(await Promise.all(['tools/encode.mjs', 'package-lock.json'].map(path => readFile(join(root, path))))));
const artwork = JSON.parse(await readFile(join(root, 'production', 'cinematic-art', 'manifest.json'), 'utf8'));
const expectedPairs = new Set(album.tracks.flatMap((a, i) => album.tracks.slice(i + 1).map(b => `${a.id}:${b.id}`)));
if (identity.status !== 'pass' || identity.failures.length || identity.albumRevision !== album.revision
    || identity.tracks.length !== 13 || new Set(identity.tracks.map(item => item.id)).size !== 13
    || identity.pairs.length !== 78 || identity.pairs.some(pair =>
      pair.status !== 'pass' || pair.failures.length || !expectedPairs.delete(pair.tracks.join(':')))
    || expectedPairs.size) throw new Error('A current, complete 78-pair composition audit is required');
if (audit.revision !== album.revision || audit.identity_audit?.sha256 !== sha(identityBytes)) {
  throw new Error('The full PCM audit must reference the current composition audit');
}
if (artwork.count !== 13 || artwork.people !== false || new Set(artwork.artworks.map(item => item.id)).size !== 13) {
  throw new Error('Thirteen distinct current no-human artworks are required');
}
const entries = [];
for (const track of album.tracks) {
  const folder = join(root, track.folder);
  const render = JSON.parse(await readFile(join(folder, 'render-receipt.json'), 'utf8'));
  const encoded = JSON.parse(await readFile(join(folder, 'mp3-receipt.json'), 'utf8'));
  if (sha(await readFile(join(folder, render.file))) !== render.wav_sha256
      || sha(await readFile(join(folder, encoded.file))) !== encoded.mp3_sha256
      || encoded.wav_sha256 !== render.wav_sha256
      || encoded.encoder_sha256 !== encoderHash || encoded.album !== 'Almost Us'
      || render.score_sha256 !== sha(await readFile(join(folder, 'score.json')))
      || render.bank_sha256 !== bankHash) throw new Error(`Stale deliverable ${track.title}`);
  const measured = audit.tracks.find(item => item.id === track.id);
  const dynamic = cinematic.tracks.find(item => item.id === track.id);
  if (!dynamic || dynamic.wav_sha256 !== render.wav_sha256 || dynamic.score_sha256 !== render.score_sha256
      || dynamic.contrastDb < dynamic.plan.minimumDb) throw new Error(`Stale cinematic audit ${track.title}`);
  if (!measured || measured.wav_sha256 !== render.wav_sha256 || measured.score_sha256 !== render.score_sha256
      || measured.clipped_samples || measured.duration !== track.duration) throw new Error(`Stale audio audit ${track.title}`);
  const analyzed = identity.tracks.find(item => item.id === track.id);
  if (!analyzed || analyzed.score_sha256 !== render.score_sha256) throw new Error(`Stale identity audit ${track.title}`);
  const prefix = encodeURI(track.folder);
  const art = artwork.artworks.find(item => item.id === track.id);
  if (!art || art.title !== track.title || art.people !== false || !art.alt || !art.concept) throw new Error(`Missing artwork direction ${track.title}`);
  for (const [file, hash] of [['cover.png', art.master_sha256], ['cover.jpg', art.display_sha256], ['cover-thumb.jpg', art.thumbnail_sha256]]) {
    const bytes = await readFile(join(folder, file));
    if (sha(bytes) !== hash) throw new Error(`Stale artwork ${track.title}: ${file}`);
    if (file === 'cover.png' && (bytes.toString('ascii', 1, 4) !== 'PNG' || bytes.readUInt32BE(16) < 3000 || bytes.readUInt32BE(20) !== bytes.readUInt32BE(16))) {
      throw new Error(`Full-resolution cover required ${track.title}`);
    }
    if (sha(await readFile(join(root, art.blend))) !== art.blend_sha256) throw new Error(`Stale editable artwork ${track.title}`);
  }
  entries.push({ ...track, wav: `${prefix}/${encodeURIComponent(render.file)}`,
    mp3: `${prefix}/${encodeURIComponent(encoded.file)}`, source: `${prefix}/song.strudel`,
    notesPage: `${prefix}/production.html`, cover: `${prefix}/cover.jpg`,
    coverThumb: `${prefix}/cover-thumb.jpg`, coverFull: `${prefix}/cover.png`, coverAlt: art.alt,
    artwork_sha256: art.master_sha256,
    wav_sha256: render.wav_sha256, mp3_sha256: encoded.mp3_sha256, peak: render.peak });
}
if (entries.length !== 13 || !existsSync(join(root, 'production', 'audio-audit.json'))) throw new Error('Complete audio audit required');
await writeFile(join(root, 'Almost Us.m3u8'), '#EXTM3U\n' + entries.map(t =>
  `#EXTINF:${t.duration},${t.title}\n${t.folder}\\${String(t.id).padStart(2, '0')} - ${t.title}.wav`).join('\n') + '\n');
const data = JSON.stringify(entries).replaceAll('<', '\\u003c');
const cards = entries.map(t => `<button class="track" data-track="${t.id - 1}" aria-label="Play ${escape(t.title)}">
<img src="${t.coverThumb}" alt="" loading="lazy" width="96" height="96"><span class="number">${String(t.id).padStart(2, '0')}</span>
<span class="track-title">${escape(t.title)}<small>${escape(t.identity.style)} / ${escape(t.meter)}</small></span><span class="length">${clock(t.duration)}</span>
</button>`).join('\n');
const page = `<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<link rel="icon" href="data:,"><title>Almost Us</title><style>
:root{color-scheme:dark;--ink:#eee7dc;--muted:#a9aaa9;--accent:#a9bfd0;font-family:system-ui,sans-serif;background:#141820;color:var(--ink)}
*{box-sizing:border-box}body{margin:0;background:radial-gradient(ellipse at 85% 0,#273037 0,transparent 58%)}button,a,select{touch-action:manipulation}button,select{font:inherit}button{cursor:pointer}a{color:#c8d8ce;text-underline-offset:4px}a:hover{color:white}
main{max-width:1500px;margin:auto;padding:60px 40px 36px}.eyebrow{color:var(--accent);font-size:12px;letter-spacing:.24em;text-transform:uppercase}h1{font:clamp(58px,9vw,128px)/1 Georgia,serif;letter-spacing:-.06em;margin:26px 0 20px;font-weight:normal}header{display:grid;grid-template-columns:1.4fr 1fr;gap:40px;align-items:end;padding-bottom:38px;border-bottom:1px solid #45474a}header p{color:var(--muted);line-height:1.8;max-width:510px}.edition{font:24px Georgia,serif;letter-spacing:.05em;color:#cabfae}.body{display:grid;grid-template-columns:minmax(280px,.85fr) minmax(400px,1.4fr);gap:54px;margin-top:42px}.player{position:sticky;top:24px;align-self:start;min-width:0}.cover{display:block;width:100%;height:auto;border:1px solid #3c4048}h2{font:30px/1.25 Georgia,serif;font-weight:normal;margin:23px 0 9px}.now-meta{color:var(--muted);font-size:13px;line-height:1.8}.controls{display:flex;gap:10px;align-items:center;margin:18px 0}.controls button{border:1px solid #64696f;background:#262d35;color:var(--ink);padding:9px 14px;border-radius:4px}.controls .primary{background:#bacdc3;color:#182021;border-color:transparent;flex:1}.controls button:hover{filter:brightness(1.12)}audio{width:100%;height:42px}.formats{display:flex;align-items:center;justify-content:space-between;gap:12px;margin:12px 0;font-size:13px;color:var(--muted)}select{background:#252c34;color:var(--ink);border:1px solid #60656a;border-radius:3px;padding:7px}.links{display:flex;flex-wrap:wrap;gap:14px;font-size:13px;margin:22px 0}.status{font-size:13px;color:var(--accent);min-height:20px;line-height:1.6}.track{display:grid;grid-template-columns:64px 25px minmax(0,1fr) 43px;align-items:center;gap:16px;width:100%;background:transparent;color:var(--ink);border:0;border-bottom:1px solid #393e46;text-align:left;padding:13px 8px}.track img{width:64px;height:64px}.track .number,.length{font-size:12px;color:#a3aaa9;font-variant-numeric:tabular-nums}.track-title{font-size:17px;line-height:1.4;overflow-wrap:anywhere}.track small{display:block;color:var(--muted);font-size:11px;margin-top:5px;letter-spacing:.09em;text-transform:uppercase}.track[aria-current="true"]{background:#28313a;border-left:2px solid var(--accent)}.track:hover{background:#242b34}.chapters{margin-top:25px}.chapters h3{font-size:12px;letter-spacing:.13em;text-transform:uppercase;color:var(--muted);font-weight:500}.chapters button{display:block;color:#c3cbc8;background:none;border:0;padding:7px 0;text-align:left;font-size:13px;line-height:1.5}.chapters time{color:var(--accent);font-variant-numeric:tabular-nums;margin-right:12px}.note{color:var(--muted);line-height:1.8;font-size:13px;border-top:1px solid #41454b;padding-top:24px;margin-top:42px}.note p{max-width:1000px}.note a{margin-right:20px}:focus-visible{outline:2px solid #e8ce95;outline-offset:4px}
@media(max-width:880px){main{padding:28px 20px}.body{grid-template-columns:1fr;gap:26px}.player{position:static;max-width:560px;width:100%;margin:auto}header{grid-template-columns:1fr;gap:0}.cover{aspect-ratio:1;object-fit:contain}.track{grid-template-columns:52px 20px minmax(0,1fr) 38px;gap:10px}.track img{width:52px;height:52px}.track-title{font-size:16px}h1{font-size:72px}}
</style></head><body><main><header><div><div class="eyebrow">An instrumental album / 13 tracks / ${clock(album.duration)}</div><h1>Almost Us</h1></div>
<p>A signal. A possibility. A question.<br>Thirteen pieces about an imagined future, the courage to leave it unfinished, and a room that is still your own.</p></header>
<div class="body"><section class="player" aria-label="Album player"><a id="cover-full" href="${entries[0].coverFull}" target="_blank" rel="noopener" aria-label="Open full-resolution cover"><img id="cover" class="cover" src="${entries[0].cover}" alt="${escape(entries[0].coverAlt)}" width="1600" height="1600"></a>
<h2 id="now-title">${escape(entries[0].title)}</h2><div class="now-meta" id="now-meta">01 / ${escape(entries[0].identity.style)} / ${escape(entries[0].identity.key)} / ${escape(entries[0].meter)} / ${clock(entries[0].duration)}</div>
<div class="controls"><button id="previous" aria-label="Previous track">Previous</button><button id="play" class="primary">Play</button><button id="next" aria-label="Next track">Next</button></div>
<audio id="audio" controls preload="metadata" src="${entries[0].wav}"></audio>
<div class="formats"><label for="format">Listening format</label><select id="format"><option value="wav">WAV / exact master</option><option value="mp3">MP3 / 192 kbps</option></select></div>
<div class="links"><a id="download-wav" href="${entries[0].wav}" download>WAV</a><a id="download-mp3" href="${entries[0].mp3}" download>MP3</a><a id="download-cover" href="${entries[0].coverFull}" download>Cover PNG</a><a id="source" href="${entries[0].source}">Strudel</a><a id="notes" href="${entries[0].notesPage}">Song notes</a></div>
<div id="status" class="status" role="status" aria-live="polite">Ready. No autoplay until you press play.</div><div id="chapters" class="chapters"></div></section>
<section aria-label="Track list">${cards}</section></div>
<footer class="note"><p>Thirteen independently rewritten romantic instrumentals: compound-time nylon folk, bossa, piano jazz waltz, after-hours soul, cello duet, chamber tango, acoustic pop, seven-eighths piano, Phrygian nylon, rubato piano, bowed elegy, unaccompanied guitar and grounded piano soul. New melodies, harmonic routes, grooves and foreground roles replace the rejected shared guitar/piano template. These are sample-based compositions, not full-song human performances. No vocals, chiptune, chip leads, bitcrushing, compressor or limiter.</p>
<p>All thirteen files are full-length. Playback advances in album order without crossfades; the browser may introduce a small track-switch gap. WAV preserves exact authored timing; MP3 adds encoder delay/padding. This page works directly from disk and does not send analytics or require the internet.</p>
<p><a href="production/expression-comparison.html">What changed / A-B listening</a><a href="production/cinematic-research.html">Your Lie in April / research</a><a href="production/cinematic-dynamics.html">Highs and lows</a><a href="artwork.html">Cinematic cover gallery</a><a href="production/guide.html">Production and sample credits</a><a href="production/song-identity-audit.json">Composition comparison</a><a href="Almost%20Us.m3u8">Album WAV playlist</a><a href="production/ALMOST_US_SINGLE_AGENT_MASTER_BIBLE_60P.pdf">Original bible</a></p></footer></main>
<script>
'use strict';
const tracks=${data};
const audio=document.getElementById('audio'), play=document.getElementById('play'), format=document.getElementById('format'), status=document.getElementById('status');
let current=0, loading=0;
const clock=s=>Math.floor(s/60)+':'+String(Math.floor(s%60)).padStart(2,'0');
function update(){
 const t=tracks[current]; document.documentElement.style.setProperty('--accent',t.color);
 document.getElementById('cover').src=t.cover;document.getElementById('cover').alt=t.coverAlt;
 document.getElementById('cover-full').href=t.coverFull;
 document.getElementById('now-title').textContent=t.title;
 document.getElementById('now-meta').textContent=String(t.id).padStart(2,'0')+' / '+t.identity.style+' / '+t.identity.key+' / '+t.meter+' / '+clock(t.duration);
 for(const [id,key] of [['download-wav','wav'],['download-mp3','mp3'],['download-cover','coverFull'],['source','source'],['notes','notesPage']])document.getElementById(id).href=t[key];
 document.querySelectorAll('[data-track]').forEach(b=>b.setAttribute('aria-current',String(Number(b.dataset.track)===current)));
 const chapters=document.getElementById('chapters');chapters.replaceChildren();
 const heading=document.createElement('h3');heading.textContent='Inside this piece';chapters.append(heading);
 for(const s of t.scenes){const button=document.createElement('button'),time=document.createElement('time');time.textContent=clock(s.start);button.append(time,document.createTextNode(s.name));button.title=s.detail;button.addEventListener('click',()=>{audio.currentTime=s.start;status.textContent=s.name;});chapters.append(button);}
}
async function start(){try{await audio.play();}catch(error){status.textContent='Playback could not start: '+error.message;}}
async function select(index,autoplay=true,position=0){
 const token=++loading;audio.pause();current=index;update();audio.src=tracks[current][format.value];audio.load();
 if(position>0)audio.addEventListener('loadedmetadata',()=>{if(token===loading)audio.currentTime=Math.min(position,audio.duration);},{once:true});
 status.textContent='Selected '+tracks[current].title;if(autoplay)await start();
}
document.querySelectorAll('[data-track]').forEach(button=>button.addEventListener('click',()=>select(Number(button.dataset.track))));
play.addEventListener('click',()=>audio.paused?start():audio.pause());
document.getElementById('previous').addEventListener('click',()=>select(current===0?0:current-1));
document.getElementById('next').addEventListener('click',()=>select(Math.min(current+1,tracks.length-1)));
format.addEventListener('change',()=>select(current,!audio.paused,audio.currentTime));
audio.addEventListener('play',()=>{play.textContent='Pause';status.textContent='Playing '+tracks[current].title;});
audio.addEventListener('pause',()=>{play.textContent='Play';});
audio.addEventListener('ended',()=>{if(current<tracks.length-1)select(current+1);else status.textContent='The album has ended. One room, still your own.';});
audio.addEventListener('error',()=>{status.textContent='Audio file could not be loaded. Keep the album folders beside this page.';});
update();
</script></body></html>\n`;
await writeFile(join(root, 'index.html'), page);
await writeFile(join(root, 'delivery-manifest.json'), JSON.stringify({
  title: album.title, revision: album.revision, duration: album.duration, complete: true,
  artwork_revision: artwork.revision, artwork_manifest: 'production/cinematic-art/manifest.json',
  identity_audit: { file: 'production/song-identity-audit.json', sha256: sha(identityBytes),
    revision: identity.revision, pairs: identity.pairs.length, status: identity.status },
  cinematic_audit: { file: 'production/cinematic-audit.json', sha256: sha(cinematicBytes), status: cinematic.status },
  tracks: entries.map(({ scenes, notes, ...entry }) => entry),
  created: new Date().toISOString(), sample_bank_sha256: bankHash, instrument_source: album.instrument_source,
  subjective_acceptance: 'Unmeasured; no human listening approval claimed.',
}, null, 2) + '\n');
console.log(`Packaged13 full tracks, ${clock(album.duration)}. Open index.html.`);
