// The camera, the sun, the photographed skies and the shutter of the 3D highway. `openRoad` builds the ride `planRide` has planned.
import * as THREE from "three";
import { HDRLoader } from "three/addons/loaders/HDRLoader.js";
import { FILES, farShade, makeWorld } from "./world.mjs";
import { makeBoards } from "./boards.mjs";
import { makeHandlebar, makeSigns } from "./machines.mjs";
import { makeLastRider } from "./rider.mjs";
import { makeHands } from "./hands.mjs";
import { EYE_HEIGHT, FOCAL_PX, LANE, LEAVE_AT, LENGTH, LIGHT, clamp, findRide, findSpeed, findSpot, isEvening, mix, smooth } from "./ride.mjs";

const WIDTH = 1080, HEIGHT = 1920;
const FULL_SAMPLES = 10;     // the fewest shutter pictures of a frame in motion; fewer show as steps in the blur of the fast ride
// the light of each hour: the sun's strength and colour, the sky's brightness, the haze, the exposure
const HOURS = {
  morning: { dusk: 0, sun: 6, sunColour: "#ffd29c", sky: 0.82, haze: "#a9b6cc", exposure: 0.9 },
  noon: { dusk: 0, sun: 6.2, sunColour: "#ffe2bc", sky: 0.85, haze: "#a6b8d4", exposure: 0.88 },
  afternoon: { dusk: 0, sun: 5.8, sunColour: "#ffc788", sky: 0.82, haze: "#c2aea6", exposure: 0.92 },
  sunset: { dusk: 1, sun: 0, sunColour: "#ff8a45", sky: 0.66, haze: "#b4664e", exposure: 1.08 },
  evening: { dusk: 1, sun: 2.2, sunColour: "#ff7c3a", sky: 0.56, haze: "#965048", exposure: 1.12 },
  night: { dusk: 1, sun: 1, sunColour: "#ff6a34", sky: 0.34, haze: "#5e3242", exposure: 1.15 },
};
function findLight(time) {
  const [a, b] = LIGHT.map((hour) => HOURS[hour]), share = clamp(time / LENGTH, 0, 1);
  const light = {};
  for (const key of ["dusk", "sun", "sky", "exposure"]) light[key] = mix(a[key], b[key], share);
  for (const key of ["sunColour", "haze"]) light[key] = new THREE.Color(a[key]).lerp(new THREE.Color(b[key]), share);
  return light;
}

let renderer = null;
function makeRenderer(canvas) {
  renderer = new THREE.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true, powerPreference: "high-performance" });
  renderer.setPixelRatio(1);
  renderer.setSize(WIDTH, HEIGHT, false);
  renderer.toneMapping = THREE.NoToneMapping;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
}
const scene = new THREE.Scene(), skyRoom = new THREE.Scene();
scene.fog = new THREE.FogExp2("#a9b6cc", 0.0003);
const camera = new THREE.PerspectiveCamera(2 * Math.atan(HEIGHT / 2 / FOCAL_PX) * 180 / Math.PI, WIDTH / HEIGHT, 0.08, 9000);
scene.add(camera);

