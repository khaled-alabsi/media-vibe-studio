// A letter that is folded into a paper aeroplane and flies over the sea (`letter_plane`): the written sheet, the desk it is written on, the sea under it and
// the sky round it. The folding stands in `letter_fold.mjs`. Lengths are in widths of the sheet; the sea lies at y 0.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";
import {findMiddle, listPanels, placeInPanel, SHEET} from "./letter_fold.mjs";
import {clamp, loadImage, makeCanvas, makeGatherer, mix, noise, openRenderer, toTexture} from "./daylight_room.mjs";

const SKY_DICT = {
  morning: {file: "../../assets/downloaded/highway/skies/kloofendal_48d_partly_cloudy_puresky.hdr", bright: 0.72, sun: "#fff1dc", power: 1.7, fill: 0.5, deep: "#0b2f42", shallow: "#2f7f86", haze: 0.0036, wind: 0.75},
  evening: {file: "../../assets/downloaded/highway/skies/qwantani_sunset_puresky.hdr", bright: 0.6, sun: "#ffd9b0", power: 0.9, fill: 0.62, deep: "#12283a", shallow: "#4a6f78", haze: 0.006, wind: 0.6},
  storm: {file: "../../assets/downloaded/highway/skies/qwantani_dusk_2_puresky.hdr", bright: 0.42, sun: "#c4d8f0", power: 1.3, fill: 0.3, deep: "#0a1d28", shallow: "#2f5562", haze: 0.012, wind: 1.7},
};
const FULL_SAMPLES = 12, QUICK_SAMPLES = 4, TEXTURE = 1500, INK_WIDE = 0.74, CUTS = 7, SOFT_SKY = {wide: 96, tall: 48};
export const HAND = "Letter hand";

export async function loadHand() {
  const face = new FontFace(HAND, "url(../../assets/fonts/LaBelleAurore.ttf)");
  document.fonts.add(await face.load());
}

// ---------- the sheet ----------
// The letter on old writing paper: `lineList` in ink, `written` from 0 to 1 says how much of it stands there.
function paintLetter(pen, paper, {lineList, written, creased}) {
  const wide = pen.canvas.width, tall = pen.canvas.height, count = lineList.reduce((sum, one) => sum + one.length, 0);
  pen.font = `100px "${HAND}"`;
  const longest = Math.max(1, ...lineList.map((line) => pen.measureText(line).width)), size = Math.min(wide * 0.085, 100 * wide * INK_WIDE / longest);
  pen.globalCompositeOperation = "source-over";
  pen.drawImage(paper, 0, 0, wide, tall);
  pen.fillStyle = "rgba(255,250,238,0.62)";
  pen.fillRect(0, 0, wide, tall);
  pen.font = `${size}px "${HAND}"`;
  pen.fillStyle = "#1d2b52";
  pen.textBaseline = "alphabetic";
  const last = Math.round(written * count);
  let done = 0;
  lineList.forEach((line, k) => {
    [...line].forEach((letter, column) => {                                                         // a hand writes no letter twice the same: each leans, sinks and presses a little otherwise
      if (done + column >= last) { return; }
      const at = done + column, lean = (noise(at + 3) - 0.5) * 0.09, big = 1 + (noise(at + 57) - 0.5) * 0.09;
      const down = tall * 0.14 + k * size * 1.36 + size * (0.05 * (noise(at + 91) - 0.5) + 0.05 * Math.sin(column * 0.34 + k * 2.1));
      pen.save();
      pen.translate(wide * (1 - INK_WIDE) / 2 + pen.measureText(line.slice(0, column)).width, down);
      pen.transform(big, 0, lean, big, 0, 0);
      pen.globalAlpha = 0.74 + 0.26 * noise(at + 133);
      pen.fillText(letter, 0, 0);
      pen.restore();
    });
    done += line.length;
  });
  if (creased) {                                                                                     // a letter that was once folded in three for its envelope
    [1 / 3, 2 / 3].forEach((one) => {
      const band = pen.createLinearGradient(0, tall * one - 16, 0, tall * one + 16);
      [[0, "rgba(90,70,40,0)"], [0.42, "rgba(90,70,40,0.2)"], [0.5, "rgba(70,52,28,0.5)"], [0.56, "rgba(255,252,240,0.75)"], [1, "rgba(255,252,240,0)"]].forEach(([at, shade]) => band.addColorStop(at, shade));
      pen.fillStyle = band;
      pen.fillRect(0, tall * one - 16, wide, 32);
    });
  }
}

