// The desert: ground, road with its gravel shoulders, buttes and mesas, rocks, bushes, grass and telephone poles.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { ROAD_HALF, bendAt, clamp, findSpot, isKeptFree, makeRandom, mix, smooth } from "./ride.mjs";

export const FILES = new URL("../../../assets/downloaded/highway/", import.meta.url).href;     // the photographed surfaces and things (`fetch-assets`)
const textureLoader = new THREE.TextureLoader(), modelLoader = new GLTFLoader();
export async function loadSurface(name, { repeat = 1, colour = "#ffffff", ...rest } = {}) {
  const [map, normalMap, roughnessMap] = await Promise.all(["Diffuse", "nor_gl", "Rough"].map((kind) => textureLoader.loadAsync(`${FILES}surfaces/${name}_${kind}.jpg`)));
  map.colorSpace = THREE.SRGBColorSpace;
  for (const one of [map, normalMap, roughnessMap]) { one.wrapS = one.wrapT = THREE.RepeatWrapping; one.anisotropy = 16; one.repeat.set(repeat, repeat); }
  return new THREE.MeshStandardMaterial({ map, normalMap, roughnessMap, color: colour, ...rest });
}
export async function loadModel(name) {
  const { scene } = await modelLoader.loadAsync(`${FILES}models/${name}/${name}.gltf`);
  scene.updateMatrixWorld(true);
  return scene;
}

const NOISE_GLSL = `
float hash2(vec2 p){ vec3 q = fract(vec3(p.xyx) * .1031); q += dot(q, q.yzx + 33.33); return fract((q.x + q.y) * q.z); }
float soft(vec2 p){ vec2 i = floor(p), f = fract(p); f = f*f*(3.-2.*f); return mix(mix(hash2(i), hash2(i+vec2(1.,0.)), f.x), mix(hash2(i+vec2(0.,1.)), hash2(i+vec2(1.,1.)), f.x), f.y); }
float layers(vec2 p){ return .5*soft(p) + .25*soft(p*2.1+3.) + .125*soft(p*4.3+7.) + .125*soft(p*8.7+1.); }`;
const hash = (x, y) => { const v = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return v - Math.floor(v); };
function soft(x, y) {
  const i = Math.floor(x), j = Math.floor(y), u = smooth(x - i), v = smooth(y - j);
  return mix(mix(hash(i, j), hash(i + 1, j), u), mix(hash(i, j + 1), hash(i + 1, j + 1), u), v);
}
const layers = (x, y) => 0.5 * soft(x, y) + 0.27 * soft(x * 2.1 + 3, y * 2.1) + 0.14 * soft(x * 4.3, y * 4.3 + 7) + 0.09 * soft(x * 9, y * 9);

export function findHeight(side, z) {
  const away = Math.abs(side), wide = smooth((away - 13) / 45), far = smooth((away - 60) / 220);
  return -0.05 * smooth((away - 3.8) / 2) + 0.16 * (layers(side * 0.4, z * 0.4) - 0.5) * smooth((away - 6) / 3) + wide * 2.6 * (layers(side * 0.035 + 40, z * 0.035) - 0.42) + far * 11 * (layers(side * 0.008 + 9, z * 0.008) - 0.45);
}

// the shadows of the mountains: one depth picture from the sun's side, drawn once, read by the ground and the rock
export const farShade = { farMap: { value: null }, farMatrix: { value: new THREE.Matrix4() }, farDark: { value: 0 } };
const FAR_GLSL = `
uniform sampler2D farMap; uniform mat4 farMatrix; uniform float farDark;
float farShadow(vec3 w){ vec3 p = (farMatrix * vec4(w, 1.)).xyz * .5 + .5; if (p.x < 0. || p.x > 1. || p.y < 0. || p.y > 1. || p.z > 1.) return 0.;
  float dark = 0.; for (int i = 0; i < 4; i++) { vec2 o = (vec2(float(i & 1), float(i >> 1)) - .5) / 2500.; dark += step(texture2D(farMap, p.xy + o).r, p.z - .0022); } return dark * .25 * farDark; }`;

