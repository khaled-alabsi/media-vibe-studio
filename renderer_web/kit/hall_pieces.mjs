// The pieces of the marble concert hall (`hall_kit.mjs`): surfaces, columns, the doors with their chain, the hall inside and the lawn before it.
import * as THREE from "three";
import {RoundedBoxGeometry} from "three/addons/geometries/RoundedBoxGeometry.js";
import {loadImage, makeCanvas, noise, toTexture} from "./daylight_room.mjs";

export const DOOR = {wide: 1.25, high: 4.1, thick: 0.09}, STEP = {high: 0.16, deep: 0.42, count: 7};

// A photographed surface; `tile` is the width of one picture of it in metres.
export async function loadSurface(name, tile, {filter = "none", isWood = false, ...look} = {}) {
  const [colour, rough, relief] = await Promise.all(["colour", "rough", "bumps"].map((kind) => loadImage(`../../assets/hall/${name}-${kind}.jpg`)));
  const dyed = makeCanvas(colour.naturalWidth, colour.naturalHeight), pen = dyed.getContext("2d");
  pen.filter = filter;
  pen.drawImage(colour, 0, 0);
  const [map, roughnessMap, normalMap] = [toTexture(dyed, true), toTexture(rough, false), toTexture(relief, false)];
  [map, roughnessMap, normalMap].forEach((texture) => { texture.wrapS = texture.wrapT = THREE.RepeatWrapping; });

  return Object.assign(new THREE.MeshStandardMaterial({map, roughnessMap, normalMap, ...look}), {userData: {tile, isWood}});
}

// A block that casts and takes shadows. Its surface keeps its size in metres on every side, and the grain of wood runs along an upright board.
export function box(parent, material, [w, h, d], [x, y, z]) {
  const geometry = new THREE.BoxGeometry(w, h, d), uv = geometry.attributes.uv, {tile, isWood} = material.userData;
  if (tile) {
    const isUpright = isWood && (h > w || h > 0.5);
    [[d, h], [d, h], [w, d], [w, d], [w, h], [w, h]].forEach(([wide, tall], side) => {
      for (let k = side * 4; k < side * 4 + 4; k += 1) {
        const across = (uv.getX(k) * wide + x) / tile, up = (uv.getY(k) * tall + y + z) / tile;
        uv.setXY(k, isUpright ? up : across, isUpright ? across : up);
      }
    });
  }
  const mesh = new THREE.Mesh(geometry, material);
  mesh.position.set(x, y, z);
  Object.assign(mesh, {castShadow: true, receiveShadow: true});
  parent.add(mesh);

  return mesh;
}

// One round column with its flutes, its base, the round cushion under its head and the head.
export function addColumn(scene, marble, x, z, high, radius) {
  const outline = new THREE.Shape(), flutes = 20;
  for (let k = 0; k <= flutes * 8; k += 1) {
    const turn = k / (flutes * 8) * Math.PI * 2, far = radius * (1 - 0.055 * Math.abs(Math.sin(turn * flutes / 2)));
    outline[k ? "lineTo" : "moveTo"](far * Math.cos(turn), far * Math.sin(turn));
  }
  const shaft = new THREE.Mesh(new THREE.ExtrudeGeometry(outline, {depth: high - 0.3, bevelEnabled: false, steps: 1}), marble);
  shaft.rotation.x = -Math.PI / 2;
  shaft.position.set(x, 0, z);
  const cushion = new THREE.Mesh(new THREE.CylinderGeometry(radius * 1.24, radius * 0.98, 0.2, 48), marble);
  cushion.position.set(x, high - 0.34, z);
  [shaft, cushion].forEach((mesh) => { Object.assign(mesh, {castShadow: true, receiveShadow: true}); scene.add(mesh); });
  [[0.12, 1.3], [high - 0.12, 1.3]].forEach(([y, wide]) => box(scene, marble, [2 * radius * wide, 0.24, 2 * radius * wide], [x, y, z]));
}

