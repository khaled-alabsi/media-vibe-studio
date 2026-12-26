// A motorcycle of our own design, of no brand, built from its real parts, so that it can stand whole, lie in pieces and be put together again. Forward is +z,
// the ground is y = 0, the middle between the axles z = 0. Every part is a group whose own middle is where it stands on the whole motorcycle.
import * as THREE from "three";

import {buildLoft, buildPlate, buildRod, buildTube, vec} from "./workshop_shapes.mjs";

const WHEEL = 0.34, REAR_Z = -0.76, FRONT_Z = 0.8, SIDES = [-1, 1];
// How the motorcycle is painted: as it was ridden for years, and as it is built anew.
export const LOOK_DICT = {
  ridden: {paint: "#0f4a63", stripe: "#efe6d2", seat: "#6b3a1f", scratchCount: 90},
  anew: {paint: "#9c1f16", stripe: "#f1ece2", seat: "#1f1d1c", scratchCount: 0},
};

const makeMaterials = (random, look) => {
  const canvas = Object.assign(document.createElement("canvas"), {width: 256, height: 256}), pen = canvas.getContext("2d");
  pen.fillStyle = "#808080";
  pen.fillRect(0, 0, 256, 256);
  for (let k = 0; k < 2400; k += 1) {
    pen.fillStyle = random() < 0.5 ? "rgba(0,0,0,0.2)" : "rgba(255,255,255,0.17)";
    pen.beginPath();
    pen.arc(random() * 256, random() * 256, 0.6 + random(), 0, Math.PI * 2);
    pen.fill();
  }
  const grain = Object.assign(new THREE.CanvasTexture(canvas), {wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping});
  grain.repeat.set(5, 5);

  return {
    paint: new THREE.MeshPhysicalMaterial({color: look.paint, metalness: 0.35, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.05}),
    stripe: new THREE.MeshPhysicalMaterial({color: look.stripe, metalness: 0.05, roughness: 0.4, clearcoat: 1, clearcoatRoughness: 0.06}),
    chrome: new THREE.MeshStandardMaterial({color: "#d4d7dc", metalness: 1, roughness: 0.13}),
    alloy: new THREE.MeshStandardMaterial({color: "#b4b6ba", metalness: 1, roughness: 0.36, bumpMap: grain, bumpScale: 0.5}),
    steel: new THREE.MeshStandardMaterial({color: "#7a7d84", metalness: 1, roughness: 0.33, bumpMap: grain, bumpScale: 0.5}),
    black: new THREE.MeshStandardMaterial({color: "#1d1e22", metalness: 0.5, roughness: 0.42, bumpMap: grain, bumpScale: 0.4}),
    rubber: new THREE.MeshStandardMaterial({color: "#141415", roughness: 0.82, bumpMap: grain, bumpScale: 1}),
    leather: new THREE.MeshPhysicalMaterial({color: look.seat, roughness: 0.52, clearcoat: 0.25, clearcoatRoughness: 0.5, bumpMap: grain, bumpScale: 1.4}),
    glass: new THREE.MeshPhysicalMaterial({color: "#e9edec", roughness: 0.3, clearcoat: 0.6, clearcoatRoughness: 0.15}),
    red: new THREE.MeshPhysicalMaterial({color: "#a8180f", roughness: 0.2, clearcoat: 1}),
  };
};