async function makeGround() {
  const material = await loadSurface("red_sand");
  const stones = await loadSurface("aerial_rocks_02"), gravel = await loadSurface("gravelly_sand");
  material.normalScale.set(1.4, 1.4);
  material.onBeforeCompile = (shader) => {
    shader.uniforms.stoneMap = { value: stones.map };
    shader.uniforms.gravelMap = { value: gravel.map };
    Object.assign(shader.uniforms, farShade);
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vWorld;").replace("#include <fog_vertex>", "#include <fog_vertex>\nvWorld = (modelMatrix * vec4(transformed, 1.)).xyz;");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>\nuniform sampler2D stoneMap, gravelMap; varying vec3 vWorld;${NOISE_GLSL}${FAR_GLSL}`)
      .replace("#include <map_fragment>", `
        vec2 m = vMapUv * 4.;     // metres
        float grain = dot(mix(texture2D(map, vMapUv).rgb, texture2D(map, vMapUv * .21 + .37).rgb, .45), vec3(.3, .55, .15));
        float stone = dot(texture2D(stoneMap, vMapUv * .3 + .2).rgb, vec3(.33));
        float pebble = dot(texture2D(gravelMap, vMapUv * 1.3).rgb, vec3(.33));
        float broad = layers(m * .016 + 5.), mid = layers(m * .09 + 2.), fine = layers(m * .6);
        vec3 ground = mix(vec3(.36, .105, .04), vec3(.56, .25, .1), smoothstep(.3, .7, broad));                    // red earth and paler sand
        ground = mix(ground, vec3(.6, .38, .2), smoothstep(.56, .74, mid) * .75);                                  // blown drifts
        ground = mix(ground, vec3(.2, .065, .035), smoothstep(.55, .75, layers(m * .035 + 31.)) * .7);             // dark crust
        ground *= .35 + grain * 2.6;
        float gravelly = smoothstep(.44, .62, layers(m * .13 + 9.));
        ground *= mix(1., .72 + pebble * .85, gravelly);
        ground = mix(ground, ground * (.65 + stone * 1.1), smoothstep(.5, .66, layers(m * .05 + 17.)));
        ground *= .86 + .3 * fine;
        float wash = abs(layers(m * vec2(.022, .045) + 3.) - .5);                                                   // dry washes
        ground = mix(ground, vec3(.55, .33, .18), smoothstep(.035, .008, wash) * .6);
        diffuseColor.rgb *= ground * mix(vec3(1.), vec3(.42, .42, .52), farShadow(vWorld));`);
  };
  const sideList = [0];
  for (let n = 1; n <= 64; n += 1) sideList.push(3.2 + 420 * Math.pow(n / 64, 2.4) + n * 0.25);
  const across = [...sideList.slice(1).reverse().map((side) => -side), ...sideList], rows = 560, first = -120, step = 2;
  const position = [], uv = [], index = [];
  for (let row = 0; row <= rows; row += 1) {
    const z = first + row * step, middle = bendAt(z);
    for (const side of across) {
      const edge = smooth((Math.abs(side) - 330) / 90), y = mix(findHeight(side, z), -1.5, Math.max(edge, smooth((z - 900) / 90)));
      position.push(middle + side, y, -z);
      uv.push((middle + side) / 4, z / 4);
    }
  }
  const wide = across.length;
  for (let row = 0; row < rows; row += 1) for (let n = 0; n < wide - 1; n += 1) { const a = row * wide + n; index.push(a, a + 1, a + wide, a + 1, a + wide + 1, a + wide); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  const near = new THREE.Mesh(geometry, material);
  near.receiveShadow = true;
  const plain = new THREE.PlaneGeometry(16000, 16000);
  const plainUv = plain.attributes.uv;
  for (let n = 0; n < plainUv.count; n += 1) plainUv.setXY(n, plainUv.getX(n) * 4000, plainUv.getY(n) * 4000);
  const far = new THREE.Mesh(plain, material);
  far.rotation.x = -Math.PI / 2;
  far.position.y = -1.6;
  return [near, far];
}

async function makeRoad() {
  const material = await loadSurface("asphalt_02"), gravel = await loadSurface("gravelly_sand");
  material.normalScale.set(0.35, 0.35);
  material.transparent = true;     // only its two edges are see-through
  material.depthWrite = true;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.gravelMap = { value: gravel.map };
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>\nuniform sampler2D gravelMap;${NOISE_GLSL}
      // small stones in tar: the distance to the nearest stone's middle and that stone's own number
      vec2 stonesAt(vec2 p){ vec2 i = floor(p), f = fract(p); float near = 8., id = 0.;
        for (int y = -1; y <= 1; y++) for (int x = -1; x <= 1; x++) { vec2 c = i + vec2(x, y); vec2 at = vec2(x, y) + vec2(hash2(c), hash2(c + 17.3)) - f; float d = dot(at, at); if (d < near) { near = d; id = hash2(c + 41.7); } }
        return vec2(sqrt(near), id); }
      float stoneHeight = 0.;`)
      .replace("#include <normal_fragment_maps>", `#include <normal_fragment_maps>
        { vec3 sx = dFdx(-vViewPosition), sy = dFdy(-vViewPosition), r1 = cross(sy, normal), r2 = cross(normal, sx); float det = dot(sx, r1);
          normal = normalize(abs(det) * normal - sign(det) * (dFdx(stoneHeight) * r1 + dFdy(stoneHeight) * r2)); }`)
      .replace("#include <map_fragment>", `
        vec2 place = vMapUv * 3.;    // metres across and along
        float side = abs(place.x);
        float grain = dot(mix(texture2D(map, vMapUv * 1.7).rgb, texture2D(map, vMapUv * .31 + .4).rgb, .3), vec3(.33));
        vec2 turned = mat2(.8, .6, -.6, .8) * place;
        vec2 small = stonesAt(turned * 74.), big = stonesAt(turned.yx * 33. + 5.);
        float fadeSmall = 1. - smoothstep(.35, 1.1, length(fwidth(turned * 74.))), fadeBig = 1. - smoothstep(.35, 1.1, length(fwidth(turned * 33.)));
        float coarse = soft(turned * 23.);
        float stonesLight = mix(1.05, mix(.5, .7 + 1.25 * small.y * small.y, smoothstep(.72, .4, small.x)), fadeSmall);
        stonesLight *= mix(1.03, 1. + step(.72, big.y) * smoothstep(.55, .3, big.x) * 1.3, fadeBig);
        stoneHeight = fadeSmall * .0035 * smoothstep(.75, .2, small.x) + fadeBig * .004 * step(.72, big.y) * smoothstep(.6, .2, big.x);
        vec3 tar = vec3(.118, .093, .07) * (.6 + grain * 1.5) * stonesLight;                                        // old sun-bleached asphalt, a warm grey
        tar *= mix(.72, 1.3, layers(place * vec2(.7, .08) + 3.));
        tar *= mix(.85, 1.15, layers(place * .9));
        float lane = side - 1.75;
        tar *= 1. + .22 * exp(-pow((abs(lane) - .82) / .32, 2.)) * (.6 + .8 * soft(place * vec2(.8, .04)));        // polished light where the wheels run
        tar *= 1. - exp(-pow(lane / .27, 2.)) * (.2 + .24 * smoothstep(.35, .75, layers(place * vec2(2., .25))));   // the dark oil line between them
        vec2 patchCell = floor(vec2(place.x * .55 + 10., place.y * .055));
        float patchEdge = .07 * (layers(place * 3.) - .5);
        float patched = step(.86, hash2(patchCell)) * smoothstep(.36, .28, abs(fract(place.y * .055) - .5) + patchEdge * .3) * smoothstep(.04, .14, fract(place.x * .55 + 10.) + patchEdge);
        tar *= 1. - .27 * patched;                                                                                  // patches
        vec2 bent = place + .3 * vec2(soft(place * 1.3), soft(place * 1.3 + 9.)) + .04 * vec2(soft(place * 7.), soft(place * 7. + 4.));
        // cracks run nearly straight, along the road or across it
        float wander = .28 * (layers(vec2(place.y * .3, 3.)) - .5) + .07 * (soft(vec2(place.y * 2.6, 1.)) - .5);
        float longAt = min(abs(place.x - .55 - wander), abs(place.x + 2.45 + wander * 1.4));
        float longCrack = .8 * smoothstep(.02, .005, longAt) * smoothstep(.42, .6, soft(vec2(place.y * .08, floor(place.x) + 4.)));
        float crossAt = abs(fract(bent.y / 6.3 + .025 * soft(vec2(bent.x * 1.7, floor(bent.y / 6.3)))) - .5) * 6.3;
        float crossCrack = smoothstep(.028, .006, crossAt) * step(.45, hash2(vec2(floor(bent.y / 6.3), 3.)));
        // some cracks across are filled with a smooth band of black tar
        float sealed = smoothstep(.065, .045, crossAt + .03 * (soft(place * 9.) - .5)) * step(.76, hash2(vec2(floor(bent.y / 6.3), 3.)));
        tar = mix(tar, vec3(.012), max(max(longCrack, crossCrack) * .8, sealed * .88));
        float flaking = smoothstep(.34, .7, layers(place * vec2(9., 4.)) * .65 + layers(place * vec2(1.2, .2)) * .55);
        float chipped = (small.x - .5) * .007 * fadeSmall, soften = fwidth(place.x) + .002;
        float middle = smoothstep(.066 + soften, .066 - soften, abs(place.x) + chipped) * step(mod(place.y + chipped * 4., 9.), 4.2);
        float edge = smoothstep(.06 + soften, .06 - soften, abs(side - 3.2) + chipped);
        float paint = mix(.75, 1.15, stonesLight - .4);
        tar = mix(tar, vec3(.55, .3, .025) * paint, middle * mix(.35, .92, flaking) * (1. - .8 * longCrack));
        tar = mix(tar, vec3(.5, .46, .39) * paint, edge * mix(.2, .85, flaking));
        // red dust blown over the edges, then the shoulder of gravel
        float dust = smoothstep(2.5, 3.75, side + 1.3 * (layers(place * vec2(1.6, .45)) - .5));
        tar = mix(tar, vec3(.33, .13, .06) * (.55 + grain * 2.4), dust * .68);
        tar += vec3(.05, .02, .008) * smoothstep(.6, .85, layers(place * vec2(1.1, .07) + 40.));                    // drifts of dust on the lane
        vec3 stones = texture2D(gravelMap, place * .55).rgb;
        float stoneLight = dot(stones, vec3(.33));
        vec3 shoulder = mix(vec3(.4, .15, .065), vec3(.45, .24, .12), soft(place * vec2(1.4, .5))) * (.55 + stoneLight * 1.5) * (.6 + .4 * stonesLight);
        float ragged = side + .55 * (layers(place * vec2(2.5, 1.6)) - .5) + .12 * (small.y - .5);
        tar = mix(tar, shoulder, smoothstep(3.45, 3.75, ragged));
        // the sand lies over the edge: the road thins out grain by grain, with no hard line anywhere
        float buried = side + 1.1 * (layers(turned * 1.9 + 7.) - .5) + .35 * (layers(turned * 9.) - .5);
        diffuseColor.a = 1. - smoothstep(3.75, 4.95, buried + (soft(turned * 31.) - .5) * .5 + (soft(turned * 90.) - .5) * .3 * fadeBig);
        if (diffuseColor.a < .004) discard;
        diffuseColor.rgb *= tar;`);
  };
  const position = [], uv = [], index = [], across = [-6, -5, -4, -3.4, -1.8, 0, 1.8, 3.4, 4, 5, 6], step = 1, rows = 1000, first = -100;
  for (let row = 0; row <= rows; row += 1) {
    const z = first + row * step;
    for (const side of across) {
      const spot = findSpot(z, side);
      position.push(spot.x, Math.abs(side) > 3.9 ? findHeight(side, z) + 0.018 : 0.07 - 0.0065 * side * side + 0.008, spot.z);
      uv.push(side / 3, z / 3);
    }
  }
  for (let row = 0; row < rows; row += 1) for (let n = 0; n < across.length - 1; n += 1) { const a = row * across.length + n, b = a + across.length; index.push(a, a + 1, b, a + 1, b + 1, b); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  const road = new THREE.Mesh(geometry, material);
  road.receiveShadow = true;
  road.renderOrder = -1;     // the soft shadows under stones and bushes lie on top of its edges
  return road;
}

// ---- the sandstone: cliffs broken into columns over stepped slopes of rubble ----
function makeGrid(rowCount, around, place) {
  const position = [], colour = [], uv = [], index = [];
  for (let row = 0; row < rowCount; row += 1) for (let n = 0; n <= around; n += 1) {
    const { point, tone, u } = place(row, n % around / around);
    position.push(...point); colour.push(...tone); uv.push(n === around ? u + place(row, 0).round : u, point[1] / 34);
  }
  for (let row = 0; row < rowCount - 1; row += 1) for (let n = 0; n < around; n += 1) { const a = row * (around + 1) + n, b = a + around + 1; index.push(a, b, a + 1, a + 1, b, b + 1); }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.Float32BufferAttribute(position, 3));
  geometry.setAttribute("color", new THREE.Float32BufferAttribute(colour, 3));
  geometry.setAttribute("uv", new THREE.Float32BufferAttribute(uv, 2));
  geometry.setIndex(index);
  geometry.computeVertexNormals();
  return geometry;
}
// how far the wall stands out at this angle: broken blocks and deep upright joints
function findJoint(share, count, seed) {
  const bent = share * count + 0.9 * (soft(share * count * 0.7, seed) - 0.5), cell = Math.floor(bent) % count, part = bent - Math.floor(bent);
  const groove = Math.pow(Math.abs(part - 0.5) * 2, 10);
  return { stand: hash(cell, seed) - 0.5, groove, cell, part };
}
const footprint = (share, rx, rz, seed) => {
  const angle = share * Math.PI * 2, cx = Math.cos(angle), cy = Math.sin(angle);
  const square = Math.pow(Math.pow(Math.abs(cx), 3.2) + Math.pow(Math.abs(cy), 3.2), -1 / 3.2);
  // broad bays and noses only: finer unevenness of the outline stands as even grooves from foot to top
  const lumpy = 0.62 + 0.76 * (0.68 * soft(cx * 1.7 + seed, cy * 1.7 + seed * 2.3) + 0.32 * soft(cx * 3.6 + 3, cy * 3.6 + seed));
  return { x: cx * square * rx * lumpy, z: cy * square * rz * lumpy, cx, cy };
};
function makeCliff(material, { rx, rz, low, high, seed, lean = 0.07 }) {
  const rowCount = 74, around = 420, big = Math.max(4, Math.round((rx + rz) / 30)), small = big * 2;
  const round = Math.max(1, Math.round((rx + rz) * Math.PI / 34)), tall = high - low;
  const geometry = makeGrid(rowCount, around, (row, share) => {
    const top = row >= rowCount - 3, up = Math.min(1, row / (rowCount - 4));
    const base = footprint(share, rx, rz, seed), a = findJoint(share, big, seed), b = findJoint(share, small, seed + 5);
    const broken = hash(a.cell, seed + 4) < 0.25 ? 0.11 : 0;     // a whole block that has fallen from the top
    const crest = high + tall * (0.12 * (hash(a.cell, seed + 1) - 0.6) + 0.05 * (hash(b.cell, seed + 2) - 0.5) - broken + 0.13 * (layers(share * 26, seed) - 0.55) + 0.05 * (layers(share * 90, seed + 3) - 0.5));
    const slim = smooth((22 - rx) / 14);     // a thin spire tapers and is knobbed, never a chimney
    // massive rock: a few deep upright cracks, rounded buttresses between them, bedding only near the top
    const bulge = 0.05 * Math.sin(Math.PI * (share * big - Math.floor(share * big)));
    let out = 1 - lean * up + slim * (0.35 * (1 - up) - 0.3 * up + 0.55 * (soft(up * 6 + seed, seed) - 0.5) + 0.25 * (soft(up * 15, seed + share * 4) - 0.5)) + 0.16 * a.stand + 0.035 * b.stand + bulge - 0.17 * Math.pow(a.groove, 1.6) - 0.035 * b.groove;
    // one soft octave only: finer ones run up the whole wall as even grooves
    out += 0.07 * (soft(share * 15, up * 2.3 + seed) - 0.5) + 0.008 * (soft(share * 70, up * 13) - 0.5);
    const high01 = smooth((up - 0.78) * 9);
    out += high01 * ((hash(Math.floor(up * 30 + soft(share * 14, seed) * 2.5), seed) - 0.5) * 0.03 + 0.015 * (soft(share * 40, up * 8) - 0.5));
    // where a big slab has broken away: a flat, clean, paler scar with crisp edges
    const from = 0.1 + 0.45 * hash(a.cell, seed + 11), to = from + 0.2 + 0.3 * hash(a.cell, seed + 12), edge = 0.07 * (layers(share * 40, up * 9) - 0.5);
    const scar = hash(a.cell, seed + 9) < 0.6 ? smooth((up - from + edge) * 40) * smooth((to - up + edge) * 40) * smooth((a.part - 0.16 + edge) * 30) * smooth((0.84 - a.part + edge) * 30) : 0;
    out = mix(out, 1 - lean * up + 0.16 * a.stand - 0.035 + 0.04 * (a.part - 0.5), scar);
    out *= 1 - 0.13 * Math.pow(clamp((up - 0.9) / 0.1, 0, 1), 2);     // the worn rim
    const cap = smooth((up - 0.955) * 60);     // a thin, pale, harder layer on top, standing a little proud
    out *= 1 + 0.035 * cap;
    let y = low + (crest - low) * up;
    if (top) { out *= [0.82, 0.5, 0.02][row - rowCount + 3]; y = crest + tall * [0.012, 0.022, 0.03][row - rowCount + 3] + tall * 0.05 * (soft(base.cx * 6 + seed, base.cy * 6) - 0.5); }
    const hollow = clamp(1 - 0.55 * Math.pow(a.groove, 1.6) - 0.07 * b.groove + 0.25 * a.stand, 0.4, 1.15);
    const strata = mix(0.92 + 0.16 * soft(share * 11 + seed, up * 2), 0.84 + 0.28 * soft(up * 40 + soft(share * 6, seed) * 3, seed), high01);
    const shade = mix(hollow * strata * (0.76 + 0.24 * smooth(up * 4)), 1.12, Math.max(scar * 0.75, cap * 0.8));
    return { point: [base.x * out, y, base.z * out], tone: [mix(0.5, 0.57, cap) * shade, mix(mix(0.175, 0.215, scar), 0.3, cap) * shade, mix(mix(0.078, 0.1, scar), 0.16, cap) * shade], u: share * round, round };
  });
  return new THREE.Mesh(geometry, material);
}
function makeSkirt(material, { rx, rz, height, spread, seed }) {
  const rowCount = 54, around = 360, round = Math.max(1, Math.round((rx + rz) * Math.PI * 1.6 / 34));
  const geometry = makeGrid(rowCount, around, (row, share) => {
    const up = row / (rowCount - 1), last = row >= rowCount - 2;
    const angle = share * Math.PI * 2, base = footprint(share, rx, rz, seed);
    const gully = layers(share * 46 + seed, up * 1.6), rib = layers(share * 120, up * 5 + seed), lumps = layers(share * 210, up * 40);
    // one or two hard ledges that break off, never a row of steps
    const hard = smooth((soft(share * 13, seed + 3) - 0.42) * 6), at = 0.62 + 0.18 * (soft(share * 4, seed) - 0.5), ledge = hard * smooth((up - at) * 22) * (1 - smooth((up - at - 0.1) * 6));
    const gullyCut = Math.pow(Math.abs(layers(share * 30 + seed * 3 + 2 * soft(up * 2, share * 9), up * 0.7) - 0.5) * 2, 0.6);
    const rise = clamp(up + 0.05 * ledge, 0, 1);
    let out = 1.08 + spread * Math.pow(1 - up, 1.7) + (gullyCut - 0.45) * 0.34 * (1 - 0.6 * up) + (gully - 0.5) * 0.3 * (1 - up) + (rib - 0.5) * 0.12 + (lumps - 0.5) * 0.05 + 0.05 * ledge;
    if (last) out = row === rowCount - 1 ? 0.05 : 0.7;
    const y = -6 + (height + 6) * (last ? 1.02 : rise) + (lumps - 0.5) * height * 0.035;
    const band = 0.5 + 0.5 * Math.sin(y * 0.13 + seed + 5 * soft(share * 9, y * 0.04));
    const shade = (0.8 + 0.4 * lumps) * (0.75 + 0.5 * rib) * (0.65 + 0.55 * gullyCut) * (1 - 0.3 * ledge);
    const pale = smooth((0.25 - up) * 6) * 0.6;
    return { point: [Math.cos(angle) * Math.hypot(base.x, base.z) * out, y, Math.sin(angle) * Math.hypot(base.x, base.z) * out], tone: [mix((0.34 + 0.1 * band) * shade, 0.42, pale), mix((0.11 + 0.055 * band) * shade, 0.17, pale), mix((0.052 + 0.03 * band) * shade, 0.08, pale)], u: share * round, round };
  });
  return new THREE.Mesh(geometry, material);
}
// a broken block of rock: a lumpy ball with flat faces split off it, one unit high, its foot just under the ground
function makeBlock(seed, detail) {
  const geometry = new THREE.IcosahedronGeometry(1, detail), { position } = geometry.attributes, random = makeRandom(seed);
  const faces = Array.from({ length: 11 }, () => ({ n: new THREE.Vector3(random() - 0.5, random() - 0.35, random() - 0.5).normalize(), d: 0.52 + 0.34 * random() }));
  const p = new THREE.Vector3();
  for (let n = 0; n < position.count; n += 1) {
    p.fromBufferAttribute(position, n);
    p.multiplyScalar(1 + 0.45 * (layers(p.x * 1.7 + seed, p.y * 1.7 + p.z * 1.3) - 0.5));
    for (const face of faces) { const over = p.dot(face.n) - face.d; if (over > 0) p.addScaledVector(face.n, -over); }
    p.multiplyScalar(1 + 0.07 * (soft(p.x * 9 + p.z * 5, p.y * 9) - 0.5));
    position.setXYZ(n, p.x, p.y, p.z);
  }
  geometry.computeBoundingBox();
  const { min, max } = geometry.boundingBox;
  geometry.translate(0, -min.y - (max.y - min.y) * 0.08, 0).scale(1 / (max.y - min.y), 0.9 / (max.y - min.y), 1 / (max.y - min.y));
  geometry.computeVertexNormals();
  return geometry;
}

// a butte: one skirt of rubble and the rock shafts standing on it, each [x, z, half width, half depth, top]
function makeButte(material, { skirt, spread = 1.5, shaftList, seed }) {
  const group = new THREE.Group(), [rx, rz, height] = skirt;
  group.add(makeSkirt(material, { rx, rz, height, spread, seed }));
  for (const [n, [x, z, wide, deep, top]] of shaftList.entries()) {
    const cliff = makeCliff(material, { rx: wide, rz: deep, low: height * 0.72, high: top, seed: seed + 7 * n + 1 });
    cliff.position.set(x, 0, z);
    group.add(cliff);
  }
  return group;
}
async function makeMountains() {
  const material = await loadSurface("cliff_side", { vertexColors: true, roughness: 1 });
  const photo = material.map;
  material.map = null; material.normalMap.repeat.set(1, 1); material.normalScale.set(0.65, 0.65); material.roughnessMap = null;
  material.onBeforeCompile = (shader) => {
    shader.uniforms.rockMap = { value: photo };
    Object.assign(shader.uniforms, farShade);
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying vec3 vRock, vFace;")
      .replace("#include <fog_vertex>", "#include <fog_vertex>\nvRock = (modelMatrix * vec4(transformed, 1.)).xyz; vFace = normalize(mat3(modelMatrix) * objectNormal);");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", `#include <common>\nuniform sampler2D rockMap; varying vec3 vRock, vFace;${NOISE_GLSL}${FAR_GLSL}
      // on the walls the photo lies on its side, so its layers run upright like the joints of massive sandstone
      float rockAt(float scale){ vec3 w = pow(abs(vFace), vec3(4.)); w /= w.x + w.y + w.z;
        return dot(texture2D(rockMap, vRock.yz / scale).rgb * w.x + texture2D(rockMap, vRock.xz / scale).rgb * w.y + texture2D(rockMap, vRock.yx / scale).rgb * w.z, vec3(.33)); }`)
      .replace("#include <color_fragment>", `#include <color_fragment>
        float along = vRock.x * .83 + vRock.z * .56;
        float detail = mix(.97, 1.04, clamp(rockAt(37.) * 2.7, 0., 1.)) * mix(.86, 1.16, clamp(rockAt(113.) * 2.6, 0., 1.));
        detail *= .88 + .25 * layers(vec2(along * .025, vRock.y * .03));      // broad, calm patches of colour
        float wall = 1. - smoothstep(.35, .7, abs(vFace.y));
        float varnish = smoothstep(.5, .75, soft(vec2(along * .045, vRock.y * .008))) * wall * .65;   // a few dark streaks down the walls
        float blocks = .82 + .36 * layers(vec2(along * .06, vRock.y * .045));
        diffuseColor.rgb *= detail * blocks * (1. - .5 * varnish);
        diffuseColor.rgb *= mix(vec3(1.), vec3(.45, .44, .55), farShadow(vRock + vFace * 4.));
        float rubble = 1. - wall;
        diffuseColor.rgb *= mix(1., .76 + .48 * smoothstep(.3, .75, layers(vRock.xz * .16)), rubble);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.13, .12, .07) * detail, rubble * smoothstep(.6, .78, layers(vRock.xz * .075 + 13.)) * .55);   // scrub on the slopes`);
  };
  const group = new THREE.Group();
  // what has come down: fine rubble in fans under the cracks, a few large blocks near the foot, dry clumps between
  const fineList = [makeBlock(301, 0), makeBlock(302, 0)], largeList = [makeBlock(303, 2), makeBlock(304, 2)], clump = new THREE.IcosahedronGeometry(0.6, 0).translate(0, 0.3, 0);
  const fallenStone = new THREE.MeshStandardMaterial({ roughness: 1, flatShading: true });
  const strew = (butte, seed, size) => {
    const skirt = butte.children[0], { position } = skirt.geometry.attributes, random = makeRandom(seed), dummy = new THREE.Object3D();
    const fanList = Array.from({ length: 11 }, () => random() * 360);
    const lay = (geometry, count, { highest, lean, low, high, colourList, inFans }) => {
      const mesh = new THREE.InstancedMesh(geometry, fallenStone, count);
      for (let n = 0; n < count; n += 1) {
        const row = 2 + Math.floor(highest * Math.pow(random(), lean));
        // a fan is narrow under its crack and spreads towards the foot
        const column = random() < inFans ? fanList[Math.floor(random() * fanList.length)] + (random() + random() - 1) * (6 + 30 * (1 - row / 47)) : random() * 360;
        const at = row * 361 + ((Math.floor(column) % 360) + 360) % 360, tall = low + (high - low) * Math.pow(random(), 4);
        dummy.position.fromBufferAttribute(position, at); dummy.position.y -= tall * 0.42;
        dummy.rotation.set((random() - 0.5) * 0.8, random() * 6.28, (random() - 0.5) * 0.8); dummy.scale.set(tall * (0.8 + random() * 0.8), tall, tall * (0.8 + random() * 0.8)); dummy.updateMatrix();
        mesh.setMatrixAt(n, dummy.matrix);
        mesh.setColorAt(n, new THREE.Color(colourList[Math.floor(random() * colourList.length)]));
      }
      butte.add(mesh);
    };
    for (const geometry of fineList) lay(geometry, Math.round(size * 9), { highest: 45, lean: 1.3, low: 0.5, high: 2.6, inFans: 0.75, colourList: ["#8a4a32", "#9c5a3c", "#77402e", "#a87050", "#b58a6a"] });
    for (const geometry of largeList) lay(geometry, Math.round(size * 0.35), { highest: 20, lean: 1.8, low: 2.2, high: 9, inFans: 0.4, colourList: ["#80412c", "#935238", "#6c382a", "#a2684a"] });
    lay(clump, Math.round(size * 3), { highest: 30, lean: 1.5, low: 0.9, high: 2.4, inFans: 0, colourList: ["#59573a", "#6d6440", "#8c7448", "#47482e"] });
  };
  const add = (x, z, turn, options) => { const butte = makeButte(material, options); strew(butte, options.seed, Math.min(150, options.skirt[0] + options.skirt[1])); butte.position.set(x, 0, -z); butte.rotation.y = turn; group.add(butte); };
  // the near right butte, the left pair of mittens, then single shapes further and further off, much open sky between them
  add(312, 980, 0.3, { seed: 11, skirt: [92, 74, 62], spread: 1.25, shaftList: [[-6, 0, 66, 46, 178], [52, 12, 24, 22, 140]] });
  add(-262, 1120, -0.2, { seed: 29, skirt: [64, 52, 66], spread: 1.7, shaftList: [[6, 0, 37, 30, 196], [-52, 8, 9, 10, 154]] });
  add(-20, 2500, 0.1, { seed: 47, skirt: [130, 70, 66], spread: 1.3, shaftList: [[-70, 0, 17, 18, 232], [-22, 10, 11, 12, 176], [8, -8, 9, 9, 262], [82, 0, 30, 24, 160]] });
  add(560, 2300, -0.4, { seed: 53, skirt: [250, 110, 90], spread: 0.9, shaftList: [[-30, 0, 215, 85, 205]] });
  add(-720, 2900, 0.5, { seed: 61, skirt: [330, 150, 100], spread: 0.9, shaftList: [[0, 0, 295, 125, 228]] });
  add(330, 4300, 0.2, { seed: 71, skirt: [500, 160, 90], spread: 0.8, shaftList: [[0, 0, 470, 130, 185]] });
  add(-270, 4900, -0.1, { seed: 73, skirt: [150, 90, 100], spread: 1.2, shaftList: [[0, 0, 110, 60, 330]] });
  add(-330, 560, 0.9, { seed: 83, skirt: [70, 56, 42], spread: 1.5, shaftList: [[0, 0, 50, 34, 118]] });
  add(390, 420, -0.7, { seed: 89, skirt: [96, 70, 46], spread: 1.3, shaftList: [[0, 0, 74, 46, 132]] });
  add(-460, 1750, 0.2, { seed: 97, skirt: [120, 90, 70], spread: 1.3, shaftList: [[-40, 0, 42, 38, 190], [46, 14, 36, 34, 160]] });
  add(1100, 1900, 0.8, { seed: 103, skirt: [240, 170, 90], spread: 0.9, shaftList: [[0, 0, 205, 130, 210]] });
  add(-1150, 1500, -0.8, { seed: 107, skirt: [230, 170, 80], spread: 0.9, shaftList: [[0, 0, 200, 140, 195]] });
  // behind the start, for the mirrors
  add(-330, -620, 0.4, { seed: 109, skirt: [110, 80, 60], spread: 1.3, shaftList: [[0, 0, 80, 55, 170]] });
  add(260, -900, 1.4, { seed: 113, skirt: [180, 110, 70], spread: 1.1, shaftList: [[0, 0, 150, 80, 185]] });
  add(-40, -2200, 0.0, { seed: 127, skirt: [380, 150, 80], spread: 1, shaftList: [[0, 0, 340, 120, 190]] });
  return group;
}

