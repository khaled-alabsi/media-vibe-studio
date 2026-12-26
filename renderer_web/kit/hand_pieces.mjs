// A hand with moving fingers that is never seen itself: it stands in the sun and throws its shadow on the wall. The model is the generic hand of the
// WebXR input profiles (MIT licence, `fetch-assets`). A pose says how far each finger is bent (0 open, 1 closed), how far the fingers are spread, and how
// the thumb lies.
import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";

import {mix, noise, smoothNoise} from "./daylight_room.mjs";

const HAND_FOLDER = new URL("../../assets/downloaded/highway/hands/", import.meta.url).href;
const FINGER_LIST = ["index", "middle", "ring", "pinky"], BEND = {proximal: 1.45, intermediate: 1.75, distal: 1.1};
const SIDE = {index: 1, middle: 0.25, ring: -0.5, pinky: -1.3};
const SLEEVE = [[0.027, 0.0], [0.028, -0.03], [0.031, -0.055], [0.044, -0.058], [0.046, -0.085], [0.05, -0.088], [0.062, -0.24], [0.075, -0.6]];     // how wide the arm and its cuff are, down from the wrist
const pose = (index, middle, ring, pinky, thumb = 0, across = 0, spread = 0.12) => ({index, middle, ring, pinky, thumb, across, spread});

// `thumb` bends its joints, `across` lays it over the palm. The letters are those of the American finger alphabet, the palm to the viewer.
export const POSE_DICT = {
  rest: pose(0.22, 0.26, 0.3, 0.34, 0.15, 0.15), open: pose(0, 0, 0, 0, 0, -0.35, 0.22), flat: pose(0, 0, 0, 0, 0.1, 0.25, 0.02),
  one: pose(0, 1, 1, 1, 0.6, 0.85, 0), two: pose(0, 0, 1, 1, 0.6, 0.9, 0.3), locked: pose(0.42, 0.66, 0.6, 0.74, 0.7, 0.55, 0.05), cup: pose(0.3, 0.34, 0.38, 0.42, 0.3, 0.5, 0.03),
  A: pose(1, 1, 1, 1, 0, 0, 0), B: pose(0, 0, 0, 0, 0.7, 0.95, 0), C: pose(0.42, 0.42, 0.42, 0.42, 0.25, 0.35, 0), D: pose(0, 0.58, 0.62, 0.66, 0.5, 0.8, 0), F: pose(0.6, 0, 0, 0, 0.5, 0.75, 0.2),
  I: pose(1, 1, 1, 0, 0.6, 0.85, 0), L: pose(0, 1, 1, 1, 0, -0.75, 0), N: pose(0.88, 0.88, 1, 1, 0.55, 0.9, 0), O: pose(0.52, 0.55, 0.58, 0.6, 0.55, 0.8, 0), S: pose(1, 1, 1, 1, 0.7, 0.95, 0),
  U: pose(0, 0, 1, 1, 0.6, 0.9, 0), V: pose(0, 0, 1, 1, 0.6, 0.9, 0.3), W: pose(0, 0, 0, 1, 0.7, 0.95, 0.25), Y: pose(1, 1, 1, 0, 0, -0.75, 0.25),
};
export const mixPose = (from, to, part) => Object.fromEntries(Object.keys(from).map((name) => [name, mix(from[name], to[name], part)]));

// A living hand is never quite still: its fingers breathe by `alive` (0 to 1) of a small measure.
export const letBreathe = (one, second, alive) => Object.fromEntries(Object.entries(one)
  .map(([name, value], k) => [name, FINGER_LIST.includes(name) || name === "thumb" ? value + alive * 0.05 * (smoothNoise(second * 0.8 + noise(k) * 90) - 0.5) : value]));

function buildSleeve(material) {
  const sleeve = new THREE.Mesh(new THREE.LatheGeometry(SLEEVE.map(([wide, along]) => new THREE.Vector2(wide, along)).reverse(), 40), material);
  sleeve.geometry.scale(0.72, 1, 1);                                           // a wrist is flatter than it is wide
  sleeve.castShadow = true;

  return sleeve;
}

