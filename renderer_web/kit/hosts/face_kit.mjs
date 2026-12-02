// The face kit: builds a character's head from its description (head shape, skin, eyes, hair, accessory) and poses
// its face from a set of numbers (brows, lids, mouth, cheeks). Everything is built in code, so the kit holds no
// downloaded file. The head is made in "head units": the skull is 2 units tall, centred on the origin, +y up, +z the
// way the face looks, +x the character's own left. The caller scales the head group to metres.
//
// The face has three layers:
//   1. the head surface: a sphere pushed into a skull, a jaw, eye sockets, a nose, cheeks and a chin;
//   2. 3D eyes: an eyeball that turns to look at a point, a catchlight that stays put, and an upper and a lower lid
//      that open, close, squint and tilt;
//   3. a painted layer just above the skin: brows, mouth, lips, teeth, cheeks and freckles, drawn on a canvas from
//      the face numbers and redrawn only when they change.
// Nothing in it reads the clock or a random source: the same numbers always give the same face.

import * as THREE from "three";
import * as BufferGeometryUtils from "three/addons/utils/BufferGeometryUtils.js";

const PAINT_SIZE = 1024;                     // pixels a side of the painted layer's canvas
const PAINT_BOX = {left: -0.8, right: 0.8, top: 0.6, bottom: -1.0};   // the head units the canvas covers, seen from the front
const PAINT_LIFT = 0.004;                    // the painted layer floats this far above the skin, in head units
const MOUTH_Y = -0.53;
const BROW_Y = 0.25;

export const FACE_DEFAULTS = {
  browInnerL: 0, browOuterL: 0, browInnerR: 0, browOuterR: 0, browSqueeze: 0, browArch: 0,
  lidOpenL: 1, lidOpenR: 1, lidLower: 0, lidTilt: 0,
  mouthWidth: 1, cornerL: 0, cornerR: 0, mouthOpen: 0, mouthRound: 0, teeth: 0, mouthShift: 0, lipPress: 0,
  cheek: 0, headPitch: 0, headTilt: 0, headYaw: 0, gazeYaw: 0, gazePitch: 0,
};

// Each feeling as the face numbers that differ from neutral. Brow and corner values are in head units (+ is up),
// lid values are shares of a normal open lid, head and gaze values are radians (+ pitch looks down for the head,
// up for the gaze).
export const EXPRESSION_DICT = {
  neutral: {},
  happy: {browInnerL: 0.035, browInnerR: 0.035, browOuterL: 0.02, browOuterR: 0.02, lidOpenL: 0.92, lidOpenR: 0.92,
          lidLower: 0.6, mouthWidth: 1.14, cornerL: 0.07, cornerR: 0.07, mouthOpen: 0.055, teeth: 1, cheek: 1,
          headPitch: -0.04, headTilt: 0.05},
  sad: {browInnerL: 0.085, browInnerR: 0.085, browOuterL: -0.04, browOuterR: -0.04, browSqueeze: 0.012,
        browArch: -0.045, lidOpenL: 0.72, lidOpenR: 0.72, lidTilt: -0.2, mouthWidth: 0.88, cornerL: -0.06, cornerR: -0.06, lipPress: 0.35,
        headPitch: 0.13, gazePitch: -0.14},
  surprised: {browInnerL: 0.12, browInnerR: 0.12, browOuterL: 0.1, browOuterR: 0.1, browArch: 0.02,
              lidOpenL: 1.4, lidOpenR: 1.4,
              lidLower: -0.15, mouthWidth: 0.72, mouthOpen: 0.15, mouthRound: 0.9, teeth: 0.35, headPitch: -0.08},
  thinking: {browInnerL: 0.06, browOuterL: 0.085, browInnerR: -0.035, browOuterR: -0.01, browSqueeze: 0.012,
             lidOpenL: 1.0, lidOpenR: 0.8, lidLower: 0.15, mouthWidth: 0.78, cornerL: -0.012, cornerR: 0.022,
             mouthShift: 0.05, lipPress: 0.65, gazeYaw: 0.28, gazePitch: 0.24, headTilt: -0.11, headPitch: -0.05},
  doubtful: {browInnerL: 0.05, browOuterL: 0.075, browInnerR: -0.04, browOuterR: -0.02, lidOpenL: 0.86,
             lidOpenR: 0.8, lidLower: 0.2, mouthWidth: 0.86, cornerL: -0.035, cornerR: 0.018, mouthShift: -0.03,
             lipPress: 0.55, headTilt: 0.09, headPitch: 0.03, gazeYaw: -0.12},
  angry: {browInnerL: -0.085, browInnerR: -0.085, browOuterL: 0.045, browOuterR: 0.045, browSqueeze: 0.035,
          browArch: -0.04, lidOpenL: 0.82, lidOpenR: 0.82, lidTilt: 0.3, lidLower: 0.35, mouthWidth: 0.88,
          cornerL: -0.05, cornerR: -0.05, lipPress: 0.8, headPitch: 0.08},
};

// Mouth shapes a talking mouth moves through, added on top of the feeling's own mouth.
export const VISEME_DICT = {
  closed: {mouthOpen: 0, mouthWidth: 0, mouthRound: 0},
  ah: {mouthOpen: 0.11, mouthWidth: 0.02, mouthRound: 0.1},
  ee: {mouthOpen: 0.045, mouthWidth: 0.16, mouthRound: 0},
  oh: {mouthOpen: 0.085, mouthWidth: -0.18, mouthRound: 0.85},
  eh: {mouthOpen: 0.07, mouthWidth: 0.08, mouthRound: 0.15},
};

function smoothStep(edge0, edge1, value) {
  const share = Math.min(1, Math.max(0, (value - edge0) / (edge1 - edge0)));
  return share * share * (3 - 2 * share);
}

function gauss(dx, dy, sigmaX, sigmaY) {
  return Math.exp(-(dx * dx) / (2 * sigmaX * sigmaX) - (dy * dy) / (2 * sigmaY * sigmaY));
}

export function makeRandom(seed) {
  // mulberry32: the same seed always gives the same numbers
  let state = seed >>> 0;
  return function nextRandom() {
    state = (state + 0x6d2b79f5) >>> 0;
    let mixed = state;
    mixed = Math.imul(mixed ^ (mixed >>> 15), mixed | 1);
    mixed ^= mixed + Math.imul(mixed ^ (mixed >>> 7), mixed | 61);
    return ((mixed ^ (mixed >>> 14)) >>> 0) / 4294967296;
  };
}

// ---------------------------------------------------------------------------------------------------------------
// 1. The head surface

