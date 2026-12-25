// The rider's own hands: leather gloves closed round the grips, and the sleeves of his jacket, seen from his eyes.
// The hand is the WebXR project's rigged human hand (MIT licence), posed here joint by joint. Camera space, metres.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { mergeGeometries } from "three/addons/utils/BufferGeometryUtils.js";
import { FILES, loadSurface } from "./world.mjs";
import { loft } from "./rider.mjs";
import { clamp, findSpeed } from "./ride.mjs";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
const INNER = V(0.203, -0.405, -0.912), OUTER = V(0.29, -0.407, -0.825), ALONG = OUTER.clone().sub(INNER).normalize(), GRIP = INNER.clone().lerp(OUTER, 0.5);
const RADIANS = Math.PI / 180;
// how far each joint closes, in degrees: knuckle, middle joint, last joint. In the hand's own space fingers point to -Y and the palm looks to -X
const FINGERS = { "index-finger": [27, 62, 46], "middle-finger": [31, 66, 52], "ring-finger": [35, 68, 54], "pinky-finger": [40, 66, 54] };
const HELD = V(-0.0065, -0.046, 0.016);     // where the grip's middle lies in the open hand
const TURN = 26 * RADIANS, ROLL = 20 * RADIANS;     // the grip runs slanting through the palm; the wrist hangs a little lower than the knuckles