// One leaf of the door, hinged at its outer side: panels, a brass handle.
export function hangDoor(scene, oak, brass, side, open) {
  const hinge = new THREE.Group(), {wide, high, thick} = DOOR;
  hinge.position.set(side * wide, 0, 0);
  hinge.rotation.y = side * open * 1.75;
  scene.add(hinge);
  box(hinge, oak, [wide - 0.012, high, thick], [-side * wide / 2, high / 2, 0]);
  [[0.62, 0.9], [1.78, 1.1], [3.2, 1.45]].forEach(([y, tall]) => {
    box(hinge, oak, [wide - 0.36, tall - 0.12, 0.05], [-side * wide / 2, y, thick / 2 + 0.012]);
    [tall / 2, -tall / 2].forEach((up) => box(hinge, oak, [wide - 0.26, 0.05, 0.07], [-side * wide / 2, y + up, thick / 2 + 0.02]));
    [-1, 1].forEach((one) => box(hinge, oak, [0.05, tall, 0.07], [-side * wide / 2 + one * (wide - 0.26) / 2, y, thick / 2 + 0.02]));
  });
  const handle = new THREE.Mesh(new THREE.CapsuleGeometry(0.02, 0.5, 6, 14), brass);
  handle.position.set(-side * (wide - 0.11), 1.15, thick / 2 + 0.11);
  handle.castShadow = true;
  hinge.add(handle);
  [0.92, 1.38].forEach((y) => box(hinge, brass, [0.03, 0.03, 0.1], [-side * (wide - 0.11), y, thick / 2 + 0.06]));
}

// A chain that runs twice round both handles, behind them and in front of them, so it has no loose end; the lock hangs in its lowest link.
export function addChain(scene, iron, brass) {
  const link = new THREE.TorusGeometry(0.024, 0.0075, 10, 22).scale(1.45, 0.9, 1), axis = new THREE.Vector3(1, 0, 0), LINK_LONG = 0.054;
  const ring = (high, sag) => {
    const pointList = [];
    for (let k = 0; k < 40; k += 1) {
      const turn = k / 40 * Math.PI * 2, across = Math.cos(turn), front = Math.sin(turn);
      const hang = (front > 0 ? sag : 0.02) * (1 - across * across);                                   // it sags where nothing holds it, in front
      pointList.push(new THREE.Vector3(0.158 * Math.sign(across) * Math.abs(across) ** 0.7, high - hang, 0.155 + 0.05 * Math.sign(front) * Math.abs(front) ** 0.6));
    }
    const curve = new THREE.CatmullRomCurve3(pointList, true), count = 2 * Math.round(curve.getLength() / LINK_LONG / 2);
    for (let k = 0; k < count; k += 1) {
      const mesh = new THREE.Mesh(link, iron), roll = new THREE.Quaternion().setFromAxisAngle(axis, k % 2 ? 1.25 : -0.3);
      mesh.position.copy(curve.getPointAt(k / count));
      mesh.quaternion.setFromUnitVectors(axis, curve.getTangentAt(k / count)).multiply(roll);
      Object.assign(mesh, {castShadow: true, receiveShadow: true});
      scene.add(mesh);
    }
  };
  ring(1.27, 0.05);
  ring(1.2, 0.13);
  const lock = new THREE.Group(), dark = new THREE.MeshStandardMaterial({color: "#17120c", roughness: 1});
  const add = (geometry, material, at) => { const mesh = new THREE.Mesh(geometry, material); mesh.position.set(...at); lock.add(mesh); return mesh; };
  add(new RoundedBoxGeometry(0.13, 0.115, 0.045, 5, 0.014), brass, [0, -0.1, 0]);
  add(new THREE.TorusGeometry(0.036, 0.0095, 12, 28, Math.PI), iron, [0, -0.018, 0]);
  [-1, 1].forEach((side) => add(new THREE.CylinderGeometry(0.0095, 0.0095, 0.04, 12), iron, [side * 0.036, -0.036, 0]));
  add(new THREE.CylinderGeometry(0.0095, 0.0095, 0.004, 20), dark, [0, -0.092, 0.023]).rotation.x = Math.PI / 2;
  add(new THREE.BoxGeometry(0.007, 0.026, 0.004), dark, [0, -0.108, 0.023]);
  lock.position.set(0, 1.065, 0.212);
  lock.rotation.set(0.05, 0.22, 0.04);
  lock.traverse((part) => { part.castShadow = part.receiveShadow = true; });
  scene.add(lock);
}

// Many copies of one shape, each at its place: `placeList` holds {x, y, z, turn?, colour?}.
function addCopies(scene, geometry, material, placeList) {
  const mesh = new THREE.InstancedMesh(geometry, material, placeList.length), dummy = new THREE.Object3D();
  placeList.forEach(({x, y, z, turn = 0, colour}, k) => {
    dummy.position.set(x, y, z);
    dummy.rotation.y = turn;
    dummy.updateMatrix();
    mesh.setMatrixAt(k, dummy.matrix);
    if (colour) {
      mesh.setColorAt(k, colour);
    }
  });
  Object.assign(mesh, {castShadow: true, receiveShadow: true, frustumCulled: false});
  scene.add(mesh);
}