// fewer triangles for a scanned stone: corners that fall into one small cell become one corner
function thin(partList, cells) {
  return partList.map((parts) => parts.map(({ geometry, material }) => {
    const flat = geometry.index ? geometry.toNonIndexed() : geometry, { position, uv, normal } = flat.attributes, cellDict = new Map(), keep = { position: [], uv: [], normal: [] };
    const findCorner = (n) => {
      const key = `${Math.round(position.getX(n) * cells)},${Math.round(position.getY(n) * cells)},${Math.round(position.getZ(n) * cells)}`;
      if (!cellDict.has(key)) cellDict.set(key, n);
      return [key, cellDict.get(key)];
    };
    for (let n = 0; n < position.count; n += 3) {
      const corners = [findCorner(n), findCorner(n + 1), findCorner(n + 2)];
      if (new Set(corners.map(([key]) => key)).size < 3) continue;
      for (const [k, [, at]] of corners.entries()) {
        keep.position.push(position.getX(at), position.getY(at), position.getZ(at));
        keep.normal.push(normal.getX(at), normal.getY(at), normal.getZ(at));
        keep.uv.push(uv.getX(n + k), uv.getY(n + k));
      }
    }
    const small = new THREE.BufferGeometry();
    for (const [name, size] of [["position", 3], ["uv", 2], ["normal", 3]]) small.setAttribute(name, new THREE.Float32BufferAttribute(keep[name], size));
    return { geometry: small, material };
  }));
}