export function calculateSkullPoint(direction, shape) {
  // A point of the skull without the face's features, for a direction from the head's centre. The hair is built on
  // this surface, so it never follows the nose or the eye sockets.
  let x = direction.x * shape.width;
  const y = direction.y < 0 ? direction.y * shape.lower_face : direction.y;     // a shorter face below the eyes
  let z = direction.z * shape.depth;
  if (y < 0) {
    const below = -y;
    x *= 1 - shape.jaw_taper * below * below;                       // the jaw narrows toward the chin
    z *= z < 0 ? 1 - 0.42 * below : 1 - 0.1 * below * below;       // the back of the head tucks in above the neck
  } else if (z < 0) {
    z *= 1 + 0.07 * y;                                               // a rounder back of the cranium
  }
  // A sphere's front curves back below the eyes, so the mouth and chin would face the floor and sit in shade. The
  // front of the lower face is brought forward to a gentler curve (depth times 1 - 0.22 y squared), most at the
  // middle of the face and none at the sides, fading out under the chin so the jaw keeps an underside.
  if (direction.y < 0 && direction.z > 0) {
    const ring = Math.sqrt(Math.max(1e-6, 1 - direction.y * direction.y));
    const frontShare = Math.pow(Math.min(1, direction.z / ring), 1.5);
    const gentle = shape.depth * ((1 - 0.22 * direction.y * direction.y) - ring);
    z += frontShare * gentle * smoothStep(-1.0, -0.8, direction.y);
  }
  z += shape.chin_forward * smoothStep(-0.45, -1.0, y);              // the chin sits in front of the neck
  return new THREE.Vector3(x, y, z);
}

function calculateFeatureLift(x, y, shape) {
  // How far the face's features push the skin forward (+) or in (-) at a point seen from the front.
  let lift = 0;

  // 1. Eye sockets, so the eyeballs sit in the head.
  for (const side of [1, -1]) {
    lift -= shape.socket_depth * gauss(x - side * shape.eye_spacing, y - shape.eye_y, shape.socket_width,
                                       shape.socket_height);
  }

  // 2. A soft brow ridge and cheekbones.
  lift += 0.03 * gauss(Math.abs(x) - 0.27, y - 0.17, 0.16, 0.05);
  for (const side of [1, -1]) {
    lift += shape.cheek_fullness * gauss(x - side * 0.38, y + 0.24, 0.14, 0.12);
  }

  // 3. The nose: a ridge from the bridge to the tip, a round tip, and two wings beside it.
  const noseTop = shape.eye_y + 0.02;
  const noseTip = shape.nose_tip_y;
  const along = Math.min(1, Math.max(0, (noseTop - y) / (noseTop - noseTip)));
  const ridgeHeight = 0.035 + (shape.nose_length - 0.035) * Math.pow(along, 1.6);
  const pastTip = Math.max(0, noseTip - y);
  const aboveTop = Math.max(0, y - noseTop);
  lift += ridgeHeight * Math.exp(-(x * x) / (2 * shape.nose_width * shape.nose_width))
          * Math.exp(-(pastTip * pastTip) / (2 * 0.035 * 0.035)) * Math.exp(-(aboveTop * aboveTop) / (2 * 0.05 * 0.05));
  lift += shape.nose_tip * gauss(x, y - noseTip - 0.01, shape.nose_width * 1.15, 0.055);
  for (const side of [1, -1]) {
    lift += shape.nose_tip * 0.3 * gauss(x - side * shape.nose_width * 1.2, y - noseTip + 0.01, 0.045, 0.04);
  }

  // 4. The mouth's volume, the two lips, and the chin.
  const mouthY = shape.mouth_y ?? MOUTH_Y;
  lift += 0.055 * gauss(x, y - mouthY, 0.24, 0.15);
  lift += shape.lip_volume * gauss(x, y - mouthY - 0.035, 0.13, 0.025);
  lift += shape.lip_volume * 1.2 * gauss(x, y - mouthY + 0.055, 0.11, 0.03);
  lift -= 0.012 * gauss(x, y - mouthY + 0.12, 0.1, 0.03);            // the dip under the lower lip
  lift += shape.chin_bump * gauss(x, y + 0.82, 0.13, 0.08);
  return lift;
}

function buildHeadGeometry(shape) {
  // A sphere pushed into the head's shape; the seam's twin vertices are merged so the shading has no line.
  const sphere = new THREE.SphereGeometry(1, 180, 140);
  sphere.deleteAttribute("normal");
  sphere.deleteAttribute("uv");
  const merged = BufferGeometryUtils.mergeVertices(sphere, 1e-5);
  const position = merged.getAttribute("position");
  const direction = new THREE.Vector3();
  for (let index = 0; index < position.count; index += 1) {
    direction.fromBufferAttribute(position, index).normalize();
    const point = calculateSkullPoint(direction, shape);
    point.z += smoothStep(0.05, 0.55, direction.z) * calculateFeatureLift(point.x, point.y, shape);
    position.setXYZ(index, point.x, point.y, point.z);
  }
  merged.computeVertexNormals();
  return merged;
}

function buildPaintGeometry(headGeometry) {
  // The painted layer: the head's front, lifted a little off the skin, its canvas laid on it from the front.
  const position = headGeometry.getAttribute("position");
  const normal = headGeometry.getAttribute("normal");
  const index = headGeometry.getIndex();
  const keptIndexList = [];
  for (let face = 0; face < index.count; face += 3) {
    const corners = [index.getX(face), index.getX(face + 1), index.getX(face + 2)];
    if (corners.every((corner) => position.getZ(corner) > 0.12 && position.getY(corner) > PAINT_BOX.bottom
                                  && position.getY(corner) < PAINT_BOX.top)) {
      keptIndexList.push(...corners);
    }
  }
  const liftedArray = new Float32Array(position.count * 3);
  const uvArray = new Float32Array(position.count * 2);
  for (let vertex = 0; vertex < position.count; vertex += 1) {
    const x = position.getX(vertex);
    const y = position.getY(vertex);
    liftedArray[vertex * 3] = x + normal.getX(vertex) * PAINT_LIFT;
    liftedArray[vertex * 3 + 1] = y + normal.getY(vertex) * PAINT_LIFT;
    liftedArray[vertex * 3 + 2] = position.getZ(vertex) + normal.getZ(vertex) * PAINT_LIFT;
    uvArray[vertex * 2] = (x - PAINT_BOX.left) / (PAINT_BOX.right - PAINT_BOX.left);
    uvArray[vertex * 2 + 1] = (y - PAINT_BOX.bottom) / (PAINT_BOX.top - PAINT_BOX.bottom);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(liftedArray, 3));
  geometry.setAttribute("normal", normal.clone());
  geometry.setAttribute("uv", new THREE.BufferAttribute(uvArray, 2));
  geometry.setIndex(keptIndexList);
  return geometry;
}

function calculateHeadSurfacePoint(x, y, shape) {
  // The skin's front point at (x, y), found by walking the front directions; used to seat eyes, ears and glasses.
  let best = null;
  for (let step = 0; step < 60; step += 1) {
    const guess = best ? best.direction : new THREE.Vector3(x / shape.width, y, 0.6).normalize();
    const point = calculateSkullPoint(guess, shape);
    point.z += smoothStep(0.05, 0.55, guess.z) * calculateFeatureLift(point.x, point.y, shape);
    const corrected = new THREE.Vector3(guess.x + (x - point.x) * 0.8, guess.y + (y - point.y) * 0.8, guess.z);
    corrected.z = Math.sqrt(Math.max(0.01, 1 - corrected.x * corrected.x - corrected.y * corrected.y));
    best = {direction: corrected.normalize(), point};
  }
  return best.point;
}