// a photographed sky, turned so that its sun stands where the light comes from
async function loadSky(name, wanted) {
  const map = await new HDRLoader().loadAsync(`${FILES}skies/${name}.hdr`), { data, width, height } = map.image;
  map.wrapS = THREE.RepeatWrapping;
  const read = (n) => THREE.DataUtils.fromHalfFloat(data[n]);
  let best = -1, at = 0, sum = 0, count = 0;
  for (let row = 0; row < height / 2; row += 4) for (let column = 0; column < width; column += 4) {
    const n = (row * width + column) * 4, level = read(n) * 0.3 + read(n + 1) * 0.6 + read(n + 2) * 0.1;
    sum += Math.min(level, 4); count += 1;
    if (level > best) { best = level; at = row * width + column; }
  }
  const angle = ((at % width) / width - 0.5) * Math.PI * 2, rise = (0.5 - Math.floor(at / width) / height) * Math.PI;
  const turn = (Math.atan2(wanted[1], wanted[0]) - angle) / (Math.PI * 2);
  const flat = Math.cos(rise), long = Math.hypot(...wanted);
  return { map, turn, gain: 0.75 / (sum / count), direction: new THREE.Vector3(wanted[0] / long * flat, Math.sin(rise), wanted[1] / long * flat) };
}
const skyMaterial = new THREE.ShaderMaterial({
  side: THREE.BackSide, depthWrite: false, fog: false,
  uniforms: { day: { value: null }, dusk: { value: null }, turn: { value: new THREE.Vector2() }, gain: { value: new THREE.Vector2() }, share: { value: 0 }, power: { value: 1 }, limit: { value: 30 }, haze: { value: new THREE.Color() }, ground: { value: new THREE.Color() }, west: { value: new THREE.Vector3(-0.3, 0.09, -0.95).normalize() } },
  // the sky lies behind everything, whatever the near and far planes of the eye that looks
  vertexShader: "varying vec3 vDir; void main(){ vDir = position; gl_Position = projectionMatrix * vec4(mat3(modelViewMatrix) * position, 1.); gl_Position.z = 0.; }",
  fragmentShader: `
    varying vec3 vDir; uniform sampler2D day, dusk; uniform vec2 turn, gain; uniform float share, power, limit; uniform vec3 haze, ground, west;
    vec3 look(sampler2D map, vec3 dir, float turned){ vec2 at = vec2(atan(dir.z, dir.x) * .15915494 + .5 - turned, asin(clamp(dir.y, -1., 1.)) * .31830989 + .5); return textureLod(map, at, 0.).rgb; }
    void main(){
      vec3 dir = normalize(vDir), up = normalize(vec3(dir.x, max(dir.y, .004), dir.z));
      vec3 colour = min(mix(look(day, up, turn.x) * gain.x, look(dusk, up, turn.y) * gain.y, share) * power, vec3(limit));
      float high = smoothstep(.04, .55, dir.y);
      colour *= mix(vec3(1.), mix(vec3(.68, .82, 1.04), vec3(.48, .5, .88), share), high);     // a deeper blue overhead
      float toward = max(dot(normalize(dir.xz + 1e-5), normalize(west.xz)), 0.), low = exp(-max(dir.y, 0.) * 7.);
      // the glow of the evening: gold at the sun, red and violet to the sides
      vec3 glow = mix(vec3(.62, .17, .16), mix(vec3(1.25, .34, .06), vec3(2.3, 1.05, .22), exp(-max(dir.y, 0.) * 22.)), pow(toward, 3.));
      colour = mix(colour, glow * (.7 + .5 * dot(colour, vec3(.3, .55, .15))), share * low * (.45 + .5 * toward));
      colour += share * vec3(2.6, 1.25, .4) * pow(max(dot(dir, west), 0.), 260.);
      colour = mix(colour, haze * power, .6 * (1. - .75 * share) * exp(-max(dir.y, 0.) * 18.));
      // what lights the scene at dusk is a blue-grey sky: the warm light comes from the last sun only
      if (limit < 20.) colour = mix(colour, vec3(dot(colour, vec3(.3, .55, .15))) * vec3(.76, .9, 1.18), .75 * share * (1. - .7 * pow(toward, 4.) * low));
      if (limit < 20.) colour = mix(colour, ground, smoothstep(.02, -.03, dir.y));
      gl_FragColor = vec4(colour, 1.);
    }`,
});
const dome = new THREE.Mesh(new THREE.SphereGeometry(1, 64, 40), skyMaterial);
dome.frustumCulled = false; dome.renderOrder = -10;
scene.add(dome);
skyRoom.add(dome.clone());
// what chrome and paint mirror besides the sky: the road, buttes round the horizon and the dark machine below
const roomList = [];
function addToRoom(colour, size, at, turn = 0) {
  const material = new THREE.MeshBasicMaterial({ fog: false }), mesh = new THREE.Mesh(new THREE.BoxGeometry(...size), material);
  mesh.position.set(...at); mesh.rotation.y = turn; skyRoom.add(mesh);
  roomList.push({ material, colour: new THREE.Color(colour) });
}
addToRoom("#211c1a", [0.5, 0.01, 8], [0, -0.3, 0]);
addToRoom("#a8721c", [0.02, 0.012, 8], [0, -0.293, 0]);
for (const side of [-0.27, 0.27]) addToRoom("#b7ab95", [0.015, 0.012, 8], [side, -0.293, 0]);
for (let n = 0; n < 16; n += 1) { const angle = n / 16 * Math.PI * 2 + 0.2, tall = 0.12 + 0.5 * Math.abs(Math.sin(n * 7.3)); addToRoom(n % 2 ? "#4a1d12" : "#6e2f1a", [0.35 + 0.6 * Math.abs(Math.sin(n * 3.1)), tall, 0.1], [Math.cos(angle) * 3.6, tall / 2 - 0.08, Math.sin(angle) * 3.6], Math.PI / 2 - angle); }
for (let n = 0; n < 14; n += 1) addToRoom(n % 3 ? "#120e0d" : "#6e1a10", [0.09 + 0.1 * (n % 4), 0.03, 0.16], [Math.sin(n * 5.7) * 0.55, -0.24 - 0.02 * (n % 3), 0.25 + Math.cos(n * 2.9) * 0.55], n);

