// The lens, the shutter and the film before the brick house: many pictures of one frame, each through another point of the lens and at another
// moment of the shutter, are added up and developed like film.
import * as THREE from "three";
import { HDRLoader } from "three/addons/loaders/HDRLoader.js";
import { FOCAL_PX, findLens } from "./windows_plan.mjs";
import { FILES } from "./windows_house.mjs";

const WIDTH = 1080, HEIGHT = 1920, FPS = 30;
const PICTURES = 24;               // of one frame; the house is far off, so fewer than the poker table's show no rings
const SHUTTER = 0.45;              // the share of a frame's time the shutter is open

const flat = { vertexShader: "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }", depthTest: false, depthWrite: false };
const makeAddUp = () => new THREE.ShaderMaterial({ ...flat, uniforms: { map: { value: null }, weight: { value: 1 } }, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor,
  fragmentShader: "varying vec2 vUv; uniform sampler2D map; uniform float weight; void main(){ gl_FragColor = vec4(min(texture2D(map, vUv).rgb, vec3(12.)) * weight, 1.); }" });
const makeCopy = () => new THREE.ShaderMaterial({ ...flat, uniforms: { map: { value: null } }, fragmentShader: "varying vec2 vUv; uniform sampler2D map; void main(){ gl_FragColor = vec4(texture2D(map, vUv).rgb, 1.); }" });
const makeDevelop = () => new THREE.ShaderMaterial({ ...flat, uniforms: { map: { value: null }, seed: { value: 0 } }, fragmentShader: `
  varying vec2 vUv; uniform sampler2D map; uniform float seed;
  vec3 fit(vec3 v){ vec3 a = v * (v + .0245786) - .000090537; vec3 b = v * (.983729 * v + .4329510) + .238081; return a / b; }
  vec3 filmic(vec3 c){
    const mat3 into = mat3(.59719, .07600, .02840, .35458, .90834, .13383, .04823, .01566, .83777);
    const mat3 back = mat3(1.60475, -.10208, -.00327, -.53108, 1.10813, -.07276, -.07367, -.00605, 1.07602);
    return clamp(back * fit(into * (c / .6)), 0., 1.);
  }
  void main(){
    vec3 colour = texture2D(map, vUv).rgb, soft = vec3(0.);
    for (int n = 3; n < 8; n++) soft += textureLod(map, vUv, float(n)).rgb;
    colour = mix(colour, soft / 5., .08);                                                         // the lamps' glow in the evening air
    vec2 off = vUv - .5; colour *= 1. - .5 * dot(off, off);
    colour = filmic(colour);
    float light = dot(colour, vec3(.2126, .7152, .0722));
    colour *= mix(vec3(.94, .99, 1.05), vec3(1.03, 1., .95), smoothstep(0., .5, light));
    colour = clamp(colour, 0., 1.);
    colour = mix(colour * 12.92, 1.055 * pow(colour, vec3(1. / 2.4)) - .055, step(.0031308, colour));
    uvec3 dot3 = uvec3(uvec2(gl_FragCoord.xy), uint(seed)) * uvec3(1664525u, 22695477u, 2891336453u); uint mixed = dot3.x ^ dot3.y ^ dot3.z; mixed = (mixed ^ (mixed >> 15u)) * 2246822519u; mixed = (mixed ^ (mixed >> 13u)) * 3266489917u; mixed ^= mixed >> 16u;
    gl_FragColor = vec4(colour + (float(mixed & 65535u) / 65535. - .5) * .022, 1.);
  }` });