function makeSheet() {
  const pointList = [], index = [];                                                                // each panel is cut into small triangles, so the paper can curl
  for (const corners of listPanels()) {
    const middle = findMiddle(corners), isTurned = middle.x < 0;                                      // the left half is a mirror of the right one: its corners run the other way round
    for (let k = 1; k < corners.length - 1; k += 1) {
      const [a, b, c] = [corners[0], corners[k], corners[k + 1]], first = pointList.length, at = (row, column) => first + row * (row + 1) / 2 + column;
      for (let row = 0; row <= CUTS; row += 1) {
        for (let column = 0; column <= row; column += 1) {
          const toB = (row - column) / CUTS, toC = column / CUTS, toA = 1 - toB - toC;
          pointList.push({x: a.x * toA + b.x * toB + c.x * toC, z: a.z * toA + b.z * toB + c.z * toC, middle});
          if (row < CUTS) {
            const down = [at(row, column), at(row + 1, column + 1), at(row + 1, column)], up = column < row ? [at(row, column), at(row, column + 1), at(row + 1, column + 1)] : [];
            index.push(...(isTurned ? down.reverse() : down), ...(isTurned ? up.reverse() : up));
          }
        }
      }
    }
  }
  const place = new Float32Array(pointList.length * 3), normal = new Float32Array(pointList.length * 3), geometry = new THREE.BufferGeometry();
  geometry.setAttribute("position", new THREE.BufferAttribute(place, 3));
  geometry.setAttribute("normal", new THREE.BufferAttribute(normal, 3));
  geometry.setAttribute("uv", new THREE.BufferAttribute(new Float32Array(pointList.flatMap(({x, z}) => [x / SHEET.wide + 0.5, 0.5 - z / SHEET.tall])), 2));
  geometry.setIndex(index);
  const step = 0.002, across = new THREE.Vector3(), along = new THREE.Vector3();
  let shown = null;
  const fold = (part) => {
    if (part === shown) { return; }
    shown = part;
    pointList.forEach(({x, z, middle}, k) => {
      const spot = placeInPanel({x, z}, middle, part), inX = x + Math.sign(middle.x - x) * step, inZ = z + Math.sign(middle.z - z) * step;     // the slope is measured inside the panel
      const beside = placeInPanel({x: inX, z}, middle, part), below = placeInPanel({x, z: inZ}, middle, part);
      across.set(beside.x - spot.x, beside.y - spot.y, beside.z - spot.z).multiplyScalar(Math.sign(inX - x));
      along.set(below.x - spot.x, below.y - spot.y, below.z - spot.z).multiplyScalar(Math.sign(inZ - z));
      along.cross(across).normalize();
      place.set([spot.x, spot.y, spot.z], k * 3);
      normal.set([along.x, along.y, along.z], k * 3);
    });
    geometry.attributes.position.needsUpdate = true;
    geometry.attributes.normal.needsUpdate = true;
    geometry.computeBoundingSphere();
  };

  return {geometry, fold};
}