const sun = new THREE.DirectionalLight("#fff", 4);
sun.castShadow = true;
sun.shadow.mapSize.set(4096, 4096);
Object.assign(sun.shadow.camera, { left: -44, right: 44, top: 44, bottom: -44, near: 1, far: 320 });
sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.08; sun.shadow.radius = 2.5;
scene.add(sun, sun.target);

// the shutter: several pictures of one frame are added up, then developed like film
const makeTarget = (options) => new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { type: THREE.HalfFloatType, ...options });
const shot = makeTarget({ samples: 4 }), film = new THREE.WebGLRenderTarget(WIDTH, HEIGHT, { type: THREE.FloatType, depthBuffer: false }), print = makeTarget({ depthBuffer: false, generateMipmaps: true, minFilter: THREE.LinearMipmapLinearFilter });
const flatCamera = new THREE.OrthographicCamera(-1, 1, 1, -1, 0, 1), sheet = new THREE.Mesh(new THREE.PlaneGeometry(2, 2));
sheet.frustumCulled = false;
const flatVertex = "varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }";
shot.depthTexture = new THREE.DepthTexture(WIDTH, HEIGHT);
// each shutter picture is added up; on the way the creases and joints of the near machine get their contact shadows
const addUp = new THREE.ShaderMaterial({ uniforms: { map: { value: null }, depth: { value: null }, weight: { value: 1 } }, vertexShader: flatVertex, blending: THREE.CustomBlending, blendEquation: THREE.AddEquation, blendSrc: THREE.OneFactor, blendDst: THREE.OneFactor, depthTest: false, depthWrite: false,
  fragmentShader: `
    varying vec2 vUv; uniform sampler2D map, depth; uniform float weight;
    float far(vec2 at){ float d = texture2D(depth, at).r * 2. - 1.; return 2. * .08 * 9000. / (9000.08 - d * 8999.92); }
    void main(){
      vec3 colour = min(texture2D(map, vUv).rgb, vec3(60.));
      float z = far(vUv);
      if (z < 2.2) {
        float turn = fract(52.98 * fract(dot(gl_FragCoord.xy, vec2(.0671, .00584)))) * 6.283, dark = 0.;
        for (int i = 0; i < 10; i++) {
          float a = turn + float(i) * .628 * 1.0, r = (.006 + .02 * fract(float(i) * .618)) * 1500. / z;
          vec2 o = vec2(cos(a), sin(a)) * r / vec2(1080., 1920.);
          float inward = z - .5 * (far(vUv + o) + far(vUv - o));
          dark += smoothstep(.0012, .009, inward) * (1. - smoothstep(.04, .09, inward));
        }
        colour *= 1. - .72 * dark / 10.;
      }
      gl_FragColor = vec4(colour * weight, 1.);
    }` });
