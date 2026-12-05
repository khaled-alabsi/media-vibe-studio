// The character kit: builds one of the hosts from its description (assets/hosts/characters/<name>.json) and poses
// it at any time from a performance: body moves, feelings on the face, talking (by an animation, or by the loudness of the
// real voice), blinks, where it looks, head moves (nod, shake) and a hand raised to hold a hologram. The bodies and
// moves are CC0 files under assets/hosts/; the head is the face kit's. Every pose is computed from the time alone, so
// a frame can be asked for in any order.
import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import * as SkeletonUtils from "three/addons/utils/SkeletonUtils.js";

import * as faceKit from "./face_kit.mjs";
import * as robotKit from "./robot_kit.mjs";

const CLIP_FADE_SECONDS = 0.35;        // two body moves blend over this long
const REST_POSE_WEIGHT = 0.001;        // the rest pose shows only where no move covers a bone
const FACE_BLEND_SECONDS = 0.3;        // a new feeling arrives over this long, unless the performance says otherwise
const EYE_SHIFT_SECONDS = 0.09;        // the eyes jump to a new target this fast
const HEAD_TURN_SECONDS = 0.45;        // the head follows over this long
const BLINK_CLOSE_SECONDS = 0.07;
const BLINK_HOLD_SECONDS = 0.03;
const BLINK_OPEN_SECONDS = 0.11;
const MOVE_HEAD_SHARE = 0.35;          // how much of a body move's own head turn the head keeps

function smoothStep(share) {
  const clamped = Math.min(1, Math.max(0, share));
  return clamped * clamped * (3 - 2 * clamped);
}

// ---------------------------------------------------------------------------------------------------------------
// 1. Shared files: the hosts' catalog of moves, its baked moves, the characters and the body models

export async function loadSharedResources(resourceBase) {
  const catalog = await (await fetch(`${resourceBase}catalog.json`)).json();
  const bakedList = await Promise.all(catalog.moves_files.map(async (file) => {
    const moves = await (await fetch(resourceBase + file)).json();
    return {clipList: moves.clips.map((json) => THREE.AnimationClip.parse(json)), hipBone: moves.hip_bone,
            hipRestPosition: new THREE.Vector3(...moves.hip_rest_position), hipRestHeight: moves.hip_rest_height,
            attachedBoneSet: new Set(moves.attached_bones)};
  }));
  return {catalog, bakedList, modelCache: new Map(), resourceBase};
}

export async function loadDescription(shared, characterId) {
  const file = shared.catalog.characters[characterId];
  if (!file) {
    throw new Error(`no host ${characterId}; the hosts are ${Object.keys(shared.catalog.characters).join(", ")}`);
  }
  return (await fetch(shared.resourceBase + file)).json();
}

async function loadBodyModel(shared, file) {
  if (!shared.modelCache.has(file)) {
    const pending = new GLTFLoader().loadAsync(shared.resourceBase + file);
    shared.modelCache.set(file, pending);
    pending.catch(() => shared.modelCache.delete(file));      // a failed load is tried again, not kept for the whole page
  }
  return shared.modelCache.get(file);
}

function fitBakedClip(clip, movesFile, model) {
  // step 3's fit: a baked move's hip track moved onto this person's own standing hips and scaled by hip height
  const hip = model.getObjectByName(movesFile.hipBone);
  const fitted = clip.clone();
  model.updateMatrixWorld(true);
  const ownHipHeight = model.worldToLocal(hip.getWorldPosition(new THREE.Vector3())).y;
  const ratio = ownHipHeight / movesFile.hipRestHeight;
  for (const track of fitted.tracks) {
    const [boneName, property] = track.name.split(".");
    if (property === "position" && movesFile.attachedBoneSet.has(boneName)) {
      track.values = track.values.map((value) => value * ratio);
    }
    if (track.name !== `${movesFile.hipBone}.position`) {
      continue;
    }
    const valueList = track.values.slice();
    for (let index = 0; index < valueList.length; index += 3) {
      const shift = new THREE.Vector3(valueList[index], valueList[index + 1], valueList[index + 2])
                             .sub(movesFile.hipRestPosition).multiplyScalar(ratio);
      hip.position.clone().add(shift).toArray(valueList, index);
    }
    track.values = valueList;
  }
  return fitted;
}

function findMoveClipList(moveName, gltf, shared, model) {
  // A move as one or two clips: its own, and for a calm-legs move, the person's standing legs beside it.
  const animation = shared.catalog.animations[moveName];
  if (!animation) {
    throw new Error(`no move ${moveName}; the moves are ${Object.keys(shared.catalog.animations).join(", ")}`);
  }
  let clip = THREE.AnimationClip.findByName(gltf.animations, animation.clip);
  for (const movesFile of shared.bakedList) {
    const baked = clip ? null : THREE.AnimationClip.findByName(movesFile.clipList, animation.clip);
    if (baked) {
      clip = fitBakedClip(baked, movesFile, model);
    }
  }
  const calmLegs = shared.catalog.calm_legs;
  const dropSet = new Set([...(animation.drop_bones || []), ...(animation.calm_legs ? calmLegs.drop_bones : [])]);
  const upper = new THREE.AnimationClip(clip.name, clip.duration,
                                        clip.tracks.filter((track) => !dropSet.has(track.name.split(".")[0])
                                                                      && !dropSet.has(track.name))
                                                   .map((track) => track.clone()));
  // a move with a groove has its arms posed in code on top of its clip (poseGroove)
  const layerList = [{clip: upper, isLooping: animation.loop, groove: animation.groove ?? null}];
  if (animation.calm_legs) {
    const idle = THREE.AnimationClip.findByName(gltf.animations, calmLegs.from_clip);
    const legBoneSet = new Set(calmLegs.drop_bones);
    layerList.push({clip: new THREE.AnimationClip(`${calmLegs.from_clip}-legs`, idle.duration,
                                                  idle.tracks.filter((track) => legBoneSet.has(track.name.split(".")[0]))
                                                             .map((track) => track.clone())),
                    isLooping: true});
  }
  return layerList;
}

