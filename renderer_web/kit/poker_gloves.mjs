// The hands at the poker table: a player's grey kid glove with a white cuff and a dark coat, and a lady's pale glove with a red sleeve.
// The hand is the WebXR project's rigged human hand (MIT licence), posed joint by joint. Its own space is in metres; the table's unit is 10 cm.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { loadSurface } from "./poker_table.mjs";
import { clamp, smooth } from "./poker_plan.mjs";

const HAND_FILE = new URL("../../assets/downloaded/highway/hands/right.glb", import.meta.url).href;     // the one hand of the program's base kit
const V = (x, y, z) => new THREE.Vector3(x, y, z), RADIANS = Math.PI / 180;
const FINGER_PARTS = ["phalanx-proximal", "phalanx-intermediate", "phalanx-distal", "tip"], THUMB_PARTS = ["thumb-metacarpal", "thumb-phalanx-proximal", "thumb-phalanx-distal", "thumb-tip"];
// how far each joint closes, in degrees. In the hand's own space the fingers point to -Y, the palm looks to -X and the thumb lies towards -Z
const PUSHING = { fingers: { "index-finger": [14, 20, 12], "middle-finger": [18, 22, 14], "ring-finger": [24, 28, 18], "pinky-finger": [30, 32, 22] }, thumb: [4, -8, -12] };
const WRIST = V(0.036, 0.05, 0.008), PALM = V(0.03, 0, 0.01);
const CARD_GRIP = 0.0185;                                     // between the skins of finger and thumb that hold a card, their gloves and the card included

const fingerAxis = () => V(0, 0, 1), thumbAxis = (n) => (n === 0 ? V(0, 1, 0.25).normalize() : V(-0.35, 0.55, 0.75).normalize());
const turnAround = (point, axis, angle) => new THREE.Matrix4().makeTranslation(point).multiply(new THREE.Matrix4().makeRotationAxis(axis, angle * RADIANS)).multiply(new THREE.Matrix4().makeTranslation(point.clone().negate()));

