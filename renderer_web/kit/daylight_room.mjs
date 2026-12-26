// A real table in the daylight of a tall window, for every look that stands on one (the book, the cards): the light of the room, the sun
// through the panes, and the gathering of several pictures into one frame, so edges, shadows and quick movements are as soft as in a film.
import * as THREE from "three";
import {HDRLoader} from "three/addons/loaders/HDRLoader.js";

const ROOM_FILE = "../../assets/book/reading-room.hdr";

export const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
export const mix = (from, to, part) => from + (to - from) * part;
export const share = (time, from, to) => clamp((time - from) / (to - from));
export const ease = (value) => value * value * (3 - 2 * value);
export const noise = (index) => { const value = Math.sin(index * 127.1 + 311.7) * 43758.5453; return value - Math.floor(value); };
export const smoothNoise = (at) => mix(noise(Math.floor(at)), noise(Math.floor(at) + 1), ease(at - Math.floor(at)));
export const makeCanvas = (width, height) => Object.assign(document.createElement("canvas"), {width, height});
export const toTexture = (canvas, isColour) => Object.assign(new THREE.CanvasTexture(canvas), {colorSpace: isColour ? THREE.SRGBColorSpace : THREE.NoColorSpace, anisotropy: 8});
// A printer curls the quotation marks.
export const inPrint = (word) => word.replace(/^(["“]?)'/, "$1‘").replace(/^"/, "“").replace(/"/g, "”").replace(/'/g, "’");

export async function loadImage(address) {
  const image = new Image();
  image.src = address.startsWith("/") && location.protocol === "file:" ? `file://${address}` : address;
  await image.decode();

  return image;
}

// The part of a photo that fills a box, with the first face whole: [left, top, width, height] in the photo's pixels. A photo with fewer than `leastPixels`
// of its own for one of the box is refused; `place` says where it would lose its sharpness ("on a card").
export function placePhoto({image, faceList = [], src}, box, {leastPixels, place, faceAt = 0.4}) {
  const scale = Math.max(box.width / image.naturalWidth, box.height / image.naturalHeight), wide = box.width / scale, high = box.height / scale, face = faceList[0];
  if (1 / scale < leastPixels) {
    throw new Error(`the photo ${src} is ${image.naturalWidth} x ${image.naturalHeight}, too small to stay sharp ${place}: choose one of at least `
                    + `${Math.ceil(box.width * leastPixels)} x ${Math.ceil(box.height * leastPixels)}`);
  }
  const left = face ? clamp((face.x + face.w / 2) * image.naturalWidth - wide / 2, 0, image.naturalWidth - wide) : (image.naturalWidth - wide) / 2;
  const faceShare = face ? face.h * image.naturalHeight / high : 0, faceDown = Math.min(Math.max(faceAt, 0.92 * faceShare), 1 - 0.54 * faceShare);     // how far down the cut the middle of the face stands: a large face lower, so its hair (0.42 of the face, looked at on portraits) is in the cut, and its chin always
  const top = face ? clamp((face.y + face.h / 2) * image.naturalHeight - high * faceDown, 0, image.naturalHeight - high) : (image.naturalHeight - high) * 0.3;

  return [left, top, wide, high];
}

// What falls through a tall window: panes with their bars, and the soft shade of a curtain at one side.
function paintWindowLight() {
  const canvas = makeCanvas(512, 512), pen = canvas.getContext("2d");
  pen.fillStyle = "#6f6f74";
  pen.fillRect(0, 0, 512, 512);
  pen.filter = "blur(9px)";
  pen.fillStyle = "#fffaf0";
  for (let row = 0; row < 3; row += 1) {
    for (let column = 0; column < 2; column += 1) {
      pen.fillRect(70 + column * 192, 20 + row * 162, 178, 148);
    }
  }
  pen.filter = "blur(26px)";
  pen.fillStyle = "rgba(120,116,112,0.55)";
  pen.fillRect(-20, -20, 92, 560);

  return toTexture(canvas, true);
}

// The room round the table and its sun: {sun, moveSun(k, count)} puts the sun where the k-th of a frame's pictures sees it.
export async function lightRoom(scene, renderer, {place = [-2.3, 2.5, 3.7], target = [0.35, 0.02, 0], power = 95, angle = 0.36} = {}) {
  const room = await new HDRLoader().setDataType(THREE.FloatType).loadAsync(ROOM_FILE), {data} = room.image;
  for (let k = 0; k < data.length; k += 4) {                                                       // a blue sky would show as a blue stain on the prints
    const grey = 0.3 * data[k] + 0.6 * data[k + 1] + 0.1 * data[k + 2];
    [0, 1, 2].forEach((one) => { data[k + one] = mix(data[k + one], grey, 0.8); });
  }
  room.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(room).texture;
  scene.environmentRotation.set(Math.PI / 2, 0, 0);                                               // the room's up is this scene's z
  scene.environmentIntensity = 0.62;
  const sun = new THREE.SpotLight("#fff3e2", power, 0, angle, 0.5, 2);
  sun.target.position.set(...target);
  sun.map = paintWindowLight();
  sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048);
  Object.assign(sun.shadow.camera, {near: 2, far: 9});
  Object.assign(sun.shadow, {bias: -0.0004, normalBias: 0.004, radius: 2});
  scene.add(sun, sun.target);
  const golden = Math.PI * (3 - Math.sqrt(5));
  const moveSun = (k, count) => {
    const turn = k * golden * 7.3 + 1, ring = Math.sqrt(((k * 7 + 3) % count + 0.5) / count);
    sun.position.set(place[0] + 0.17 * ring * Math.cos(turn), place[1] + 0.17 * ring * Math.sin(turn), place[2] + 0.12 * ring * Math.sin(turn * 1.7));
  };

  return {sun, moveSun};
}

export function openRenderer(canvas, width, height) {
  const renderer = new THREE.WebGLRenderer({canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance"});
  renderer.setPixelRatio(1);
  renderer.setSize(width, height, false);
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFShadowMap;
  renderer.autoClear = false;

  return renderer;
}

// ---------- the mean of a frame's pictures ----------
const SHOW_SHADER = `uniform sampler2D sum; uniform float time; varying vec2 at;
  float grain(vec2 p) { return fract(sin(dot(p + fract(time) * 17.0, vec2(12.9898, 78.233))) * 43758.5453) - 0.5; }
  void main() {
    vec3 c = texture2D(sum, at).rgb * vec3(1.03, 1.0, 1.05);              // the old room's green walls taken out of the daylight
    vec3 over = max(c - 0.72, 0.0);
    c = min(c, 0.72) + over / (1.0 + over / 0.27);                       // bright paper runs softly into white
    c *= 1.0 - 0.32 * pow(length((at - 0.5) * vec2(0.9, 1.05)) * 1.25, 3.0);
    c = mix(c * 12.92, 1.055 * pow(c, vec3(1.0 / 2.4)) - 0.055, step(0.0031308, c));
    gl_FragColor = vec4(c + grain(gl_FragCoord.xy) * 0.018, 1.0);
  }`;
export function makeGatherer(renderer, width, height) {
  const target = (type) => new THREE.WebGLRenderTarget(width, height, {type, minFilter: THREE.NearestFilter, magFilter: THREE.NearestFilter});
  const one = target(THREE.HalfFloatType), sum = target(THREE.FloatType), scene = new THREE.Scene(), camera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1);
  const vertexShader = "varying vec2 at; void main() { at = uv; gl_Position = vec4(position.xy, 0.0, 1.0); }";
  const adding = new THREE.ShaderMaterial({uniforms: {one: {value: one.texture}, part: {value: 1}}, depthTest: false, depthWrite: false, transparent: true, blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, vertexShader,
    fragmentShader: "uniform sampler2D one; uniform float part; varying vec2 at; void main() { gl_FragColor = vec4(texture2D(one, at).rgb * part, part); }"});
  const showing = new THREE.ShaderMaterial({uniforms: {sum: {value: sum.texture}, time: {value: 0}}, depthTest: false, depthWrite: false, vertexShader, fragmentShader: SHOW_SHADER});
  const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), adding);
  quad.frustumCulled = false;
  scene.add(quad);

  return {
    start() {
      renderer.setRenderTarget(sum);
      renderer.setClearColor(0x000000, 0);
      renderer.clear();
    },
    add(shownScene, shownCamera, part) {
      renderer.setRenderTarget(one);
      renderer.clear();
      renderer.render(shownScene, shownCamera);
      renderer.setRenderTarget(sum);
      quad.material = adding;
      adding.uniforms.part.value = part;
      renderer.render(scene, camera);
    },
    show(time) {
      renderer.setRenderTarget(null);
      renderer.clear();
      quad.material = showing;
      showing.uniforms.time.value = time;
      renderer.render(scene, camera);
    },
  };
}