// ---------------------------------------------------------------------------------------------------------------
// 2. Building a character

function smoothBodyShading(model) {
  // The body's low-poly faces are shaded smooth, so the body sits with the round head instead of looking cut from
  // flat facets; the vertices at one spot are welded first, or each facet would keep its own normal.
  model.traverse((part) => {
    if (!part.isSkinnedMesh || part.userData.isSmoothed) {
      return;
    }
    const geometry = part.geometry.clone();
    geometry.deleteAttribute("normal");
    const merged = mergeByPosition(geometry);
    merged.computeVertexNormals();
    part.geometry = merged;
    part.userData.isSmoothed = true;
  });
}

function mergeByPosition(geometry) {
  // vertices at the same position (and the same bones) become one, so their normals average
  const position = geometry.getAttribute("position");
  const keyToIndex = new Map();
  const remap = new Uint32Array(position.count);
  const keptList = [];
  for (let vertex = 0; vertex < position.count; vertex += 1) {
    const key = `${position.getX(vertex).toFixed(4)},${position.getY(vertex).toFixed(4)},${position.getZ(vertex).toFixed(4)}`;
    if (!keyToIndex.has(key)) {
      keyToIndex.set(key, keptList.length);
      keptList.push(vertex);
    }
    remap[vertex] = keyToIndex.get(key);
  }
  const merged = new THREE.BufferGeometry();
  for (const [name, attribute] of Object.entries(geometry.attributes)) {
    const array = new attribute.array.constructor(keptList.length * attribute.itemSize);
    keptList.forEach((source, target) => {
      for (let item = 0; item < attribute.itemSize; item += 1) {
        array[target * attribute.itemSize + item] = attribute.array[source * attribute.itemSize + item];
      }
    });
    merged.setAttribute(name, new THREE.BufferAttribute(array, attribute.itemSize, attribute.normalized));
  }
  const sourceIndex = geometry.getIndex();
  const indexArray = new Uint32Array(sourceIndex ? sourceIndex.count : position.count);
  for (let corner = 0; corner < indexArray.length; corner += 1) {
    indexArray[corner] = remap[sourceIndex ? sourceIndex.getX(corner) : corner];
  }
  merged.setIndex(new THREE.BufferAttribute(indexArray, 1));
  for (const group of geometry.groups) {
    merged.addGroup(group.start, group.count, group.materialIndex);
  }
  return merged;
}

function recolourBody(model, colourDict, finish, glowDict = {}) {
  // finish: how the body's surface takes the light; cloth by default, metal for a robot
  // glowDict: the materials that glow by themselves (neon trims of a cyberpunk outfit), by name, with their colour
  model.traverse((part) => {
    if (!part.isMesh) {
      return;
    }
    const recolour = (material) => {
      const copy = new THREE.MeshStandardMaterial({color: material.color, roughness: finish.roughness,
                                                   metalness: finish.metalness, name: material.name});
      if (colourDict[material.name]) {
        copy.color = new THREE.Color(colourDict[material.name]);
      }
      if (glowDict[material.name]) {
        copy.color = new THREE.Color(glowDict[material.name]);
        copy.emissive = new THREE.Color(glowDict[material.name]);
        copy.emissiveIntensity = 0.85;
      }
      return copy;
    };
    part.material = Array.isArray(part.material) ? part.material.map(recolour) : recolour(part.material);
  });
}

function isShown(part) {
  for (let node = part; node; node = node.parent) {
    if (!node.visible) {
      return false;
    }
  }
  return true;
}

function findShownMaterial(model, materialName) {
  let found = null;
  model.traverse((part) => {
    if (part.isMesh && isShown(part) && part.material.name === materialName) {
      found = part.material;
    }
  });
  if (!found) {
    throw new Error(`the body shows no material named ${materialName}`);
  }
  return found;
}

function buildCollar(collar, shirtMaterial) {
  // The pack's shirts open in a low-poly V that was filled by the painted head's own neck; with that head hidden, the
  // V would show the built neck down to the chest. A crew-neck collar in the shirt's own material closes it: a short
  // widening tube round the neck, with a rolled edge on top.
  const group = new THREE.Group();
  const tube = new THREE.Mesh(new THREE.CylinderGeometry(collar.radius, collar.radius * (collar.flare ?? 2.0),
                                                         collar.length, 40, 1, true),
                              shirtMaterial);
  tube.position.y = collar.top - collar.length / 2;
  tube.position.z = collar.forward;
  const edge = new THREE.Mesh(new THREE.TorusGeometry(collar.radius * 1.02, collar.radius * 0.12, 12, 48),
                              shirtMaterial);
  edge.rotation.x = Math.PI / 2;
  edge.position.set(0, collar.top, collar.forward);
  group.add(tube, edge);
  group.traverse((part) => {
    part.castShadow = true;
    part.receiveShadow = true;
  });
  return group;
}

const CAPE_COLUMN_COUNT = 12;
const CAPE_ROW_COUNT = 16;