// The angles at which the first finger and the thumb close on a card, found by small changes joint by joint.
function findPinch(root) {
  const readPoints = (nameList) => nameList.map((name) => root.getObjectByName(name).position.clone()), finger = readPoints(FINGER_PARTS.map((part) => `index-finger-${part}`)), thumb = readPoints(THUMB_PARTS);
  const reach = (startList, axis, angleList) => startList[3].clone().applyMatrix4(angleList.reduce((whole, angle, n) => whole.multiply(turnAround(startList[n], axis(n), angle)), new THREE.Matrix4()));
  const rest = [48, 40, 14, 30, -8, -10], low = [20, 15, 4, 0, -30, -40], high = [75, 75, 45, 70, 35, 20];
  const findCost = (a) => {
    const gap = reach(finger, fingerAxis, a.slice(0, 3).map((one) => -one)).distanceTo(reach(thumb, thumbAxis, a.slice(3)));
    return Math.abs(gap - CARD_GRIP) * 1000 + a.reduce((sum, one, n) => sum + 0.0008 * (one - rest[n]) ** 2, 0);
  };
  let best = [...rest], least = findCost(best);
  for (let step = 12; step > 0.2; step *= 0.7) for (let turn = 0; turn < 12; turn += 1) for (let n = 0; n < 6; n += 1) for (const change of [-step, step]) {
    const next = [...best];
    next[n] = clamp(next[n] + change, low[n], high[n]);
    const cost = findCost(next);
    if (cost < least) { best = next; least = cost; }
  }
  const [a, b, c] = best;
  return { fingers: { "index-finger": [a, b, c], "middle-finger": [a + 5, b + 6, c + 4], "ring-finger": [a + 10, b + 12, c + 8], "pinky-finger": [a + 14, b + 16, c + 12] }, thumb: best.slice(3) };
}
function poseHand(root, { fingers, thumb }) {
  const close = (nameList, axis, angleList) => {
    const startList = nameList.map((name) => root.getObjectByName(name).position.clone());
    let whole = new THREE.Matrix4();
    nameList.forEach((name, n) => {
      if (angleList[n]) whole = whole.clone().multiply(turnAround(startList[n], axis(n), angleList[n]));
      const one = root.getObjectByName(name);
      whole.clone().multiply(new THREE.Matrix4().compose(one.position, one.quaternion, one.scale)).decompose(one.position, one.quaternion, one.scale);
    });
  };
  for (const [finger, angleList] of Object.entries(fingers)) close(FINGER_PARTS.map((part) => `${finger}-${part}`), fingerAxis, [...angleList.map((angle) => -angle), 0]);
  close(THUMB_PARTS, thumbAxis, [...thumb, 0]);
  return Object.fromEntries(["index-finger-tip", "middle-finger-tip", "thumb-tip"].map((name) => [name, root.getObjectByName(name).position.clone()]));
}
const nameSpot = (place, n) => `${place.getX(n).toFixed(5)}:${place.getY(n).toFixed(5)}:${place.getZ(n).toFixed(5)}`;
function castGlove(root, thick) {     // the posed skin as a plain solid, the glove's leather over it
  root.updateMatrixWorld(true);
  let skin = null;
  root.traverse((one) => { if (one.isSkinnedMesh) skin = one; });
  skin.skeleton.update();
  const source = skin.geometry, geometry = source.clone(), place = geometry.attributes.position, point = V(0, 0, 0);
  for (let n = 0; n < place.count; n += 1) { point.fromBufferAttribute(source.attributes.position, n); skin.applyBoneTransform(n, point); place.setXYZ(n, point.x, point.y, point.z); }
  geometry.computeVertexNormals();
  // vertices that share a place share a normal, so the glove keeps no open seam
  const normal = geometry.attributes.normal, keyList = Array.from({ length: place.count }, (_, n) => nameSpot(place, n)), sumByKey = new Map();
  for (let n = 0; n < place.count; n += 1) sumByKey.set(keyList[n], (sumByKey.get(keyList[n]) ?? V(0, 0, 0)).add(V(0, 0, 0).fromBufferAttribute(normal, n)));
  for (let n = 0; n < place.count; n += 1) { const way = sumByKey.get(keyList[n]).clone().normalize(); place.setXYZ(n, place.getX(n) + way.x * thick, place.getY(n) + way.y * thick, place.getZ(n) + way.z * thick); }
  geometry.deleteAttribute("skinIndex"); geometry.deleteAttribute("skinWeight");
  return geometry;
}
// One round of Loop's subdivision: every triangle becomes four and the skin loses its edges.
function smoothSkin(geometry) {
  const place = geometry.attributes.position, index = geometry.index.array, idByKey = new Map(), pointList = [], own = [];
  for (let n = 0; n < place.count; n += 1) {
    const key = nameSpot(place, n);
    if (!idByKey.has(key)) { idByKey.set(key, pointList.length); pointList.push(V(place.getX(n), place.getY(n), place.getZ(n))); }
    own.push(idByKey.get(key));
  }
  const faceList = [];
  for (let n = 0; n < index.length; n += 3) { const face = [own[index[n]], own[index[n + 1]], own[index[n + 2]]]; if (new Set(face).size === 3) faceList.push(face); }
  const edgeByKey = new Map(), near = pointList.map(() => new Set()), rim = pointList.map(() => new Set()), nameEdge = (a, b) => (a < b ? `${a}:${b}` : `${b}:${a}`);
  for (const [a, b, c] of faceList) for (const [p, q, r] of [[a, b, c], [b, c, a], [c, a, b]]) {
    near[p].add(q); near[q].add(p);
    const key = nameEdge(p, q);
    if (!edgeByKey.has(key)) edgeByKey.set(key, { p, q, across: [] });
    edgeByKey.get(key).across.push(r);
  }
  for (const { p, q, across } of edgeByKey.values()) if (across.length === 1) { rim[p].add(q); rim[q].add(p); }
  const newList = pointList.map((point, n) => {
    const list = [...(rim[n].size ? rim[n] : near[n])], weight = rim[n].size ? 0.125 : list.length === 3 ? 3 / 16 : 3 / (8 * list.length), next = point.clone().multiplyScalar(1 - list.length * weight);
    for (const one of list) next.addScaledVector(pointList[one], weight);
    return next;
  });
  for (const edge of edgeByKey.values()) {
    edge.id = newList.length;
    const middle = pointList[edge.p].clone().add(pointList[edge.q]);
    newList.push(edge.across.length === 2 ? middle.multiplyScalar(0.375).addScaledVector(pointList[edge.across[0]], 0.125).addScaledVector(pointList[edge.across[1]], 0.125) : middle.multiplyScalar(0.5));
  }
  const out = [];
  for (const [a, b, c] of faceList) { const [ab, bc, ca] = [[a, b], [b, c], [c, a]].map(([p, q]) => edgeByKey.get(nameEdge(p, q)).id); out.push(a, ab, ca, ab, b, bc, ca, bc, c, ab, bc, ca); }
  const next = new THREE.BufferGeometry();
  next.setAttribute("position", new THREE.Float32BufferAttribute(newList.flatMap((point) => point.toArray()), 3)); next.setIndex(out); next.computeVertexNormals();
  return next;
}
// Raised seams over the back of the glove, found on the skin itself; the back of the hand looks to +X.
function sewSeams(geometry) {
  const solid = new THREE.Mesh(geometry, new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })), ray = new THREE.Raycaster(), seamList = [];
  for (const [front, rear] of [[-0.004, 0.002], [0.017, 0.011], [0.035, 0.02]]) {
    const pointList = [];
    for (let n = 0; n <= 14; n += 1) { ray.set(V(0.2, -0.03 + n / 14 * 0.062, front + (rear - front) * n / 14), V(-1, 0, 0)); const hit = ray.intersectObject(solid)[0]; if (hit) pointList.push(hit.point.clone().add(V(0.0002, 0, 0))); }
    if (pointList.length > 3) seamList.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pointList), 60, 0.0009, 8));
  }
  return seamList;
}
// Leather and cloth by position, so no seam of a map shows.
function dressMaterial(material, map, { base, worn, size, deep = 0.006 }) {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { hideMap: { value: map }, hideBase: { value: new THREE.Color(base) }, hideWorn: { value: new THREE.Color(worn) } });
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vOwn, vOwnNormal;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvOwn = position; vOwnNormal = normal;");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>
      uniform sampler2D hideMap; uniform vec3 hideBase, hideWorn; varying vec3 vOwn, vOwnNormal;
      float hash3(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float soft3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(mix(hash3(i), hash3(i+vec3(1,0,0)), f.x), mix(hash3(i+vec3(0,1,0)), hash3(i+vec3(1,1,0)), f.x), f.y), mix(mix(hash3(i+vec3(0,0,1)), hash3(i+vec3(1,0,1)), f.x), mix(hash3(i+vec3(0,1,1)), hash3(i+vec3(1,1,1)), f.x), f.y), f.z); }
      float hide(vec3 p){ vec3 w = pow(abs(normalize(vOwnNormal)), vec3(4.)); w /= w.x + w.y + w.z; p *= ${size.toFixed(1)};
        return dot(vec3(dot(texture2D(hideMap, p.zy).rgb, vec3(.33)), dot(texture2D(hideMap, p.xz).rgb, vec3(.33)), dot(texture2D(hideMap, p.xy).rgb, vec3(.33))), w); }
      float relief(vec3 p){ return hide(p) * .55 + .5 * soft3(p * 95.) + .3 * soft3(p * 240.); }`)
      .replace("#include <map_fragment>", `
        float grain = hide(vOwn), blot = soft3(vOwn * 42.) * .6 + soft3(vOwn * 120.) * .4;
        diffuseColor.rgb = mix(hideBase, hideWorn, smoothstep(.1, 1.1, blot)) * (.7 + .6 * grain);`)
      .replace("#include <normal_fragment_maps>", `
        { vec3 px = dFdx(vOwn), py = dFdy(vOwn), sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
          float here = relief(vOwn), dx = relief(vOwn + px) - here, dy = relief(vOwn + py) - here;
          vec3 r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1);
          normal = normalize(abs(det) * normal - ${deep.toFixed(4)} * sign(det) * (dx * r1 + dy * r2)); }`);
  };
  material.customProgramCacheKey = () => `dress${base}${size}${deep}`;
  return material;
}
// A sleeve: rings [middle, width, depth] along a line.
function loftSleeve(knotList, material, { steps = 60, sides = 64, wrinkle = 0 } = {}) {
  const curve = new THREE.CatmullRomCurve3(knotList.map(([point]) => point), false, "catmullrom", 0.4), position = [], index = [];
  for (let i = 0; i <= steps; i += 1) {
    const share = i / steps, at = share * (knotList.length - 1), k = Math.min(knotList.length - 2, Math.floor(at)), part = at - k, centre = curve.getPoint(share), along = curve.getTangent(share).normalize();
    const u = V(0, 0, 0).crossVectors(along, Math.abs(along.z) > 0.8 ? V(1, 0, 0) : V(0, 0, 1)).normalize(), v = V(0, 0, 0).crossVectors(u, along).normalize();
    const wide = THREE.MathUtils.lerp(knotList[k][1], knotList[k + 1][1], part), deep = THREE.MathUtils.lerp(knotList[k][2], knotList[k + 1][2], part);
    for (let j = 0; j < sides; j += 1) {
      const a = j / sides * Math.PI * 2, fold = 1 + wrinkle * (Math.sin(share * 37 + 2.2 * Math.sin(a * 3)) * 0.6 + Math.sin(share * 19 - a * 5) * 0.4);
      position.push(...centre.clone().addScaledVector(u, Math.cos(a) * wide * fold).addScaledVector(v, Math.sin(a) * deep * fold).toArray());
    }
  }
  for (let i = 0; i < steps; i += 1) for (let j = 0; j < sides; j += 1) { const a = i * sides + j, b = i * sides + (j + 1) % sides; index.push(a, a + sides, b, b, a + sides, b + sides); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3)); geometry.setIndex(index); geometry.computeVertexNormals();
  return new THREE.Mesh(geometry, material);
}

let clothPromise = null;
async function loadCloth() {
  const [leather, wool, linen] = await Promise.all(["brown_leather", "caban", "rough_linen"].map((name) => loadSurface(name))), side = THREE.DoubleSide;
  return {
    kid: dressMaterial(new THREE.MeshPhysicalMaterial({ roughness: 0.62, clearcoat: 0.12, clearcoatRoughness: 0.55 }), leather.map, { base: "#6f727c", worn: "#b4b7c0", size: 9, deep: 0.009 }),     // grey, a colour no bare hand has
    lace: dressMaterial(new THREE.MeshPhysicalMaterial({ roughness: 0.8, sheen: 0.3, sheenRoughness: 0.6 }), linen.map, { base: "#a99a80", worn: "#d8cbb2", size: 30, deep: 0.008 }),
    coat: dressMaterial(new THREE.MeshPhysicalMaterial({ roughness: 0.95, sheen: 0.4, sheenRoughness: 0.6, sheenColor: new THREE.Color("#3a3a44"), side }), wool.map, { base: "#131317", worn: "#23232a", size: 14 }),
    shirt: dressMaterial(new THREE.MeshPhysicalMaterial({ roughness: 0.85, side }), linen.map, { base: "#d9d1c0", worn: "#f3eddf", size: 22, deep: 0.004 }),
    gown: dressMaterial(new THREE.MeshPhysicalMaterial({ roughness: 0.6, sheen: 1, sheenRoughness: 0.35, sheenColor: new THREE.Color("#b9485a"), side }), wool.map, { base: "#4a0f1c", worn: "#6e1a2a", size: 12 }),
    gold: new THREE.MeshStandardMaterial({ color: "#d2a24a", metalness: 1, roughness: 0.25 }),
  };
}
// One hand, its fingertips at the group's middle. "push" lies on a card and points to -z; "hold" pinches a standing card's upper edge from above.
export async function makeHand(poseName, { isLady = false } = {}) {
  clothPromise ??= loadCloth();
  const [{ scene }, cloth] = await Promise.all([new GLTFLoader().loadAsync(HAND_FILE), clothPromise]);
  const isPush = poseName === "push", tips = poseHand(scene, isPush ? PUSHING : findPinch(scene)), pose = new THREE.Matrix4();
  const geometry = smoothSkin(smoothSkin(castGlove(scene, isLady ? 0.0011 : 0.0016))), seamList = sewSeams(geometry);
  const first = tips["index-finger-tip"], touch = first.clone().lerp(tips[isPush ? "middle-finger-tip" : "thumb-tip"], 0.5);
  if (isPush) pose.makeBasis(V(0, 1, 0), V(0, 0, 1), V(1, 0, 0)).premultiply(new THREE.Matrix4().makeRotationX(-20 * RADIANS));
  else {     // the card stands between the thumb before it and the finger behind it; the arm comes down from the upper right
    const across = tips["thumb-tip"].clone().sub(first).normalize(), arm = WRIST.clone().sub(touch);
    arm.addScaledVector(across, -arm.dot(across)).normalize();
    const makeFrame = (z, y) => new THREE.Matrix4().makeBasis(V(0, 0, 0).crossVectors(y, z), y, z);
    pose.copy(makeFrame(V(0, 0, 1), V(0.62, 0.785, 0).normalize())).multiply(makeFrame(across, arm).transpose());
  }
  pose.setPosition(touch.applyMatrix4(pose).negate());
  geometry.applyMatrix4(pose); geometry.computeBoundingBox();
  const drop = isPush ? -geometry.boundingBox.min.y : 0;     // no finger sinks into the felt
  geometry.translate(0, drop, 0); pose.premultiply(new THREE.Matrix4().makeTranslation(0, drop, 0));

  const wrist = WRIST.clone().applyMatrix4(pose), palm = PALM.clone().applyMatrix4(pose), elbow = wrist.clone().add(isPush ? V(0.05, 0.11, 0.25) : V(0.17, 0.2, 0.12)), arm = (share) => wrist.clone().lerp(elbow, share);
  const hand = new THREE.Group(), glove = isLady ? cloth.lace : cloth.kid;
  for (const seam of seamList) hand.add(new THREE.Mesh(seam.applyMatrix4(pose), glove));
  hand.add(new THREE.Mesh(geometry, glove), loftSleeve([[palm.clone().lerp(wrist, 0.55), 0.034, 0.026], [wrist.clone(), 0.035, 0.029], [arm(0.12), 0.035, 0.031], [arm(0.3), 0.038, 0.035]], glove, { wrinkle: 0.02 }));
  if (isLady) hand.add(loftSleeve([[arm(0.26), 0.05, 0.047], [arm(0.3), 0.054, 0.051], [arm(0.55), 0.06, 0.057], [arm(1), 0.07, 0.067]], cloth.gown, { wrinkle: 0.05 }));
  else {
    const link = new THREE.Mesh(new THREE.SphereGeometry(0.0042, 20, 14), cloth.gold);
    link.position.copy(arm(0.185)).add(V(-0.043, 0.006, 0));
    hand.add(link, loftSleeve([[arm(0.12), 0.0405, 0.037], [arm(0.13), 0.0425, 0.039], [arm(0.4), 0.044, 0.041]], cloth.shirt, { wrinkle: 0.008 }),
             loftSleeve([[arm(0.24), 0.047, 0.044], [arm(0.25), 0.0505, 0.0475], [arm(0.55), 0.056, 0.054], [arm(1), 0.066, 0.064]], cloth.coat, { steps: 90, wrinkle: 0.035 }));
  }
  hand.traverse((one) => { one.castShadow = one.receiveShadow = true; });
  hand.scale.setScalar(10 * (isLady ? 0.88 : 1));
  const holder = new THREE.Group();
  holder.add(hand); holder.visible = false;
  return holder;
}
// A hand's timetable: it comes from outside the frame, stays on what it moves, and goes. `at(time)` is the place it touches.
export function moveHand(hand, workList, time) {
  const work = workList.find(({ come, gone }) => time >= come && time <= gone);
  hand.visible = Boolean(work);
  if (!work) return;
  const { come, touch, release, gone, at, turn = 0, lean = 0, away } = work, near = at(clamp(time, touch, release));
  const far = time < touch ? 1 - smooth((time - come) / (touch - come)) : time > release ? smooth((time - release) / (gone - release)) : 0;
  hand.position.set(near[0] + away[0] * far, near[1] + away[1] * far, near[2] + away[2] * far);
  hand.rotation.set(0, turn, lean);
}
