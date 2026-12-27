// A letter that is folded into a paper aeroplane and flies over the sea (`letter_plane`): the written sheet, the desk it is written on, the sea under it and
// the sky round it. The folding stands in `letter_fold.mjs`. Lengths are in widths of the sheet; the sea lies at y 0.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {foldPoint, SHEET} from "./letter_fold.mjs";
import {clamp, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, toTexture} from "./daylight_room.mjs";

const SKY_DICT = {
  morning: {file: "../../assets/downloaded/highway/skies/kloofendal_48d_partly_cloudy_puresky.hdr", bright: 0.62, sun: "#fff1dc", power: 2.6, deep: "#0b2f42", shallow: "#2f7f86", haze: 0.0036, wind: 0.75},
  evening: {file: "../../assets/downloaded/highway/skies/qwantani_sunset_puresky.hdr", bright: 0.6, sun: "#ffd2a0", power: 2.2, deep: "#12283a", shallow: "#4a6f78", haze: 0.006, wind: 0.6},
  storm: {file: "../../assets/downloaded/windows/skies/qwantani_dusk_2_puresky.hdr", bright: 0.16, sun: "#a9c2dd", power: 0.9, deep: "#04090e", shallow: "#1c343d", haze: 0.013, wind: 1.7},
};
const FULL_SAMPLES = 12, QUICK_SAMPLES = 4, GRID = {x: 240, z: 330}, TEXTURE = 1500;
export const HAND = "Letter hand";

export async function loadHand() {
  const face = new FontFace(HAND, "url(../../assets/fonts/LaBelleAurore.ttf)");
  document.fonts.add(await face.load());
}

// ---------- the sheet ----------
// The letter on old writing paper: `lineList` in ink, `written` from 0 to 1 says how much of it stands there.
function paintLetter(pen, paper, {lineList, written}) {
  const wide = pen.canvas.width, tall = pen.canvas.height, size = wide * 0.076, count = lineList.reduce((sum, one) => sum + one.length, 0);
  pen.globalCompositeOperation = "source-over";
  pen.drawImage(paper, 0, 0, wide, tall);
  pen.fillStyle = "rgba(255,250,238,0.62)";
  pen.fillRect(0, 0, wide, tall);
  pen.font = `${size}px "${HAND}"`;
  pen.fillStyle = "#1d2b52";
  pen.textBaseline = "alphabetic";
  let left = Math.round(written * count);
  lineList.forEach((line, k) => {
    pen.fillText(line.slice(0, Math.max(0, left)), wide * 0.1, tall * 0.14 + k * size * 1.36);
    left -= line.length;
  });
}

function makeSheet() {
  const across = GRID.x + 1, down = GRID.z + 1, place = new Float32Array(across * down * 3), uv = new Float32Array(across * down * 2), index = [];
  for (let row = 0; row < down; row += 1) {
    for (let column = 0; column < across; column += 1) { uv.set([column / GRID.x, 1 - row / GRID.z], (row * across + column) * 2); }
  }
  for (let row = 0; row < GRID.z; row += 1) {
    for (let column = 0; column < GRID.x; column += 1) { const at = row * across + column; index.push(at, at + across, at + 1, at + 1, at + across, at + across + 1); }
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(place, 3));
  geometry.setAttribute("uv", new THREE.BufferAttribute(uv, 2));
  geometry.setIndex(index);
  let shown = null;
  const fold = (part) => {
    if (part === shown) { return; }
    shown = part;
    for (let k = 0; k < across * down; k += 1) {
      const {x, y, z} = foldPoint({x: (uv[k * 2] - 0.5) * SHEET.wide, z: (0.5 - uv[k * 2 + 1]) * SHEET.tall}, part);
      place.set([x, y, z], k * 3);
    }
    geometry.attributes.position.needsUpdate = true;
    geometry.computeVertexNormals();
    geometry.computeBoundingSphere();
  };

  return {geometry, fold};
}