function bendHand(root) {
  const bone = (name) => root.getObjectByName(name), turnAround = (point, axis, angle) => new THREE.Matrix4().makeTranslation(point).multiply(new THREE.Matrix4().makeRotationAxis(axis, angle)).multiply(new THREE.Matrix4().makeTranslation(point.clone().negate()));
  const follow = (nameList, axis, angleList) => {
    let whole = new THREE.Matrix4();
    const startList = nameList.map((name) => bone(name).position.clone());
    nameList.forEach((name, n) => {
      if (angleList[n]) whole = whole.clone().multiply(turnAround(startList[n], axis(n), angleList[n] * RADIANS));
      const one = bone(name), matrix = whole.clone().multiply(new THREE.Matrix4().compose(one.position, one.quaternion, one.scale));
      matrix.decompose(one.position, one.quaternion, one.scale);
    });
  };
  for (const [finger, [knuckle, middle, last]] of Object.entries(FINGERS))
    follow(["phalanx-proximal", "phalanx-intermediate", "phalanx-distal", "tip"].map((part) => `${finger}-${part}`), () => V(0, 0, 1), [-knuckle, -middle, -last, 0]);
  // the thumb comes round the other side of the grip and lies under the first finger
  follow(["thumb-metacarpal", "thumb-phalanx-proximal", "thumb-phalanx-distal", "thumb-tip"], (n) => (n === 0 ? V(0, 1, 0.25).normalize() : V(-0.35, 0.55, 0.75).normalize()), [16, -26, -34, 0]);
}
function bakeHand(root, thick) {     // the posed skin as a plain solid, a glove's leather thicker than the hand
  root.updateMatrixWorld(true);
  let skin = null;
  root.traverse((one) => { if (one.isSkinnedMesh) skin = one; });
  skin.skeleton.update();
  const source = skin.geometry, geometry = source.clone(), place = geometry.attributes.position, point = V(0, 0, 0);
  for (let n = 0; n < place.count; n += 1) { point.fromBufferAttribute(source.attributes.position, n); skin.applyBoneTransform(n, point); place.setXYZ(n, point.x, point.y, point.z); }
  // vertices that share a place share a normal, so no seam of the skin's map shows
  geometry.computeVertexNormals();
  const normal = geometry.attributes.normal, sums = new Map(), key = (n) => `${place.getX(n).toFixed(5)}:${place.getY(n).toFixed(5)}:${place.getZ(n).toFixed(5)}`;
  for (let n = 0; n < place.count; n += 1) sums.set(key(n), (sums.get(key(n)) ?? V(0, 0, 0)).add(point.fromBufferAttribute(normal, n).clone()));
  const keyList = Array.from({ length: place.count }, (_, n) => key(n));
  for (let n = 0; n < place.count; n += 1) { const way = sums.get(keyList[n]).clone().normalize(); normal.setXYZ(n, way.x, way.y, way.z); place.setXYZ(n, place.getX(n) + way.x * thick, place.getY(n) + way.y * thick, place.getZ(n) + way.z * thick); }
  geometry.deleteAttribute("skinIndex"); geometry.deleteAttribute("skinWeight");
  return geometry;
}
function mirror(geometry) {     // the left hand
  const other = geometry.clone(), index = other.index.array;
  for (const name of ["position", "normal"]) { const list = other.attributes[name]; for (let n = 0; n < list.count; n += 1) list.setX(n, -list.getX(n)); }
  for (let n = 0; n < index.length; n += 3) [index[n], index[n + 1]] = [index[n + 1], index[n]];
  return other;
}
// worn leather by position, not by the skin's map: grain, creases, pale rubbed knuckles
function wearLeather(material, { base, worn, size, ridge = 0 }) {
  material.onBeforeCompile = (shader) => {
    Object.assign(shader.uniforms, { hideMap: { value: material.userData.map }, hideBase: { value: new THREE.Color(base) }, hideWorn: { value: new THREE.Color(worn) } });
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vOwn, vOwnNormal;").replace("#include <begin_vertex>", "#include <begin_vertex>\nvOwn = position; vOwnNormal = normal;");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>
      uniform sampler2D hideMap; uniform vec3 hideBase, hideWorn; varying vec3 vOwn, vOwnNormal;
      float hash3(vec3 p){ p = fract(p * .1031); p += dot(p, p.zyx + 31.32); return fract((p.x + p.y) * p.z); }
      float soft3(vec3 p){ vec3 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(mix(hash3(i), hash3(i+vec3(1,0,0)), f.x), mix(hash3(i+vec3(0,1,0)), hash3(i+vec3(1,1,0)), f.x), f.y), mix(mix(hash3(i+vec3(0,0,1)), hash3(i+vec3(1,0,1)), f.x), mix(hash3(i+vec3(0,1,1)), hash3(i+vec3(1,1,1)), f.x), f.y), f.z); }
      float hide(vec3 p){ vec3 w = pow(abs(normalize(vOwnNormal)), vec3(4.)); w /= w.x + w.y + w.z; p *= ${size.toFixed(1)};
        return dot(vec3(dot(texture2D(hideMap, p.zy).rgb, vec3(.33)), dot(texture2D(hideMap, p.xz).rgb, vec3(.33)), dot(texture2D(hideMap, p.xy).rgb, vec3(.33))), w); }
      float relief(vec3 p){ return hide(p) * .55 + .5 * soft3(p * 95.) + .35 * soft3(p * 240.) + ${ridge.toFixed(2)} * soft3(p * vec3(46., 46., 46.)); }`)
      .replace("#include <map_fragment>", `
        float grain = hide(vOwn), blot = soft3(vOwn * 42.) * .6 + soft3(vOwn * 120.) * .4;
        // rubbed paler where it stands up, a little darker in its creases, never spotted
        vec3 leather = mix(hideBase, hideWorn, smoothstep(.1, 1.15, .45 * blot + .6 * normalize(vOwnNormal).y));
        diffuseColor.rgb = leather * (.62 + .8 * grain) * (.93 + .14 * blot);`)
      .replace("#include <normal_fragment_maps>", `
        { vec3 px = dFdx(vOwn), py = dFdy(vOwn), sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition);
          float here = relief(vOwn), dx = relief(vOwn + px) - here, dy = relief(vOwn + py) - here;
          vec3 r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1);
          normal = normalize(abs(det) * normal - .00085 * sign(det) * (dx * r1 + dy * r2)); }`);
  };
  material.customProgramCacheKey = () => `hide${base}${size}${ridge}`;
  return material;
}

export async function makeHands() {
  const [{ scene }, leather] = await Promise.all([new GLTFLoader().loadAsync(`${FILES}hands/right.glb`), loadSurface("fabric_leather_01")]);
  bendHand(scene);
  const geometry = bakeHand(scene, 0.0016);
  // from the hand's own space to the grip: the back of the hand up, the little finger at the grip's outer end
  const up = V(0, 1, 0), back = V(0, 0, 0).crossVectors(ALONG, up).normalize();
  const pose = new THREE.Matrix4().makeBasis(up, back, V(0, 0, 0).crossVectors(up, back));
  pose.premultiply(new THREE.Matrix4().makeRotationAxis(up, TURN)).premultiply(new THREE.Matrix4().makeRotationAxis(ALONG, ROLL));
  const held = HELD.clone().applyMatrix4(pose);
  pose.setPosition(GRIP.clone().sub(held));
  // three raised seams run over the back of the glove from between the knuckles, found on the skin itself
  const solid = new THREE.Mesh(geometry.clone(), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide })), ray = new THREE.Raycaster(), seamList = [];
  for (const [front, rear] of [[-0.004, 0.002], [0.017, 0.011], [0.035, 0.02]]) {
    const pointList = [];
    for (let n = 0; n <= 14; n += 1) { ray.set(V(0.2, -0.03 + n / 14 * 0.062, front + (rear - front) * n / 14), V(-1, 0, 0)); const hit = ray.intersectObject(solid)[0]; if (hit) pointList.push(hit.point.clone().add(V(0.0003, 0, 0))); }
    if (pointList.length > 3) seamList.push(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pointList), 60, 0.00125, 8));
  }
  const seams = mergeGeometries(seamList).applyMatrix4(pose);
  geometry.applyMatrix4(pose);
  const wrist = V(0.036, 0.05, 0.008).applyMatrix4(pose), palm = V(0.033, 0.012, 0.012).applyMatrix4(pose), elbow = V(0.335, -0.64, -0.36);
  const glove = wearLeather(new THREE.MeshPhysicalMaterial({ roughness: 0.5, clearcoat: 0.3, clearcoatRoughness: 0.42, envMapIntensity: 0.9 }), { base: "#0c0a09", worn: "#2b2622", size: 7 });
  glove.userData.map = leather.map;
  const suede = wearLeather(new THREE.MeshPhysicalMaterial({ roughness: 0.92, envMapIntensity: 0.5, sheen: 0.35, sheenRoughness: 0.7, sheenColor: new THREE.Color("#8a5a34") }), { base: "#573619", worn: "#8a5f36", size: 4, ridge: 0.8 });
  suede.userData.map = leather.map;
  const arm = (share) => wrist.clone().lerp(elbow, share);
  const cuff = loft([[palm.clone().lerp(wrist, 0.62), 0.033, 0.028], [wrist.clone(), 0.0365, 0.0315], [arm(0.05), 0.0385, 0.0345], [arm(0.17), 0.0425, 0.039]], glove, { steps: 60, sides: 56, wrinkle: 0.024 });
  // a strap closes the glove at the wrist
  const strap = loft([[arm(0.022), 0.0392, 0.0348], [arm(0.026), 0.0408, 0.0364], [arm(0.052), 0.0415, 0.0373], [arm(0.056), 0.0398, 0.0357]], glove, { steps: 24, sides: 56 });
  const sleeve = loft([[arm(0.128), 0.047, 0.0435], [arm(0.14), 0.0515, 0.048], [arm(0.24), 0.053, 0.0505], [arm(0.45), 0.059, 0.057], [arm(0.75), 0.067, 0.066], [arm(1), 0.075, 0.074]], suede, { steps: 120, sides: 72, wrinkle: 0.042 });
  const hem = loft([[arm(0.126), 0.0508, 0.0472], [arm(0.134), 0.0528, 0.0492], [arm(0.148), 0.0522, 0.0486]], suede, { steps: 14, sides: 72 });
  // stitches: a double row round the sleeve's hem
  const thread = new THREE.MeshStandardMaterial({ color: "#c9a878", roughness: 0.8 }), stitchList = [];
  const way = elbow.clone().sub(wrist).normalize(), reference = V(0, 0, 1), u = V(0, 0, 0).crossVectors(way, Math.abs(way.z) > 0.8 ? V(0, 1, 0) : reference).normalize(), v = V(0, 0, 0).crossVectors(u, way).normalize();
  const stitch = (from, to, radius = 0.00062) => { const one = new THREE.CapsuleGeometry(radius, Math.max(0.0005, from.distanceTo(to) - radius), 3, 6); one.applyQuaternion(new THREE.Quaternion().setFromUnitVectors(V(0, 1, 0), to.clone().sub(from).normalize())); one.translate(...from.clone().lerp(to, 0.5).toArray()); stitchList.push(one); };
  for (const [share, wide, deep] of [[0.162, 0.0538, 0.0505], [0.172, 0.054, 0.0508]]) for (let n = 0; n < 96; n += 1) {
    const point = (a) => arm(share).addScaledVector(u, Math.cos(a) * wide).addScaledVector(v, Math.sin(a) * deep);
    stitch(point(n / 96 * Math.PI * 2), point((n + 0.6) / 96 * Math.PI * 2));
  }
  const stitches = mergeGeometries(stitchList);
  const pair = new THREE.Group(), sideList = [];
  for (const side of [1, -1]) {
    const hand = new THREE.Group(), own = (one) => (side > 0 ? one : mirror(one));
    hand.add(new THREE.Mesh(own(seams), glove), new THREE.Mesh(own(strap.geometry), glove), new THREE.Mesh(own(geometry), glove), new THREE.Mesh(own(cuff.geometry), glove), new THREE.Mesh(own(sleeve.geometry), suede), new THREE.Mesh(own(hem.geometry), suede), new THREE.Mesh(own(stitches), thread));
    hand.traverse((one) => { one.castShadow = one.receiveShadow = true; });
    // everything turns about the grip
    const pivot = new THREE.Group(), centre = GRIP.clone().multiply(V(side, 1, 1));
    pivot.position.copy(centre); hand.position.copy(centre).negate(); pivot.add(hand); pair.add(pivot);
    sideList.push({ pivot, axis: ALONG.clone().multiply(V(side, 1, 1)), side });
  }
  pair.userData.move = (time) => {     // the right wrist opens and closes the throttle; both hands take up the road's trembling
    const push = clamp((findSpeed(time + 0.18) - findSpeed(Math.max(0, time - 0.18))) / 16, -1, 1), tremble = 0.006 * Math.sin(time * 31) + 0.004 * Math.sin(time * 47 + 1);
    for (const { pivot, axis, side } of sideList) pivot.quaternion.setFromAxisAngle(axis, side > 0 ? 0.13 * push + tremble : -0.02 * push - tremble);
  };
  return pair;
}