function buildCape(cape) {
  // A comic hero's cape: a cloth that starts across the shoulders behind the neck and hangs to the knees, widening
  // as it falls. Built in metres with the character facing +z, so the cloth lies behind the back at -z. Its outside
  // and its lining are two meshes, so each side shows its own colour.
  const geometry = new THREE.PlaneGeometry(1, 1, CAPE_COLUMN_COUNT, CAPE_ROW_COUNT);
  const position = geometry.attributes.position;
  for (let index = 0; index < position.count; index += 1) {
    const across = position.getX(index);
    const down = 0.5 - position.getY(index);
    const width = cape.width_top + (cape.width_bottom - cape.width_top) * down;
    position.setXYZ(index, across * width, cape.top - down * cape.length, -cape.back);
  }
  geometry.computeVertexNormals();
  const outside = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
    color: cape.colour, roughness: 0.55, metalness: 0.1, side: THREE.BackSide}));
  const lining = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({
    color: cape.lining, roughness: 0.7, side: THREE.FrontSide,
    emissive: new THREE.Color(cape.lining), emissiveIntensity: cape.lining_glow ?? 0}));
  const group = new THREE.Group();
  group.add(outside, lining);
  group.traverse((part) => {
    part.castShadow = true;
    part.receiveShadow = true;
    part.frustumCulled = false;
  });
  return {group, geometry, restArray: Float32Array.from(position.array), cape};
}

function swingCape(capeState, time) {
  // The cloth flares out behind as it falls, and a wave runs down it, so it swings with the dance.
  const {geometry, restArray, cape} = capeState;
  const position = geometry.attributes.position;
  for (let index = 0; index < position.count; index += 1) {
    const restY = restArray[index * 3 + 1];
    const down = (cape.top - restY) / cape.length;
    const bend = down * down;
    const wave = Math.sin(time * cape.sway_speed - down * 2.6);
    position.setX(index, restArray[index * 3] * (1 + 0.06 * wave * down));
    position.setZ(index, restArray[index * 3 + 2] - bend * (cape.flare + cape.sway * wave));
  }
  position.needsUpdate = true;
  geometry.computeVertexNormals();
}

function addLightBands(model, bandList) {
  // Neon strips of a cyberpunk outfit: glowing rings round a limb or the waist. Each ring sits on a bone, part of the
  // way towards the bone it points at, turned across that direction, so it moves with the body.
  const yAxis = new THREE.Vector3(0, 1, 0);
  for (const band of bandList) {
    const bone = model.getObjectByName(band.bone);
    const towardBone = model.getObjectByName(band.toward);
    if (!bone || !towardBone) {
      throw new Error(`a light band names a bone the body does not have: ${bone ? band.toward : band.bone} `
                      + "(bone names are written without the dot, as UpperArmL)");
    }
    const start = bone.getWorldPosition(new THREE.Vector3());
    const end = towardBone.getWorldPosition(new THREE.Vector3());
    const ring = new THREE.Mesh(
      new THREE.TorusGeometry(band.radius, band.thickness ?? 0.008, 10, 48),
      new THREE.MeshStandardMaterial({color: band.colour, emissive: new THREE.Color(band.colour),
                                      emissiveIntensity: band.glow ?? 1.2, roughness: 0.4}));
    ring.rotation.x = Math.PI / 2;
    ring.scale.set(band.squash?.[0] ?? 1, band.squash?.[1] ?? 1, 1);
    const holder = new THREE.Group();
    holder.add(ring);
    holder.position.lerpVectors(start, end, band.along);
    holder.quaternion.setFromUnitVectors(yAxis, end.clone().sub(start).normalize());
    holder.updateMatrixWorld(true);
    bone.attach(holder);
  }
}

function attachAtWorld(bone, object, worldPosition) {
  // places an object at a world point with world-aligned axes, then hangs it on a bone, keeping where it is
  object.position.copy(worldPosition);
  object.quaternion.identity();
  object.scale.setScalar(1);
  object.updateMatrixWorld(true);
  bone.attach(object);
}

