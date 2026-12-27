// The pieces of the clothes design (`wardrobe_kit.mjs`): garments that fell as real cloth does (`scripts/wardrobe/drape_clothes.mjs`), with their collars,
// buttons and trimmings, wooden hangers and iron hooks. All places are in metres: a garment's own place is the middle of its neck, x to the right, z to the viewer.
import * as THREE from "three";
import {clamp, mix, noise} from "./daylight_room.mjs";

const FOLDER = "../../assets/wardrobe", SMALLEST = 1e4;
// What each cloth is made of: the surface, how many metres one tile covers, its shine, and how it takes the light at its edge.
const CLOTH_DICT = {
  wool: {file: "caban", tile: 0.16, rough: 0.95, sheen: 0.55, bumps: 1.4, isGrey: true},
  tweed: {file: "poly_wool_herringbone", tile: 0.14, rough: 0.95, sheen: 0.4, bumps: 1.2, isGrey: true},
  check: {file: "wool_boucle", tile: 0.17, rough: 0.95, sheen: 0.4, bumps: 1.2, isGrey: false},
  velvet: {file: "velour_velvet", tile: 0.3, rough: 0.6, sheen: 1, bumps: 0.8, isGrey: true},
  satin: {file: "crepe_satin", tile: 0.25, rough: 0.33, sheen: 0.3, bumps: 0.5, isGrey: true},
  brocade: {file: "floral_jacquard", tile: 0.3, rough: 0.5, sheen: 0.4, bumps: 1, isGrey: true, contrast: 1.5},
  lattice: {file: "quatrefoil_jacquard_fabric", tile: 0.2, rough: 0.42, sheen: 0.5, bumps: 1.2, isGrey: true, contrast: 1.5},
};

export const paint = (color, roughness = 0.7, extra = {}) => new THREE.MeshStandardMaterial({color, roughness, ...extra});
export const cast = (mesh) => Object.assign(mesh, {castShadow: true, receiveShadow: true});

const pictureDict = {};
const loadPicture = (address) => pictureDict[address] ??= new Promise((resolve, reject) => {
  const image = new Image();
  image.onload = () => resolve(image);
  image.onerror = () => reject(new Error(`the cloth ${address} does not load`));
  image.src = address;
});

function readMap(source, tile, isColour) {
  const map = Object.assign(new THREE.CanvasTexture(source), {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, anisotropy: 16, colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace});
  map.repeat.set(1 / tile, 1 / tile);
  return map;
}

// A cloth in a colour of its own: the weave's light and dark stay, its colour goes.
export async function weave(name, colour) {
  const {file, tile, rough, sheen, bumps, isGrey, contrast = 1} = CLOTH_DICT[name];
  const [picture, relief] = await Promise.all([loadPicture(`${FOLDER}/${file}-colour.jpg`), loadPicture(`${FOLDER}/${file}-bumps.jpg`)]);
  const canvas = Object.assign(document.createElement("canvas"), {width: 1024, height: 1024}), pen = canvas.getContext("2d");
  pen.drawImage(picture, 0, 0, 1024, 1024);
  if (isGrey) {
    const pixels = pen.getImageData(0, 0, 1024, 1024), {data} = pixels;
    let sum = 0;
    for (let k = 0; k < data.length; k += 4) {
      sum += data[k] = 0.3 * data[k] + 0.59 * data[k + 1] + 0.11 * data[k + 2];
    }
    const middle = sum / (data.length / 4);
    for (let k = 0; k < data.length; k += 4) {
      data[k] = data[k + 1] = data[k + 2] = clamp(200 * (1 + (data[k] / middle - 1) * contrast), 0, 255);
    }
    pen.putImageData(pixels, 0, 0);
  }

  return new THREE.MeshPhysicalMaterial({color: colour, map: readMap(canvas, tile, true), normalMap: readMap(relief, tile, false), normalScale: new THREE.Vector2(bumps, bumps), roughness: rough,
                                         sheen, sheenRoughness: 0.55, sheenColor: new THREE.Color(colour).lerp(new THREE.Color("#ffffff"), 0.35), side: THREE.DoubleSide, envMapIntensity: 0.4});
}

// ---------- the cloth's shape ----------
const shapeDict = {};
async function loadShape(name) {
  return shapeDict[name] ??= fetch(`${FOLDER}/${name}.json`).then((answer) => answer.json());
}