// ---------- the sea and the sky ----------
const SEA_SHADER = `
  uniform sampler2D sky; uniform mat4 toWorld; uniform vec3 eye, deep, shallow, sunWay, sunShade; uniform vec2 lens; uniform float seconds, wind, haze, bright, turn, storm;
  uniform vec4 shade; varying vec2 at;
  const float PI = 3.14159265;
  vec3 lookSky(vec3 way) {
    float a = atan(way.z, way.x) / (2.0 * PI) + 0.5 + turn;
    vec3 c = texture2D(sky, vec2(fract(a), 0.5 + asin(clamp(way.y, -1.0, 1.0)) / PI)).rgb * bright;
    c = min(c, vec3(6.0));
    return mix(c, vec3(dot(c, vec3(0.3, 0.6, 0.1))) * vec3(0.86, 0.96, 1.08), storm * 0.85);
  }
  // Many waves on top of each other, each with a sharp crest and a wide trough, and each pushed on by the ones before it.
  vec3 swell(vec2 p, float reach) {
    float angle = 0.0, tall = 1.0, tight = 0.11, speed = 1.1, sum = 0.0, all = 0.0; vec2 slope = vec2(0.0);
    for (int k = 0; k < 22; k++) {
      vec2 way = vec2(sin(angle), cos(angle));
      float seen = clamp(1.5 - tight * reach * 0.0045, 0.0, 1.0);
      if (seen <= 0.0) break;
      float run = dot(way, p) * tight + seconds * speed, crest = exp(sin(run) - 1.0), rise = crest * cos(run);
      p -= way * rise * tall * 1.6;
      sum += crest * tall * seen; slope += way * rise * tight * tall * seen; all += tall;
      tall *= 0.8; tight *= 1.23; speed *= 1.075; angle += 2.399;
    }
    return vec3(sum / all, slope / all);
  }
  void main() {
    vec3 way = normalize((toWorld * vec4((at * 2.0 - 1.0) * lens, -1.0, 0.0)).xyz);
    vec3 air = lookSky(vec3(way.x, max(way.y, 0.0) + 0.012, way.z)), c = lookSky(way);
    if (way.y < -0.0004) {
      float high = 3.2 * wind, reach = eye.y / -way.y;
      vec3 wave = swell((eye + way * reach).xz, reach);
      for (int k = 0; k < 3; k++) { reach = (eye.y - (wave.x - 0.45) * high) / -way.y; wave = swell((eye + way * reach).xz, reach); }
      vec2 spot = (eye + way * reach).xz;
      vec3 up = normalize(vec3(-wave.y * high * 5.0, 1.0, -wave.z * high * 5.0));
      vec3 back = reflect(way, up); back.y = abs(back.y) + 0.02;
      float facing = max(dot(-way, up), 0.0), mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
      vec3 water = mix(deep, shallow, clamp(wave.x * 1.7 - 0.45, 0.0, 1.0) * 0.55) * (0.35 + 0.65 * max(sunWay.y, 0.2)) * (0.55 + bright);
      c = mix(water, lookSky(normalize(back)), mirror);
      float glint = pow(max(dot(normalize(back), sunWay), 0.0), 260.0);
      c += sunShade * glint * 5.0 * (1.0 - storm);
      float grain = swell(spot * 5.3 + 31.0, reach * 3.0).x, foam = smoothstep(0.66 - 0.1 * storm, 0.86, wave.x + (grain - 0.45) * 0.42) * smoothstep(0.6, 1.5, wind);
      c = mix(c, vec3(0.75, 0.82, 0.86) * (0.25 + bright), foam * 0.75);
      vec2 off = spot - shade.xy; float dark = shade.w * exp(-dot(off, off) / (shade.z * shade.z));
      c *= 1.0 - 0.5 * dark;
      c = mix(air, c, exp(-reach * haze));
    } else { c = mix(c, air, exp(-way.y * 14.0) * clamp(haze * 60.0, 0.0, 1.0)); }
    gl_FragColor = vec4(c, 1.0);
  }`;