export async function buildCharacter(description, shared) {
  // 1. The body: a clone of the model, its painted head hidden, recoloured, shaded smooth, scaled to its height.
  const gltf = await loadBodyModel(shared, description.body.file);
  const model = SkeletonUtils.clone(gltf.scene);
  model.traverse((part) => {
    if (part.isMesh) {
      part.castShadow = true;
      part.receiveShadow = true;
      part.frustumCulled = false;
    }
    if (description.body.hide.includes(part.name)) {
      part.visible = false;
    }
  });
  const isRobot = description.look.kind === "robot";
  recolourBody(model, {...description.body.colours, Skin: description.look.skin},
               description.body.finish ?? {roughness: 0.85, metalness: 0}, description.body.glow);
  smoothBodyShading(model);
  model.updateMatrixWorld(true);
  const box = new THREE.Box3().setFromObject(model);
  const scale = description.body.height / (box.max.y - box.min.y);
  model.scale.setScalar(scale);
  const centre = box.getCenter(new THREE.Vector3());
  model.position.set(-centre.x * scale, -box.min.y * scale, -centre.z * scale);
  const holder = new THREE.Group();
  holder.add(model);
  holder.updateMatrixWorld(true);

  // 2. The head: built in head units, scaled to metres, hung on the head bone through a pivot that turns it.
  const headBone = model.getObjectByName("Head");
  const neckBone = model.getObjectByName("Neck");
  const head = isRobot ? robotKit.buildRobotHead(description.look) : faceKit.buildHead(description.look);
  const headScale = description.look.head_metres;
  head.group.scale.setScalar(headScale);
  const pivot = new THREE.Group();
  attachAtWorld(headBone, pivot, headBone.getWorldPosition(new THREE.Vector3()));
  const restPivotQuaternion = pivot.quaternion.clone();
  head.group.position.set(...description.look.head_offset);
  pivot.add(head.group);
  // a robot's neck is a metal pole; a person's has the skin's warm sheen
  const neckMaterial = isRobot
    ? new THREE.MeshStandardMaterial({color: description.look.trim, metalness: 0.7, roughness: 0.35})
    : new THREE.MeshPhysicalMaterial({color: description.look.skin, roughness: 0.58, sheen: 0.5, sheenRoughness: 0.6,
                                      sheenColor: new THREE.Color("#ff9a7a"), ...(description.look.skin_finish ?? {})});
  const neckLength = description.look.neck_length;
  const neck = new THREE.Mesh(new THREE.CylinderGeometry(description.look.neck_radius,
                                                         description.look.neck_radius * 1.12, neckLength, 32),
                              neckMaterial);
  neck.castShadow = true;
  neck.receiveShadow = true;
  const neckHolder = new THREE.Group();
  attachAtWorld(neckBone, neckHolder, headBone.getWorldPosition(new THREE.Vector3()));
  neck.position.set(0, -neckLength / 2 + description.look.neck_top, description.look.neck_forward);
  neckHolder.add(neck);
  const collar = description.body.collar;
  if (collar) {
    neckHolder.add(buildCollar(collar, findShownMaterial(model, collar.material)));
  }
  if (description.body.light_bands) {
    addLightBands(model, description.body.light_bands);
  }
  let capeState = null;
  if (description.body.cape) {
    capeState = buildCape(description.body.cape);
    const chestBone = model.getObjectByName("Chest");
    attachAtWorld(chestBone, capeState.group, chestBone.getWorldPosition(new THREE.Vector3()));
  }

  // 3. The moves' mixer, with an always-on rest pose at a tiny weight (step 3: a bone no move covers stays at rest).
  const restTrackList = [];
  model.traverse((part) => {
    if (part.isBone) {
      restTrackList.push(new THREE.VectorKeyframeTrack(`${part.name}.position`, [0], part.position.toArray()),
                         new THREE.QuaternionKeyframeTrack(`${part.name}.quaternion`, [0], part.quaternion.toArray()),
                         new THREE.VectorKeyframeTrack(`${part.name}.scale`, [0], part.scale.toArray()));
    }
  });
  const mixer = new THREE.AnimationMixer(model);
  const restAction = mixer.clipAction(new THREE.AnimationClip("rest", 1, restTrackList));
  restAction.play();
  restAction.setEffectiveWeight(REST_POSE_WEIGHT);

  return {description, holder, model, head, pivot, restPivotQuaternion, headBone, mixer, gltf, shared, capeState,
          segmentList: [], performance: null, blinkTimeList: []};
}

// ---------------------------------------------------------------------------------------------------------------
// 3. A performance: what the character does over time

export function setPerformance(character, performance, duration) {
  // Builds the body's move segments and the blink times once; posing then only reads them.
  const {mixer, gltf, shared, model} = character;
  for (const segment of character.segmentList) {
    segment.action.stop();
  }
  const moveList = performance.moves || [{from: 0, do: "idle"}];
  character.segmentList = moveList.map((step, index) => {
    const nextStep = moveList[index + 1];
    const end = nextStep ? nextStep.from : duration + CLIP_FADE_SECONDS;
    return findMoveClipList(step.do, gltf, shared, model).map((layer) => {
      const action = mixer.clipAction(layer.clip);
      action.play();
      return {action, start: step.from, end, duration: layer.clip.duration, isLooping: layer.isLooping,
              offset: step.offset ?? 0, groove: layer.groove ?? null};
    });
  }).flat();
  const random = faceKit.makeRandom(performance.seed ?? character.description.seed);
  const blinkTimeList = [];
  for (let time = 0.5 + random() * 1.4; time < duration + 1; time += 2.1 + random() * 2.4) {
    blinkTimeList.push(time);
  }
  character.blinkTimeList = [...blinkTimeList, ...(performance.blinks || [])].sort((a, b) => a - b);
  character.performance = performance;
  character.holder.position.set(performance.at[0], 0, performance.at[1]);
  character.holder.rotation.y = THREE.MathUtils.degToRad(performance.facing ?? 0);
}

function calculateSegmentWeight(segment, time) {
  const fadeIn = segment.start === 0 ? 1 : smoothStep((time - segment.start) / CLIP_FADE_SECONDS);
  const fadeOut = 1 - smoothStep((time - segment.end) / CLIP_FADE_SECONDS);
  return time < segment.start ? 0 : fadeIn * fadeOut;
}

export function poseBody(character, time) {
  for (const segment of character.segmentList) {
    const weight = calculateSegmentWeight(segment, time);
    const localTime = Math.max(0, time - segment.start) + segment.offset;
    segment.action.enabled = weight > 0;
    segment.action.setEffectiveWeight(weight);
    segment.action.time = segment.isLooping ? localTime % segment.duration : Math.min(localTime, segment.duration - 0.001);
  }
  character.mixer.update(0);
  if (character.capeState) {
    swingCape(character.capeState, time);
  }
}

function calculateFace(performance, time) {
  // The feeling at this time: each keyframe's face, blended in from the one before it.
  const keyList = performance.faces || [{at: 0, face: "neutral"}];
  const index = keyList.reduce((found, key, at) => (key.at <= time ? at : found), -1);
  if (index < 0) {
    return faceKit.buildFace(keyList[0].face);
  }
  const current = faceKit.buildFace(keyList[index].face);
  if (index === 0) {
    return current;
  }
  const previous = faceKit.buildFace(keyList[index - 1].face);
  const share = smoothStep((time - keyList[index].at) / (keyList[index].blend ?? FACE_BLEND_SECONDS));
  return faceKit.blendFaces(previous, current, share);
}