// ---------- the sea and the sky ----------
const SEA_SHADER = `
  uniform sampler2D sky, softSky; uniform mat4 toWorld; uniform vec3 eye, deep, shallow, sunWay, sunShade; uniform vec2 lens; uniform float seconds, wind, haze, bright, turn, storm;
  uniform vec4 shade; varying vec2 at;
  const float PI = 3.14159265;
  vec3 lookSky(vec3 way) {
    float a = atan(way.z, way.x) / (2.0 * PI) + 0.5 + turn;
    vec3 c = texture2D(sky, vec2(fract(a), 0.5 + asin(clamp(way.y, -1.0, 1.0)) / PI)).rgb * bright;
    return min(c, vec3(6.0));
  }
  vec3 mirrorSky(vec3 way) {                                                                       // moving water shows the sky without its edges
    float a = atan(way.z, way.x) / (2.0 * PI) + 0.5 + turn;
    vec3 soft = min(texture2D(softSky, vec2(fract(a), 0.5 + asin(clamp(way.y, -1.0, 1.0)) / PI)).rgb * bright, vec3(3.0));
    return mix(lookSky(way), soft, 0.86);
  }
  // Many waves on top of each other, each with a sharp crest and a wide trough, and each pushed on by the ones before it.
  vec3 swell(vec2 p, float reach) {
    float angle = 0.0, tall = 1.0, tight = mix(0.11, 0.19, storm), speed = mix(1.1, 1.7, storm), sum = 0.0, all = 0.0; vec2 slope = vec2(0.0);
    for (int k = 0; k < 22; k++) {
      vec2 way = vec2(sin(angle), cos(angle));
      float seen = clamp(1.5 - tight * reach * 0.0045, 0.0, 1.0);
      if (seen <= 0.0) break;
      float run = dot(way, p) * tight + seconds * speed, crest = exp(sin(run) - 1.0), rise = crest * cos(run);
      p -= way * rise * tall * 1.6;
      sum += crest * tall * seen; slope += way * rise * tight * tall * seen; all += tall;
      tall *= 0.8; tight *= 1.23; speed *= 1.075; angle += 2.399;
    }
    return vec3(sum, slope) / max(all, 0.001);                                                    // far out no wave is large enough to be seen, and nothing was added
  }
  void main() {
    vec3 way = normalize((toWorld * vec4((at * 2.0 - 1.0) * lens, -1.0, 0.0)).xyz);
    vec3 air = lookSky(vec3(way.x, 0.03, way.z)), c = lookSky(vec3(way.x, max(way.y, 0.0) + 0.03, way.z));
    if (way.y < -0.0004) {
      float high = 3.2 * wind, reach = eye.y / -way.y;
      vec3 wave = swell((eye + way * reach).xz, reach);
      for (int k = 0; k < 3; k++) { reach = (eye.y - (wave.x - 0.45) * high) / -way.y; wave = swell((eye + way * reach).xz, reach); }
      vec2 spot = (eye + way * reach).xz;
      vec3 up = normalize(vec3(-wave.y * high * 5.0, 1.0, -wave.z * high * 5.0));
      vec3 back = reflect(way, up); back.y = abs(back.y) + 0.02;
      float facing = max(dot(-way, up), 0.0), mirror = 0.02 + 0.98 * pow(1.0 - facing, 5.0);
      vec3 water = mix(deep, shallow, clamp(wave.x * 1.7 - 0.45, 0.0, 1.0) * 0.55) * (0.35 + 0.65 * max(sunWay.y, 0.2)) * (0.55 + bright);
      c = mix(water, mirrorSky(normalize(back)), mirror);
      vec3 fine = swell(spot * 16.0 + 11.0, reach * 5.0);                                            // small ripples break the sun into many sparks
      vec3 spark = reflect(way, normalize(up + vec3(-fine.y, 0.0, -fine.z) * 1.6)); spark.y = abs(spark.y) + 0.02;
      float glint = pow(max(dot(normalize(spark), sunWay), 0.0), 700.0);
      c += sunShade * glint * 1.3 * (1.0 - storm);
      float grain = swell(spot * 5.3 + 31.0, reach * 3.0).x, foam = smoothstep(0.62 - 0.12 * storm, 0.82 - 0.1 * storm, wave.x + (grain - 0.45) * 0.55) * smoothstep(0.6, 1.5, wind);
      c = mix(c, vec3(0.75, 0.82, 0.86) * (0.25 + bright), foam * 0.75);
      vec2 off = spot - shade.xy; float dark = shade.w * exp(-dot(off, off) / (shade.z * shade.z));
      c *= 1.0 - 0.5 * dark;
      c = mix(air, c, exp(-reach * haze));
    } else { c = mix(c, air, exp(-way.y * 14.0) * clamp(haze * 60.0, 0.0, 1.0)); }
    gl_FragColor = vec4(c, 1.0);
  }`;

// The same sky in few large points, each the mean of its place: what a moving sea throws back.
function softenSky(sky) {
  const {data, width, height} = sky.image, {wide, tall} = SOFT_SKY, soft = new Float32Array(wide * tall * 4), x = width / wide, y = height / tall;
  for (let row = 0; row < tall; row += 1) {
    for (let column = 0; column < wide; column += 1) {
      const sum = [0, 0, 0];
      let count = 0;
      for (let down = Math.floor(row * y); down < Math.floor((row + 1) * y); down += 2) {
        for (let along = Math.floor(column * x); along < Math.floor((column + 1) * x); along += 2) {
          const at = (down * width + along) * 4;
          [0, 1, 2].forEach((one) => { sum[one] += Math.min(data[at + one], 4); });
          count += 1;
        }
      }
      soft.set([...sum.map((value) => value / count), 1], (row * wide + column) * 4);
    }
  }
  const texture = new THREE.DataTexture(soft, wide, tall, THREE.RGBAFormat, THREE.FloatType);
  Object.assign(texture, {magFilter: THREE.LinearFilter, minFilter: THREE.LinearFilter, wrapS: THREE.RepeatWrapping, flipY: sky.flipY, needsUpdate: true});

  return texture;
}

function makeSea() {
  const uniforms = Object.fromEntries(["sky", "softSky", "toWorld", "eye", "deep", "shallow", "sunWay", "sunShade", "lens", "seconds", "wind", "haze", "bright", "turn", "storm", "shade"].map((name) => [name, {value: null}]));
  const material = new THREE.ShaderMaterial({uniforms, depthTest: false, depthWrite: false, fragmentShader: SEA_SHADER,
    vertexShader: "varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 1.0, 1.0); }"});
  const sea = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), material);
  sea.frustumCulled = false;
  sea.renderOrder = -1;

  return {sea, uniforms};
}