// every plant or stone of a model: its parts (twigs, leaves, wood) together, standing on the ground at the middle, one unit high
function listParts(model, { leaves = false, tint = "#ffffff" } = {}) {
  const plantDict = new Map();
  model.traverse((one) => {
    if (!one.isMesh) return;
    const key = one.parent === model ? one : one.parent;
    if (!plantDict.has(key)) plantDict.set(key, []);
    plantDict.get(key).push(one);
  });
  return [...plantDict.values()].map((meshList) => {
    const around = new THREE.Box3();
    for (const mesh of meshList) around.expandByObject(mesh);
    const { min, max } = around, tall = max.y - min.y;
    return meshList.map((mesh) => {
      const geometry = mesh.geometry.clone().applyMatrix4(mesh.matrixWorld), material = mesh.material.clone();
      geometry.translate(-(min.x + max.x) / 2, -min.y, -(min.z + max.z) / 2);
      geometry.scale(1 / tall, 1 / tall, 1 / tall);
      material.color.set(tint);
      if (leaves) {
        Object.assign(material, { transparent: false, alphaTest: 0.3, side: THREE.DoubleSide, depthWrite: true, normalMap: null });
        // lit as one round crown, not as thousands of flat cards
        const { position, normal } = geometry.attributes, up = new THREE.Vector3();
        for (let n = 0; n < normal.count; n += 1) { up.set(position.getX(n), position.getY(n) * 0.7 + 0.45, position.getZ(n)).normalize(); normal.setXYZ(n, up.x, up.y, up.z); }
        material.onBeforeCompile = (shader) => {     // both faces keep the crown's normal; the sun shines through dry twigs
          shader.fragmentShader = shader.fragmentShader.replace("#include <normal_fragment_begin>", "#include <normal_fragment_begin>\nnormal *= faceDirection; nonPerturbedNormal = normal;")
            .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * 3.2;");
        };
      }
      return { geometry, material };
    });
  });
}
const isFree = (side, z) => !isKeptFree(side, z) && Math.abs(side) > ROAD_HALF + 1;
let shadeMaterial = null;
function findShadeMaterial() {     // the soft dark where a plant or stone meets the ground
  if (shadeMaterial) return shadeMaterial;
  const canvas = document.createElement("canvas"); canvas.width = canvas.height = 128;
  const c = canvas.getContext("2d"), glow = c.createRadialGradient(64, 64, 0, 64, 64, 64);
  glow.addColorStop(0, "rgba(20,8,4,.78)"); glow.addColorStop(0.5, "rgba(24,10,5,.45)"); glow.addColorStop(1, "rgba(30,12,6,0)");
  c.fillStyle = glow; c.fillRect(0, 0, 128, 128);
  shadeMaterial = new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(canvas), transparent: true, depthWrite: false, polygonOffset: true, polygonOffsetFactor: -4, polygonOffsetUnits: -4 });
  return shadeMaterial;
}
const flatDisc = new THREE.PlaneGeometry(1, 1).rotateX(-Math.PI / 2);
function scatter(partList, { count, sink = 0, size, near, far, seed, shadow = true, shade = 0, tintList = null, first = -110, until = 870, power = 1.7 }) {
  const group = new THREE.Group(), random = makeRandom(seed), long = 60, chunks = new Map(), dummy = new THREE.Object3D();
  for (let n = 0; n < count; n += 1) {
    const z = first + random() * (until - first), side = (random() > 0.5 ? 1 : -1) * mix(near, far, Math.pow(random(), power)), part = Math.floor(random() * partList.length);
    const tall = mix(size[0], size[1], Math.pow(random(), 2)), turn = random() * 6.28, fat = 0.85 + random() * 0.4, tone = random();
    // plants grow in groups: thin them out where the ground is bare
    if (!isFree(side, z) || random() > 0.15 + 1.7 * smooth((layers(side * 0.09 + 70, z * 0.09) - 0.36) / 0.25)) continue;
    dummy.position.set(bendAt(z) + side, findHeight(side, z) - tall * sink, -z);
    dummy.rotation.set((random() - 0.5) * 0.2, turn, (random() - 0.5) * 0.2);
    dummy.scale.set(tall * fat, tall, tall * fat);
    dummy.updateMatrix();
    const key = `${Math.floor(z / long)}:${part}`;
    if (!chunks.has(key)) chunks.set(key, []);
    const spread = tall * fat * shade;
    chunks.get(key).push({ matrix: dummy.matrix.clone(), tone, under: new THREE.Matrix4().compose(new THREE.Vector3(dummy.position.x - spread * 0.14, findHeight(side, z) + 0.025, -z - spread * 0.05), new THREE.Quaternion(), new THREE.Vector3(spread * 1.2, 1, spread)) });
  }
  for (const [key, list] of chunks) {
    const [zone, part] = key.split(":").map(Number), middle = (zone + 0.5) * long;
    for (const { geometry, material } of partList[part]) {
      const mesh = new THREE.InstancedMesh(geometry, material, list.length);
      list.forEach(({ matrix, tone }, index) => { mesh.setMatrixAt(index, matrix); if (tintList) mesh.setColorAt(index, new THREE.Color(tintList[Math.floor(tone * tintList.length)])); });
      mesh.castShadow = shadow;
      mesh.receiveShadow = true;
      mesh.computeBoundingSphere();
      mesh.userData.z = middle;
      group.add(mesh);
    }
    if (shade) {
      const under = new THREE.InstancedMesh(flatDisc, findShadeMaterial(), list.length);
      list.forEach(({ under: matrix }, index) => under.setMatrixAt(index, matrix));
      under.computeBoundingSphere();
      under.userData.z = middle;
      group.add(under);
    }
  }
  return group;
}
async function makePoles() {
  const wood = await loadSurface("weathered_brown_planks", { colour: "#8d7a68" });
  const glass = new THREE.MeshPhysicalMaterial({ color: "#5d8f84", roughness: 0.15, clearcoat: 1 }), wire = new THREE.MeshStandardMaterial({ color: "#1b1816", roughness: 0.6, metalness: 0.5 });
  const group = new THREE.Group(), topList = [], side = -14.5;
  const trunk = new THREE.CylinderGeometry(0.11, 0.17, 9.2, 14, 1), arm = new THREE.BoxGeometry(2.6, 0.15, 0.12), cup = new THREE.CylinderGeometry(0.045, 0.06, 0.16, 10);
  const trunkUv = trunk.attributes.uv;
  for (let n = 0; n < trunkUv.count; n += 1) trunkUv.setXY(n, trunkUv.getX(n) * 0.5, trunkUv.getY(n) * 4);
  for (let z = -72; z < 900; z += 42) {
    const spot = findSpot(z, side), pole = new THREE.Group(), ground = findHeight(side, z);
    const post = new THREE.Mesh(trunk, wood); post.position.y = 4.4;
    const cross = new THREE.Mesh(arm, wood); cross.position.y = 8.3;
    pole.add(post, cross);
    for (const x of [-1.15, -0.55, 0.55, 1.15]) { const one = new THREE.Mesh(cup, glass); one.position.set(x, 8.46, 0); pole.add(one); }
    pole.position.set(spot.x, ground, spot.z);
    pole.rotation.set(0, -spot.heading, (hash(z, 3) - 0.5) * 0.05);
    pole.traverse((one) => { one.castShadow = true; });
    pole.updateMatrixWorld(true);
    topList.push([-1.15, -0.55, 0.55, 1.15].map((x) => new THREE.Vector3(x, 8.55, 0).applyMatrix4(pole.matrixWorld)));
    group.add(pole);
  }
  for (let n = 0; n + 1 < topList.length; n += 1) for (let k = 0; k < 4; k += 1) {
    const a = topList[n][k], b = topList[n + 1][k], middle = a.clone().lerp(b, 0.5);
    middle.y -= 1.7 + 0.25 * hash(n, k);
    const line = new THREE.Mesh(new THREE.TubeGeometry(new THREE.QuadraticBezierCurve3(a, middle, b), 14, 0.013, 5), wire);
    group.add(line);
  }
  return group;
}