function calculateVoiceTalk(performance, time, seed) {
  // A mouth that follows the real voice: each `voice` segment holds the loudness of a spoken animation, from 0 (silent) to 1
  // (its loudest), sampled `rate` times a second from `start`. The mouth opens as far as the voice is loud, read
  // between two samples; the vowel shape changes every quarter second, chosen from the seed. Null outside every
  // segment, so a host who is not speaking keeps the feeling's own mouth.
  for (const voice of performance.voice || []) {
    const position = (time - voice.start) * voice.rate;
    if (position < 0 || position > voice.values.length - 1) {
      continue;
    }
    const index = Math.floor(position);
    const share = position - index;
    const loudness = voice.values[index] * (1 - share) + (voice.values[index + 1] ?? 0) * share;
    const shapeIndex = Math.floor((time - voice.start) * 4);
    const random = faceKit.makeRandom((seed * 7919 + shapeIndex * 104729 + Math.round(voice.start * 1000)) >>> 0);
    const vowelName = ["ah", "eh", "ee", "oh", "ah", "eh"][Math.floor(random() * 6)];
    return {viseme: faceKit.VISEME_DICT[vowelName], amount: Math.min(1, loudness * 1.15),
            stress: loudness > 0.85 ? loudness : 0};
  }
  return null;
}

function calculateTalk(performance, time, seed) {
  // A talking mouth: an animation of syllables at the talk's rate; each syllable opens to a vowel shape, holds it, and closes
  // to a consonant (fully for m, b, p, part way for the others). Which vowel and how far it closes come from the seed,
  // the same way every time. Returns how open the talk makes the mouth, and its stress (for brows and head).
  const voiceTalk = calculateVoiceTalk(performance, time, seed);
  if (voiceTalk) {
    return voiceTalk;
  }
  for (const talk of performance.talk || []) {
    if (time < talk.from || time >= talk.to) {
      continue;
    }
    const rate = talk.rate ?? 4.6;
    const elapsed = time - talk.from;
    const syllable = Math.floor(elapsed * rate);
    const phase = elapsed * rate - syllable;
    const random = faceKit.makeRandom((seed * 7919 + syllable * 104729 + Math.round(talk.from * 1000)) >>> 0);
    const vowelName = ["ah", "eh", "ee", "oh", "ah", "eh"][Math.floor(random() * 6)];
    const strength = 0.65 + random() * 0.45;
    const closure = random() < 0.35 ? 1 : 0.45;
    const isStressed = random() < 0.3;
    const pauseRandom = faceKit.makeRandom((seed * 31 + Math.floor(syllable / 4) * 977) >>> 0);
    const isPause = syllable % 4 === 3 && pauseRandom() < 0.45;
    let openness;
    if (phase < 0.3) {
      openness = smoothStep(phase / 0.3);
    } else if (phase < 0.72) {
      openness = 1;
    } else {
      openness = 1 - closure * smoothStep((phase - 0.72) / 0.28);
    }
    const edge = smoothStep(elapsed / 0.12) * smoothStep((talk.to - time) / 0.12);
    const amount = (isPause ? 0.15 : 1) * openness * strength * edge;
    return {viseme: faceKit.VISEME_DICT[vowelName], amount, stress: isStressed ? edge * openness : 0};
  }
  return null;
}

function calculateBlink(blinkTimeList, time) {
  let blink = 0;
  for (const start of blinkTimeList) {
    const since = time - start;
    if (since < 0 || since > BLINK_CLOSE_SECONDS + BLINK_HOLD_SECONDS + BLINK_OPEN_SECONDS) {
      continue;
    }
    if (since < BLINK_CLOSE_SECONDS) {
      blink = Math.max(blink, smoothStep(since / BLINK_CLOSE_SECONDS));
    } else if (since < BLINK_CLOSE_SECONDS + BLINK_HOLD_SECONDS) {
      blink = 1;
    } else {
      blink = Math.max(blink, 1 - smoothStep((since - BLINK_CLOSE_SECONDS - BLINK_HOLD_SECONDS) / BLINK_OPEN_SECONDS));
    }
  }
  return blink;
}

function calculateLookPoint(performance, time, resolveTarget, followSeconds) {
  // Where the character looks at this time, moving from the previous target to the current one over followSeconds.
  const keyList = performance.look || [{at: 0, target: "camera"}];
  const index = keyList.reduce((found, key, at) => (key.at <= time ? at : found), -1);
  const current = resolveTarget(keyList[Math.max(0, index)].target);
  if (index <= 0) {
    return current;
  }
  const previous = resolveTarget(keyList[index - 1].target);
  return previous.lerp(current, smoothStep((time - keyList[index].at) / followSeconds));
}

function calculateHeadMove(performance, time) {
  // Nods, shakes and tilts on top of where the head looks: radians of pitch (down +), yaw and roll.
  const move = {pitch: 0, yaw: 0, roll: 0};
  for (const step of performance.head || []) {
    if (time < step.from || time > step.to) {
      continue;
    }
    const elapsed = time - step.from;
    const envelope = smoothStep(elapsed / 0.15) * smoothStep((step.to - time) / 0.2);
    if (step.do === "nod") {
      move.pitch += (step.size ?? 0.16) * envelope * Math.sin(elapsed * Math.PI * 2 * (step.rate ?? 2.2)) ** 2;
    } else if (step.do === "shake") {
      move.yaw += (step.size ?? 0.16) * envelope * Math.sin(elapsed * Math.PI * 2 * (step.rate ?? 2.4));
    } else if (step.do === "tilt") {
      move.roll += (step.size ?? 0.12) * envelope;
    }
  }
  return move;
}

export function calculateEyeMidpoint(character) {
  const [left, right] = character.head.eyeCentreList;
  return character.head.group.localToWorld(left.clone().add(right).multiplyScalar(0.5));
}