// ---------- the rain ----------
// Drops driven by the wind: each is a thin streak in a box round the camera, and one that leaves the box below comes in again above.
function makeRain(count = 2600) {
  const place = new Float32Array(count * 6), box = 9, way = new THREE.Vector3(3.4, -10, 1.6), long = 0.014, nearest = 0.9;
  const lines = new THREE.LineSegments(new THREE.BufferGeometry().setAttribute("position", new THREE.BufferAttribute(place, 3)),
    new THREE.LineBasicMaterial({color: "#cfe2f2", transparent: true, opacity: 0.34, depthWrite: false}));
  lines.frustumCulled = false;
  const wrap = (value) => value - Math.floor(value);

  return {lines, fall(seconds, eye) {
    for (let k = 0; k < count; k += 1) {
      const at = [0, 1, 2].map((one) => { const start = wrap(noise(k * 3 + one) + way.getComponent(one) * seconds / box - eye.getComponent(one) / box); return eye.getComponent(one) + (start - 0.5) * box; });
      const drawn = Math.hypot(at[0] - eye.x, at[1] - eye.y, at[2] - eye.z) < nearest ? 0 : long;     // a drop right before the lens would be a ruler's line across the picture
      place.set([...at, ...at.map((value, one) => value + way.getComponent(one) * drawn)], k * 6);
    }
    lines.geometry.attributes.position.needsUpdate = true;
  }};
}

// ---------- the ice ----------
const ICE_WORDS = {
  head: "uniform float ice; float iceNoise(vec2 p) { vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); vec4 h = fract(sin(vec4(dot(i, vec2(127.1, 311.7)), dot(i + vec2(1.0, 0.0), vec2(127.1, 311.7)), dot(i + vec2(0.0, 1.0), vec2(127.1, 311.7)), dot(i + 1.0, vec2(127.1, 311.7)))) * 43758.5453); return mix(mix(h.x, h.y, f.x), mix(h.z, h.w, f.x), f.y); }\nvoid main() {",
  // The frost grows from the wings' front edges inwards: they are the folds that leave the nose at 22.5 degrees.
  shade: "#include <map_fragment>\n vec2 fromNose = vec2(abs(vMapUv.x - 0.5), (1.0 - vMapUv.y) * 1.38); float toEdge = (tan(0.3927) * fromNose.y - fromNose.x) * 0.924;"
    + " float rough = iceNoise(vMapUv * 14.0) * 0.5 + iceNoise(vMapUv * 45.0) * 0.32 + iceNoise(vMapUv * 170.0) * 0.18;"
    + " float iced = smoothstep(0.0, 0.16, ice * 0.42 - max(toEdge, 0.0) + (rough - 0.5) * 0.34) * step(0.001, ice);"
    + " diffuseColor.rgb = mix(diffuseColor.rgb, vec3(0.9, 0.97, 1.04) * (0.86 + 0.2 * iceNoise(vMapUv * 230.0)), iced * 0.94);",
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
  if (place === "storm" && !hasDesk) {                                                              // the red of a dusk sky would stain the ice
    const {data} = sky.image;
    for (let k = 0; k < data.length; k += 4) {
      const grey = 0.3 * data[k] + 0.6 * data[k + 1] + 0.1 * data[k + 2];
      [0.9, 0.98, 1.08].forEach((shade, one) => { data[k + one] = mix(data[k + one], grey * shade, 0.92); });
    }
  }
  const softSky = softenSky(sky);
  scene.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture;
  scene.environmentIntensity = hasDesk ? 0.55 : look.fill;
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
  const rain = place === "storm" && !hasDesk ? makeRain() : null;
  if (rain) { scene.add(rain.lines); }
  const gatherer = makeGatherer(renderer, width, height), count = isQuick ? QUICK_SAMPLES : FULL_SAMPLES;
  let shownLetter = "";

  return {
    // state: {folded, written, ice, seen, at, turn: {pitch, yaw, roll}, eye, look, angle, seconds}; `seen` from 1 to 0 lets the letter go into the haze
    draw(time, state) {
      const key = `${state.written ?? 1}`;
      if (key !== shownLetter) { shownLetter = key; paintLetter(pen, paper, {lineList, written: state.written ?? 1, creased: Boolean(state.creased)}); map.needsUpdate = true; }
      sheet.fold(state.folded ?? 0);
      ice.value = state.ice ?? 0;
      const seen = state.seen ?? 1;
      Object.assign(material, {opacity: seen, transparent: seen < 1});
      plane.visible = seen > 0.004;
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
      Object.assign(uniforms.softSky, {value: softSky});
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
        rain?.fall(uniforms.seconds.value, camera.position);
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
