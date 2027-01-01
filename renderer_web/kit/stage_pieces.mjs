// The things on the 3D stage (`stage_kit.mjs`): a model file (.stl or .glb) or a simple shape, with a surface that looks like bone, stone, metal, glass,
// flesh, clay or plastic. Each can be cut open: the cut closes with a flat face of its own colour, as in a drawing of a fruit cut in half.
import * as THREE from "three";
import {GLTFLoader} from "three/addons/loaders/GLTFLoader.js";
import {STLLoader} from "three/addons/loaders/STLLoader.js";
import {mergeGeometries, mergeVertices} from "three/addons/utils/BufferGeometryUtils.js";

const RADIAN = Math.PI / 180, ROUND = 96;
// A surface: its colour, the darker colour in its hollows, the colour of a cut, how rough and how metallic it is, how strong its grain and its bumps are and
// how many of them lie along the thing, and for glass how much one sees through it.
const SURFACES = {
  bone: {colour: "#a37f59", hollow: "#2e1b10", cut: "#c7ab84", rough: 0.62, grain: 0.75, bump: 0.07, scale: 22},
  tooth: {colour: "#f1ead8", hollow: "#a98d62", cut: "#f6efdf", rough: 0.28, grain: 0.1, bump: 0.08, scale: 5, coat: 0.5},
  stone: {colour: "#a48f78", hollow: "#3c3027", cut: "#8d7a66", rough: 0.95, grain: 0.5, bump: 1.3, scale: 7},
  metal: {colour: "#c9ccd1", hollow: "#4b4f55", cut: "#9da1a7", rough: 0.28, metal: 1, grain: 0.08, bump: 0.05, scale: 14},
  gold: {colour: "#e6b450", hollow: "#7a5212", cut: "#d09a35", rough: 0.24, metal: 1, grain: 0.06, bump: 0.05, scale: 14},
  glass: {colour: "#dbeef5", hollow: "#9cc3d1", cut: "#bfe0ea", rough: 0.05, grain: 0, bump: 0, scale: 4, coat: 1, seen: 0.28},
  flesh: {colour: "#cf6f63", hollow: "#6b1f24", cut: "#e59a8a", rough: 0.42, grain: 0.3, bump: 0.45, scale: 8, coat: 0.45},
  clay: {colour: "#b5714c", hollow: "#552c19", cut: "#c98a64", rough: 0.9, grain: 0.2, bump: 0.35, scale: 12},
  plastic: {colour: "#e9e6df", hollow: "#8b877d", cut: "#d4d0c6", rough: 0.35, grain: 0, bump: 0, scale: 6, coat: 0.6},
  glow: {colour: "#ffb35c", hollow: "#ff6a1e", cut: "#ffd9a0", rough: 0.6, grain: 0.35, bump: 0.2, scale: 6, light: 1.3},
};

// ---------- the shapes, each in a box of side 1 round 0 ----------
const roundShape = (pointList) => new THREE.LatheGeometry(pointList.map(([x, y]) => new THREE.Vector2(x, y)), ROUND);
const SHAPES = {
  ball: () => new THREE.SphereGeometry(0.5, ROUND, ROUND / 2),
  box: () => new THREE.BoxGeometry(1, 1, 1, 1, 1, 1),
  cylinder: () => new THREE.CylinderGeometry(0.5, 0.5, 1, ROUND),
  cone: () => new THREE.ConeGeometry(0.5, 1, ROUND),
  capsule: () => new THREE.CapsuleGeometry(0.17, 0.66, 24, ROUND),
  ring: () => new THREE.TorusGeometry(0.36, 0.14, 40, ROUND),
  rock: () => {
    const geometry = new THREE.IcosahedronGeometry(0.5, 40), place = geometry.attributes.position, at = new THREE.Vector3();
    for (let k = 0; k < place.count; k += 1) {
      at.fromBufferAttribute(place, k);
      const swell = [[3.1, 0.16], [6.7, 0.07], [14, 0.03]].reduce((sum, [fine, strong]) => sum + strong * Math.sin(at.x * fine * 2.1 + 1.3 + 2 * Math.sin(at.z * fine)) * Math.cos(at.y * fine * 1.7 + at.z * fine + 0.4), 0);
      at.multiplyScalar(1 + swell);
      place.setXYZ(k, at.x, at.y, at.z);
    }
    return geometry;
  },
  turned: ({profile}) => roundShape(profile),                                                      // an outline that is turned round its upright axis: a bottle, a volcano, a tooth's root
  tube: ({points, thick = 10}) => {                                                                // its ends are round, so it is closed and can be cut like any other thing
    const placeList = points.map((point) => new THREE.Vector3(...point)), endList = [placeList[0], placeList.at(-1)].map(({x, y, z}) => new THREE.SphereGeometry(thick / 2, 40, 24).translate(x, y, z));
    return mergeGeometries([new THREE.TubeGeometry(new THREE.CatmullRomCurve3(placeList), 240, thick / 2, 40, false), ...endList]);
  },
};