function buildWheel({rubber, black, chrome, steel, alloy}, isRear) {
  const wheel = new THREE.Group(), half = isRear ? 0.085 : 0.06, line = [[0.245, -0.7], [0.28, -0.95], [0.308, -1], [0.328, -0.78], [0.338, -0.4], [0.34, 0], [0.338, 0.4], [0.328, 0.78], [0.308, 1], [0.28, 0.95], [0.245, 0.7]];
  const lathe = (list, material) => new THREE.Mesh(new THREE.LatheGeometry(list.map(([r, y]) => new THREE.Vector2(r, y * half)), 80).rotateZ(Math.PI / 2), material);
  wheel.add(lathe(line, rubber), lathe([[0.232, -0.78], [0.256, -0.76], [0.25, -0.5], [0.226, -0.3], [0.226, 0.3], [0.25, 0.5], [0.256, 0.76], [0.232, 0.78], [0.214, 0.2], [0.214, -0.2], [0.232, -0.78]], chrome));
  const groove = new THREE.InstancedMesh(new THREE.BoxGeometry(half * 0.8, 0.006, 0.013), new THREE.MeshStandardMaterial({color: "#050505", roughness: 1}), 60), place = new THREE.Object3D();
  for (let k = 0; k < 60; k += 1) {
    const turn = Math.floor(k / 2) / 30 * Math.PI * 2 + (k % 2) * 0.1, side = k % 2 ? 1 : -1;
    place.position.set(side * half * 0.46, Math.cos(turn) * 0.3345, Math.sin(turn) * 0.3345);
    place.rotation.set(turn, 0, 0);
    place.rotateY(side * 0.55);
    place.updateMatrix();
    groove.setMatrixAt(k, place.matrix);
  }
  wheel.add(groove, buildRod([-half * 0.9, 0, 0], [half * 0.9, 0, 0], 0.036, alloy, {round: 28}));
  for (let k = 0; k < 36; k += 1) {                                                      // wire spokes, crossed as on an old wheel
    const turn = k / 36 * Math.PI * 2, side = k % 2 ? 1 : -1, lean = (Math.floor(k / 2) % 2 ? 1 : -1) * 0.42;
    wheel.add(buildRod([side * half * 0.72, Math.cos(turn) * 0.04, Math.sin(turn) * 0.04], [side * half * 0.12, Math.cos(turn + lean) * 0.222, Math.sin(turn + lean) * 0.222], 0.0024, chrome, {round: 6}));
  }
  for (const side of isRear ? [-1] : SIDES) {
    const ring = new THREE.Shape().absarc(0, 0, isRear ? 0.125 : 0.16, 0, Math.PI * 2);
    ring.holes.push(new THREE.Path().absarc(0, 0, isRear ? 0.07 : 0.1, 0, Math.PI * 2, true));
    for (let k = 0; k < 18; k += 1) {
      const turn = k / 18 * Math.PI * 2, far = (isRear ? 0.097 : 0.13) + (k % 2 ? 0.012 : -0.01);
      ring.holes.push(new THREE.Path().absarc(Math.cos(turn) * far, Math.sin(turn) * far, 0.007, 0, Math.PI * 2, true));
    }
    const disc = new THREE.Mesh(new THREE.ExtrudeGeometry(ring, {depth: 0.006, bevelEnabled: false, curveSegments: 40}).rotateY(Math.PI / 2), steel);
    disc.position.x = side * (half * 0.8 + 0.008);
    wheel.add(disc, buildRod([side * half * 0.7, 0, 0], [side * (half * 0.8 + 0.02), 0, 0], 0.075, black, {round: 28}));
  }

  return wheel;
}

function buildEngine({alloy, chrome, black, steel}) {
  const engine = new THREE.Group();
  engine.add(new THREE.Mesh(buildLoft([[-0.29, 0.41, 0.075, 0.08, 3, 3], [-0.17, 0.41, 0.105, 0.115, 3, 3], [0.1, 0.38, 0.115, 0.135, 3, 3], [0.24, 0.37, 0.08, 0.09, 3, 3]], {round: 32}), alloy));
  for (const side of SIDES) {
    for (const [z, y, r] of [[0.08, 0.38, 0.125], [-0.18, 0.41, 0.092]]) {
      engine.add(buildRod([side * 0.09, y, z], [side * 0.152, y, z], r, alloy, {round: 44}), buildRod([side * 0.152, y, z], [side * 0.17, y, z], r * 0.8, chrome, {round: 44, endRadius: r * 0.7}), buildRod([side * 0.17, y, z], [side * 0.178, y, z], r * 0.36, black, {round: 28}));
      for (let k = 0; k < 7; k += 1) {
        const turn = k / 7 * Math.PI * 2;
        engine.add(buildRod([side * 0.15, y + Math.sin(turn) * r * 0.89, z + Math.cos(turn) * r * 0.89], [side * 0.163, y + Math.sin(turn) * r * 0.89, z + Math.cos(turn) * r * 0.89], 0.008, chrome, {round: 6}));
      }
    }
  }
  for (const [z, lean] of [[0.15, 0.4], [-0.1, -0.4]]) {                                // two cylinders in a V, with their cooling fins
    const cylinder = new THREE.Group(), head = new THREE.Mesh(buildLoft([[-0.02, 0, 0.088, 0.088, 3, 3], [0.03, 0, 0.096, 0.096, 4, 4], [0.055, 0, 0.055, 0.055, 2, 2]], {round: 28}).rotateX(-Math.PI / 2), chrome);
    cylinder.add(new THREE.Mesh(buildLoft([[-0.15, 0, 0.084, 0.084, 3, 3], [0.15, 0, 0.086, 0.086, 3, 3]], {round: 32, fine: 1}).rotateX(-Math.PI / 2), black));
    for (let k = 0; k < 13; k += 1) {
      const wide = 0.1 + Math.sin(k / 12 * Math.PI) * 0.012, plate = new THREE.Mesh(buildLoft([[-0.0045, 0, wide * 0.98, wide * 0.98, 3, 3], [0.0045, 0, wide, wide, 3, 3]], {round: 32, fine: 1}).rotateX(-Math.PI / 2), k > 9 ? alloy : steel);
      plate.position.y = -0.115 + k * 0.0205;
      cylinder.add(plate);
    }
    head.position.y = 0.165;
    cylinder.add(head);
    cylinder.position.set(0, 0.575, z);
    cylinder.rotation.x = lean;
    engine.add(cylinder);
  }
  // the air cleaner between the cylinders: its pipe, its round cover and the cover's screws
  engine.add(buildRod([0, 0.6, 0.025], [0.13, 0.6, 0.025], 0.036, black, {round: 28}), buildRod([0.125, 0.6, 0.025], [0.158, 0.6, 0.025], 0.074, black, {round: 48}), buildRod([0.158, 0.6, 0.025], [0.17, 0.6, 0.025], 0.074, chrome, {round: 48, endRadius: 0.064}));
  for (let k = 0; k < 3; k += 1) {
    const turn = k / 3 * Math.PI * 2 + 0.5, y = 0.6 + Math.sin(turn) * 0.042, z = 0.025 + Math.cos(turn) * 0.042;
    engine.add(buildRod([0.168, y, z], [0.175, y, z], 0.007, steel, {round: 6}));
  }

  return engine;
}