// ---------------------------------------------------------------------------------------------------------------
// 2. The eyes

function buildIrisTexture(eyeLook) {
  // The eyeball's picture, laid round the sphere: white, the iris and pupil facing +z (a quarter of the way along
  // the canvas, half way down).
  const canvas = document.createElement("canvas");
  canvas.width = 1024;
  canvas.height = 512;
  const context = canvas.getContext("2d");
  const white = context.createLinearGradient(0, 0, 0, 512);
  white.addColorStop(0, "#d9d2cb");
  white.addColorStop(0.5, "#f6f2ec");
  white.addColorStop(1, "#e2dbd3");
  context.fillStyle = white;
  context.fillRect(0, 0, 1024, 512);
  const centreX = 256;
  const centreY = 256;
  const irisRadius = (eyeLook.iris_degrees / 360) * 1024;
  const iris = context.createRadialGradient(centreX, centreY, irisRadius * 0.2, centreX, centreY, irisRadius);
  iris.addColorStop(0, eyeLook.iris_inner);
  iris.addColorStop(0.75, eyeLook.iris_outer);
  iris.addColorStop(0.93, eyeLook.iris_outer);
  iris.addColorStop(1, eyeLook.limbal);
  context.fillStyle = iris;
  context.beginPath();
  context.arc(centreX, centreY, irisRadius, 0, Math.PI * 2);
  context.fill();
  const random = makeRandom(eyeLook.seed);
  context.lineWidth = 1.6;
  for (let stroke = 0; stroke < 140; stroke += 1) {
    const angle = random() * Math.PI * 2;
    const inner = irisRadius * (0.35 + random() * 0.1);
    const outer = irisRadius * (0.7 + random() * 0.25);
    context.strokeStyle = random() > 0.5 ? "rgba(255, 240, 220, 0.16)" : "rgba(0, 0, 0, 0.18)";
    context.beginPath();
    context.moveTo(centreX + Math.cos(angle) * inner, centreY + Math.sin(angle) * inner);
    context.lineTo(centreX + Math.cos(angle) * outer, centreY + Math.sin(angle) * outer);
    context.stroke();
  }
  context.fillStyle = "#0d0b0c";
  context.beginPath();
  context.arc(centreX, centreY, irisRadius * eyeLook.pupil_share, 0, Math.PI * 2);
  context.fill();
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.anisotropy = 4;
  return texture;
}

function buildLidGeometry(radius, isUpper, lashColour, skinColour, lashWidth) {
  // Half a sphere round the eyeball: the upper lid covers the top half, the lower lid the bottom half, each turning
  // about the eye's side-to-side axis. The rows at the lid's edge are coloured as lashes (upper) or a soft line.
  const geometry = new THREE.SphereGeometry(radius, 48, 28, 0, Math.PI * 2, isUpper ? 0 : Math.PI / 2, Math.PI / 2);
  const position = geometry.getAttribute("position");
  const colourArray = new Float32Array(position.count * 3);
  const skin = new THREE.Color(skinColour);
  const lash = new THREE.Color(lashColour);
  const colour = new THREE.Color();
  for (let vertex = 0; vertex < position.count; vertex += 1) {
    const polar = Math.acos(THREE.MathUtils.clamp(position.getY(vertex) / radius, -1, 1));
    const fromEdge = Math.abs(polar - Math.PI / 2);
    const lashShare = isUpper ? 1 - smoothStep(lashWidth * 0.6, lashWidth, fromEdge)
                              : 0.35 * (1 - smoothStep(0.02, 0.07, fromEdge));
    colour.copy(skin).lerp(lash, lashShare);
    colour.toArray(colourArray, vertex * 3);
  }
  geometry.setAttribute("color", new THREE.BufferAttribute(colourArray, 3));
  return geometry;
}

function buildEye(side, shape, look, skinMaterialOptions) {
  // One eye: a pivot at the eyeball's centre holding the eyeball (it turns to look) and the two lids (they turn to
  // open and close), and a catchlight that never turns.
  const radius = shape.eye_radius;
  const surface = calculateHeadSurfacePoint(side * shape.eye_spacing, shape.eye_y, {...shape, socket_depth: 0});
  const centre = new THREE.Vector3(side * shape.eye_spacing, shape.eye_y, surface.z - radius * shape.eye_set_back);
  const holder = new THREE.Group();
  holder.position.copy(centre);
  holder.rotation.y = side * shape.eye_splay;                  // the eyes sit on a round head, turned a little out

  const eyeball = new THREE.Mesh(new THREE.SphereGeometry(radius, 48, 32),
                                 new THREE.MeshPhysicalMaterial({map: buildIrisTexture({...look.eyes, seed: 7 + side}),
                                                                 roughness: 0.35, clearcoat: 1,
                                                                 clearcoatRoughness: 0.08}));
  const gaze = new THREE.Group();
  gaze.add(eyeball);
  holder.add(gaze);

  const catchlight = new THREE.Mesh(new THREE.SphereGeometry(radius * 0.085, 12, 8),
                                    new THREE.MeshBasicMaterial({color: "#ffffff", transparent: true, opacity: 0.92}));
  catchlight.position.copy(new THREE.Vector3(-0.42, 0.42, 1).normalize().multiplyScalar(radius * 1.0));
  holder.add(catchlight);

  const lidMaterial = new THREE.MeshPhysicalMaterial({...skinMaterialOptions, color: "#ffffff", vertexColors: true});
  const upperLid = new THREE.Mesh(buildLidGeometry(radius * 1.06, true, look.lash_colour, look.skin,
                                                   look.lash_width ?? 0.13), lidMaterial);
  const lowerLid = new THREE.Mesh(buildLidGeometry(radius * 1.045, false, look.lash_colour, look.skin, 0.1),
                                  lidMaterial);
  upperLid.rotation.order = "ZXY";
  lowerLid.rotation.order = "ZXY";
  holder.add(upperLid, lowerLid);
  return {side, holder, gaze, upperLid, lowerLid};
}

// ---------------------------------------------------------------------------------------------------------------
// 3. The painted layer: brows, mouth, cheeks, freckles

function toCanvasX(x) {
  return (x - PAINT_BOX.left) / (PAINT_BOX.right - PAINT_BOX.left) * PAINT_SIZE;
}

function toCanvasY(y) {
  return (PAINT_BOX.top - y) / (PAINT_BOX.top - PAINT_BOX.bottom) * PAINT_SIZE;
}

function toCanvasLength(length) {
  return length / (PAINT_BOX.right - PAINT_BOX.left) * PAINT_SIZE;
}

