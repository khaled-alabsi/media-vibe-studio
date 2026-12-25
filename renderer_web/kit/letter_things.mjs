// The things that lie on the desk of the letters look (`letter_kit.mjs`), each {group, move(time)}: a photo that comes out of its envelope, a letter
// and a telegram that unfold, and a closed envelope of the post. z is up from the desk; a thing lies round its own middle.
import * as THREE from "three";
import {clamp, ease, mix, share, toTexture} from "./daylight_room.mjs";
import {HEADED_WORDS, LETTER, LETTER_WORDS, makeWriting, paintPaper, paintPortrait, paintPrint, paintStamp, paintWireHead, PRINT, WIRE, WIRE_WORDS} from "./letter_paper.mjs";

const ENVELOPE = {wide: 1.62, high: 1.06, flap: 0.62, y: -0.62}, SHEET_COLUMNS = 14, SHEET_ROWS = 60;
const ENVELOPE_TONES = ["#e9dcc0", "#e4d5b4", "#eee3cb", "#dccba8"], STAMP_TONES = ["#9c2f2a", "#2f5a46", "#2d4870"];
const PAPER_TONE = "#efe6d0", WIRE_TONE = "#dcc38a", BACK_TONE = "#e2d6ba";
const PRINTED = {after: 1.2, seconds: 1.4};                                         // the words of a letter on the desk come up while it lies open

const paperMaterial = (map, extra = {}) => new THREE.MeshStandardMaterial({map, roughness: 0.92, envMapIntensity: 0.85, side: THREE.DoubleSide, ...extra});

// A sheet whose rows follow a bent line: `bend(v)` gives {y, z} for v from 0 (its lower edge) to 1; its sides stand up a little.
function makeSheet(wide, texture, backTexture, frontMaterial = null) {
  const shape = new THREE.PlaneGeometry(wide, 1, SHEET_COLUMNS, SHEET_ROWS), group = new THREE.Group();
  [frontMaterial || paperMaterial(texture, {side: THREE.FrontSide}), paperMaterial(backTexture, {side: THREE.BackSide, color: "#efe6d2"})].forEach((material) => {
    const mesh = new THREE.Mesh(shape, material);
    mesh.castShadow = mesh.receiveShadow = true;
    group.add(mesh);
  });

  return {group, setBend(bend, sides = 0.05) {
    const place = shape.attributes.position;
    for (let row = 0, k = 0; row <= SHEET_ROWS; row += 1) {
      const {y, z} = bend(1 - row / SHEET_ROWS);
      for (let column = 0; column <= SHEET_COLUMNS; column += 1, k += 1) {
        const u = column / SHEET_COLUMNS - 0.5;
        place.setXYZ(k, u * wide, y, z + sides * 4 * u * u);
      }
    }
    place.needsUpdate = true;
    shape.computeVertexNormals();
  }};
}

// A letter folded twice: 0 folded shut, 1 lying open; the creases stay in the paper.
function foldLine(high, open) {
  const third = high / 3, top = mix(Math.PI * 0.985, 0.16, ease(clamp(open * 1.5 - 0.5))), low = mix(Math.PI * 0.97, 0.13, ease(clamp(open * 1.5)));

  return (v) => {
    const at = (v - 0.5) * high;
    if (Math.abs(at) <= third / 2) {
      return {y: at, z: 0.012 * Math.cos(at / third * Math.PI)};
    }
    const isTop = at > 0, turn = isTop ? top : low, far = Math.abs(at) - third / 2, round = 0.02 * Math.sin(clamp(turn / Math.PI) * Math.PI / 2), y = third / 2 + far * Math.cos(turn);

    return {y: isTop ? y : -y, z: far * Math.sin(turn) + round * clamp(far * 12) * (isTop ? 1.6 : 0.8)};
  };
}

// The side of an envelope with the stamp: no address on it, only the marks of the post.
function makeEnvelopeFront(seed, paper) {
  paintStamp(paper, STAMP_TONES[seed % STAMP_TONES.length]);
  const texture = toTexture(paper.canvas, true), sheet = makeSheet(ENVELOPE.wide, texture, texture);
  sheet.setBend((v) => ({y: (v - 0.5) * ENVELOPE.high, z: 0.02 + 0.012 * Math.sin(v * Math.PI)}), 0.035);

  return {group: sheet.group, setOpen() {}};
}

