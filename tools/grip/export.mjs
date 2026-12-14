// Export the procedural feathers and their UVs, without a browser or a GL context.
import { mkdirSync, writeFileSync } from 'node:fs';
import { createCanvas } from '@napi-rs/canvas';
import { makeShuttle } from './shuttlecock.ts';

globalThis.document = { createElement: () => createCanvas(1, 1) };
mkdirSync('work', { recursive: true });
const shuttle = makeShuttle();
shuttle.updateMatrixWorld(true);
const parts = [];
const textures = new Set();
shuttle.traverse((mesh) => {
  if (!mesh.isMesh) return;
  const geo = mesh.geometry.clone().applyMatrix4(mesh.matrixWorld);
  const mat = mesh.material;
  if (mat.map && !textures.has(mat.name)) {
    writeFileSync('work/' + mat.name + '.png', mat.map.image.toBuffer('image/png'));
    textures.add(mat.name);
  }
  parts.push({
    name: mat.name, color: mat.color.getHexString(), texture: !!mat.map,
    pos: [...geo.attributes.position.array], uv: [...geo.attributes.uv.array],
    idx: [...geo.index.array],
  });
});
writeFileSync('work/shuttle.json', JSON.stringify(parts));