function drawBrow(context, side, face, look) {
  // A brow is a tapered stroke along a curve from its inner end to its outer end, thick at the inner end.
  const brow = look.brows;
  const isLeft = side > 0;
  const inner = isLeft ? face.browInnerL : face.browInnerR;
  const outer = isLeft ? face.browOuterL : face.browOuterR;
  const innerPoint = [side * (brow.inner_x - face.browSqueeze), BROW_Y + brow.lift + inner - 0.01];
  const outerPoint = [side * brow.outer_x, BROW_Y + brow.lift - 0.035 + outer];
  const middlePoint = [side * (brow.inner_x + brow.outer_x) * 0.48,
                       BROW_Y + brow.lift + Math.max(0, brow.arch + face.browArch) + (inner + outer) * 0.55];
  const sampleCount = 24;
  const upperList = [];
  const lowerList = [];
  for (let sample = 0; sample <= sampleCount; sample += 1) {
    const t = sample / sampleCount;
    const point = [0, 1].map((axis) => (1 - t) * (1 - t) * innerPoint[axis] + 2 * (1 - t) * t * middlePoint[axis]
                                       + t * t * outerPoint[axis]);
    const tangent = [0, 1].map((axis) => 2 * (1 - t) * (middlePoint[axis] - innerPoint[axis])
                                         + 2 * t * (outerPoint[axis] - middlePoint[axis]));
    const length = Math.hypot(tangent[0], tangent[1]);
    const normal = [-tangent[1] / length, tangent[0] / length];
    const width = (brow.inner_width + (brow.outer_width - brow.inner_width) * Math.pow(t, 0.8))
                  * (t < 0.08 ? 0.75 + t * 3.1 : 1);
    const flip = normal[1] < 0 ? -1 : 1;                       // keep "upper" pointing up on both sides
    upperList.push([point[0] + normal[0] * flip * width * 0.5, point[1] + normal[1] * flip * width * 0.5]);
    lowerList.push([point[0] - normal[0] * flip * width * 0.5, point[1] - normal[1] * flip * width * 0.5]);
  }
  context.fillStyle = brow.colour;
  context.beginPath();
  context.moveTo(toCanvasX(upperList[0][0]), toCanvasY(upperList[0][1]));
  upperList.forEach(([x, y]) => context.lineTo(toCanvasX(x), toCanvasY(y)));
  [...lowerList].reverse().forEach(([x, y]) => context.lineTo(toCanvasX(x), toCanvasY(y)));
  context.closePath();
  context.fill();
}

function drawMouth(context, face, look) {
  // The mouth: two corners, a line between them (closed) or an opening (open) with teeth and tongue, and the two
  // lips round it. The corners lift for a smile and drop for a frown, each on its own.
  const mouth = look.mouth;
  const width = mouth.width * Math.max(0.4, face.mouthWidth) * (1 - 0.35 * face.mouthRound);
  const centreX = face.mouthShift;
  const centreY = look.head.mouth_y ?? MOUTH_Y;
  const open = Math.max(0, face.mouthOpen);
  const round = face.mouthRound;
  const leftCorner = [centreX + width / 2, centreY + face.cornerL];
  const rightCorner = [centreX - width / 2, centreY + face.cornerR];
  const smile = (face.cornerL + face.cornerR) / 2;
  const topY = centreY + open * (0.28 + 0.2 * round) - smile * 0.15;
  const bottomY = centreY - open * (0.95 + 0.15 * round) - Math.max(0, smile) * 0.55;
  const spread = 0.28 - 0.12 * round;
  const topControlList = [[centreX - width * spread, topY], [centreX + width * spread, topY]];
  const bottomControlList = [[centreX + width * (spread + 0.05), bottomY], [centreX - width * (spread + 0.05), bottomY]];
  const toPoint = ([x, y]) => [toCanvasX(x), toCanvasY(y)];
  const tracePath = (path) => {
    path.moveTo(...toPoint(rightCorner));
    path.bezierCurveTo(...toPoint(topControlList[0]), ...toPoint(topControlList[1]), ...toPoint(leftCorner));
    path.bezierCurveTo(...toPoint(bottomControlList[0]), ...toPoint(bottomControlList[1]), ...toPoint(rightCorner));
  };

  // 1. The lips: an upper lip with a soft bow above the line, a fuller lower lip under it.
  const lipThickness = mouth.lip_thickness * (1 - 0.45 * face.lipPress);
  const upperLipY = topY + lipThickness * 0.85;
  const lowerLipY = bottomY - lipThickness * 1.15;
  context.fillStyle = mouth.lip_colour;
  context.beginPath();
  context.moveTo(...toPoint(rightCorner));
  context.bezierCurveTo(...toPoint([centreX - width * 0.32, upperLipY + 0.002]),
                        ...toPoint([centreX - width * 0.12, upperLipY + 0.01]),
                        ...toPoint([centreX, upperLipY - 0.006 * mouth.bow]));
  context.bezierCurveTo(...toPoint([centreX + width * 0.12, upperLipY + 0.01]),
                        ...toPoint([centreX + width * 0.32, upperLipY + 0.002]), ...toPoint(leftCorner));
  context.bezierCurveTo(...toPoint([centreX + width * 0.32, lowerLipY - 0.004]),
                        ...toPoint([centreX - width * 0.32, lowerLipY - 0.004]), ...toPoint(rightCorner));
  context.closePath();
  context.fill();

  // 2. The opening: dark inside, upper teeth, a tongue; or, when closed, a line with soft ends.
  if (open > 0.012) {
    const opening = new Path2D();
    tracePath(opening);
    context.fillStyle = mouth.inside_colour;
    context.fill(opening);
    context.save();
    context.clip(opening);
    if (face.teeth > 0.02) {
      context.fillStyle = `rgba(246, 242, 234, ${Math.min(1, face.teeth)})`;
      context.fillRect(toCanvasX(centreX - width * 0.45), toCanvasY(topY + 0.03),
                       toCanvasLength(width * 0.9), toCanvasLength(0.03 + 0.04 * face.teeth));
    }
    context.fillStyle = mouth.tongue_colour;
    context.beginPath();
    context.ellipse(toCanvasX(centreX), toCanvasY(bottomY + 0.01), toCanvasLength(width * 0.3),
                    toCanvasLength(0.05), 0, 0, Math.PI * 2);
    context.fill();
    context.restore();
    context.strokeStyle = mouth.line_colour;
    context.lineWidth = toCanvasLength(0.006);
    context.stroke(opening);
  } else {
    context.strokeStyle = mouth.line_colour;
    context.lineCap = "round";
    context.lineWidth = toCanvasLength(mouth.line_width ?? 0.011);
    context.beginPath();
    context.moveTo(...toPoint(rightCorner));
    context.bezierCurveTo(...toPoint([centreX - width * 0.25, centreY - smile * 0.2]),
                          ...toPoint([centreX + width * 0.25, centreY - smile * 0.2]), ...toPoint(leftCorner));
    context.stroke();
  }

  // 3. Small creases at the corners when the mouth smiles.
  if (smile > 0.02) {
    context.strokeStyle = `rgba(80, 40, 30, ${Math.min(0.35, smile * 4)})`;
    context.lineWidth = toCanvasLength(0.007);
    for (const corner of [leftCorner, rightCorner]) {
      const side = corner === leftCorner ? 1 : -1;
      context.beginPath();
      context.arc(toCanvasX(corner[0] + side * 0.02), toCanvasY(corner[1] + 0.005), toCanvasLength(0.03),
                  side > 0 ? -0.9 : Math.PI - 0.6, side > 0 ? 0.6 : Math.PI + 0.9);
      context.stroke();
    }
  }
}