function buildTube({points, round}, {rowCount, first}) {
  const place = new Float32Array(rowCount * (round + 1) * 3), uv = new Float32Array(rowCount * (round + 1) * 2), index = [], read = (row, k) => {
    const at = (first + row * round + k % round) * 3;
    return [points[at] / SMALLEST, points[at + 1] / SMALLEST, points[at + 2] / SMALLEST];
  };
  const far = (a, b) => Math.hypot(...a.map((value, axis) => value - b[axis])), middle = Math.floor(rowCount / 2), wide = Array.from({length: round}, (_, k) => far(read(middle, k), read(middle, k + 1))).reduce((sum, one) => sum + one, 0);
  let along = 0;                                                                                   // the weave runs straight down each column and straight round each row, as the threads do
  for (let row = 0; row < rowCount; row += 1) {
    along += row ? Array.from({length: round}, (_, k) => far(read(row, k), read(row - 1, k))).reduce((sum, one) => sum + one, 0) / round : 0;
    for (let k = 0; k <= round; k += 1) {
      const point = read(row, k), at = row * (round + 1) + k;
      place.set(point, at * 3);
      uv.set([k / round * wide, -along], at * 2);
      if (row && k) {
        const a = at - round - 2, b = at - round - 1, c = at - 1;
        index.push(a, b, at, a, at, c);
      }
    }
  }
  const shape = new THREE.BufferGeometry();
  shape.setAttribute("position", new THREE.BufferAttribute(place, 3));
  shape.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  shape.setIndex(index);
  shape.computeVertexNormals();
  const normal = shape.getAttribute("normal");                                                    // the seam at the tube's side is one point twice
  for (let row = 0; row < rowCount; row += 1) {
    const a = row * (round + 1), b = a + round, both = [0, 1, 2].map((axis) => normal.array[a * 3 + axis] + normal.array[b * 3 + axis]), long = Math.hypot(...both) || 1;
    normal.setXYZ(a, ...both.map((value) => value / long));
    normal.setXYZ(b, ...both.map((value) => value / long));
  }

  return shape;
}

// A band sewn on the cloth: it follows the points `list` ([row, k] of a piece), `wide` metres across, a hair above the cloth.
function sewBand(shape, stride, list, wide, material, lift = 0.0035) {
  const read = (attribute) => ([row, k]) => {                                                       // also between two threads, so a slanted band has a straight edge
    const one = (r, c) => new THREE.Vector3().fromBufferAttribute(attribute, r * stride + c), r = Math.floor(row), c = Math.floor(k), next = Math.min(c + 1, stride - 1);
    return one(r, c).lerp(one(r, next), k - c).lerp(one(Math.ceil(row), c).lerp(one(Math.ceil(row), next), k - c), row - r);
  };
  const even = (own) => own.map((one, at) => {                                                      // a sewn band lies calmer than the cloth under it
    const near = own.slice(Math.max(0, at - 3), at + 4), half = Math.min(at, own.length - 1 - at, 3), part = own.slice(at - half, at + half + 1);
    return near.length < 3 ? one : part.reduce((sum, next) => sum.add(next), new THREE.Vector3()).divideScalar(part.length);
  });
  const middle = even(list.map(read(shape.getAttribute("position")))), up = even(list.map(read(shape.getAttribute("normal")))).map((one) => one.normalize());
  const place = [], uv = [], index = [];
  middle.forEach((point, at) => {
    const way = middle[Math.min(at + 1, middle.length - 1)].clone().sub(middle[Math.max(at - 1, 0)]).normalize(), side = way.clone().cross(up[at]).normalize();
    [-0.5, -0.36, 0.36, 0.5].forEach((part, edge) => {
      const one = point.clone().addScaledVector(side, part * wide).addScaledVector(up[at], edge % 3 ? lift : 0.0004);
      place.push(one.x, one.y, one.z);
      uv.push(part * wide, at * 0.012);
      if (at && edge) {
        const c = at * 4 + edge;
        index.push(c - 5, c - 4, c, c - 5, c, c - 1);
      }
    });
  });
  const band = new THREE.BufferGeometry();
  band.setAttribute("position", new THREE.Float32BufferAttribute(place, 3));
  band.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  band.setIndex(index);
  band.computeVertexNormals();

  return cast(new THREE.Mesh(band, material));
}

