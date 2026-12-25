// The last rider: a man on a chopper seen from behind, who rides away from us into the dusk. His front is towards -Z, metres.
import * as THREE from "three";
import { makeWheel } from "./machines.mjs";

const V = (x, y, z) => new THREE.Vector3(x, y, z);
// nearly black against the low sun, with a thin warm rim on the side that faces it
function rimmed(options, rim) {
  const material = new THREE.MeshStandardMaterial(options);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.rimPower = { value: rim };
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", "#include <common>\nuniform float rimPower;")
      .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += vec3(1., .4, .13) * rimPower * smoothstep(.45, .98, -normal.x) * pow(1. - abs(normal.z), 1.5);");
  };
  material.customProgramCacheKey = () => "rimmed";
  return material;
}
// a soft solid drawn along a path: at each knot [point, half width, half depth], an elliptic ring; wrinkles make folds
export function loft(knotList, material, { steps = 36, sides = 40, wrinkle = 0, square = 2 } = {}) {
  const curve = new THREE.CatmullRomCurve3(knotList.map(([point]) => point), false, "catmullrom", 0.4);
  const position = [], index = [];
  for (let i = 0; i <= steps; i += 1) {
    const share = i / steps, at = share * (knotList.length - 1), k = Math.min(knotList.length - 2, Math.floor(at)), part = at - k;
    const centre = curve.getPoint(share), along = curve.getTangent(share).normalize();
    const reference = Math.abs(along.z) > 0.8 ? V(0, 1, 0) : V(0, 0, 1);
    const u = V(0, 0, 0).crossVectors(along, reference).normalize(), v = V(0, 0, 0).crossVectors(u, along).normalize();
    const wide = THREE.MathUtils.lerp(knotList[k][1], knotList[k + 1][1], part), deep = THREE.MathUtils.lerp(knotList[k][2], knotList[k + 1][2], part);
    for (let j = 0; j < sides; j += 1) {
      const a = j / sides * Math.PI * 2, cos = Math.cos(a), sin = Math.sin(a);
      const round = Math.pow(Math.pow(Math.abs(cos), square) + Math.pow(Math.abs(sin), square), -1 / square);
      const fold = 1 + wrinkle * (Math.sin(share * 37 + 2.2 * Math.sin(a * 3)) * 0.6 + Math.sin(share * 19 - a * 5) * 0.4);
      const point = centre.clone().addScaledVector(u, cos * round * wide * fold).addScaledVector(v, sin * round * deep * fold);
      position.push(point.x, point.y, point.z);
    }
  }
  for (let i = 0; i < steps; i += 1) for (let j = 0; j < sides; j += 1) {
    const a = i * sides + j, b = i * sides + (j + 1) % sides, c = a + sides, d = b + sides;
    index.push(a, c, b, b, c, d);
  }
  // both ends are closed
  for (const [ring, end, turn] of [[0, 0, false], [steps, 1, true]]) {
    const middle = curve.getPoint(end), n = position.length / 3;
    position.push(middle.x, middle.y, middle.z);
    for (let j = 0; j < sides; j += 1) { const a = ring * sides + j, b = ring * sides + (j + 1) % sides; if (turn) index.push(a, n, b); else index.push(a, b, n); }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return new THREE.Mesh(geometry, material);
}
const tube = (pointList, radius, material) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pointList, false, "catmullrom", 0.3), 40, radius, 12), material);
function ball(radius, material, x, y, z, scale = [1, 1, 1]) {
  const mesh = new THREE.Mesh(new THREE.SphereGeometry(radius, 32, 22), material);
  mesh.position.set(x, y, z); mesh.scale.set(...scale);
  return mesh;
}