function drawFace(context, face, look) {
  context.clearRect(0, 0, PAINT_SIZE, PAINT_SIZE);

  // 1. Cheeks: a warm blush that grows with a smile.
  for (const side of [1, -1]) {
    const gradient = context.createRadialGradient(toCanvasX(side * 0.4), toCanvasY(-0.27), 0, toCanvasX(side * 0.4),
                                                  toCanvasY(-0.27), toCanvasLength(0.2));
    const strength = look.blush_strength * (0.6 + 0.6 * face.cheek);
    gradient.addColorStop(0, `rgba(${look.blush_rgb}, ${strength})`);
    gradient.addColorStop(1, `rgba(${look.blush_rgb}, 0)`);
    context.fillStyle = gradient;
    context.fillRect(0, 0, PAINT_SIZE, PAINT_SIZE);
  }

  // 2. Freckles, scattered the same way every time.
  if (look.freckles) {
    const random = makeRandom(look.freckles.seed);
    for (let dot = 0; dot < look.freckles.count; dot += 1) {
      const x = (random() - 0.5) * 0.9;
      const y = -0.12 - random() * 0.3 + Math.abs(x) * 0.15;
      if (Math.abs(x) < 0.06 && y > -0.2) {
        continue;
      }
      context.fillStyle = `rgba(${look.freckles.rgb}, ${0.25 + random() * 0.3})`;
      context.beginPath();
      context.arc(toCanvasX(x), toCanvasY(y), toCanvasLength(0.004 + random() * 0.006), 0, Math.PI * 2);
      context.fill();
    }
  }

  // 3. A soft crease above each eye, and an eyeliner flick at the outer corner when the look has one.
  const shape = look.head;
  for (const side of [1, -1]) {
    const eyeX = side * shape.eye_spacing;
    const radius = shape.eye_radius;
    context.strokeStyle = "rgba(70, 35, 25, 0.22)";
    context.lineWidth = toCanvasLength(0.008);
    context.beginPath();
    context.moveTo(toCanvasX(eyeX - side * radius * 0.75), toCanvasY(shape.eye_y + radius * 0.95));
    context.quadraticCurveTo(toCanvasX(eyeX + side * radius * 0.1), toCanvasY(shape.eye_y + radius * 1.45),
                             toCanvasX(eyeX + side * radius * 1.05), toCanvasY(shape.eye_y + radius * 0.85));
    context.stroke();
    if (look.eyeliner) {
      context.fillStyle = look.lash_colour;
      context.beginPath();
      context.moveTo(toCanvasX(eyeX + side * radius * 0.78), toCanvasY(shape.eye_y + radius * 0.42));
      context.quadraticCurveTo(toCanvasX(eyeX + side * radius * 1.12), toCanvasY(shape.eye_y + radius * 0.42),
                               toCanvasX(eyeX + side * radius * (0.95 + look.eyeliner)),
                               toCanvasY(shape.eye_y + radius * 0.78));
      context.quadraticCurveTo(toCanvasX(eyeX + side * radius * 1.0), toCanvasY(shape.eye_y + radius * 0.6),
                               toCanvasX(eyeX + side * radius * 0.74), toCanvasY(shape.eye_y + radius * 0.62));
      context.closePath();
      context.fill();
    }
  }

  // 4. Brows and mouth.
  drawBrow(context, 1, face, look);
  drawBrow(context, -1, face, look);
  drawMouth(context, face, look);
}

// ---------------------------------------------------------------------------------------------------------------
// 4. Hair, ears and accessories

function buildHairShell(shape, hair, columnCount, rowCount, calculateEdgePolar, calculateOuterPoint) {
  // A hair volume: for every direction round the head (a column), an outer surface from the crown down to the hair's
  // edge at that column, a rim, and an inner surface back up, so the hair has a thickness when seen from below.
  const random = makeRandom(hair.seed);
  const streakList = Array.from({length: columnCount + 1}, () => 0.82 + random() * 0.32);
  streakList[columnCount] = streakList[0];
  const base = new THREE.Color(hair.colour);
  const dark = new THREE.Color(hair.colour).multiplyScalar(0.55);
  const positionList = [];
  const colourList = [];
  const uvList = [];
  const profileLength = rowCount * 2 + 2;
  for (let column = 0; column <= columnCount; column += 1) {
    const azimuth = (column / columnCount) * Math.PI * 2;
    const edgePolar = calculateEdgePolar(azimuth);
    for (let row = 0; row < profileLength; row += 1) {
      const isOuter = row <= rowCount;
      const t = isOuter ? row / rowCount : (profileLength - 1 - row) / rowCount;
      const polar = Math.max(0.0001, t * edgePolar);
      const direction = new THREE.Vector3(Math.sin(polar) * Math.sin(azimuth), Math.cos(polar),
                                          Math.sin(polar) * Math.cos(azimuth));
      const point = calculateOuterPoint(direction, polar, azimuth, t, isOuter);
      positionList.push(point.x, point.y, point.z);
      const colour = isOuter ? base.clone().multiplyScalar(streakList[column] * (0.92 + 0.12 * (1 - t))) : dark;
      colourList.push(colour.r, colour.g, colour.b);
      uvList.push(column / columnCount, isOuter ? 1 - t : 0);
    }
  }
  const indexList = [];
  for (let column = 0; column < columnCount; column += 1) {
    for (let row = 0; row < profileLength - 1; row += 1) {
      const a = column * profileLength + row;
      const b = (column + 1) * profileLength + row;
      indexList.push(a, b, a + 1, b, b + 1, a + 1);
    }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(positionList, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colourList, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uvList, 2));
  geometry.setIndex(indexList);
  geometry.computeVertexNormals();
  return geometry;
}