// ---------- the garments ----------
// look: {shape, cloth, colour, trim (a second colour), detail: "coat" | "robe" | "gown" | "jacket" | "beads" | "plain", button}
export async function buildGarment({shape: name, cloth, colour, trim = "#2a2522", trimCloth = "satin", detail = "plain", button = "#2b2119"}) {
  const drawn = await loadShape(name), material = await weave(cloth, colour), edge = await weave(trimCloth, trim), group = new THREE.Group(), {round} = drawn, stride = round + 1;
  const shapeList = drawn.pieces.map((piece) => buildTube(drawn, piece)), [body] = shapeList, rows = drawn.pieces[0].rowCount, front = Math.round(round / 4);
  shapeList.forEach((shape) => group.add(cast(new THREE.Mesh(shape, material))));
  const point = (row, k) => new THREE.Vector3().fromBufferAttribute(body.getAttribute("position"), row * stride + k), up = (row, k) => new THREE.Vector3().fromBufferAttribute(body.getAttribute("normal"), row * stride + k);
  const ring = (row, from = 0, to = round) => Array.from({length: to - from + 1}, (_, k) => [row, from + k]), column = (k, from, to) => Array.from({length: to - from + 1}, (_, row) => [from + row, k]);

  function putButtons(k, rowList, size, colourOf = button) {
    rowList.forEach((row) => {
      const one = cast(new THREE.Mesh(new THREE.SphereGeometry(size, 20, 12).scale(1, 1, 0.45), paint(colourOf, 0.35)));
      one.position.copy(point(row, k)).addScaledVector(up(row, k), 0.005);
      one.lookAt(one.position.clone().add(up(row, k)));
      group.add(one);
    });
  }
  function hem(wide, pieceList = shapeList.map((_, k) => k)) {
    pieceList.forEach((k) => { const last = drawn.pieces[k].rowCount - 1; group.add(sewBand(shapeList[k], stride, ring(last), wide, edge)); });
  }

  // A turned-down collar: it stands round the neck, folds over, and its two points lie on the chest.
  function putCollar(cloth, reach) {
    const steps = 144, gap = 0.1, place = [], uv = [], index = [], rowCount = 9, turnOf = (k) => Math.PI / 2 + gap + k / steps * (2 * Math.PI - 2 * gap);
    const between = (row, k) => { const r = Math.floor(row), c = Math.floor(k); return point(r, c % round).lerp(point(r, (c + 1) % round), k - c).lerp(point(r + 1, c % round).lerp(point(r + 1, (c + 1) % round), k - c), row - r); };
    const underList = Array.from({length: steps + 1}, (_, k) => between(9 + 3 * Math.abs(Math.sin(turnOf(k))), (turnOf(k) / (2 * Math.PI) * round) % round));
    for (let k = 0; k <= steps; k += 1) {
      const turn = turnOf(k), cos = Math.cos(turn), sin = Math.sin(turn), toFront = Math.max(0, sin) ** 4;
      const part = underList.slice(Math.max(0, k - 12), k + 13), near = part.reduce((sum, one) => sum.add(one), new THREE.Vector3()).divideScalar(part.length);   // it lies calmer than the cloth under it
      const neck = new THREE.Vector3(0.064 * cos, 0.004, 0.05 * sin), fold = new THREE.Vector3(0.071 * cos, 0.024, 0.058 * sin), over = near.clone().add(new THREE.Vector3(0.014 * cos, 0.012, 0.016 * sin));
      const edge = fold.clone().lerp(over, reach * (1 + 0.35 * toFront)).add(new THREE.Vector3(0.012 * cos + 0.03 * toFront * Math.sign(cos), 0, 0.012 * sin));
      const way = new THREE.CatmullRomCurve3([neck, fold, fold.clone().lerp(edge, 0.4).add(new THREE.Vector3(0.012 * cos, 0.006, 0.014 * sin)), edge]);
      way.getPoints(rowCount - 1).forEach((spot, row) => { place.push(spot.x, spot.y, spot.z); uv.push(k / steps * 0.42, row * 0.012); });
      if (k) {
        for (let row = 1; row < rowCount; row += 1) { const c = k * rowCount + row; index.push(c - 1, c - rowCount - 1, c - rowCount, c - 1, c - rowCount, c); }
      }
    }
    const shape = new THREE.BufferGeometry();
    shape.setAttribute("position", new THREE.Float32BufferAttribute(place, 3));
    shape.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
    shape.setIndex(index);
    shape.computeVertexNormals();
    group.add(cast(new THREE.Mesh(shape, cloth)));
  }

  if (detail === "coat") {
    group.add(sewBand(body, stride, column(front + 3, 5, rows - 2), 0.008, material, 0.006));
    putCollar(edge, 0.42);
    putButtons(front - 1, [0.2, 0.36, 0.52, 0.68].map((part) => Math.round(part * rows)), 0.0125);
    [front - 12, front + 12].forEach((k) => group.add(sewBand(body, stride, ring(Math.round(rows * 0.55), k - 5, k + 5), 0.035, material, 0.007)));
  } else if (detail === "school") {                                                                // a girl's plain dress with a white collar, a belt and white cuffs
    putCollar(edge, 0.55);
    group.add(sewBand(body, stride, ring(Math.round(rows * 0.5)), 0.03, material, 0.007));
    hem(0.022, [1, 2]);
  } else if (detail === "robe") {
    hem(0.055);
    group.add(sewBand(body, stride, ring(2), 0.035, edge));
    group.add(sewBand(body, stride, column(front, 3, rows - 2), 0.05, edge));
  } else if (detail === "gown") {                                                                  // a high collar, the slanted opening and its loops, thin piping round every edge
    group.add(sewBand(body, stride, ring(1), 0.034, material, 0.004), sewBand(body, stride, ring(3), 0.006, edge, 0.006));
    const slant = Array.from({length: 24}, (_, k) => [4 + 17 * (k / 23) ** 1.5, front - k * front / 23]);
    group.add(sewBand(body, stride, slant, 0.007, edge, 0.005));
    [0, 9, 17].forEach((at) => { const [row, k] = slant[at].map(Math.round); putButtons(k, [row], 0.0075, trim); });
    hem(0.008);
  } else if (detail === "jacket") {
    group.add(sewBand(body, stride, column(front + 2, 8, rows - 2), 0.007, material, 0.006));
    putButtons(front - 1, [0.52, 0.66, 0.8].map((part) => Math.round(part * rows)), 0.011);
    putCollar(material, 0.45);
    [front - 12, front + 12].forEach((k) => group.add(sewBand(body, stride, ring(Math.round(rows * 0.68), k - 5, k + 5), 0.05, material, 0.006)));
  } else if (detail === "beads") {
    const place = [], shine = new THREE.InstancedMesh(new THREE.SphereGeometry(0.0034, 8, 6), new THREE.MeshPhysicalMaterial({color: trim, metalness: 0.85, roughness: 0.22}), 5200);
    for (let k = 0; k < 5200; k += 1) {                                                           // rows of beads, thicker to the hem
      const row = Math.min(rows - 1, Math.round(rows * (0.06 + 0.94 * noise(k) ** 0.8))), at = Math.floor(noise(k + 0.5) * round), spot = point(row, at).addScaledVector(up(row, at), 0.002);
      place.push(spot);
      shine.setMatrixAt(k, new THREE.Matrix4().makeTranslation(spot.x, spot.y, spot.z));
    }
    group.add(cast(shine));
    hem(0.03);
  }

  return Object.assign(group, {isOnHook: drawn.hung === "hook", long: -point(rows - 1, front).y});
}