// How deep each corner of a mesh lies in a hollow, 0 to 1: how far the mean of its neighbours stands out over it, made smooth over a few rounds.
function addHollows(geometry) {
  const {index, attributes: {position, normal}} = geometry, count = position.count, sum = new Float32Array(count * 3), near = new Float32Array(count);
  const edgeList = (k) => [[0, 1], [1, 2], [2, 0]].map(([one, other]) => [index.getX(k + one), index.getX(k + other)]);
  for (let k = 0; k < index.count; k += 3) {
    for (const [one, other] of edgeList(k)) {
      for (const [to, from] of [[one, other], [other, one]]) {
        sum[to * 3] += position.getX(from);
        sum[to * 3 + 1] += position.getY(from);
        sum[to * 3 + 2] += position.getZ(from);
        near[to] += 1;
      }
    }
  }
  let depth = new Float32Array(count);
  for (let k = 0; k < count; k += 1) {
    depth[k] = [position.getX(k), position.getY(k), position.getZ(k)].reduce((total, here, axis) => total + (sum[k * 3 + axis] / near[k] - here) * normal.getComponent(k, axis), 0);
  }
  for (let round = 0; round < 10; round += 1) {
    const mean = new Float32Array(count);
    for (let k = 0; k < index.count; k += 3) {
      edgeList(k).forEach(([one, other]) => { mean[one] += depth[other]; mean[other] += depth[one]; });
    }
    depth = mean.map((value, k) => 0.5 * depth[k] + 0.5 * value / near[k]);
  }
  const spread = Math.sqrt(depth.reduce((total, value) => total + value * value, 0) / count) || 1;
  geometry.setAttribute("hollow", new THREE.BufferAttribute(depth.map((value) => Math.max(-1, Math.min(1, value / spread / 2.2))), 1));
}

const NOISE = `
  float stageHash(vec3 p) { p = fract(p * 0.3183099 + 0.1); p *= 17.0; return fract(p.x * p.y * p.z * (p.x + p.y + p.z)); }
  float stageNoise(vec3 x) { vec3 i = floor(x), f = fract(x); f = f * f * (3.0 - 2.0 * f);
    return mix(mix(mix(stageHash(i), stageHash(i + vec3(1,0,0)), f.x), mix(stageHash(i + vec3(0,1,0)), stageHash(i + vec3(1,1,0)), f.x), f.y),
               mix(mix(stageHash(i + vec3(0,0,1)), stageHash(i + vec3(1,0,1)), f.x), mix(stageHash(i + vec3(0,1,1)), stageHash(i + vec3(1,1,1)), f.x), f.y), f.z); }
  float stageCloud(vec3 p) { return 0.5 * stageNoise(p) + 0.27 * stageNoise(p * 2.1 + 3.0) + 0.15 * stageNoise(p * 4.3 + 7.0) + 0.08 * stageNoise(p * 9.1); }`;