const copy = new THREE.ShaderMaterial({ uniforms: { map: { value: null } }, vertexShader: flatVertex, fragmentShader: "varying vec2 vUv; uniform sampler2D map; void main(){ gl_FragColor = vec4(texture2D(map, vUv).rgb, 1.); }", depthTest: false, depthWrite: false });
const develop = new THREE.ShaderMaterial({
  uniforms: { map: { value: null }, exposure: { value: 1 }, seed: { value: 0 } }, vertexShader: flatVertex, depthTest: false, depthWrite: false,
  fragmentShader: `
    varying vec2 vUv; uniform sampler2D map; uniform float exposure, seed;
    vec3 fit(vec3 v){ vec3 a = v * (v + .0245786) - .000090537; vec3 b = v * (.983729 * v + .4329510) + .238081; return a / b; }
    vec3 filmic(vec3 c){
      const mat3 into = mat3(.59719, .07600, .02840, .35458, .90834, .13383, .04823, .01566, .83777);
      const mat3 back = mat3(1.60475, -.10208, -.00327, -.53108, 1.10813, -.07276, -.07367, -.00605, 1.07602);
      return clamp(back * fit(into * (c / .6)), 0., 1.);
    }
    void main(){
      vec3 colour = texture2D(map, vUv).rgb;
      vec3 soft = vec3(0.), glint = vec3(0.);
      for (int n = 3; n < 8; n++) soft += textureLod(map, vUv, float(n)).rgb; colour = mix(colour, soft / 5., .055);
      for (int n = 2; n < 7; n++) glint += max(textureLod(map, vUv, float(n)).rgb - 1.7, 0.);
      colour += glint * .11;                                              // bright metal and the sun spill into the lens
      vec2 off = vUv - .5; colour *= 1. - .48 * dot(off, off);
      colour = filmic(colour * exposure);
      // the print of a road film: cool shadows, warm lights, a firm curve
      float light = dot(colour, vec3(.2126, .7152, .0722));
      colour = max(mix(vec3(light), colour, 1.1), 0.);
      colour *= mix(vec3(.9, .99, 1.1), vec3(1.05, 1., .93), smoothstep(0., .55, light));
      colour = clamp(mix(colour, colour * colour * (3. - 2. * colour), .12), 0., 1.);
      colour = mix(colour * 12.92, 1.055 * pow(colour, vec3(1. / 2.4)) - .055, step(.0031308, colour));
      uvec3 dot3 = uvec3(uvec2(gl_FragCoord.xy), uint(seed)) * uvec3(1664525u, 22695477u, 2891336453u); uint mixed = dot3.x ^ dot3.y ^ dot3.z; mixed = (mixed ^ (mixed >> 15u)) * 2246822519u; mixed = (mixed ^ (mixed >> 13u)) * 3266489917u; mixed ^= mixed >> 16u;
      float grain = float(mixed & 65535u) / 65535. - .5;
      gl_FragColor = vec4(colour + grain * .022, 1.);
    }`,
});
function drawSheet(material, target) { sheet.material = material; renderer.setRenderTarget(target); renderer.render(sheet, flatCamera); }