// A curtain of `wide` x `tall` metres; `shape(x, y)` gives a point of its cloth {y, z}.
function addCurtain(scene, colour, [wide, tall, rows], at, shape) {
  const cloth = new THREE.PlaneGeometry(wide, tall, 360, rows), place = cloth.attributes.position;
  for (let k = 0; k < place.count; k += 1) {
    const {y, z} = shape(place.getX(k), place.getY(k));
    place.setY(k, y);
    place.setZ(k, z);
  }
  cloth.computeVertexNormals();
  const mesh = new THREE.Mesh(cloth, new THREE.MeshStandardMaterial({color: colour, roughness: 0.88, side: THREE.DoubleSide}));
  mesh.position.set(...at);
  Object.assign(mesh, {castShadow: true, receiveShadow: true});
  scene.add(mesh);
}

// What one sees through the open doors: a hall full of light, rows of red seats, a stage with its curtains.
export function buildInside(scene) {
  const material = (color, roughness) => new THREE.MeshStandardMaterial({color, roughness});
  const plaster = material("#f3ead8", 0.9), velvet = material("#a8323a", 0.95), floor = material("#c9a57a", 0.5), wood = material("#6b4226", 0.55);
  box(scene, floor, [12, 0.1, 22], [0, -0.06, -11.4]);
  box(scene, plaster, [12, 9, 0.2], [0, 4.5, -22]);
  [-1, 1].forEach((side) => box(scene, plaster, [0.2, 9, 22], [side * 6, 4.5, -11.4]));
  box(scene, plaster, [12, 0.2, 22], [0, 8.6, -11.4]);
  box(scene, floor, [9, 1.0, 5.2], [0, 0.5, -19.0]);
  addCurtain(scene, "#9c2f36", [9, 6.4, 1], [0, 4.1, -21.4], (x, y) => ({y, z: 0.11 * Math.sin(x * 13) + 0.05 * Math.sin(x * 5.3)}));
  addCurtain(scene, "#a8363c", [9, 1.7, 24], [0, 6.9, -20.95], (x, y) => {                              // the short curtain over the stage hangs in bows
    const down = 0.5 - y / 1.7, bow = Math.abs(Math.sin(x * Math.PI / 1.5));
    return {y: 0.85 - down * (1.05 + 0.6 * bow), z: 0.1 * Math.sin(down * 16 - 5 * bow) * bow + 0.06 * Math.sin(x * 21) * (1 - bow)};
  });
  [-1, 1].forEach((side) => box(scene, plaster, [0.7, 7.6, 0.6], [side * 4.7, 3.8, -21]));
  [[7.75, 0.5, 0.5], [8.05, 0.12, 0.8], [8.22, 0.2, 0.62], [8.42, 0.14, 1.0]].forEach(([y, h, d]) => box(scene, plaster, [10.4, h, d], [0, y, -20.9]));

  const seatList = [];
  for (let row = 0; row < 10; row += 1) {
    for (let seat = -7; seat <= 7; seat += 1) {
      if (seat) {
        seatList.push({x: seat * 0.62 + Math.sign(seat) * 0.12, y: 0, z: -3 - row * 1.15});
      }
    }
  }
  addCopies(scene, new RoundedBoxGeometry(0.5, 0.66, 0.13, 5, 0.06).rotateX(-0.14).translate(0, 0.8, -0.05), velvet, seatList);
  addCopies(scene, new RoundedBoxGeometry(0.54, 0.6, 0.05, 4, 0.02).rotateX(-0.14).translate(0, 0.72, 0.03), wood, seatList);
  addCopies(scene, new RoundedBoxGeometry(0.5, 0.14, 0.48, 5, 0.055).translate(0, 0.44, -0.3), velvet, seatList);
  [-0.29, 0.29].forEach((x) => {
    addCopies(scene, new RoundedBoxGeometry(0.06, 0.05, 0.42, 4, 0.02).translate(x, 0.66, -0.26), wood, seatList);
    addCopies(scene, new RoundedBoxGeometry(0.045, 0.64, 0.34, 3, 0.015).translate(x, 0.32, -0.2), wood, seatList);
  });
  const lamp = new THREE.PointLight("#ffe7bf", 60, 40, 1.6), spot = new THREE.SpotLight("#fff3dc", 460, 40, 0.24, 0.6, 1.8);
  lamp.position.set(0, 7, -11);
  spot.position.set(0, 7.8, -7);
  spot.target.position.set(0, 2.9, -17);
  scene.add(lamp, spot, spot.target);
}