// far scrub: thousands of small rough clumps, what gives the plain its size
function makeScrub() {
  const clump = new THREE.IcosahedronGeometry(0.5, 1), { position } = clump.attributes;
  for (let n = 0; n < position.count; n += 1) {
    const x = position.getX(n), y = position.getY(n), z = position.getZ(n), push = 0.55 + 0.9 * hash(Math.round(x * 40) + Math.round(z * 17) * 7, Math.round(y * 40));
    position.setXYZ(n, x * push, y * push * 0.8 + 0.3, z * push);
  }
  clump.computeVertexNormals();
  const material = new THREE.MeshStandardMaterial({ color: "#ffffff", roughness: 1, flatShading: true });
  return scatter([[{ geometry: clump, material }]], { count: 44000, size: [0.35, 1.6], near: 45, far: 420, seed: 77, shadow: false, shade: 1.3, power: 1, tintList: ["#62633c", "#706a42", "#565a36", "#8a7040", "#766844"] });
}

// a bush built blade by blade: dry bunchgrass (long thin blades) or sagebrush (a dome of small leaves on twigs), one unit high
function makeTuft({ blades, seed, long, width, leaf = false }) {
  const random = makeRandom(seed), position = [], normal = [], colour = [];
  const push = (point, share) => {
    position.push(point.x, point.y, point.z);
    const up = new THREE.Vector3(point.x * 1.2, point.y * 0.6 + 0.35, point.z * 1.2).normalize();
    normal.push(up.x, up.y, up.z);
    const light = 0.3 + 0.95 * share;
    colour.push(light, light, light);
  };
  for (let n = 0; n < blades; n += 1) {
    const turn = random() * 6.283, lean = Math.pow(random(), 0.7), aside = new THREE.Vector3(-Math.sin(turn), 0, Math.cos(turn));
    let base, tip;
    if (leaf) {     // leaves sit on the shell of the dome and a few inside
      const rise = random(), reach = 0.62 * Math.sqrt(1 - rise * rise * 0.8) * (0.55 + 0.55 * random());
      base = new THREE.Vector3(Math.cos(turn) * reach, 0.08 + rise * 0.8, Math.sin(turn) * reach);
      tip = base.clone().add(new THREE.Vector3((random() - 0.5) * long, long * (0.3 + random()), (random() - 0.5) * long));
    } else {
      base = new THREE.Vector3(Math.cos(turn) * 0.16 * random(), 0, Math.sin(turn) * 0.16 * random());
      tip = new THREE.Vector3(Math.cos(turn) * lean * 0.75, (1 - 0.45 * lean) * (0.55 + 0.45 * random()) * long, Math.sin(turn) * lean * 0.75);
    }
    const share = leaf ? clamp(base.y, 0, 1) : 0;
    push(base.clone().addScaledVector(aside, width), share); push(base.clone().addScaledVector(aside, -width), share); push(tip, leaf ? share + 0.15 : 1);
  }
  const geometry = new THREE.BufferGeometry();
  for (const [name, list] of [["position", position], ["normal", normal], ["color", colour]]) geometry.setAttribute(name, new THREE.Float32BufferAttribute(list, 3));
  const material = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 1, side: THREE.DoubleSide });
  material.onBeforeCompile = (shader) => {     // both faces are lit as the crown, and light passes through
    shader.fragmentShader = shader.fragmentShader.replace("#include <normal_fragment_begin>", "#include <normal_fragment_begin>\nnormal *= faceDirection; nonPerturbedNormal = normal;")
      .replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\ntotalEmissiveRadiance += diffuseColor.rgb * .15;");
  };
  return [{ geometry, material }];
}