// Builds the road, its boards and signs on `canvas`; gives {seek(time)}, which draws one frame. `isQuick`: one picture a frame, with no motion blur.
export async function openRoad({ canvas, isQuick = false }) {
  makeRenderer(canvas);
  const pmrem = new THREE.PMREMGenerator(renderer);
  const [day, dusk, { world, mountains, showNear }, { boards, moveBoards }, signs] = await Promise.all([
    loadSky("kloofendal_48d_partly_cloudy_puresky", [0.78, 0.6]), loadSky("qwantani_sunset_puresky", [-0.3, -0.95]), makeWorld(), makeBoards(), makeSigns()]);
  // a lower sun than the photographed one: long shadows and a lit and a shaded side on every rock
  day.direction.set(0.78, 0, 0.6).normalize().multiplyScalar(Math.cos(0.45)).setY(Math.sin(0.45));
  // each mirror has its own eye, turned towards its own side
  const mirrorList = [-1, 1].map((side) => {
    const view = new THREE.WebGLRenderTarget(512, 340, { type: THREE.HalfFloatType, samples: 4 });
    view.texture.wrapS = THREE.RepeatWrapping; view.texture.repeat.x = -1;     // a mirror turns left and right round
    return { side, view };
  });
  const rearCamera = new THREE.PerspectiveCamera(34, 512 / 340, 1.5, 9000);
  const handlebar = makeHandlebar(mirrorList.map(({ view }) => view.texture)), rider = makeLastRider(), hands = await makeHands();
  handlebar.add(hands);
  scene.add(world, boards, signs, rider);
  camera.add(handlebar);
  const uniforms = skyMaterial.uniforms;
  uniforms.day.value = day.map; uniforms.dusk.value = dusk.map; uniforms.turn.value.set(day.turn, dusk.turn); uniforms.gain.value.set(day.gain, dusk.gain);
  let room = null, roomKey = "";
  dusk.direction.y = Math.max(dusk.direction.y, 0.09); dusk.direction.normalize();

  {     // the mountains' shadows, seen once from the daytime sun
    const eye = new THREE.OrthographicCamera(-1900, 1900, 1900, -1900, 100, 7000), target = new THREE.WebGLRenderTarget(4096, 4096);
    target.depthTexture = new THREE.DepthTexture(4096, 4096);
    const middle = new THREE.Vector3(0, 0, -1500);
    eye.position.copy(middle).addScaledVector(day.direction, 3500); eye.lookAt(middle); eye.updateMatrixWorld(true);
    const only = new THREE.Scene(); only.add(mountains); only.overrideMaterial = new THREE.MeshBasicMaterial({ side: THREE.DoubleSide });
    renderer.setRenderTarget(target); renderer.render(only, eye); renderer.setRenderTarget(null);
    world.add(mountains);
    farShade.farMap.value = target.depthTexture; farShade.farMatrix.value.multiplyMatrices(eye.projectionMatrix, eye.matrixWorldInverse);
  }

  function lightUp(time) {
    const light = findLight(time), direction = isEvening() ? dusk.direction : day.direction, key = `${light.dusk.toFixed(2)}:${light.sky.toFixed(2)}`;
    uniforms.share.value = light.dusk; uniforms.power.value = light.sky; uniforms.haze.value.copy(light.haze);
    uniforms.ground.value.set("#9a6a48").multiplyScalar(0.34 * light.sky * (1 - 0.55 * light.dusk));
    if (key !== roomKey) {
      uniforms.limit.value = 9;
      for (const { material, colour } of roomList) material.color.copy(colour).multiplyScalar(light.sky * (1 - 0.6 * light.dusk));
      renderer.setRenderTarget(null);
      const next = pmrem.fromScene(skyRoom, 0, 0.1, 10);
      room?.dispose(); room = next; roomKey = key;
      scene.environment = room.texture;
    }
    uniforms.limit.value = 30;
    scene.fog.color.copy(light.haze).multiplyScalar(light.sky * 0.92);
    sun.color.copy(light.sunColour); sun.intensity = light.sun; sun.userData.direction = direction;
    develop.uniforms.exposure.value = light.exposure;
    farShade.farDark.value = 1 - light.dusk;
  }
  function placeCamera(time) {
    const ride = findRide(time), spot = findSpot(ride.z, ride.x), before = findRide(Math.max(0, time - 0.12)), after = findRide(time + 0.12), lean = clamp((after.x - before.x) * 0.035, -0.09, 0.09);
    // at the very end the eye sinks, so the rider who leaves stands before the sky
    camera.position.set(spot.x, mix(EYE_HEIGHT, 0.95, smooth((time - LEAVE_AT - 0.2) / 1.2)) + 0.012 * Math.sin(time * 9) * smooth((after.z - before.z) / 4), spot.z);
    camera.rotation.set(0, -spot.heading, -lean * 0.6, "YXZ");
    camera.updateProjectionMatrix();
    camera.projectionMatrix.elements[9] = (ride.hor - HEIGHT / 2) / (HEIGHT / 2);     // the horizon's row, without tilting the picture
    camera.projectionMatrixInverse.copy(camera.projectionMatrix).invert();
    handlebar.visible = time < LEAVE_AT && ride.hor < 1420;
    const middle = findSpot(ride.z + 24, 0);
    sun.target.position.set(Math.round(middle.x * 8) / 8, 0, Math.round(middle.z * 8) / 8);
    sun.position.copy(sun.target.position).addScaledVector(sun.userData.direction, 150);
    showNear(ride.z);
    // another rider overtakes on the left and rides away
    const away = clamp((time - LEAVE_AT - 0.1) / 2.3, 0, 1), far = findSpot(ride.z + 2 + 11 * away + 16 * away * away, LANE - 0.2);
    rider.visible = time > LEAVE_AT + 0.1; rider.position.set(far.x, 0.05, far.z); rider.rotation.y = -far.heading; rider.userData.halo.scale.setScalar(rider.userData.glow * (0.8 + 0.8 * away));
  }
  const seek = (time) => {
    lightUp(time);
    moveBoards(time);
    placeCamera(time);
    // the machine under us stands still during one picture, so its rims and lettering stay sharp
    const sway = findRide(time + 0.12).x - findRide(Math.max(0, time - 0.12)).x;
    handlebar.userData.move(time); hands.userData.move(time); handlebar.rotation.z = -clamp(sway * 0.035, -0.09, 0.09) * 0.8;
    if (handlebar.visible) {
      handlebar.visible = false; showNear(findRide(time).z - 230);
      for (const { side, view } of mirrorList) {
        rearCamera.position.copy(camera.position); rearCamera.position.y -= 0.3;
        rearCamera.position.x += side * 0.45 * Math.cos(camera.rotation.y); rearCamera.position.z -= side * 0.45 * Math.sin(camera.rotation.y);
        rearCamera.rotation.set(0.015, camera.rotation.y + Math.PI + side * 0.24, 0, "YXZ");
        renderer.autoClear = true; renderer.setRenderTarget(view); renderer.render(scene, rearCamera);
      }
    }
    // as many shutter pictures as the motion needs, and a shorter shutter in the quick turns
    const sideways = Math.abs(findRide(time + 0.04).x - findRide(Math.max(0, time - 0.04)).x) / 0.08, speed = Math.abs(findSpeed(time));
    const shutter = 0.27 - 0.1 * smooth(sideways / 6 + (speed - 30) / 40);
    // the pictures lie so close together that the road's small stones smear into streaks and never into a weave
    const count = isQuick ? 1 : Math.round(clamp(speed * shutter / 30 / 0.0042 + sideways * 3, speed < 1 ? 8 : FULL_SAMPLES, 36));
    renderer.setRenderTarget(film); renderer.setClearColor(0, 1); renderer.clear();
    renderer.autoClear = false;
    for (let n = 0; n < count; n += 1) {
      placeCamera(time + (count > 1 ? n / count / 30 * shutter : 0));
      renderer.setRenderTarget(shot); renderer.clear(); renderer.render(scene, camera);
      addUp.uniforms.map.value = shot.texture; addUp.uniforms.depth.value = shot.depthTexture; addUp.uniforms.weight.value = 1 / count;
      drawSheet(addUp, film);
    }
    copy.uniforms.map.value = film.texture; drawSheet(copy, print);
    develop.uniforms.map.value = print.texture; develop.uniforms.seed.value = time * 30 % 97; drawSheet(develop, null);
    renderer.getContext().finish();
  };
  return { seek };
}
