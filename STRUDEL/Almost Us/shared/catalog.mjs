import { identities, revision } from './identities.mjs';

export const tracks = [
  [1, 'Finding a Home in You', 112, 168, 'The Signal', '#a9bfd0'],
  [2, 'A Little Too Often', 104, 174, 'The Signal', '#8fc8b8'],
  [3, 'She Likes Me Too', 144, 180, 'The Signal', '#efd28b'],
  [4, 'Until Morning', 102, 204, 'The Signal', '#427778'],
  [5, 'Tell Me Everything', 100, 184, 'The Possibility', '#e2d3b5'],
  [6, 'This Is Getting Serious', 120, 180, 'The Possibility', '#8094a4'],
  [7, "I Think I'm Falling", 124, 192, 'The Possibility', '#dba358'],
  [8, 'The Questions', 112, 168, 'The Self-Check', '#769bbd'],
  [9, 'What If', 132, 174, 'The Self-Check', '#366569'],
  [10, 'The Answer', 88, 156, 'The Self-Check', '#454958'],
  [11, 'Almost Us', 126, 204, 'Almost Us', '#9a88ad'],
  [12, "Don't Look For Me", 96, 162, 'Almost Us', '#777b83'],
  [13, 'Alone, But Not Empty', 108, 198, 'After', '#aed0b4'],
].map(([id, title, bpm, duration, act, color]) => ({
  id, title, bpm, duration, act, color, revision,
  meter: identities[id].meter, identity: identities[id],
  folder: `${String(id).padStart(2, '0')} - ${title}`,
}));

export const landmarks = {
  1: { guitarCoda: 156 },
  4: { quietStart: 96, quietEnd: 108 },
  7: { breakdownStart: 112, soloEnd: 118, returnStart: 136, returnEnd: 176 },
  8: { passes: [15, 45, 75, 105], passLength: 30 },
  10: { silence: 153 },
  11: { peakStart: 132, peakEnd: 172 },
  12: { twoNoteCoda: 148, silence: 160 },
  13: { soloStart: 140, soloEnd: 148, finalChord: 186, finalRelease: 8 },
};