function makeChopper() {
  const bike = new THREE.Group();
  const paint = rimmed({ color: "#140f10", metalness: 0.4, roughness: 0.25 }, 0.5), chrome = rimmed({ color: "#8d8780", metalness: 1, roughness: 0.22 }, 0.4);
  const dark = rimmed({ color: "#0e0c0b", metalness: 0.3, roughness: 0.75 }, 0.18), hide = rimmed({ color: "#120c09", roughness: 0.6 }, 0.3);
  for (const [z, radius, fat] of [[0.75, 0.34, 0.095], [-1.15, 0.36, 0.055]]) {
    const wheel = makeWheel(radius, fat);
    wheel.rotation.y = Math.PI / 2; wheel.position.set(0, radius, z);
    bike.add(wheel);
  }
  // the rear fender: a rounded cap over the tyre, ending in a lip
  const arch = (from, to) => Array.from({ length: 9 }, (_, n) => { const a = from + n / 8 * (to - from); return [V(0, 0.34 + Math.sin(a) * 0.375, 0.75 + Math.cos(a) * 0.375), 0.118, 0.032]; });
  bike.add(loft(arch(2.45, 0.12), paint, { square: 2.4 }));
  // pipes on both sides, each ending in a muffler with a dark mouth
  for (const x of [-1, 1]) {
    bike.add(tube([V(x * 0.08, 0.55, -0.35), V(x * 0.19, 0.33, -0.3), V(x * 0.21, 0.31, 0.3), V(x * 0.22, 0.35, 0.8)], 0.028, chrome));
    bike.add(loft([[V(x * 0.22, 0.345, 0.62), 0.032, 0.032], [V(x * 0.22, 0.36, 0.86), 0.05, 0.05], [V(x * 0.225, 0.39, 1.2), 0.05, 0.05]], chrome));
    const mouth = new THREE.Mesh(new THREE.CircleGeometry(0.036, 24), dark); mouth.position.set(x * 0.225, 0.39, 1.203); bike.add(mouth);
    // shock, frame rail, foot peg on its forward control, fork and the high handlebar
    bike.add(tube([V(x * 0.15, 0.36, 0.77), V(x * 0.15, 0.7, 0.66)], 0.026, chrome), tube([V(x * 0.12, 0.34, 0.75), V(x * 0.12, 0.34, 0), V(x * 0.1, 0.45, -0.55), V(x * 0.05, 0.95, -0.72)], 0.022, paint));
    bike.add(tube([V(x * 0.1, 0.4, -0.58), V(x * 0.37, 0.37, -0.66)], 0.017, chrome), tube([V(x * 0.075, 0.36, -1.15), V(x * 0.075, 0.98, -0.72)], 0.024, chrome));
    bike.add(tube([V(x * 0.05, 0.98, -0.72), V(x * 0.2, 1.06, -0.55), V(x * 0.36, 1.36, -0.37), V(x * 0.4, 1.47, -0.3), V(x * 0.52, 1.47, -0.24)], 0.015, chrome), tube([V(x * 0.44, 1.47, -0.28), V(x * 0.54, 1.47, -0.23)], 0.022, dark));
    // the thin sissy bar
    bike.add(tube([V(x * 0.11, 0.6, 1.0), V(x * 0.075, 0.95, 1.06), V(x * 0.045, 1.08, 1.08), V(0, 1.11, 1.085)], 0.008, chrome));
  }
  // engine, tank, saddle and the pillion pad
  for (const [y, z, lean] of [[0.55, -0.3, -0.35], [0.55, -0.02, 0.35]]) {
    for (let n = 0; n < 6; n += 1) { const fin = new THREE.Mesh(new THREE.CylinderGeometry(0.11, 0.11, 0.016, 20), chrome); fin.position.set(0, y + n * 0.034 - 0.08, z + lean * n * 0.03); fin.rotation.x = lean; bike.add(fin); }
  }
  bike.add(ball(0.13, chrome, 0, 0.4, -0.15, [1.35, 1, 1.5]), ball(1, paint, 0, 0.86, -0.3, [0.15, 0.13, 0.33]));
  bike.add(loft([[V(0, 0.8, -0.05), 0.07, 0.035], [V(0, 0.72, 0.22), 0.17, 0.055], [V(0, 0.75, 0.45), 0.155, 0.05], [V(0, 0.83, 0.62), 0.09, 0.04], [V(0, 0.77, 0.86), 0.075, 0.03]], hide));
  // the tail lamp and the number plate under it
  const lampGlow = new THREE.MeshStandardMaterial({ color: "#5a0705", emissive: "#ff2010", emissiveIntensity: 7 });
  bike.add(ball(0.042, lampGlow, 0, 0.6, 1.13, [1, 0.8, 0.7]), ball(0.052, chrome, 0, 0.6, 1.11, [1, 0.85, 0.5]));
  const plate = new THREE.Mesh(new THREE.BoxGeometry(0.17, 0.1, 0.012), rimmed({ color: "#6d665a", metalness: 0.5, roughness: 0.5 }, 0.1)); plate.position.set(0, 0.5, 1.125); plate.rotation.x = 0.2; bike.add(plate);
  return bike;
}