function buildStrandTexture(seed) {
  // Fine strands running from the crown to the ends: thin light and dark lines, laid round the hair 6 times.
  const canvas = document.createElement("canvas");
  canvas.width = 1024;
  canvas.height = 256;
  const context = canvas.getContext("2d");
  context.fillStyle = "#c8c8c8";
  context.fillRect(0, 0, 1024, 256);
  const random = makeRandom(seed);
  for (let strand = 0; strand < 900; strand += 1) {
    const x = random() * 1024;
    const shade = random() > 0.5 ? 255 : 70;
    context.strokeStyle = `rgba(${shade}, ${shade}, ${shade}, ${0.08 + random() * 0.16})`;
    context.lineWidth = 0.8 + random() * 2.2;
    context.beginPath();
    context.moveTo(x, 0);
    context.bezierCurveTo(x + (random() - 0.5) * 14, 90, x + (random() - 0.5) * 14, 170, x + (random() - 0.5) * 10, 256);
    context.stroke();
  }
  const texture = new THREE.CanvasTexture(canvas);
  texture.colorSpace = THREE.SRGBColorSpace;
  texture.wrapS = THREE.RepeatWrapping;
  texture.repeat.set(6, 1);
  texture.anisotropy = 8;
  return texture;
}

function buildBobHair(shape, hair) {
  // A chin-length bob with a side-swept fringe: the hair follows the skull to just under its widest line, then falls
  // straight, tucks in at the ends, and leaves a window for the face.
  const faceWindow = hair.face_window;
  function calculateEdgePolar(azimuth) {
    const signedAzimuth = azimuth > Math.PI ? azimuth - Math.PI * 2 : azimuth;
    // the fringe's edge is cut in soft points and the ends are a little uneven, as cut hair is
    const fringePolar = hair.fringe_polar + hair.fringe_slant * (signedAzimuth / faceWindow)
                        + 0.022 * Math.abs(Math.sin(signedAzimuth * 7)) ** 1.5;
    const windowShare = smoothStep(faceWindow, faceWindow + 0.18, Math.abs(signedAzimuth));
    const backDrop = hair.length_polar + 0.06 * Math.cos(signedAzimuth)        // a touch longer at the front corners
                     + 0.012 * Math.sin(signedAzimuth * 17) + 0.007 * Math.sin(signedAzimuth * 29 + 1);
    return fringePolar + (backDrop - fringePolar) * windowShare;
  }
  function calculateOuterPoint(direction, polar, azimuth, t, isOuter) {
    const thickness = isOuter ? hair.thickness * (0.75 + 0.25 * Math.cos(polar)) + 0.02 : 0.02;
    const skull = calculateSkullPoint(direction, shape);
    const fallPolar = hair.fall_polar;
    let point = skull.clone().multiplyScalar(1 + thickness);
    if (polar > fallPolar) {
      const fallDirection = new THREE.Vector3(Math.sin(fallPolar) * Math.sin(azimuth), Math.cos(fallPolar),
                                              Math.sin(fallPolar) * Math.cos(azimuth));
      const fallPoint = calculateSkullPoint(fallDirection, shape).multiplyScalar(1 + thickness);
      const edgePolar = calculateEdgePolar(azimuth);
      const tuck = smoothStep(edgePolar - 0.22, edgePolar, polar);
      const flare = 1 + 0.05 * (polar - fallPolar) - (isOuter ? 0.05 : 0.02) * tuck;
      point = new THREE.Vector3(fallPoint.x * flare, skull.y, fallPoint.z * flare);
      point.z = Math.max(point.z, skull.z * (1 + thickness));
    }
    return point;
  }
  return buildHairShell(shape, hair, 220, 70, calculateEdgePolar, calculateOuterPoint);
}

function buildCurlyHair(shape, hair) {
  // Short curls: a thin cap over the scalp down to the hairline, and many round curls on it, fuller on top, with a few
  // falling over the forehead.
  function calculateHairlinePolar(azimuth) {
    const signedAzimuth = azimuth > Math.PI ? azimuth - Math.PI * 2 : azimuth;
    const sideShare = Math.abs(signedAzimuth) / Math.PI;
    const temple = hair.front_polar + (hair.side_polar - hair.front_polar) * smoothStep(0.15, 0.42, sideShare);
    const sideburn = 0.28 * gauss(sideShare - 0.43, 0, 0.035, 1);
    return temple + sideburn + (hair.back_polar - hair.side_polar) * smoothStep(0.5, 0.85, sideShare);
  }
  const cap = buildHairShell(shape, hair, 140, 40, calculateHairlinePolar,
                             // the cap swells with the curls on top, so no gap between curls shows a deep fold
                             (direction, polar, azimuth, t, isOuter) =>
                               calculateSkullPoint(direction, shape).multiplyScalar(
                                 isOuter ? 1.04 + hair.volume * 0.85 * Math.max(0, Math.cos(polar)) ** 2 : 1.012));

  const random = makeRandom(hair.seed);
  const curlList = [];
  const goldenAngle = Math.PI * (3 - Math.sqrt(5));
  const sampleCount = hair.curl_samples;
  const base = new THREE.Color(hair.colour);
  for (let sample = 0; sample < sampleCount; sample += 1) {
    const y = 1 - (sample / (sampleCount - 1)) * 2;
    const ringRadius = Math.sqrt(1 - y * y);
    const turn = goldenAngle * sample;
    const direction = new THREE.Vector3(Math.sin(turn) * ringRadius, y, Math.cos(turn) * ringRadius);
    const polar = Math.acos(y);
    const azimuth = (Math.atan2(direction.x, direction.z) + Math.PI * 2) % (Math.PI * 2);
    const hairlinePolar = calculateHairlinePolar(azimuth);
    const isFringeCurl = direction.z > 0.55 && polar < hairlinePolar + 0.16 && polar > hairlinePolar - 0.02;
    if (polar > hairlinePolar - 0.05 && !isFringeCurl) {
      continue;
    }
    const topShare = Math.max(0, Math.cos(polar));
    const curlRadius = hair.curl_radius * (0.75 + 0.5 * random()) * (0.75 + 0.45 * topShare);
    const lift = 1.02 + hair.volume * topShare * topShare + 0.03 * random();
    const centre = calculateSkullPoint(direction, shape).multiplyScalar(lift);
    if (isFringeCurl) {
      centre.y -= 0.03;
      centre.z += 0.02;
    }
    const curl = new THREE.SphereGeometry(curlRadius, 16, 12);
    curl.scale(1, 1, hair.curl_flatten);
    curl.lookAt(direction);
    curl.translate(centre.x, centre.y, centre.z);
    const shade = base.clone().multiplyScalar(0.92 + random() * 0.16);
    const colourArray = new Float32Array(curl.getAttribute("position").count * 3);
    for (let vertex = 0; vertex < colourArray.length / 3; vertex += 1) {
      shade.toArray(colourArray, vertex * 3);
    }
    curl.setAttribute("color", new THREE.BufferAttribute(colourArray, 3));
    curl.deleteAttribute("uv");
    curlList.push(curl);
  }
  cap.deleteAttribute("uv");
  return BufferGeometryUtils.mergeGeometries([cap, ...curlList]);
}