// Gives a material its grain, its hollows and its cut face. `cutPlane` is the plane of the cut in the world, `state.cut` is 1 while one is made; `fileSide` is the
// thing's longest side in the units of its file, so the grain is as fine on a scan in millimetres as on a shape of side 1.
function dressMaterial(material, surface, {cutPlane, state, hasHollows, size, fileSide}) {
  const uniforms = {cutPlane: {value: cutPlane}, cutOn: state.cut, cutColour: {value: new THREE.Color(surface.cut)}, hollowColour: {value: new THREE.Color(surface.hollow)}, grain: {value: surface.grain}, bump: {value: surface.bump * 0.006},
    scale: {value: surface.scale}, fileSide: {value: fileSide}, thingSize: {value: size}};
  material.onBeforeCompile = (shader) => {
    Object.entries(uniforms).forEach(([name, uniform]) => { shader.uniforms[`stage_${name}`] = uniform; });
    shader.vertexShader = shader.vertexShader.replace("#include <common>", `#include <common>\n ${hasHollows ? "attribute float hollow;" : ""} varying vec3 stageAt; varying vec3 stageWorld; varying float stageHollow;`)
      .replace("#include <begin_vertex>", `#include <begin_vertex>\n stageAt = position; stageWorld = (modelMatrix * vec4(position, 1.0)).xyz; stageHollow = ${hasHollows ? "hollow" : "0.0"};`);
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>
      uniform vec4 stage_cutPlane; uniform float stage_cutOn, stage_grain, stage_bump, stage_scale, stage_thingSize, stage_fileSide; uniform vec3 stage_cutColour, stage_hollowColour;
      varying vec3 stageAt; varying vec3 stageWorld; varying float stageHollow; ${NOISE}
      float stageHeight(vec3 p) { return 2.2 * stageCloud(p * 1.4) + 0.5 * stageNoise(p * 7.0); }`)
      .replace("#include <color_fragment>", `#include <color_fragment>
      vec3 stagePoint = stageAt / stage_fileSide * stage_scale;
      float stageSpot = stageCloud(stagePoint) - 0.5;
      diffuseColor.rgb *= 1.0 + stage_grain * 2.2 * stageSpot;
      diffuseColor.rgb = mix(diffuseColor.rgb, stage_hollowColour, clamp(max(stageHollow, 0.0) * 0.85 + stage_grain * 0.5 * smoothstep(0.1, 0.35, -stageSpot), 0.0, 0.9));
      diffuseColor.rgb *= 1.0 + 0.22 * max(-stageHollow, 0.0);`)
      .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
      if (stage_bump > 0.0) {
        float high = stageHeight(stagePoint) * stage_bump * stage_thingSize;
        vec3 along = dFdx(-vViewPosition), down = dFdy(-vViewPosition), one = cross(down, normal), two = cross(normal, along);
        float area = dot(along, one);
        vec3 slope = sign(area) * (dFdx(high) * one + dFdy(high) * two);
        normal = normalize(abs(area) * normal - slope);
      }`)
      // the inside of a cut thing is seen only through the cut: it is painted as the flat face that lies in the plane of the cut
      .replace("#include <opaque_fragment>", `
      if (!gl_FrontFacing && stage_cutOn > 0.5) {
        vec3 ray = normalize(stageWorld - cameraPosition), flat_ = stage_cutPlane.xyz;
        vec3 onCut = cameraPosition + ray * (-(dot(flat_, cameraPosition) + stage_cutPlane.w) / dot(flat_, ray));
        float fine = 1.6 * (stageCloud(onCut / stage_thingSize * stage_scale * 1.3) - 0.5) + 0.5 * (stageNoise(onCut / stage_thingSize * stage_scale * 11.0) - 0.5);
        outgoingLight = stage_cutColour * (0.82 + 0.25 * max(dot(-flat_, normalize(vec3(-0.5, 0.6, 0.65))), 0.0)) * (1.0 + 0.35 * fine);
      }
      #include <opaque_fragment>`);
  };
}

async function loadModel(src) {
  const address = src.startsWith("/") && location.protocol === "file:" ? `file://${src}` : src;
  if (/\.stl$/i.test(src)) {
    const geometry = await new STLLoader().loadAsync(address);
    geometry.deleteAttribute("normal");
    return [{geometry, material: null}];
  }
  if (!/\.gl(b|tf)$/i.test(src)) {
    throw new Error(`stage_3d: ${src.split("/").at(-1)} is no model it can read: give it a .glb or an .stl file`);
  }
  const {scene} = await new GLTFLoader().loadAsync(address), meshList = [];
  scene.updateMatrixWorld(true);
  scene.traverse((node) => {
    if (node.isMesh) {
      meshList.push({geometry: node.geometry.clone().applyMatrix4(node.matrixWorld), material: node.material.clone()});
    }
  });

  return meshList;
}