// A hand of one side ("left" or "right"): {group, setPose(pose)}. In the group the wrist stands at the middle, the fingers point up, the palm to the viewer.
export async function openHand(side) {
  const file = await new GLTFLoader().loadAsync(`${HAND_FOLDER}${side}.glb`), group = new THREE.Group(), turned = new THREE.Group();
  let skin = null;
  file.scene.traverse((one) => { skin = one.isSkinnedMesh ? one : skin; });
  const unseen = new THREE.MeshBasicMaterial({colorWrite: false, depthWrite: false, side: THREE.DoubleSide});
  Object.assign(skin, {material: unseen, castShadow: true, frustumCulled: false});

  // 1. Where every bone stands in the open hand of the file, and the chain of bones of each finger.
  file.scene.updateMatrixWorld(true);
  const {bones} = skin.skeleton, boneDict = Object.fromEntries(bones.map((bone) => [bone.name, bone])), restDict = {}, find = (name) => boneDict[name] || boneDict[name.replaceAll("-", "")];
  const base = new THREE.Matrix4().copy(bones[0].parent.matrixWorld).invert();
  bones.forEach((bone) => {
    restDict[bone.name] = base.clone().multiply(bone.matrixWorld);
    bone.matrixAutoUpdate = false;
  });
  const chainDict = Object.fromEntries(FINGER_LIST.map((finger) => [finger, ["metacarpal", "phalanx-proximal", "phalanx-intermediate", "phalanx-distal", "tip"].map((part) => find(`${finger}-finger-${part}`))]));
  chainDict.thumb = ["thumb-metacarpal", "thumb-phalanx-proximal", "thumb-phalanx-distal", "thumb-tip"].map(find);

  // 2. A chain bends from its root on: each bone keeps its place to the one before it.
  const bendChain = (boneList, turnList) => {
    let moved = restDict[boneList[0].name].clone();
    boneList.forEach((bone, k) => {
      if (k) {
        moved = moved.clone().multiply(restDict[boneList[k - 1].name].clone().invert().multiply(restDict[bone.name]));
      }
      if (turnList[k]) {
        moved.multiply(new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...turnList[k], "YXZ")));
      }
      bone.matrix.copy(moved);
      bone.matrixWorldNeedsUpdate = true;
    });
  };
  const mirrored = side === "right" ? 1 : -1;
  const setPose = (one) => {
    FINGER_LIST.forEach((finger) => {
      const bend = one[finger], aside = mirrored * SIDE[finger] * one.spread * (1 - bend);
      bendChain(chainDict[finger], [null, [-bend * BEND.proximal, aside, 0], [-bend * BEND.intermediate, 0, 0], [-bend * BEND.distal, 0, 0]]);
    });
    bendChain(chainDict.thumb, [[-0.25 * one.across, mirrored * -0.55 * one.across, 0], [-0.5 * one.thumb, mirrored * -0.45 * Math.max(0, one.across), 0], [-0.9 * one.thumb, 0, 0]]);
  };
  setPose(POSE_DICT.rest);

  // 3. The model lies in its y-z plane: its fingers (-y) go up, its thumb (-z) to the side, its palm's normal (x) to the viewer.
  const wrist = new THREE.Vector3().setFromMatrixPosition(restDict[find("wrist").name]), sleeve = buildSleeve(unseen);
  sleeve.position.set(wrist.x, wrist.y + 0.012, wrist.z);
  sleeve.rotation.x = Math.PI;
  turned.add(file.scene, sleeve);
  turned.matrixAutoUpdate = false;
  turned.matrix.makeBasis(new THREE.Vector3(0, 0, 1), new THREE.Vector3(0, -1, 0), new THREE.Vector3(1, 0, 0)).multiply(new THREE.Matrix4().makeTranslation(-wrist.x, -wrist.y, -wrist.z));
  group.add(turned);

  return {group, setPose};
}