// Grass as one sees it from some metres: blades of many greens, worn in places.
function paintGrass() {
  const canvas = makeCanvas(1024, 1024), pen = canvas.getContext("2d");
  pen.fillStyle = "#6d8a45";
  pen.fillRect(0, 0, 1024, 1024);
  for (let k = 0; k < 60000; k += 1) {
    const x = noise(k) * 1024, y = noise(k + 0.37) * 1024, light = 24 + 26 * noise(k + 0.71) + 6 * Math.sin(x / 90) * Math.cos(y / 70);
    pen.strokeStyle = `hsl(${68 + 22 * noise(k + 0.13)},${20 + 12 * noise(k + 0.59)}%,${0.8 * light}%)`;
    pen.beginPath();
    pen.moveTo(x, y);
    pen.lineTo(x + 5 * (noise(k + 0.83) - 0.5), y - 4 - 7 * noise(k + 0.29));
    pen.stroke();
  }
  const map = toTexture(canvas, true);
  map.wrapS = map.wrapT = THREE.RepeatWrapping;
  map.repeat.set(130, 130);

  return new THREE.MeshStandardMaterial({map, roughness: 1});
}

// The open air before the hall: a lawn with rows of wooden chairs that all face the steps, and microphones beside the picture.
export function buildLawn(scene, brass, iron) {
  const ground = -STEP.high * STEP.count, wood = new THREE.MeshStandardMaterial({color: "#ffffff", roughness: 0.6});
  const lawn = new THREE.Mesh(new THREE.PlaneGeometry(400, 400), paintGrass());
  lawn.rotation.x = -Math.PI / 2;
  lawn.position.set(0, ground, 190);
  lawn.receiveShadow = true;
  scene.add(lawn);
  const chairList = [];
  for (let row = 0; row < 16; row += 1) {
    for (let seat = -12; seat <= 12; seat += 1) {
      if (Math.abs(seat) > 1) {
        const k = row * 91 + seat * 7;
        chairList.push({x: seat * 0.62 + 0.1 * (noise(k) - 0.5), y: ground, z: 7.9 + row * 1.15 + 0.24 * (noise(k + 0.6) - 0.5), turn: 0.42 * (noise(k + 0.8) - 0.5),
                        colour: new THREE.Color().setHSL(0.075 + 0.02 * noise(k + 0.4), 0.3 + 0.16 * noise(k + 0.7), 0.28 + 0.24 * noise(k + 0.2))});
      }
    }
  }
  [[[0.42, 0.03, 0.4], [0, 0.45, 0]], [[0.42, 0.18, 0.025], [0, 0.82, 0.2]], [[0.42, 0.07, 0.025], [0, 0.62, 0.2]], [[0.03, 0.92, 0.03], [-0.2, 0.46, 0.2]],
   [[0.03, 0.92, 0.03], [0.2, 0.46, 0.2]], [[0.03, 0.45, 0.03], [-0.2, 0.22, -0.18]], [[0.03, 0.45, 0.03], [0.2, 0.22, -0.18]]]
    .forEach(([size, at]) => addCopies(scene, new THREE.BoxGeometry(...size).translate(...at), wood, chairList));
  [[-3.2, 2.3], [-2.88, 2.55], [0.62, 2.75], [0.95, 2.5]].forEach(([x, z], k) => {
    const high = 1.5 - 0.07 * (k % 2);
    [[new THREE.CylinderGeometry(0.014, 0.014, high, 12), iron, high / 2, 0], [new THREE.CylinderGeometry(0.15, 0.17, 0.04, 28), iron, 0.02, 0], [new THREE.CapsuleGeometry(0.055, 0.1, 8, 18), brass, high + 0.05, 0.5]]
      .forEach(([geometry, material, y, lean]) => {
        const mesh = new THREE.Mesh(geometry, material);
        mesh.position.set(x, y, z);
        mesh.rotation.x = lean;
        mesh.castShadow = true;
        scene.add(mesh);
      });
  });
}