// {holder, spinner, half, radius, setCut(part)}: `holder` stands at the thing's place and grows, `spinner` turns; `half` is half its box.
export async function buildThing(spec) {
  const {id, src, shape, size, material: surfaceName, colour, tilt = [0, 0, 0], wide = 1, deep = 1} = spec;
  if (!src && !SHAPES[shape]) {
    throw new Error(`stage_3d: the object ${id} needs a model file in src or one of the shapes ${Object.keys(SHAPES).join(", ")}`);
  }
  const partList = src ? await loadModel(src) : [{geometry: SHAPES[shape](spec), material: null}];

  // 1. Turned upright, its middle at 0, its longest side `size`.
  const upright = new THREE.Matrix4().makeRotationFromEuler(new THREE.Euler(...tilt.map((angle) => angle * RADIAN), "XYZ")), box = new THREE.Box3();
  partList.forEach(({geometry}) => {
    geometry.scale(wide, 1, deep);
    geometry.applyMatrix4(upright);
    geometry.computeBoundingBox();
    box.union(geometry.boundingBox);
  });
  const middle = box.getCenter(new THREE.Vector3()), side = box.getSize(new THREE.Vector3()), grow = size / Math.max(side.x, side.y, side.z), half = side.multiplyScalar(grow / 2);

  // 2. Its surface.
  const holder = new THREE.Group(), spinner = new THREE.Group(), cutPlane = new THREE.Vector4(0, 0, -1, 0), plane = new THREE.Plane(), state = {cut: {value: 0}}, materialList = [];
  let radius = 0;                                                   // how far its farthest point lies from its middle
  holder.add(spinner);
  for (const {geometry, material: ownMaterial} of partList) {
    geometry.translate(-middle.x, -middle.y, -middle.z);
    for (let k = 0; k < geometry.attributes.position.count; k += 1) {
      radius = Math.max(radius, grow * Math.hypot(geometry.attributes.position.getX(k), geometry.attributes.position.getY(k), geometry.attributes.position.getZ(k)));
    }
    const isScan = Boolean(src) && !ownMaterial, smooth = isScan ? mergeVertices(geometry, side.length() / grow * 1e-5) : geometry;
    if (isScan) {
      smooth.computeVertexNormals();
      addHollows(smooth);
    }
    const surface = {...SURFACES[surfaceName || (src ? "bone" : "plastic")], ...(colour ? {colour, cut: new THREE.Color(colour).lerp(new THREE.Color("#ffffff"), 0.25).getStyle(), hollow: new THREE.Color(colour).multiplyScalar(0.3).getStyle()} : {})};
    const isPlain = !ownMaterial || Boolean(surfaceName);
    const material = isPlain ? new THREE.MeshPhysicalMaterial({color: surface.colour, roughness: surface.rough, metalness: surface.metal || 0, clearcoat: surface.coat || 0, clearcoatRoughness: 0.25,
      transparent: Boolean(surface.seen), opacity: surface.seen || 1, depthWrite: !surface.seen, emissive: surface.light ? surface.colour : "#000000", emissiveIntensity: surface.light || 0}) : ownMaterial;
    Object.assign(material, {side: THREE.DoubleSide, shadowSide: THREE.DoubleSide, clipShadows: true});
    dressMaterial(material, isPlain ? surface : {...surface, grain: 0, bump: 0}, {cutPlane, state, hasHollows: isScan, size, fileSide: size / grow});
    const mesh = new THREE.Mesh(smooth, material);
    Object.assign(mesh, {castShadow: !surface.seen, receiveShadow: true});
    mesh.scale.setScalar(grow);
    spinner.add(mesh);
    materialList.push({material, unit: grow});
  }

  // 3. The cut: a plane that faces the viewer comes from the front of the thing to its middle, and everything before it goes.
  const facing = new THREE.Vector3(Math.sin(24 * RADIAN), 0, Math.cos(24 * RADIAN));
  const setCut = (part) => {
    state.cut.value = part > 0 ? 1 : 0;
    const before = half.length() * (1 - part) * 1.02;
    plane.setFromNormalAndCoplanarPoint(facing.clone().negate(), holder.position.clone().addScaledVector(facing, before));
    cutPlane.set(plane.normal.x, plane.normal.y, plane.normal.z, plane.constant);
    materialList.forEach(({material}) => {
      const planeList = part > 0 ? [plane] : null;
      if (Boolean(material.clippingPlanes) !== Boolean(planeList)) {
        material.clippingPlanes = planeList;
        material.needsUpdate = true;
      }
    });
  };

  return {holder, spinner, half, radius, setCut};
}