function buildEar(side, shape, skinMaterial) {
  const ear = new THREE.Group();
  const anchor = calculateSkullPoint(new THREE.Vector3(side, shape.ear_y, -0.08).normalize(), shape);
  ear.position.set(anchor.x - side * 0.03, anchor.y, anchor.z);
  ear.rotation.set(0, side * 0.35, side * -0.12);
  const outer = new THREE.Mesh(new THREE.SphereGeometry(1, 32, 24), skinMaterial);
  outer.scale.set(0.06, 0.16, 0.105);
  const innerMaterial = skinMaterial.clone();
  innerMaterial.color = new THREE.Color(skinMaterial.color).multiplyScalar(0.78);
  const inner = new THREE.Mesh(new THREE.SphereGeometry(1, 24, 16), innerMaterial);
  inner.scale.set(0.035, 0.1, 0.065);
  inner.position.set(side * 0.032, -0.005, 0.01);
  ear.add(outer, inner);
  return ear;
}

function buildRoundGlasses(shape, glasses) {
  // Round frames in front of the eyes, a bridge over the nose, and arms back to the ears.
  const group = new THREE.Group();
  const material = new THREE.MeshPhysicalMaterial({color: glasses.colour, roughness: 0.32, clearcoat: 0.8,
                                                   clearcoatRoughness: 0.2});
  const frameZ = calculateHeadSurfacePoint(shape.eye_spacing, shape.eye_y, shape).z + glasses.gap;
  for (const side of [1, -1]) {
    const rim = new THREE.Mesh(new THREE.TorusGeometry(glasses.radius, glasses.thickness, 16, 64), material);
    rim.position.set(side * shape.eye_spacing, shape.eye_y + 0.005, frameZ);
    rim.rotation.y = side * 0.1;
    rim.scale.set(1.04, 0.96, 1);
    group.add(rim);
    const lens = new THREE.Mesh(new THREE.CircleGeometry(glasses.radius, 48),
                                new THREE.MeshPhysicalMaterial({color: "#dfe8ee", transparent: true, opacity: 0.1,
                                                                roughness: 0.05, depthWrite: false}));
    lens.position.copy(rim.position);
    lens.rotation.y = rim.rotation.y;
    group.add(lens);
    const armStart = new THREE.Vector3(side * (shape.eye_spacing + glasses.radius * 1.02), shape.eye_y + 0.04,
                                       frameZ - 0.02);
    const earPoint = calculateSkullPoint(new THREE.Vector3(side, shape.ear_y + 0.1, -0.05).normalize(), shape);
    const armEnd = new THREE.Vector3(earPoint.x + side * 0.015, earPoint.y + 0.02, earPoint.z);
    const arm = new THREE.Mesh(new THREE.CylinderGeometry(glasses.thickness * 0.75, glasses.thickness * 0.75,
                                                          armStart.distanceTo(armEnd), 10), material);
    arm.position.copy(armStart).add(armEnd).multiplyScalar(0.5);
    arm.quaternion.setFromUnitVectors(new THREE.Vector3(0, 1, 0), armEnd.clone().sub(armStart).normalize());
    group.add(arm);
  }
  const bridge = new THREE.Mesh(new THREE.TorusGeometry(shape.eye_spacing - glasses.radius, glasses.thickness * 0.85,
                                                        12, 24, Math.PI), material);
  bridge.position.set(0, shape.eye_y + 0.02, frameZ + 0.005);
  group.add(bridge);
  return group;
}

function buildMohawk(shape, hair) {
  // A punk mohawk: a row of glowing spikes standing out of the skull along its middle, from the hairline to the back
  // of the head, the sides shaved. hair: {colour, count, height, width, glow}.
  const material = new THREE.MeshStandardMaterial({color: hair.colour, emissive: hair.colour,
                                                   emissiveIntensity: hair.glow ?? 0.5, roughness: 0.5,
                                                   flatShading: true});
  const group = new THREE.Group();
  const up = new THREE.Vector3(0, 1, 0);
  const skullTop = calculateSkullPoint(up.clone(), shape);
  for (let index = 0; index < hair.count; index += 1) {
    const share = index / (hair.count - 1);
    const angle = 0.55 - share * 2.2;                     // from just above the forehead over the top to the nape
    const direction = new THREE.Vector3(0, Math.cos(angle), Math.sin(angle)).normalize();
    // the spikes stand on a ball as high as the skull's top, sunk a little so none floats off the head
    const root = direction.clone().multiplyScalar(skullTop.length() * 0.92);
    const height = hair.height * (0.7 + 0.3 * Math.sin(share * Math.PI));
    const spike = new THREE.Mesh(new THREE.ConeGeometry(hair.width, height, 4), material);
    spike.scale.x = 0.55;                                 // thinner from side to side than front to back
    spike.quaternion.setFromUnitVectors(up, direction);
    spike.position.copy(root).addScaledVector(direction, height * 0.45);
    group.add(spike);
  }
  return group;
}

function buildVisor(shape, visor) {
  // A cyberpunk visor: a curved band of glowing tinted glass across the eyes, ear to ear, the eyes faint behind it.
  // visor: {colour, height, gap, opacity}
  const frontZ = calculateHeadSurfacePoint(0, shape.eye_y, shape).z;
  const radius = frontZ + visor.gap;
  const band = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, visor.height, 48, 1, true,
                                                         -Math.PI * 0.42, Math.PI * 0.84),
                              new THREE.MeshStandardMaterial({color: visor.colour, emissive: visor.colour,
                                                              emissiveIntensity: 0.7, transparent: true,
                                                              opacity: visor.opacity, roughness: 0.15,
                                                              metalness: 0.3, side: THREE.DoubleSide,
                                                              depthWrite: false}));
  band.position.y = shape.eye_y + 0.01;
  return band;
}

function buildPencil(pencil) {
  // A yellow pencil tucked behind the ear: a six-sided body, a sharpened wooden tip, a metal band and an eraser.
  const group = new THREE.Group();
  const length = pencil.length;
  const radius = pencil.radius;
  const body = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, length, 6),
                              new THREE.MeshStandardMaterial({color: pencil.colour, roughness: 0.5, flatShading: true}));
  const wood = new THREE.Mesh(new THREE.ConeGeometry(radius, radius * 3.2, 6),
                              new THREE.MeshStandardMaterial({color: "#d8b48a", roughness: 0.8, flatShading: true}));
  wood.position.y = length / 2 + radius * 1.6;
  const lead = new THREE.Mesh(new THREE.ConeGeometry(radius * 0.36, radius * 1.15, 8),
                              new THREE.MeshStandardMaterial({color: "#2b2b2e", roughness: 0.4}));
  lead.position.y = length / 2 + radius * 2.62;
  const band = new THREE.Mesh(new THREE.CylinderGeometry(radius * 1.04, radius * 1.04, radius * 1.4, 16),
                              new THREE.MeshStandardMaterial({color: "#b9b6ad", roughness: 0.35, metalness: 0.6}));
  band.position.y = -length / 2 - radius * 0.7;
  const eraser = new THREE.Mesh(new THREE.CylinderGeometry(radius, radius, radius * 1.6, 16),
                                new THREE.MeshStandardMaterial({color: "#d98f86", roughness: 0.9}));
  eraser.position.y = -length / 2 - radius * 2.1;
  group.add(body, wood, lead, band, eraser);
  group.position.set(...pencil.at);
  group.rotation.set(...pencil.rotation.map((degrees) => THREE.MathUtils.degToRad(degrees)));
  return group;
}