// ---------- what they hang on ----------
export function buildHanger(wide = 0.4, colour = "#9a6b3f") {
  const group = new THREE.Group(), wood = paint(colour, 0.45), metal = paint("#b9b6ae", 0.3, {metalness: 0.9}), half = wide / 2;
  const way = new THREE.CatmullRomCurve3([[-half, -0.085, 0], [-half * 0.6, -0.034, 0], [-0.045, 0.004, 0], [0, 0.012, 0], [0.045, 0.004, 0], [half * 0.6, -0.034, 0], [half, -0.085, 0]].map((one) => new THREE.Vector3(...one)));
  group.add(cast(new THREE.Mesh(new THREE.TubeGeometry(way, 60, 0.011, 12).scale(1, 1, 0.8), wood)));
  const turn = Array.from({length: 26}, (_, k) => { const at = -0.6 + k / 25 * 4.3; return new THREE.Vector3(0.026 * Math.cos(at) , 0.098 + 0.026 * Math.sin(at), 0); });
  group.add(cast(new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3([new THREE.Vector3(0, 0.01, 0), new THREE.Vector3(0, 0.05, 0), new THREE.Vector3(0.012, 0.074, 0), ...turn]), 80, 0.0024, 8), metal)));
  const ball = cast(new THREE.Mesh(new THREE.SphereGeometry(0.013, 20, 14), wood));
  [-1, 1].forEach((side) => { const one = ball.clone(); one.position.set(side * half, -0.085, 0); group.add(one); });

  return Object.assign(group, {rodOver: 0.124});                                                   // the rod's middle stands so far above the hanger's own place
}

export {mix};
