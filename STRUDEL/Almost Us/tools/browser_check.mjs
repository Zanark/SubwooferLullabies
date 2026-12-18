import { readFile, writeFile } from 'node:fs/promises';
import { dirname, join, resolve } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { setTimeout as delay } from 'node:timers/promises';
import { launchBrowser } from './audio_browser.mjs';

const root = resolve(dirname(fileURLToPath(import.meta.url)), '..');
const album = JSON.parse(await readFile(join(root, 'album.json'), 'utf8'));
const artwork = JSON.parse(await readFile(join(root, 'production', 'cinematic-art', 'manifest.json'), 'utf8'));
const browser = await launchBrowser(String.raw`C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe`);
const result = { revision: album.revision, artwork_revision: artwork.revision, files: [], covers: [], layouts: [], actual_listening: false };
try {
  await browser.page.call('Page.navigate', { url: pathToFileURL(join(root, 'index.html')).href });
  await delay(1000);
  await browser.page.evaluate('document.getElementById("cover").decode()');
  for (const [width, height] of [[1440, 1100], [390, 844]]) {
    await browser.page.call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 500 });
    await delay(200);
    const layout = await browser.page.evaluate(`({
      width:innerWidth,document:document.documentElement.scrollWidth,body:document.body.scrollWidth,
      tracks:document.querySelectorAll('[data-track]').length,paused:document.getElementById('audio').paused
    })`);
    if (layout.document > width || layout.body > width || layout.tracks !== 13 || !layout.paused) throw new Error(JSON.stringify(layout));
    result.layouts.push(layout);
    const image = await browser.page.call('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    await writeFile(join(root, 'production', `player-${width}.png`), Buffer.from(image.data, 'base64'));
  }
  for (const track of album.tracks) {
    for (const [filename, size] of [['cover.png', 3000], ['cover.jpg', 1600], ['cover-thumb.jpg', 480]]) {
      const src = pathToFileURL(join(root, track.folder, filename)).href;
      const info = await browser.page.evaluate(`(async()=>{
        const image=new Image();image.src=${JSON.stringify(src)};await image.decode();
        return {width:image.naturalWidth,height:image.naturalHeight};
      })()`);
      if (info.width !== size || info.height !== size) throw new Error(`Invalid cover ${track.id} ${filename}`);
      result.covers.push({ id: track.id, filename, ...info });
    }
    for (const format of ['wav', 'mp3']) {
      const source = pathToFileURL(join(root, track.folder, `${String(track.id).padStart(2, '0')} - ${track.title}.${format}`)).href;
      const info = await browser.page.evaluate(`(async()=>{
        const audio=document.getElementById('audio');audio.pause();audio.src=${JSON.stringify(source)};
        await new Promise((resolve,reject)=>{audio.onloadedmetadata=resolve;audio.onerror=()=>reject(new Error('Decode failed'));audio.load();});
        const duration=audio.duration;
        const seek=position=>new Promise((resolve,reject)=>{
          const timer=setTimeout(()=>reject(new Error('Seek timed out')),15000);
          audio.addEventListener('seeked',()=>{clearTimeout(timer);resolve();},{once:true});
          audio.currentTime=position;
        });
        await seek(Math.min(12,duration/3));await audio.play();
        const before=audio.currentTime,deadline=Date.now()+5000;
        while(audio.currentTime<=before+.025&&Date.now()<deadline)await new Promise(r=>setTimeout(r,100));
        const advanced=audio.currentTime>before+.025;
        audio.pause();await seek(duration-.25);
        return {duration,advanced,readyState:audio.readyState,endPosition:audio.currentTime};
      })()`);
      if (Math.abs(info.duration - track.duration) > (format === 'wav' ? .001 : .12) || !info.advanced
          || info.endPosition < track.duration - .4) throw new Error(`${track.id} ${format}: ${JSON.stringify(info)}`);
      result.files.push({ id: track.id, format, ...info });
      console.log(`${String(track.id).padStart(2, '0')} ${format}: ${info.duration.toFixed(3)}s`);
    }
  }
  await browser.page.call('Page.navigate', { url: pathToFileURL(join(root, 'index.html')).href });
  await delay(500);
  await browser.page.click('document.querySelector(\'[data-track="6"]\')');
  for (let attempt = 0; attempt < 50; attempt++) {
    if (await browser.page.evaluate('!document.getElementById("audio").paused && document.getElementById("audio").readyState >= 2')) break;
    await delay(100);
  }
  const ui = await browser.page.evaluate(`({title:document.getElementById('now-title').textContent,playing:!document.getElementById('audio').paused,chapters:document.querySelectorAll('#chapters button').length})`);
  if (ui.title !== album.tracks[6].title || !ui.playing || ui.chapters !== album.tracks[6].scenes.length) throw new Error(`UI selection failed ${JSON.stringify(ui)}`);
  await browser.page.click('document.getElementById("play")');
  const chapter = album.tracks[6].scenes.findIndex(scene => scene.start === album.landmarks[7].breakdownStart);
  if (chapter < 0) throw new Error('Missing07breakdown scene');
  await browser.page.click(`document.querySelectorAll("#chapters button")[${chapter}]`);
  const seek = await browser.page.evaluate('document.getElementById("audio").currentTime');
  if (Math.abs(seek - album.landmarks[7].breakdownStart) > .05) throw new Error('Scene seek failed');
  result.transport = { ...ui, scene_seek: seek };
  await browser.page.evaluate('document.getElementById("cover").decode()');
  const selectedArt = await browser.page.evaluate(`({
    source:document.getElementById('cover').getAttribute('src'),
    alt:document.getElementById('cover').alt,full:document.getElementById('cover-full').getAttribute('href')
  })`);
  if (!selectedArt.source.endsWith('/cover.jpg') || !selectedArt.full.endsWith('/cover.png')
      || selectedArt.alt !== artwork.artworks.find(item => item.id === 7).alt) throw new Error('Selected cover was not updated');
  result.selected_art = selectedArt;
  await browser.page.call('Page.navigate', { url: pathToFileURL(join(root, 'artwork.html')).href });
  await delay(500);
  await browser.page.evaluate('(async()=>{for(const img of document.images){img.loading="eager";await img.decode();}})()');
  result.gallery = [];
  for (const [width, height] of [[1440, 1100], [390, 844]]) {
    await browser.page.call('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile: width < 500 });
    await delay(150);
    const layout = await browser.page.evaluate('({width:innerWidth,document:document.documentElement.scrollWidth,covers:document.images.length})');
    if (layout.document > width || layout.covers !== 13) throw new Error('Cover gallery layout failed');
    result.gallery.push(layout);
    const capture = await browser.page.call('Page.captureScreenshot', { format: 'png', captureBeyondViewport: false });
    await writeFile(join(root, 'production', `gallery-${width}.png`), Buffer.from(capture.data, 'base64'));
  }
  const errors = browser.page.events.filter(e => e.method === 'Runtime.exceptionThrown'
    || (e.method === 'Runtime.consoleAPICalled' && e.params.type === 'error'));
  if (errors.length) throw new Error(JSON.stringify(errors));
  await writeFile(join(root, 'production', 'browser-receipt.json'), JSON.stringify(result, null, 2) + '\n');
} finally {
  await browser.close();
}