// The side with the flap: setOpen(part) folds it back, from 0 (shut) to 1.
function makeEnvelopeBack(paper) {
  const {wide, high, flap} = ENVELOPE, group = new THREE.Group(), x = wide / 2, y = high / 2, texture = toTexture(paper.canvas, true);
  texture.wrapS = texture.wrapT = THREE.MirroredRepeatWrapping;
  const cutPaper = (pointList, z, shade) => {
    const geometry = new THREE.ExtrudeGeometry(new THREE.Shape(pointList.map(([across, up]) => new THREE.Vector2(across, up))), {depth: 0.004, bevelEnabled: false}), uv = geometry.attributes.uv, place = geometry.attributes.position;
    for (let k = 0; k < uv.count; k += 1) {
      uv.setXY(k, place.getX(k) / wide + 0.5, place.getY(k) / high + 0.5);
    }
    const mesh = new THREE.Mesh(geometry, paperMaterial(texture, {color: shade}));
    mesh.position.z = z;
    mesh.castShadow = mesh.receiveShadow = true;
    return mesh;
  };
  group.add(cutPaper([[-x, -y], [x, -y], [x, y], [-x, y]], 0.004, "#cdbf9f"));                     // the back wall, seen inside
  group.add(cutPaper([[-x, -y], [-x, y], [-0.06, 0.02], [-0.06, -0.06]], 0.034, "#f7f0e2"), cutPaper([[x, -y], [x, y], [0.06, 0.02], [0.06, -0.06]], 0.036, "#fbf5e8"));
  group.add(cutPaper([[-x, -y], [x, -y], [0.1, 0.09], [0, 0.13], [-0.1, 0.09]], 0.042, "#ffffff"));
  const hinge = new THREE.Group();
  hinge.position.set(0, y, 0.05);
  hinge.add(cutPaper([[-x, 0], [x, 0], [0.12, -flap + 0.03], [0, -flap], [-0.12, -flap + 0.03]], 0, "#fffaf0"));
  group.add(hinge);

  return {group, setOpen(part) {
    hinge.rotation.x = -mix(0.012, Math.PI * 0.985, part);
    hinge.position.z = mix(0.05, 0.012, part);
  }};
}

export function makeEnvelope(seed, isFront = false) {
  const paper = paintPaper(ENVELOPE, ENVELOPE_TONES[seed % ENVELOPE_TONES.length], seed + 1);

  return isFront ? makeEnvelopeFront(seed, paper) : makeEnvelopeBack(paper);
}

// An envelope opens and a photo comes out of it and lies down over it. `move(time)` counts from the second the envelope comes.
export async function makePhoto(spec, seed) {
  const envelope = makeEnvelope(seed), map = toTexture(await paintPrint(spec), true), back = toTexture(paintPaper(PRINT, "#e8dfca", 4).canvas, true), group = new THREE.Group();
  const print = makeSheet(PRINT.wide, map, back, new THREE.MeshPhysicalMaterial({map, roughness: 0.5, clearcoat: 0.35, clearcoatRoughness: 0.3, envMapIntensity: 0.9}));
  group.add(envelope.group, print.group);
  envelope.group.position.set(0, ENVELOPE.y, 0);

  return {group, corners: print.group, half: [PRINT.wide / 2, PRINT.high / 2], move(time) {
    const out = ease(share(time, 0.8, 1.55)), down = ease(share(time, 1.35, 2.0)), lift = Math.sin(Math.PI * share(time, 1.2, 2.0));
    envelope.setOpen(ease(share(time, 0.45, 0.95)));
    print.group.position.set(0.02 * down, mix(-0.86, 0.62, out) - 0.32 * down, 0.018 + 0.34 * lift + 0.055 * down);
    print.group.rotation.set(0.12 * lift, 0, mix(0, -0.035, down));
    print.group.visible = out > 0;
    const bottom = ENVELOPE.y - ENVELOPE.high / 2 + 0.05 - print.group.position.y;                  // the envelope's lower edge, seen from the print
    print.setBend((v) => {
      const at = (v - 0.5) * PRINT.high;
      if (out < 1 && at < bottom) {
        return {y: 2 * bottom - at, z: -0.0165};                                                     // what the envelope cannot hold lies folded under it
      }
      const over = 0.06 * (1 - down) * ease(clamp((at - bottom - ENVELOPE.high + 0.2) / 0.2));       // it bends up over the open flap

      return {y: at, z: over + 0.03 * down * (2 * v - 1) ** 2 + 0.1 * lift * Math.sin(v * Math.PI)};
    }, out < 1 ? 0 : 0.012 + 0.05 * down);
  }};
}

// A letter or a telegram with words. spec: {kind: "letter" | "telegram", textList, momentList?, src?, faceList?, isOpen?}; with no moments the words
// come up once the paper lies open.
export async function makeWrittenPaper(spec, seed, tool) {
  const isWire = spec.kind === "telegram", size = isWire ? WIRE : LETTER, paper = paintPaper(size, isWire ? WIRE_TONE : PAPER_TONE, seed + 11);
  if (isWire) {
    paintWireHead(paper);
  } else if (spec.src) {
    await paintPortrait(paper, spec);
  }
  const count = spec.textList.length, momentList = spec.momentList || spec.textList.map((_, k) => ({from: PRINTED.after + PRINTED.seconds * k / count}));
  const writing = makeWriting(paper, spec.textList, momentList, isWire ? WIRE_WORDS : spec.src ? HEADED_WORDS : LETTER_WORDS, tool);
  const sheet = makeSheet(size.wide, writing.texture, toTexture(paintPaper(size, BACK_TONE, 5).canvas, true));
  sheet.group.position.z = 0.02;
  // the words where they stand on the sheet, in the desk's measure
  const wordList = writing.wordList.map((word) => ({...word, left: (word.x / paper.canvas.width - 0.5) * size.wide, base: (0.5 - word.y / paper.canvas.height) * size.high, roomWidth: word.width / paper.canvas.width * size.wide}));

  return {group: sheet.group, corners: sheet.group, half: [size.wide / 2, size.high / 2], wordList, move(time) {
    const open = spec.isOpen ? 1 : share(time, 0.5, 1.35);
    sheet.setBend(foldLine(size.high, open), 0.05 * open + 0.01);
    writing.write(time);
  }};
}
