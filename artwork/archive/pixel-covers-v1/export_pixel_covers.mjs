// Archive-only exporter. No installation or current-artwork writes are supported.
import assert from 'node:assert/strict';
import { createHash } from 'node:crypto';
import { readFileSync, writeFileSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { parseArgs } from 'node:util';

const { values } = parseArgs({ options: {
  'studio-root': { type: 'string' },
  check: { type: 'boolean', default: false },
} });
assert.ok(values['studio-root'], 'Supply --studio-root for the shared SpriteCanvas model and PNG renderer.');
const directory = dirname(fileURLToPath(import.meta.url));
const { validateProject, composite } = await import(pathToFileURL(join(values['studio-root'], 'web', 'lib', 'model.js')));
const { encodePng } = await import(pathToFileURL(join(values['studio-root'], 'scripts', 'png.mjs')));
const hash = (bytes) => createHash('sha256').update(bytes).digest('hex');
const manifest = JSON.parse(readFileSync(join(directory, 'manifest.json')));
const collection = validateProject(JSON.parse(readFileSync(join(directory, 'collection.spritecanvas.json'))));
assert.equal(manifest.producer, 'subwooferlullabies-spritecanvas-pixel-covers-v1');
assert.equal(manifest.songs.length, 14);
assert.equal(collection.frames.length, 14);
assert.equal(collection.layers.length, 7);
assert.equal(collection.id, manifest.baseline_project_id);
assert.ok(collection.layers.every((l) => !l.locked), 'Locked collection content must be preserved.');
const projects = [];
const files = [];
const records = [];
for (const [index, song] of manifest.songs.entries()) {
  const folder = join(directory, song.title);
  const source = readFileSync(join(directory, song.editable));
  const project = validateProject(JSON.parse(source));
  assert.equal(project.id, manifest.baseline_project_id, `${song.title}: original project identity must be retained.`);
  assert.equal(project.width, 128);
  assert.equal(project.height, 128);
  assert.equal(project.frames.length, 1);
  assert.deepEqual(project.layers, collection.layers, 'Collection and standalone layer metadata must match.');
  assert.equal(project.frames[0].id, collection.frames[index].id);
  assert.equal(project.frames[0].duration, collection.frames[index].duration);
  assert.ok(project.layers.every((l) => !l.locked), `${song.title}: locked content must be preserved.`);
  const pixels = composite(project);
  for (let i = 3; i < pixels.length; i += 4) assert.equal(pixels[i], 255, `${song.title}: transparent background.`);
  const rendered = Object.fromEntries(
    [['native.png', 1], ['preview.png', 4], ['cover.png', 16]]
      .map(([name, scale]) => [name, encodePng(project, 0, scale)]));
  for (const [name, bytes] of Object.entries(rendered)) files.push([join(folder, name), bytes]);
  const record = { ...song, palette: project.palette,
    project_sha256: hash(source), native_sha256: hash(rendered['native.png']),
    preview_sha256: hash(rendered['preview.png']), export_sha256: hash(rendered['cover.png']) };
  if (values.check) {
    for (const key of ['project_sha256', 'native_sha256', 'preview_sha256', 'export_sha256']) {
      assert.equal(song[key], record[key], `${song.title}: stale ${key}.`);
    }
  }
  records.push(record);
  projects.push(project);
}
collection.palette = [...new Set(projects.flatMap((p) => p.palette))];
collection.frames = projects.map((p, index) => ({ ...collection.frames[index], cels: p.frames[0].cels }));
validateProject(collection);
const collectionBytes = Buffer.from(JSON.stringify(collection) + '\n');
files.push([join(directory, 'collection.spritecanvas.json'), collectionBytes]);
manifest.songs = records;
if (values.check) assert.deepEqual(manifest.layers, collection.layers, 'Manifest layer metadata is stale.');
manifest.layers = collection.layers;
const cells = 128 * 128 * collection.layers.length * collection.frames.length;
assert.ok(cells <= 2_000_000);
assert.ok(collection.palette.length <= 256);
if (values.check) {
  assert.equal(manifest.candidate_sha256, hash(collectionBytes));
  assert.equal(manifest.candidate_bytes, collectionBytes.length);
  assert.equal(manifest.editable_cells, cells);
  for (const [path, bytes] of files) assert.deepEqual(readFileSync(path), bytes, `Stale archive export: ${path}`);
  console.log('14 archival projects, all 42 PNGs, collection frames, preview hashes and export hashes match.');
} else {
  manifest.editable_cells = cells;
  manifest.candidate_sha256 = hash(collectionBytes);
  manifest.candidate_bytes = collectionBytes.length;
  for (const [path, bytes] of files) writeFileSync(path, bytes);
  writeFileSync(join(directory, 'manifest.json'), JSON.stringify(manifest, null, 2) + '\n');
  console.log('Exported 14 archived covers only; current artwork and STRUDEL were not accessed.');
}