export async function makeWorld() {
  const world = new THREE.Group();
  const [ground, road, mountains, poles, ...models] = await Promise.all([makeGround(), makeRoad(), makeMountains(), makePoles(), ...["wild_rooibos_bush", "namaqualand_boulder_02", "rock_09"].map(loadModel)]);
  const [rooibos, boulder, stone] = models;
  // broken sandstone blocks, lit hard on the sunny side; a few scanned boulders among them
  const sandstone = await loadSurface("cliff_side", { roughness: 1 });
  sandstone.roughnessMap = null; sandstone.map.repeat.set(1.6, 1.6); sandstone.normalMap.repeat.set(1.6, 1.6);
  sandstone.color.set("#e2c0ac");
  sandstone.onBeforeCompile = (shader) => {     // dusty: paler and greyer on the upper faces, dark towards the ground
    shader.vertexShader = shader.vertexShader.replace("#include <common>", "#include <common>\nvarying float vUp, vHigh;")
      .replace("#include <fog_vertex>", "#include <fog_vertex>\nvUp = normalize(mat3(modelMatrix) * mat3(instanceMatrix) * objectNormal).y; vHigh = position.y;");
    shader.fragmentShader = shader.fragmentShader.replace("#include <common>", "#include <common>\nvarying float vUp, vHigh;")
      .replace("#include <color_fragment>", `#include <color_fragment>
        float light = dot(diffuseColor.rgb, vec3(.3, .55, .15));
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(light) * vec3(1.18, .96, .8), .28);
        diffuseColor.rgb = mix(diffuseColor.rgb, vec3(.34, .19, .11) * (.6 + light * 2.), smoothstep(.45, .95, vUp) * .5);
        diffuseColor.rgb *= mix(.45, 1., smoothstep(0., .5, vHigh));`);
  };
  const blocks = (detail) => [11, 12, 13, 14].map((seed) => [{ geometry: makeBlock(seed, detail), material: sandstone }]);
  const rocks = thin(listParts(boulder, { tint: "#c29a86" }), 16), stones = blocks(3), pebbles = blocks(1);
  const far = new THREE.Group();
  far.add(
    scatter(listParts(rooibos, { leaves: true }), { count: 650, size: [0.3, 1.1], near: 5.6, far: 120, seed: 5, sink: 0.05, shade: 1.3, tintList: ["#ffffff", "#e8d9a8", "#c9d0a0"] }),
    scatter([1, 2, 3].map((seed) => makeTuft({ blades: 90, seed, long: 1, width: 0.012 })), { count: 19000, size: [0.16, 0.66], near: 4.3, far: 120, seed: 17, sink: 0.04, shadow: false, shade: 1.5, power: 1.3, tintList: ["#a88a44", "#8f6c30", "#767434", "#5e4a22", "#b09a5c"] }),
    scatter([4, 5, 6].map((seed) => makeTuft({ blades: 420, seed, long: 0.14, width: 0.027, leaf: true })), { count: 6200, size: [0.3, 1.25], near: 5.2, far: 160, seed: 19, sink: 0.08, shade: 1.6, power: 1.15, tintList: ["#737d58", "#66714c", "#7e7c5c", "#5e6a46", "#847447"] }),
    scatter(rocks, { count: 130, size: [0.7, 3], near: 11, far: 150, seed: 23, sink: 0.2, shade: 2.4 }),
    scatter(stones, { count: 700, size: [0.25, 1.5], near: 7, far: 110, seed: 29, sink: 0.3, shade: 2 }),
    scatter(stones, { count: 2600, size: [0.07, 0.4], near: 4.4, far: 45, seed: 31, sink: 0.32, shade: 1.9 }),
    scatter(pebbles, { count: 7000, size: [0.03, 0.13], near: 3.9, far: 13, seed: 37, sink: 0.32, shadow: false, shade: 1.7, power: 1.3 }),
    makeScrub(),
  );
  world.add(...ground, road, mountains, poles, far);
  const chunkList = far.children.flatMap((group) => group.children);
  return { world, mountains, showNear:(z) => { for (const chunk of chunkList) chunk.visible = chunk.userData.z > z - 90 && chunk.userData.z < z + 360; } };
}
export { clamp };