export function poseFace(character, time, resolveTarget, overrideFace) {
  // Sets the head's turn and the face for this time. The body must be posed and the scene's matrices updated first.
  const performance = character.performance;
  const seed = performance.seed ?? character.description.seed;

  // 1. The face: the feeling, a talking mouth on top, and the blink. A robot's head also moves its antenna and lights
  //    with the time.
  character.head.setTime?.(time);
  const face = overrideFace ? {...overrideFace} : calculateFace(performance, time);
  const talk = overrideFace ? null : calculateTalk(performance, time, seed);
  if (talk) {
    face.mouthOpen += talk.viseme.mouthOpen * talk.amount;
    face.mouthWidth += talk.viseme.mouthWidth * talk.amount;
    face.mouthRound = Math.max(face.mouthRound, talk.viseme.mouthRound * talk.amount);
    face.teeth = Math.max(face.teeth, 0.55 * talk.amount * (talk.viseme === faceKit.VISEME_DICT.oh ? 0.3 : 1));
    face.browInnerL += 0.018 * talk.stress;
    face.browInnerR += 0.018 * talk.stress;
    face.browOuterL += 0.012 * talk.stress;
    face.browOuterR += 0.012 * talk.stress;
  }
  const blink = overrideFace ? (overrideFace.blink ?? 0) : calculateBlink(character.blinkTimeList, time);

  // 2. The head turns part of the way toward where it looks, plus the feeling's own tilt, nods and a slow sway.
  //    The head's frame is mostly the body's (where it stands facing), with a share of the move's own head motion
  //    kept, so a move that bows the head (folded arms) does not keep the face turned to the floor.
  const headLookWorld = calculateLookPoint(performance, time, resolveTarget, HEAD_TURN_SECONDS);
  const eyeLookWorld = calculateLookPoint(performance, time, resolveTarget, EYE_SHIFT_SECONDS);
  const boneWorldQuaternion = character.headBone.getWorldQuaternion(new THREE.Quaternion());
  const bodyQuaternion = character.holder.getWorldQuaternion(new THREE.Quaternion());
  const moveHeadQuaternion = boneWorldQuaternion.clone().multiply(character.restPivotQuaternion);
  const frameQuaternion = bodyQuaternion.clone().slerp(moveHeadQuaternion, MOVE_HEAD_SHARE);
  const pivotWorld = character.pivot.getWorldPosition(new THREE.Vector3());
  const direction = headLookWorld.clone().sub(pivotWorld).applyQuaternion(frameQuaternion.clone().invert());
  const lookYaw = THREE.MathUtils.clamp(Math.atan2(direction.x, direction.z), -0.9, 0.9);
  const lookPitch = THREE.MathUtils.clamp(-Math.atan2(direction.y - 0.05, Math.hypot(direction.x, direction.z)),
                                          -0.4, 0.4);
  const headMove = calculateHeadMove(performance, time);
  const sway = overrideFace ? 0 : 1;
  const pitch = lookPitch * 0.45 + face.headPitch + headMove.pitch + sway * 0.018 * Math.sin(time * 0.9 + seed)
                + (talk ? 0.02 * talk.stress : 0);
  // a robot's face is a flat screen that cannot be read from the side, so it turns its head less and its screen eyes
  // do more of the looking
  const headTurnShare = character.description.look.head_turn_share ?? 0.6;
  const yaw = lookYaw * headTurnShare + face.headYaw + headMove.yaw + sway * 0.025 * Math.sin(time * 0.53 + seed * 2);
  const roll = face.headTilt + headMove.roll + sway * 0.015 * Math.sin(time * 0.71 + seed * 3);
  const headWorldQuaternion = frameQuaternion.multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(pitch, yaw,
                                                                                                         roll, "YXZ")));
  character.pivot.quaternion.copy(boneWorldQuaternion.invert().multiply(headWorldQuaternion));
  character.pivot.updateMatrixWorld(true);

  // 3. The eyes look at their target, turned by the feeling's own glance (thinking looks up and aside).
  const eyeTargetList = character.head.eyeCentreList.map((eyeCentre) => {
    const local = character.head.group.worldToLocal(eyeLookWorld.clone());
    const fromEye = local.sub(eyeCentre);
    fromEye.applyAxisAngle(new THREE.Vector3(0, 1, 0), face.gazeYaw);
    fromEye.applyAxisAngle(new THREE.Vector3(1, 0, 0), -face.gazePitch);
    return eyeCentre.clone().add(fromEye);
  });
  character.head.setFace(face, blink, eyeTargetList);
}

// ---------------------------------------------------------------------------------------------------------------
// 4. A hand raised to hold a hologram

// where the upper arm and the forearm point when the hand is raised, in the character's own frame (+x its left, +y up,
// +z ahead); `side` is +1 for the left arm, -1 for the right: the elbow near the waist, the forearm forward, out to
// the side and a little up, so the open hand is at chest height beside the body and its hologram never hides the face
// (a forearm pointing up put the hand at the chin and the hologram over the face)
const RAISED_UPPER_ARM = [0.3, -0.86, 0.4];
const RAISED_FOREARM = [0.55, 0.12, 0.83];

function findArmBoneList(character, side) {
  const suffix = side > 0 ? "L" : "R";
  return ["UpperArm", "LowerArm", "Wrist"].map((name) => character.model.getObjectByName(`${name}${suffix}`));
}

function aimBone(bone, child, characterDirection, bodyQuaternion, weight) {
  // turns a bone so the line to its child points along a direction given in the character's frame
  const from = child.getWorldPosition(new THREE.Vector3()).sub(bone.getWorldPosition(new THREE.Vector3())).normalize();
  const to = new THREE.Vector3(...characterDirection).normalize().applyQuaternion(bodyQuaternion);
  const turned = new THREE.Quaternion().setFromUnitVectors(from, to).multiply(bone.getWorldQuaternion(new THREE.Quaternion()));
  const local = bone.parent.getWorldQuaternion(new THREE.Quaternion()).invert().multiply(turned);
  bone.quaternion.slerp(local, weight);
  bone.updateMatrixWorld(true);
}