// {partDict: {name: group}, material}. A part's group stands at its own middle, and `userData.home` is where that is on the whole motorcycle.
export function buildMotorcycle(random, look) {
  const material = makeMaterials(random, look), {paint, stripe, chrome, alloy, steel, black, rubber, leather, glass, red} = material, partDict = {};
  const keep = (name, ...meshList) => {
    const inner = new THREE.Group(), outer = new THREE.Group();
    inner.add(...meshList);
    const middle = new THREE.Box3().setFromObject(inner).getCenter(vec(0, 0, 0));
    inner.position.copy(middle).negate();
    outer.add(inner);
    outer.position.copy(middle);
    outer.userData.home = middle.clone();
    outer.traverse((one) => { if (one.isMesh) one.castShadow = one.receiveShadow = true; });
    partDict[name] = outer;
  };
  const wheelAt = (isRear, z) => {
    const wheel = buildWheel(material, isRear);
    wheel.position.set(0, WHEEL, z);
    return wheel;
  };
  keep("rear", wheelAt(true, REAR_Z));
  keep("front", wheelAt(false, FRONT_Z));
  keep("engine", buildEngine(material));
  keep("frame", ...SIDES.flatMap((side) => [
    buildTube([[side * 0.035, 0.86, 0.42], [side * 0.11, 0.66, 0.39], [side * 0.125, 0.3, 0.33], [side * 0.125, 0.21, 0.2], [side * 0.125, 0.21, -0.25], [side * 0.125, 0.33, -0.36], [side * 0.112, 0.6, -0.37], [side * 0.109, 0.735, -0.385]], 0.019, black, {steps: 70}),
    buildTube([[side * 0.03, 0.9, 0.4], [side * 0.09, 0.82, 0.12], [side * 0.11, 0.73, -0.26], [side * 0.105, 0.735, -0.62], [side * 0.08, 0.76, -0.84]], 0.017, black, {steps: 50}),
    buildPlate([[-0.39, 0.29], [-0.25, 0.27], [-0.24, 0.4], [-0.35, 0.44]], 0.012, black, {x: side * 0.136}), buildRod([side * 0.13, 0.32, -0.29], [side * 0.27, 0.32, -0.29], 0.015, rubber)]),
  buildRod([0, 0.94, 0.385], [0, 0.78, 0.45], 0.034, black, {round: 24}),
  buildTube([[0.12, 0.21, -0.02], [0.2, 0.12, -0.06], [0.27, 0.012, -0.1]], 0.011, black, {steps: 20}), buildRod([0.25, 0.01, -0.095], [0.315, 0.01, -0.115], 0.012, black));       // the stand it leans on
  keep("fork", ...SIDES.flatMap((side) => [
    buildRod([side * 0.095, WHEEL - 0.01, FRONT_Z], [side * 0.095, 0.62, 0.62], 0.029, alloy, {round: 24}), buildRod([side * 0.095, 0.6, 0.63], [side * 0.095, 0.98, 0.39], 0.02, chrome, {round: 24}),
    buildRod([side * 0.095, 0.605, 0.628], [side * 0.095, 0.64, 0.607], 0.034, black, {round: 24})]),
  buildRod([-0.12, WHEEL, FRONT_Z], [0.12, WHEEL, FRONT_Z], 0.012, chrome), buildTube([[0.13, 0.96, 0.42], [0.142, 0.78, 0.5], [0.132, 0.62, 0.6], [0.126, 0.46, 0.68]], 0.0055, black, {steps: 40, round: 8}), ...[[0.94, 0.415], [0.77, 0.525]].map(([y, z]) => buildPlate([[z - 0.03, y - 0.02], [z + 0.04, y - 0.02], [z + 0.04, y + 0.014], [z - 0.03, y + 0.014]], 0.25, black)));
  keep("bars", buildTube([[-0.38, 1.03, 0.22], [-0.25, 1.06, 0.31], [-0.11, 1.0, 0.39], [0.11, 1.0, 0.39], [0.25, 1.06, 0.31], [0.38, 1.03, 0.22]], 0.0125, chrome, {steps: 80}), ...SIDES.flatMap((side) => [
    buildRod([side * 0.27, 1.056, 0.297], [side * 0.39, 1.027, 0.212], 0.018, rubber), buildTube([[side * 0.24, 1.062, 0.33], [side * 0.3, 1.06, 0.33], [side * 0.39, 1.03, 0.25]], 0.006, chrome, {steps: 20, round: 8}),
    buildRod([side * 0.25, 1.06, 0.31], [side * 0.29, 1.2, 0.27], 0.005, chrome, {round: 8}), new THREE.Mesh(new THREE.SphereGeometry(0.052, 32, 20).scale(1, 0.72, 0.28).translate(side * 0.3, 1.225, 0.262), chrome)]));
  const shell = new THREE.Mesh(new THREE.SphereGeometry(0.098, 40, 24).scale(1, 1, 0.92).translate(0, 0.855, 0.58), paint), pane = new THREE.Mesh(new THREE.SphereGeometry(0.09, 40, 20, 0, Math.PI * 2, 0, 0.9).rotateX(Math.PI / 2).scale(1, 1, 0.42).translate(0, 0.855, 0.648), glass);
  keep("lamp", shell, pane, new THREE.Mesh(new THREE.TorusGeometry(0.088, 0.011, 14, 60).translate(0, 0.855, 0.642), chrome));
  const tank = buildLoft([[-0.17, 0.79, 0.06, 0.045, 2, 2], [-0.1, 0.815, 0.1, 0.08, 2.4, 2], [0.03, 0.845, 0.15, 0.108, 2.6, 2.4], [0.16, 0.86, 0.175, 0.118, 2.7, 2.6], [0.28, 0.86, 0.155, 0.1, 2.5, 2.4], [0.36, 0.85, 0.09, 0.06, 2.2, 2.2]],
    {round: 72, fine: 8, dent: (v, turn) => -0.11 * Math.exp(-(((v - 0.25) / 0.17) ** 2)) * Math.exp(-(((Math.abs(Math.cos(turn)) - 0.93) / 0.12) ** 2))});
  const skin = Object.assign(document.createElement("canvas"), {width: 1024, height: 1024}), pen = skin.getContext("2d");      // round the tank is x (the top at a half), along it is y, the front below
  pen.fillStyle = look.paint;
  pen.fillRect(0, 0, 1024, 1024);
  for (const side of [0, 1]) {                                                           // a light band along each flank, with a thin line over it
    const at = (x) => (side ? 1024 - x : x);
    const run = (from, to, colour) => {
      pen.fillStyle = colour;
      pen.beginPath();
      pen.moveTo(at((from + to) / 2), 90);
      pen.bezierCurveTo(at(from), 260, at(from), 700, at(from + 14), 1000);
      pen.lineTo(at(to + 14), 1000);
      pen.bezierCurveTo(at(to), 700, at(to), 260, at((from + to) / 2), 90);
      pen.fill();
    };
    run(232, 296, look.stripe);
    run(308, 318, look.stripe);
  }
  for (let k = 0; k < look.scratchCount; k += 1) {                                        // years on the road: fine scratches down to the metal, most of them along the ride
    const x = random() * 1024, y = 120 + random() * 800, long = 20 + 110 * random() ** 2;
    Object.assign(pen, {strokeStyle: `rgba(214,216,214,${0.2 + 0.5 * random()})`, lineWidth: 0.8 + 2.2 * random() ** 3});
    pen.beginPath();
    pen.moveTo(x, y);
    pen.lineTo(x + (random() - 0.5) * 46, y + long);
    pen.stroke();
  }
  const skinMap = Object.assign(new THREE.CanvasTexture(skin), {colorSpace: THREE.SRGBColorSpace, anisotropy: 8});
  keep("tank", new THREE.Mesh(tank, new THREE.MeshPhysicalMaterial({map: skinMap, metalness: 0.25, roughness: 0.32, clearcoat: 1, clearcoatRoughness: 0.05})), buildRod([0, 0.965, 0.18], [0, 0.985, 0.18], 0.04, chrome, {round: 36}));
  keep("seat", new THREE.Mesh(buildLoft([[-0.78, 0.86, 0.075, 0.03, 2.4, 2], [-0.66, 0.825, 0.125, 0.045, 3, 2], [-0.42, 0.79, 0.135, 0.045, 3, 2], [-0.24, 0.795, 0.11, 0.04, 2.6, 2], [-0.15, 0.81, 0.07, 0.025, 2, 2]], {round: 40, fine: 6}), leather));
  const guard = (z, from, to, far, wide) => new THREE.Mesh(buildLoft(Array.from({length: 13}, (_, k) => {
    const turn = from + (to - from) * k / 12, thin = k === 0 || k === 12 ? 0.6 : 1;
    return [Math.sin(turn) * far, Math.cos(turn) * far, wide * thin, 0.014 * thin, 2.4, 1];
  }), {round: 28}).translate(0, WHEEL, z), paint);
  keep("tail", guard(REAR_Z, -1.25, 0.5, 0.385, 0.092), new THREE.Mesh(new THREE.SphereGeometry(0.036, 28, 18).scale(1.3, 0.8, 0.8).translate(0, 0.575, -1.115), red), ...SIDES.map((side) => buildRod([side * 0.105, 0.74, -0.7], [side * 0.09, 0.62, -0.99], 0.008, chrome)));
  keep("guard", guard(FRONT_Z, -0.95, 0.55, 0.372, 0.066));
  keep("pipes", ...[[0.27, 0.665, 0.2], [0.08, 0.62, -0.2]].flatMap(([front, y, z], k) => [
    buildTube(k ? [[0.07, y, z], [0.15, 0.54, -0.27], [0.17, 0.36, -0.33], [0.175, 0.31, -0.45]] : [[0.07, y, z + 0.05], [0.16, 0.58, 0.36], [0.17, 0.34, 0.31], [0.17, 0.23, 0.12], [0.17, 0.22, -0.3], [0.18, 0.22, -0.45]], 0.024, chrome, {steps: 60, round: 20}),
    buildTube(k ? [[0.176, 0.312, -0.44], [0.19, 0.33, -0.7], [0.195, 0.36, -1.06]] : [[0.18, 0.22, -0.44], [0.195, 0.225, -0.7], [0.2, 0.25, -1.04]], 0.042, chrome, {steps: 40, round: 28, taper: (u) => 0.6 + 0.4 * Math.min(1, u * 5) - 0.12 * Math.max(0, (u - 0.8) / 0.2)}),
    buildRod(k ? [0.195, 0.359, -1.05] : [0.2, 0.249, -1.03], k ? [0.195, 0.361, -1.066] : [0.2, 0.251, -1.046], 0.03, black, {round: 24})]));
  const coil = (side) => new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({length: 121}, (_, k) => {
    const turn = k / 120 * Math.PI * 18;
    return vec(side * 0.155 + Math.cos(turn) * 0.03, 0.4 + k / 120 * 0.28, -0.72 + k / 120 * 0.13 + Math.sin(turn) * 0.03);
  })), 240, 0.0062, 8, false), chrome);
  const chain = buildTube([[0.095, 0.44, -0.26], [0.095, 0.4, -0.52], [0.095, 0.392, -0.75], [0.095, 0.34, -0.812], [0.095, 0.288, -0.75], [0.095, 0.31, -0.52], [0.095, 0.34, -0.26]], 0.007, steel, {steps: 90, round: 8});
  keep("arm", chain, ...SIDES.flatMap((side) => [buildPlate([[-0.27, 0.36], [-0.27, 0.42], [-0.76, 0.375], [-0.8, 0.34], [-0.76, 0.305]], 0.022, alloy, {x: side * 0.12}), coil(side), buildRod([side * 0.155, 0.36, -0.735], [side * 0.155, 0.73, -0.575], 0.013, black)]),
    buildRod([-0.14, 0.39, -0.29], [0.14, 0.39, -0.29], 0.02, steel), buildRod([-0.16, WHEEL, REAR_Z], [0.16, WHEEL, REAR_Z], 0.012, chrome));

  return {partDict, material};
}

