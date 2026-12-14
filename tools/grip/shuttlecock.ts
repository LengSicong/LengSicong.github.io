import * as THREE from 'three';

const TAU = 2 * Math.PI;
const feathers = 16;

// The textures are generated once at construction. Keep the grain stable on reload.
function surface(kind: 'cork' | 'vane') {
  let seed = 42;
  const random = () => (seed = Math.imul(seed, 1664525) + 1013904223 >>> 0) / 4294967296;
  const canvas = document.createElement('canvas');
  canvas.width = kind === 'cork' ? 512 : 256;
  canvas.height = kind === 'cork' ? 256 : 512;
  const ctx = canvas.getContext('2d')!;
  if (kind === 'cork') {
    ctx.fillStyle = '#f0e7d3';
    ctx.fillRect(0, 0, 512, 256);
    for (let i = 0; i < 8500; i++) {
      const x = random() * 512, y = random() * 256;
      ctx.fillStyle = random() < 0.5 ? '#fffef8ae' : '#886a4447';
      ctx.beginPath();
      ctx.arc(x, y, 0.35 + random() * 1.15, 0, TAU);
      ctx.fill();
    }
  } else {
    // Overlap shadow, the groove beside the shaft, and two fans of fine barbs.
    const wash = ctx.createLinearGradient(0, 0, 256, 0);
    wash.addColorStop(0, '#a59f86');
    wash.addColorStop(0.3, '#e6e2d4');
    wash.addColorStop(0.46, '#d8d3bf');
    wash.addColorStop(0.5, '#aca68e');
    wash.addColorStop(0.56, '#eeeadd');
    wash.addColorStop(0.8, '#faf8eb');
    wash.addColorStop(1, '#c5c1b1');
    ctx.fillStyle = wash;
    ctx.fillRect(0, 0, 256, 512);
    for (const side of [-1, 1]) {
      for (let y = 0; y < 690; y += 2 + random() * 2) {
        const rise = 115 + random() * 4;
        ctx.strokeStyle = random() > 0.55 ? '#fffef4bd' : '#736b5166';
        ctx.lineWidth = 0.6 + random();
        ctx.beginPath();
        ctx.moveTo(128, y);
        ctx.quadraticCurveTo(128 + side * 55, y - 30, 128 + side * 130, y - rise);
        ctx.stroke();
      }
    }
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

function lathe(points: number[][]) {
  return new THREE.LatheGeometry(points.map(([r, y]) => new THREE.Vector2(r, y)), 64);
}

// Coordinates in one feather's frame. +X is tangent to the skirt, +Z points out.
function spine(y: number) {
  const t = (y - 11) / 64;
  return new THREE.Vector3(-2.4 * t * t, y, 10.6 + 21.6 * t + 2.6 * t * (1 - t));
}

function vane() {
  const geom = new THREE.PlaneGeometry(1, 1, 10, 28);
  const {position, uv} = geom.attributes;
  for (let i = 0; i < position.count; i++) {
    const u = uv.getX(i) * 2 - 1;
    // Cluster samples around the rounded tip. The leading edge sits above the
    // next feather's trailing edge, so the skirt stays open between the stems.
    const t = Math.sin(uv.getY(i) * Math.PI / 2);
    const p = spine(31.5 + t * 43.5);
    const width = (0.45 + 6.8 * (1 - (1 - t) ** 6)) * Math.sqrt(1 - t ** 7);
    const x = u * (width + 0.12) * (1 - 0.15 * u);
    position.setXYZ(i, p.x + x, p.y, p.z + 0.32 * x - 0.023 * x * x);
    uv.setXY(i, 0.5 + x / 18, t);
  }
  geom.computeVertexNormals();
  return geom;
}

function shaft() {
  const geom = new THREE.CylinderGeometry(0.13, 0.93, 64, 10, 12, true);
  const {position} = geom.attributes;
  for (let i = 0; i < position.count; i++) {
    const p = spine(43 + position.getY(i));
    position.setXYZ(i, p.x + position.getX(i), p.y, p.z + position.getZ(i) + 0.04);
  }
  geom.computeVertexNormals();
  return geom;
}

function binding(y: number) {
  const points = Array.from({ length: 21 }, (_, i) => {
    const angle = (i / 20) * 2 * TAU;
    const p = spine(y + (i - 10) * 0.055);
    return p.add(new THREE.Vector3(Math.cos(angle) * 1.08, 0, Math.sin(angle) * 1.08));
  });
  return new THREE.TubeGeometry(new THREE.CatmullRomCurve3(points), 24, 0.27, 5);
}

/** Millimetres. The cork dome is centred on the origin and the skirt opens towards +Y. */
export function makeShuttle(): THREE.Group {
  const shuttle = new THREE.Group();
  const matte = (name: string, color: number) => new THREE.MeshStandardMaterial({ name, color, roughness: 0.78 });
  const leather = surface('cork'), feather = surface('vane');
  const shell = new THREE.MeshStandardMaterial({
    name: 'Shuttle cork', map: leather, bumpMap: leather, bumpScale: 0.17, roughness: 0.9,
  });
  const silk = new THREE.MeshStandardMaterial({
    name: 'White feather', map: feather, side: THREE.DoubleSide, roughness: 0.82,
  });
  const ivory = matte('Ivory shaft', 0xfff9e7), twine = matte('Cotton twine', 0xd6ceb4);
  const ribbon = new THREE.MeshStandardMaterial({ name: 'Olive ribbon', color: 0x637c34, roughness: 0.48 });
  const piping = matte('Deep olive trim', 0x394d24);

  const dome = Array.from({ length: 19 }, (_, i) => {
    const theta = Math.PI * i / 36;
    return [13 * Math.sin(theta), -13 * Math.cos(theta)];
  });
  for (let y = 1; y <= 10; y++) dome.push([13, y]);
  dome.push([12.9, 10.6], [12.5, 11], [12, 11.1], [0, 11.1]);
  shuttle.add(
    new THREE.Mesh(lathe(dome), shell),
    new THREE.Mesh(lathe([[13, 4.4], [13.14, 4.5], [13.14, 9.6], [13, 9.7]]), ribbon),
    new THREE.Mesh(lathe([[13.15, 4.5], [13.15, 4.82]]), piping),
    new THREE.Mesh(lathe([[13.15, 9.28], [13.15, 9.6]]), piping),
    new THREE.Mesh(lathe([[13.15, 8.8], [13.15, 8.98]]), ivory),
  );

  const plume = new THREE.Group();
  plume.add(new THREE.Mesh(vane(), silk), new THREE.Mesh(shaft(), ivory));
  for (const y of [20.5, 31]) {
    plume.add(new THREE.Mesh(binding(y), ivory));
    for (const dy of [-0.24, 0.24]) {
      const p = spine(y + dy);
      const ring = new THREE.TorusGeometry(Math.hypot(p.x, p.z) + 0.69, 0.31, 6, 96);
      ring.rotateX(Math.PI / 2).translate(0, p.y, 0);
      shuttle.add(new THREE.Mesh(ring, twine));
    }
  }
  for (let i = 0; i < feathers; i++) {
    const copy = plume.clone();
    copy.rotation.y = i * TAU / feathers;
    shuttle.add(copy);
  }
  return shuttle;
}