export function raiseHand(character, side, weight) {
  // Raises the arm on `side` toward the pose above, `weight` of the way (0 leaves the move's own arm), and gives back
  // what the move had set, for `lowerHand` after the frame is drawn. The body must be posed and its matrices updated.
  if (weight <= 0) {
    return null;
  }
  const [upper, lower, wrist] = findArmBoneList(character, side);
  const saved = [upper, lower].map((bone) => ({bone, quaternion: bone.quaternion.clone()}));
  const bodyQuaternion = character.holder.getWorldQuaternion(new THREE.Quaternion());
  aimBone(upper, lower, [side * RAISED_UPPER_ARM[0], RAISED_UPPER_ARM[1], RAISED_UPPER_ARM[2]], bodyQuaternion, weight);
  aimBone(lower, wrist, [side * RAISED_FOREARM[0], RAISED_FOREARM[1], RAISED_FOREARM[2]], bodyQuaternion, weight);
  return saved;
}

export function lowerHand(saved) {
  // puts back what the move had set: the mixer writes a bone only when its own value changes, so a bone left raised
  // would stay raised on the next frame
  for (const {bone, quaternion} of saved || []) {
    bone.quaternion.copy(quaternion);
  }
}

// ---------------------------------------------------------------------------------------------------------------
// 5. A groove: arms posed in code on top of a move's clip

// "robot-pop": the classic robot dance, the arms snapping from one stiff pose to the next on every beat. Each pose
// gives the upper arm's and the forearm's direction for the left and the right arm, in the arm's own frame: +x out
// to its side, +y up, +z ahead. Every dancer counts the beats from the scene's start, so two robots pop together; a
// performance's `beat` (seconds) matches the pops to the music, 120 beats a minute when it gives none.
const ROBOT_POP_BEAT_SECONDS = 0.5;
const ROBOT_POP_SNAP_SECONDS = 0.09;
const DOWN_BENT = {upper: [0.2, -0.95, 0.1], fore: [0.05, 0, 1]};       // elbow at the waist, forearm forward
// upper arm out and a little down, forearm up and leaning out, so the hand stays clear of a big robot head
const GOALPOST = {upper: [1, -0.3, 0.05], fore: [0.65, 1, 0]};
// both arms stiff ahead at chest height, the robot's march (arms straight out to the sides read as a frozen T-pose)
const ARMS_AHEAD = {upper: [0.15, -0.05, 1], fore: [0.1, 0, 1]};
const ARM_OUT_HAND_DOWN = {upper: [1, 0, 0], fore: [0, -1, 0]};         // upper arm out, forearm hanging down
const POINT_AHEAD = {upper: [0.5, 0.2, 0.85], fore: [0.55, 0.3, 0.8]};  // the whole arm pointing ahead, out and up
const HANDS_UP = {upper: [0.9, 0.45, 0], fore: [0.6, 1, 0]};            // both hands in the air in a wide V, clear of the head
const ROBOT_POP_POSE_LIST = [
  {left: DOWN_BENT, right: DOWN_BENT},
  {left: GOALPOST, right: GOALPOST},
  {left: ARMS_AHEAD, right: ARMS_AHEAD},
  {left: HANDS_UP, right: HANDS_UP},
  {left: GOALPOST, right: DOWN_BENT},
  {left: DOWN_BENT, right: GOALPOST},
  {left: ARM_OUT_HAND_DOWN, right: ARM_OUT_HAND_DOWN},
  {left: POINT_AHEAD, right: DOWN_BENT},
];

function blendDirection(from, to, share) {
  return from.map((value, index) => value + (to[index] - value) * share);
}

// "big-head-wave": the library's wave lifts the hand beside a person's small head, which on a robot is inside its big
// head or against its speaker ear. On a head that knows its box (a robot's), the waving arm, the one the clip raises
// higher, is held up and wide instead, and its forearm swings side to side above the ear. Other heads keep the clip.
const BIG_HEAD_WAVE_UPPER = [0.9, 0.45, 0.15];
const BIG_HEAD_WAVE_FORE = [0.5, 1, 0.1];
const BIG_HEAD_WAVE_SWING = 0.3;             // how far the forearm leans out and back, as a share of its up
const BIG_HEAD_WAVE_RATE = 1.8;              // swings a second

function poseBigHeadWave(character, time, bodyQuaternion, weight) {
  if (!character.head.shape) {
    return [];
  }
  // beside a partner the arm away from it waves, so the wave goes to the camera and never reaches the partner, and
  // the other arm hangs at the side; alone, the arm the clip raises higher waves
  let side;
  if (character.partnerSide) {
    side = -character.partnerSide;
  } else {
    const [leftWrist, rightWrist] = [1, -1].map((armSide) => findArmBoneList(character, armSide)[2]);
    side = leftWrist.getWorldPosition(new THREE.Vector3()).y >= rightWrist.getWorldPosition(new THREE.Vector3()).y
      ? 1 : -1;
  }
  const savedList = [];
  if (character.partnerSide) {
    const [restUpper, restLower, restWrist] = findArmBoneList(character, -side);
    savedList.push(...[restUpper, restLower].map((bone) => ({bone, quaternion: bone.quaternion.clone()})));
    aimBone(restUpper, restLower, [-side * 0.15, -1, 0.05], bodyQuaternion, weight);
    aimBone(restLower, restWrist, [-side * 0.1, -1, 0.15], bodyQuaternion, weight);
  }
  const [upper, lower, wrist] = findArmBoneList(character, side);
  savedList.push(...[upper, lower].map((bone) => ({bone, quaternion: bone.quaternion.clone()})));
  const swing = BIG_HEAD_WAVE_SWING * Math.sin(time * Math.PI * 2 * BIG_HEAD_WAVE_RATE);
  aimBone(upper, lower, [side * BIG_HEAD_WAVE_UPPER[0], BIG_HEAD_WAVE_UPPER[1], BIG_HEAD_WAVE_UPPER[2]], bodyQuaternion,
          weight);
  aimBone(lower, wrist, [side * (BIG_HEAD_WAVE_FORE[0] + swing), BIG_HEAD_WAVE_FORE[1], BIG_HEAD_WAVE_FORE[2]],
          bodyQuaternion, weight);
  return savedList;
}