function makeMan() {
  const man = new THREE.Group();
  const jacket = rimmed({ color: "#17100c", roughness: 0.55 }, 1.1), denim = rimmed({ color: "#0d0f15", roughness: 0.92 }, 0.3);
  const boot = rimmed({ color: "#0d0907", roughness: 0.45 }, 0.6), glove = rimmed({ color: "#120b07", roughness: 0.5 }, 0.6);
  const skin = rimmed({ color: "#5a3424", roughness: 0.6 }, 0.9), hair = rimmed({ color: "#241a12", roughness: 0.8 }, 1.3);
  const helmet = rimmed({ color: "#15130f", metalness: 0.2, roughness: 0.2 }, 0.9);
  // the jacket: a hem that stands off the hips, a waist, broad shoulders, a collar
  man.add(loft([[V(0, 0.85, 0.27), 0.222, 0.16], [V(0, 0.9, 0.27), 0.214, 0.15], [V(0, 0.93, 0.27), 0.188, 0.132], [V(0, 1.05, 0.29), 0.188, 0.128], [V(0, 1.2, 0.32), 0.21, 0.136], [V(0, 1.34, 0.34), 0.232, 0.134], [V(0, 1.43, 0.35), 0.238, 0.112], [V(0, 1.49, 0.35), 0.165, 0.09], [V(0, 1.525, 0.345), 0.08, 0.075]], jacket, { steps: 80, sides: 64, wrinkle: 0.055, square: 2.5 }));
  man.add(loft([[V(0, 0.77, 0.27), 0.155, 0.12], [V(0, 0.9, 0.27), 0.165, 0.12]], denim));     // the seat of his jeans
  const collar = new THREE.Mesh(new THREE.TorusGeometry(0.072, 0.022, 10, 32), jacket); collar.position.set(0, 1.525, 0.345); collar.rotation.x = Math.PI / 2; man.add(collar);
  man.add(loft([[V(0, 1.49, 0.34), 0.058, 0.058], [V(0, 1.62, 0.33), 0.052, 0.055]], skin));
  // an open helmet with hair under its rim, and the ears
  const shell = new THREE.Mesh(new THREE.SphereGeometry(0.128, 40, 24, 0, Math.PI * 2, 0, Math.PI * 0.6), helmet); shell.position.set(0, 1.68, 0.325); shell.scale.set(1, 1.04, 1.08); shell.rotation.x = 0.12; man.add(shell);
  man.add(ball(0.098, hair, 0, 1.655, 0.335, [1, 1, 1.05]), ball(0.025, skin, -0.104, 1.64, 0.32, [0.55, 1.15, 1]), ball(0.025, skin, 0.104, 1.64, 0.32, [0.55, 1.15, 1]));
  for (let n = 0; n < 26; n += 1) {     // locks that the wind lifts at the neck
    const a = -1.25 + n / 25 * 2.5, lift = Math.sin(n * 7.7);
    man.add(loft([[V(Math.sin(a) * 0.085, 1.64, 0.33 + Math.cos(a) * 0.09), 0.02, 0.014], [V(Math.sin(a) * 0.098 + 0.012 * lift, 1.575 + 0.02 * lift, 0.345 + Math.cos(a) * 0.105), 0.002, 0.002]], hair, { steps: 6, sides: 8 }));
  }
  const seam = tube([V(0, 0.9, 0.398), V(0, 1.05, 0.403), V(0, 1.25, 0.452), V(0, 1.42, 0.468)], 0.0045, jacket); man.add(seam);
  for (const x of [-1, 1]) {
    // bent arms up to the high bar, gloved hands closed round the grips
    man.add(loft([[V(x * 0.17, 1.43, 0.34), 0.082, 0.085], [V(x * 0.285, 1.38, 0.3), 0.078, 0.075], [V(x * 0.4, 1.23, 0.12), 0.056, 0.056], [V(x * 0.415, 1.23, 0.08), 0.058, 0.058], [V(x * 0.455, 1.44, -0.2), 0.041, 0.041]], jacket, { steps: 48, wrinkle: 0.06 }));
    man.add(ball(0.05, glove, x * 0.465, 1.47, -0.245, [1.15, 0.9, 1]));
    // thighs forward and out, shins down to the pegs, heeled boots
    man.add(loft([[V(x * 0.09, 0.84, 0.28), 0.105, 0.11], [V(x * 0.2, 0.83, 0.05), 0.095, 0.095], [V(x * 0.31, 0.81, -0.26), 0.068, 0.07]], denim, { wrinkle: 0.03 }));
    man.add(loft([[V(x * 0.31, 0.83, -0.26), 0.07, 0.07], [V(x * 0.335, 0.66, -0.4), 0.064, 0.064], [V(x * 0.34, 0.47, -0.54), 0.056, 0.056]], denim, { wrinkle: 0.022 }));
    man.add(loft([[V(x * 0.34, 0.53, -0.52), 0.064, 0.064], [V(x * 0.342, 0.4, -0.57), 0.062, 0.066], [V(x * 0.345, 0.335, -0.6), 0.066, 0.075]], boot));
    man.add(loft([[V(x * 0.345, 0.34, -0.56), 0.062, 0.045], [V(x * 0.36, 0.34, -0.66), 0.062, 0.042], [V(x * 0.38, 0.34, -0.76), 0.048, 0.03]], boot, { square: 3 }));
  }
  return man;
}

export function makeLastRider() {
  const group = new THREE.Group();
  group.add(makeChopper(), makeMan());
  group.traverse((one) => { one.castShadow = true; });
  const canvas = document.createElement("canvas"); canvas.width = canvas.height = 128;
  const c = canvas.getContext("2d"), glow = c.createRadialGradient(64, 64, 0, 64, 64, 64);
  glow.addColorStop(0, "rgba(255,90,60,1)"); glow.addColorStop(0.2, "rgba(255,40,20,.55)"); glow.addColorStop(1, "rgba(255,20,10,0)");
  c.fillStyle = glow; c.fillRect(0, 0, 128, 128);
  const map = new THREE.CanvasTexture(canvas); map.colorSpace = THREE.SRGBColorSpace;
  const halo = new THREE.Sprite(new THREE.SpriteMaterial({ map, color: new THREE.Color(2.2, 0.9, 0.7), blending: THREE.AdditiveBlending, depthWrite: false, fog: false }));
  halo.position.set(0, 0.6, 1.17);
  group.add(halo);
  Object.assign(group.userData, { glow: 0.2, halo });
  return group;
}