// ---------------------------------------------------------------------------------------------------------------
// 5. The whole head, and posing it

export function buildHead(look) {
  // Builds the head in head units and returns it with a function that sets its face from face numbers.
  const shape = look.head;
  // a warm sheen at grazing angles stands in for light passing through skin, so the face is not plastic
  // `skin_finish` gives an android a chrome face instead: its roughness, metalness and sheen replace the skin's
  const skinOptions = {color: look.skin, roughness: 0.58, metalness: 0, sheen: 0.5, sheenRoughness: 0.6,
                       sheenColor: new THREE.Color("#ff9a7a"), ...(look.skin_finish ?? {})};
  const skinMaterial = new THREE.MeshPhysicalMaterial(skinOptions);
  const group = new THREE.Group();

  // 1. Skin and the painted layer.
  const headGeometry = buildHeadGeometry(shape);
  const skin = new THREE.Mesh(headGeometry, skinMaterial);
  const paintCanvas = document.createElement("canvas");
  paintCanvas.width = PAINT_SIZE;
  paintCanvas.height = PAINT_SIZE;
  const paintContext = paintCanvas.getContext("2d");
  const paintTexture = new THREE.CanvasTexture(paintCanvas);
  paintTexture.colorSpace = THREE.SRGBColorSpace;
  paintTexture.anisotropy = 8;
  const paint = new THREE.Mesh(buildPaintGeometry(headGeometry),
                               new THREE.MeshStandardMaterial({map: paintTexture, transparent: true, depthWrite: false,
                                                               roughness: 0.6, polygonOffset: true,
                                                               polygonOffsetFactor: -2, polygonOffsetUnits: -2}));
  paint.renderOrder = 1;
  group.add(skin, paint);

  // 2. Eyes, ears, hair and the accessory.
  const eyeList = [buildEye(1, shape, look, skinOptions), buildEye(-1, shape, look, skinOptions)];
  eyeList.forEach((eye) => group.add(eye.holder));
  group.add(buildEar(1, shape, skinMaterial), buildEar(-1, shape, skinMaterial));
  const isBob = look.hair.style === "bob";
  const hair = look.hair.style === "mohawk" ? buildMohawk(shape, look.hair)
    : new THREE.Mesh(isBob ? buildBobHair(shape, look.hair) : buildCurlyHair(shape, look.hair),
                     new THREE.MeshStandardMaterial({color: "#ffffff", vertexColors: true,
                                                     map: isBob ? buildStrandTexture(look.hair.seed) : null,
                                                     roughness: look.hair.roughness, side: THREE.DoubleSide}));
  group.add(hair);
  if (look.accessory?.kind === "round-glasses") {
    group.add(buildRoundGlasses(shape, look.accessory));
  }
  if (look.accessory?.kind === "visor") {
    group.add(buildVisor(shape, look.accessory));
  }
  if (look.hair.bun) {
    // a round bun on top, wrapped in the same strands
    const bun = new THREE.Mesh(new THREE.SphereGeometry(look.hair.bun.radius, 48, 32), hair.material);
    bun.scale.set(1, 0.9, 1);
    bun.position.set(...look.hair.bun.at);
    group.add(bun);
  }
  if (look.accessory?.kind === "pencil") {
    group.add(buildPencil(look.accessory));
  }
  group.traverse((part) => {
    if (part.isMesh) {
      part.castShadow = !part.material.transparent;
      part.receiveShadow = true;
    }
  });
  // the face's own shadows (nose on lip, lips on chin) read as smudges at this size: the skin takes none
  paint.castShadow = false;
  skin.receiveShadow = false;
  paint.receiveShadow = false;

  let lastPaintKey = "";
  function setFace(face, blink, gazeTargetLocalList) {
    // face: the face numbers; blink: 0 open to 1 shut; gazeTargetLocalList: for each eye, the point it looks at, in
    // head units of this head (the caller turns a world point into head units).

    // 1. The painted layer, redrawn only when a number it draws has changed.
    const paintKey = ["browInnerL", "browOuterL", "browInnerR", "browOuterR", "browSqueeze", "browArch", "mouthWidth",
                      "cornerL",
                      "cornerR", "mouthOpen", "mouthRound", "teeth", "mouthShift", "lipPress", "cheek"]
      .map((name) => face[name].toFixed(4)).join(",");
    if (paintKey !== lastPaintKey) {
      drawFace(paintContext, face, look);
      paintTexture.needsUpdate = true;
      lastPaintKey = paintKey;
    }

    // 2. Eyes and lids. A lid's edge sits where its half sphere is turned to: the upper lid turns up to open, the
    //    lower lid turns down; a blink brings the upper lid down onto the lower lid, which rises a little to meet it.
    for (const eye of eyeList) {
      const isLeft = eye.side > 0;
      const lidOpen = isLeft ? face.lidOpenL : face.lidOpenR;
      const target = gazeTargetLocalList[isLeft ? 0 : 1];
      const local = target.clone().sub(eye.holder.position).applyAxisAngle(new THREE.Vector3(0, 1, 0),
                                                                           -eye.holder.rotation.y);
      const yaw = THREE.MathUtils.clamp(Math.atan2(local.x, local.z), -0.6, 0.6);
      const pitch = THREE.MathUtils.clamp(Math.atan2(local.y, Math.hypot(local.x, local.z)), -0.4, 0.4);
      eye.gaze.rotation.set(-pitch, yaw, 0, "YXZ");
      const lowerAngle = 0.64 - 0.42 * face.lidLower - 0.18 * blink + Math.min(0, pitch) * 0.25;
      const openUpper = -(0.04 + 0.34 * lidOpen) - pitch * 0.22;      // the lid follows a downward look a little
      const closedUpper = lowerAngle + 0.06;
      const upperAngle = openUpper + (closedUpper - openUpper) * blink;
      const tilt = eye.side * face.lidTilt;
      eye.upperLid.rotation.set(upperAngle, 0, tilt);
      eye.lowerLid.rotation.set(lowerAngle, 0, tilt * 0.4);
    }
  }

  const eyeCentreList = eyeList.map((eye) => eye.holder.position.clone());
  return {group, setFace, eyeCentreList, shape};
}

export function blendFaces(fromFace, toFace, share) {
  const blended = {};
  for (const name of Object.keys(FACE_DEFAULTS)) {
    blended[name] = fromFace[name] + (toFace[name] - fromFace[name]) * share;
  }
  return blended;
}

export function buildFace(expressionName) {
  const expression = EXPRESSION_DICT[expressionName];
  if (!expression) {
    throw new Error(`no expression ${expressionName}; the kit has ${Object.keys(EXPRESSION_DICT).join(", ")}`);
  }
  return {...FACE_DEFAULTS, ...expression};
}