// A closed riding helmet of its own middle, its visor towards +z; `crushed`: a heavy wheel went over its side (+x) and pressed it in.
export function buildHelmet({stripe, paint, black}, crushed) {
  const group = new THREE.Group(), dark = new THREE.MeshPhysicalMaterial({color: "#0d1115", roughness: 0.08, clearcoat: 1}), radius = 0.14;
  const press = (x, y, z, out = 1) => {
    if (!crushed) return [x, y, z];
    return [Math.min(x, pressedAt(y, z) + (out - 1) * radius * 1.6 + Math.max(0, x) * 0.05), y * 1.1, z * 1.07];      // every layer keeps its place over the one under it
  };
  // How far out the pressed side still reaches: broken plates that meet at sharp edges, deepest in the middle.
  const pressedAt = (y, z) => {
    const far = Math.hypot(y * 0.9, z * 0.8) / radius, plate = Math.max(0.22 * (z - 0.02) + 0.1 * (y + 0.01), -0.26 * (z - 0.02) + 0.06 * (y + 0.01), -0.3 * (y + 0.01));
    return 0.03 + 0.6 * plate + 0.05 * far * far;
  };
  // A piece of the shell: `from` and `wide` go round the head, `top` and `high` from the crown down, `out` lifts it off the shell.
  const piece = (from, wide, top, high, out, material, [across, down] = [96, 64]) => {
    const geometry = new THREE.SphereGeometry(radius * out, across, down, from, wide, top, high), spots = geometry.attributes.position;
    for (let k = 0; k < spots.count; k += 1) {
      const y = spots.getY(k), jaw = y < 0 && spots.getZ(k) > 0 ? 1 + 0.9 * -y : 1;
      spots.setXYZ(k, ...press(spots.getX(k) * 0.9, y, spots.getZ(k) * 1.1 * jaw, out));
    }
    geometry.computeVertexNormals();
    group.add(new THREE.Mesh(geometry, Object.assign(material.clone(), {side: THREE.DoubleSide})));
  };
  piece(0, Math.PI * 2, 0, 2.42, 1, stripe);
  piece(0, Math.PI * 2, 2.36, 0.07, 1.012, black, [96, 4]);
  piece(Math.PI * 0.03, Math.PI * 0.94, 1.12, 0.66, 1.008, black);                        // the rubber round the visor
  piece(Math.PI * 0.05, Math.PI * 0.9, 1.17, 0.56, 1.02, dark);
  piece(Math.PI * 1.44, Math.PI * 0.12, 0.05, 1.75, 1.004, paint, [12, 64]);               // a band over the crown, back and front
  piece(Math.PI * 0.44, Math.PI * 0.12, 0.05, 1.05, 1.004, paint, [12, 64]);
  if (crushed) {                                                                         // the cracks the weight left
    const crack = (list, wide = 0.0024) => group.add(buildTube(list.map(([y, z]) => [pressedAt(y / 1.1, z / 1.07) + 0.0075, y, z]), wide, black, {steps: 60, round: 6}));
    crack([[0.105, 0.07], [0.07, 0.045], [0.045, 0.05], [0.02, 0.028], [-0.01, 0.022]], 0.003);
    crack([[-0.01, 0.022], [-0.02, -0.02], [-0.012, -0.05], [-0.03, -0.09], [-0.02, -0.12]], 0.003);
    crack([[-0.01, 0.022], [-0.04, 0.03], [-0.06, 0.02], [-0.095, 0.03]], 0.003);
    crack([[0.045, 0.05], [0.05, 0.01], [0.075, -0.02], [0.08, -0.05]]);
    crack([[-0.012, -0.05], [0.03, -0.07], [0.04, -0.1]]);
    crack([[-0.02, -0.02], [-0.06, -0.035], [-0.085, -0.06]]);
  }
  group.traverse((one) => { if (one.isMesh) one.castShadow = one.receiveShadow = true; });

  return group;
}