export function poseGroove(character, time) {
  // Poses the arms of every groove move that shows at this time, as far as the move shows, and gives back what the
  // clip had set, for `lowerHand` after the frame is drawn. The body must be posed and its matrices updated.
  const savedList = [];
  const bodyQuaternion = character.holder.getWorldQuaternion(new THREE.Quaternion());
  for (const segment of character.segmentList) {
    const weight = segment.groove ? calculateSegmentWeight(segment, time) : 0;
    if (weight <= 0) {
      continue;
    }
    if (segment.groove === "big-head-wave") {
      savedList.push(...poseBigHeadWave(character, time, bodyQuaternion, weight));
      continue;
    }
    const beatSeconds = character.performance.beat ?? ROBOT_POP_BEAT_SECONDS;
    const beat = Math.floor(time / beatSeconds);
    const sinceBeat = time - beat * beatSeconds;
    const count = ROBOT_POP_POSE_LIST.length;
    const pose = ROBOT_POP_POSE_LIST[((beat % count) + count) % count];
    const previousPose = ROBOT_POP_POSE_LIST[(((beat - 1) % count) + count) % count];
    const share = smoothStep(sinceBeat / ROBOT_POP_SNAP_SECONDS);
    for (const side of [1, -1]) {
      const [upper, lower, wrist] = findArmBoneList(character, side);
      savedList.push(...[upper, lower].map((bone) => ({bone, quaternion: bone.quaternion.clone()})));
      const arm = side > 0 ? pose.left : pose.right;
      const previousArm = side > 0 ? previousPose.left : previousPose.right;
      const upperDirection = blendDirection(previousArm.upper, arm.upper, share);
      const foreDirection = blendDirection(previousArm.fore, arm.fore, share);
      aimBone(upper, lower, [side * upperDirection[0], upperDirection[1], upperDirection[2]], bodyQuaternion, weight);
      aimBone(lower, wrist, [side * foreDirection[0], foreDirection[1], foreDirection[2]], bodyQuaternion, weight);
    }
  }
  return savedList;
}

// ---------------------------------------------------------------------------------------------------------------
// 6. Hands kept out of a big head

// A move made for a person's small head (a wave, a dance clip) puts the hand where a big robot head is. A hand closer
// to the head's box than this, in the head's own units, swings its whole arm out beside the head, a step at a time.
const HAND_HEAD_ROOM = 0.35;                 // the hand point is the palm's middle, so the fingers need this room
const HAND_CLEAR_STEP_RADIANS = 0.1;
const HAND_CLEAR_STEP_LIMIT = 6;             // at most this far, so an arm never ends straight out like a T-pose

export function isHandInHead(character, side) {
  const shape = character.head.shape;
  const hand = character.head.group.worldToLocal(findHandPoint(character, side));
  return Math.abs(hand.x) < shape.width / 2 + HAND_HEAD_ROOM && Math.abs(hand.y) < shape.height / 2 + HAND_HEAD_ROOM
         && Math.abs(hand.z) < shape.depth / 2 + HAND_HEAD_ROOM;
}

export function keepHandsClearOfHead(character) {
  // Swings each arm whose hand is in the head out to its side, around the body's forward line, until the hand is
  // clear, and gives back what the move had set, for `lowerHand` after the frame is drawn. Only a head that knows its
  // box (a robot's) is checked. The body must be posed and its matrices updated.
  const savedList = [];
  if (!character.head.shape) {
    return savedList;
  }
  const forward = new THREE.Vector3(0, 0, 1).applyQuaternion(character.holder.getWorldQuaternion(new THREE.Quaternion()));
  for (const side of [1, -1]) {
    const [upper] = findArmBoneList(character, side);
    const before = upper.quaternion.clone();
    for (let step = 0; step < HAND_CLEAR_STEP_LIMIT && isHandInHead(character, side); step += 1) {
      const parentQuaternion = upper.parent.getWorldQuaternion(new THREE.Quaternion());
      const worldQuaternion = parentQuaternion.clone().multiply(upper.quaternion);
      // the left arm (+x) turns from up toward its left side, the right arm toward its right
      const turn = new THREE.Quaternion().setFromAxisAngle(forward, -side * HAND_CLEAR_STEP_RADIANS);
      upper.quaternion.copy(parentQuaternion.invert().multiply(turn.multiply(worldQuaternion)));
      upper.updateMatrixWorld(true);
    }
    if (!upper.quaternion.equals(before)) {
      savedList.push({bone: upper, quaternion: before});
    }
  }
  return savedList;
}

export function findHandPoint(character, side) {
  // the middle of the hand, a little past the wrist along the forearm
  const [, lower, wrist] = findArmBoneList(character, side);
  const wristPoint = wrist.getWorldPosition(new THREE.Vector3());
  const along = wristPoint.clone().sub(lower.getWorldPosition(new THREE.Vector3())).normalize();
  return wristPoint.add(along.multiplyScalar(0.07));
}