// Gives {scene, seek, placeAll, toFrame}. `moveAll(time)` sets the lamps, the door and the plates, `findEye(time)` gives {eye, look}.
export async function openHouseFilm({ canvas, isQuick, moveAll, findEye }) {
  const renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(1); renderer.setSize(WIDTH, HEIGHT, false);
  renderer.toneMapping = THREE.NoToneMapping; renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate = false;     // only the door and a plate move, slowly: the shadows are drawn once for a frame
  const scene = new THREE.Scene(), camera = new THREE.PerspectiveCamera(2 * Math.atan(HEIGHT / 2 / FOCAL_PX) * 180 / Math.PI, WIDTH / HEIGHT, 0.5, 400);
  const sky = await new HDRLoader().loadAsync(`${FILES}skies/qwantani_dusk_2_puresky.hdr`);
  sky.mapping = THREE.EquirectangularReflectionMapping;
  scene.environment = new THREE.PMREMGenerator(renderer).fromEquirectangular(sky).texture; scene.background = sky;
  scene.environmentIntensity = 0.42; scene.backgroundIntensity = 0.07; scene.environmentRotation.y = scene.backgroundRotation.y = 2.2;

  const makeTarget = (options) => new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { type: THREE.HalfFloatType, ...options });
  const shot = makeTarget({ samples: 4 }), film = makeTarget({ type: THREE.FloatType, depthBuffer: false }), print = makeTarget({ depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
  const flatCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2)), addUp = makeAddUp(), copy = makeCopy(), develop = makeDevelop();
  sheet.frustumCulled = false;
  const drawSheet = (material, target) => { sheet.material = material; renderer.setRenderTarget(target); renderer.render(sheet, flatCamera); };

  const side = new THREE.Vector3(), up = new THREE.Vector3(), lookPoint = new THREE.Vector3();
  const placeCamera = (time, n = 0, count = 1) => {     // every picture through another point of the lens, all aimed at the same spot
    const { eye, look } = findEye(time);
    camera.position.set(...eye); camera.lookAt(lookPoint.set(...look)); camera.updateMatrixWorld(); camera.updateProjectionMatrix();
    if (count < 2) return;
    const far = camera.position.distanceTo(lookPoint), angle = n * 2.39996, wide = findLens(eye) * Math.sqrt((n + 0.5) / count), right = Math.cos(angle) * wide, high = Math.sin(angle) * wide;
    side.setFromMatrixColumn(camera.matrixWorld, 0); up.setFromMatrixColumn(camera.matrixWorld, 1);
    camera.position.addScaledVector(side, right).addScaledVector(up, high);     // the lens shifts, it does not turn: the front of the house stays sharp
    camera.updateMatrixWorld();
    camera.projectionMatrix.elements[8] = -right * FOCAL_PX / far / (WIDTH / 2); camera.projectionMatrix.elements[9] = -high * FOCAL_PX / far / (HEIGHT / 2);
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
  };
  const placeAll = (time) => { moveAll(time); placeCamera(time); scene.updateMatrixWorld(); };
  const seek = (time) => {
    renderer.autoClear = false;
    renderer.setRenderTarget(film); renderer.setClearColor(0, 1); renderer.clear();
    renderer.shadowMap.needsUpdate = true;
    const count = isQuick ? 1 : PICTURES;
    for (let n = 0; n < count; n += 1) {
      const moment = time + ((n * 13) % count) / count / FPS * SHUTTER;     // the shutter's moments are spread over the lens
      moveAll(moment); placeCamera(moment, n, count);
      renderer.setRenderTarget(shot); renderer.clear(); renderer.render(scene, camera);
      addUp.uniforms.map.value = shot.texture; addUp.uniforms.weight.value = 1 / count; drawSheet(addUp, film);
    }
    copy.uniforms.map.value = film.texture; drawSheet(copy, print);
    develop.uniforms.map.value = print.texture; develop.uniforms.seed.value = Math.round(time * FPS) % 97; drawSheet(develop, null);
    renderer.getContext().finish();
    placeAll(time);
  };
  // where a box on a thing (`x`, `y` from its middle, in the house's unit) stands in the frame, once `placeAll` has placed the thing
  const point = new THREE.Vector3();
  const toFrame = (thing, { x, y, width, height }) => {
    const cornerList = [[-1, -1], [1, -1], [-1, 1], [1, 1]].map(([right, high]) => {
      thing.localToWorld(point.set(x + right * width / 2, y + high * height / 2, 0)).project(camera);
      return { x: (point.x + 1) / 2 * WIDTH, y: (1 - point.y) / 2 * HEIGHT };
    });
    const [xs, ys] = [cornerList.map((one) => one.x), cornerList.map((one) => one.y)];
    return { left: Math.min(...xs), top: Math.min(...ys), right: Math.max(...xs), bottom: Math.max(...ys) };
  };
  return { scene, seek, placeAll, toFrame };
}