function makeSea() {
  const uniforms = Object.fromEntries(["sky", "toWorld", "eye", "deep", "shallow", "sunWay", "sunShade", "lens", "seconds", "wind", "haze", "bright", "turn", "storm", "shade"].map((name) => [name, {value: null}]));
  const material = new THREE.ShaderMaterial({uniforms, depthTest: false, depthWrite: false, fragmentShader: SEA_SHADER,
    vertexShader: "varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }"});
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  sea.frustumCulled = false;
  sea.renderOrder = -1;

  return {sea, uniforms};
}

// ---------- the ice ----------
const ICE_WORDS = {
  head: "uniform float ice; float iceNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)), dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }\nvoid main() {",
  shade: "#include <map_fragment>\n float frost = iceNoise(vMapUv * 9.0) * 0.5 + iceNoise(vMapUv * 27.0) * 0.3 + iceNoise(vMapUv * 90.0) * 0.2; float iced = smoothstep(0.62 - 0.5 * ice, 0.82 - 0.5 * ice, frost) * step(0.001, ice); diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.72, 0.84, 0.94) * (0.75 + 0.5 * iceNoise(vMapUv * 160.0)), iced * 0.88);",
};

export async function openLetter({canvas, width, height, isQuick, place = "morning", lineList = [], hasDesk = false}) {
  const renderer = openRenderer(canvas, width, height), scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(38, width / height, 0.02, 400), look = SKY_DICT[place];
  const paper = await loadImage("../../assets/book/old-paper.jpg"), written = makeCanvas(TEXTURE, Math.round(TEXTURE * SHEET.tall)), pen = written.getContext("2d");
  const sheet = makeSheet(), map = toTexture(written, true);
  const material = new THREE.MeshStandardMaterial({map, side: THREE.DoubleSide, roughness: 0.82, metalness: 0});
  const ice = {value: 0};
  material.onBeforeCompile = (shader) => {
    shader.uniforms.ice = ice;
    shader.fragmentShader = shader.fragmentShader.replace("void main() {", ICE_WORDS.head).replace("#include <map_fragment>", ICE_WORDS.shade);
  };
  const plane = new THREE.Mesh(sheet.geometry, material), holder = new THREE.Group();
  plane.castShadow = true;
  plane.receiveShadow = true;
  holder.add(plane);
  scene.add(holder);

  const sky = await new HDRLoader().setDataType(THREE.FloatType).loadAsync(hasDesk ? "../../assets/book/reading-room.hdr" : look.file);
  sky.mapping = THREE.EquirectangularReflectionMapping;
  sky.wrapS = THREE.RepeatWrapping;
  scene.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture;
  scene.environmentIntensity = hasDesk ? 0.55 : look.bright * 1.5;
  const sun = new THREE.DirectionalLight(hasDesk ? "#fff0dc" : look.sun, hasDesk ? 2.8 : look.power);
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {left: -2, right: 2, top: 2, bottom: -2, near: 0.1, far: 20});
  Object.assign(sun.shadow, {bias: -0.0006, normalBias: 0.004, radius: 3});
  scene.add(sun, sun.target);

  const {sea, uniforms} = makeSea();
  if (hasDesk) {
    const [colour, bumps] = await Promise.all(["table-colour", "table-bumps"].map((name) => loadImage(`../../assets/book/${name}.jpg`)));
    const [deskMap, deskBumps] = [[colour, true], [bumps, false]].map(([image, isColour]) => {
      const texture = Object.assign(new THREE.Texture(image), {colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace, anisotropy: 8, wrapS: THREE.RepeatWrapping, wrapT: THREE.RepeatWrapping, needsUpdate: true});
      texture.repeat.set(2.2, 2.2);
      return texture;
    });
    const desk = new THREE.Mesh(new THREE.PlaneGeometry(7, 7), new THREE.MeshStandardMaterial({map: deskMap, bumpMap: deskBumps, bumpScale: 1.2, roughness: 0.6}));
    desk.rotation.x = -Math.PI / 2;
    desk.position.y = -0.006;
    desk.receiveShadow = true;
    scene.add(desk);
  } else { scene.add(sea); }
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
  let shownLetter = "";

  return {
    // state: {folded, written, ice, at, turn: {pitch, yaw, roll}, eye, look, angle, seconds}
    draw(time, state) {
      const key = `${state.written ?? 1}`;
      if (key !== shownLetter) { shownLetter = key; paintLetter(pen, paper, {lineList, written: state.written ?? 1}); map.needsUpdate = true; }
      sheet.fold(state.folded ?? 0);
      ice.value = state.ice ?? 0;
      holder.position.set(...(state.at ?? [0, 0, 0]));
      const {pitch = 0, yaw = 0, roll = 0} = state.turn ?? {};
      holder.rotation.set(pitch, yaw, roll, "YXZ");
      camera.fov = state.angle ?? 38;
      camera.position.set(...state.eye);
      camera.lookAt(...state.look);
      camera.rotateZ(state.tilt ?? 0);
      camera.updateProjectionMatrix();
      camera.updateMatrixWorld();
      const sunWay = new THREE.Vector3(...(hasDesk ? [-0.62, 0.55, -0.35] : state.sun ?? [-0.5, 0.42, -0.6])).normalize(), tall = Math.tan(camera.fov * Math.PI / 360);
      Object.assign(uniforms.sky, {value: sky});
      uniforms.toWorld.value = camera.matrixWorld;
      uniforms.eye.value = camera.position;
      uniforms.deep.value = new THREE.Color(look.deep);
      uniforms.shallow.value = new THREE.Color(look.shallow);
      uniforms.sunWay.value = sunWay;
      uniforms.sunShade.value = new THREE.Color(look.sun);
      uniforms.lens.value = new THREE.Vector2(tall * width / height, tall);
      Object.assign(uniforms.wind, {value: look.wind});
      Object.assign(uniforms.haze, {value: state.haze ?? look.haze});
      Object.assign(uniforms.bright, {value: look.bright});
      Object.assign(uniforms.turn, {value: state.skyTurn ?? 0});
      Object.assign(uniforms.storm, {value: place === "storm" ? 1 : 0});
      const under = holder.position.y / sunWay.y;
      uniforms.shade.value = new THREE.Vector4(holder.position.x - sunWay.x * under, holder.position.z - sunWay.z * under, 0.6 + holder.position.y * 0.05, clamp(1.1 - holder.position.y * 0.03));
      gatherer.start();
      for (let k = 0; k < count; k += 1) {
        uniforms.seconds.value = (state.seconds ?? time) + (noise(k + 9) - 0.5) / 60;
        const turn = k * 2.39996, ring = 0.16 * Math.sqrt((k + 0.5) / count);
        sun.position.copy(holder.position).addScaledVector(sunWay, 6).add(new THREE.Vector3(ring * Math.cos(turn), ring * 0.5, ring * Math.sin(turn)).multiplyScalar(hasDesk ? 3 : 1));
        sun.target.position.copy(holder.position);
        camera.setViewOffset(width, height, noise(k) - 0.5, noise(k + 0.5) - 0.5, width, height);
        gatherer.add(scene, camera, 1 / count);
      }
      gatherer.show(time);
      camera.clearViewOffset();
      camera.updateMatrixWorld();
    },
    placeOnScreen(point) { const spot = new THREE.Vector3(...point).project(camera); return {x: (spot.x + 1) / 2 * width, y: (1 - spot.y) / 2 * height}; },
  };
}
export {mix};
