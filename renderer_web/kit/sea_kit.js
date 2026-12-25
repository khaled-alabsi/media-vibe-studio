// The sea-and-daylight look of a singer's video (`sea_shore`, `sea_steps`, `sea_dawn`, `sea_prints`, `sea_sand`, `sea_farewell`): the video lies on a beach.
// The ground of every page is real photographed sand (assets/template-pictures/beach/) in low morning sun; words and footprints are pressed into it. A wave
// comes only where it has a meaning (it clears the sand for the first words, it takes the name at the end), and it behaves as on a beach: it runs up, thins
// out, runs back faster, and leaves dark wet sand, foam, small channels and what is left of the letters. The sand, the water and the light are drawn by the
// graphics chip, one picture for one second, so a seek to any second draws the same. `poster_kit.js` loads first: the photos and their faces come from there.
(function () {
  const {SAFE, PRINT_SECONDS, POSTER_LOOK, makeCanvas, makeLine, makeRandom, loadImage, readRowShare, breakLargest, findLineGap, clamp, ease} = PosterKit;
  const FONT = "Lilita One";
  const LABEL_PX = {place: 124, year: 124, yearAlone: 220};
  const SAND_PICTURES = {colour: "../../assets/template-pictures/beach/damp-sand-colour.jpg", relief: "../../assets/template-pictures/beach/damp-sand-relief.jpg"};
  const ONLY_SAND = 2;                     // a `shore` above the frame: sand alone
  const NO_WAVE = -1;
  const WAVE_SECONDS = {up: 1.7, down: 2.9};   // a wave runs up quickly and slower to its end, then back
  const LETTER_SECONDS = 0.22;             // one letter or one footprint sinks in this long

  const VERTEX = "attribute vec2 corner; varying vec2 at; void main() { at = corner * 0.5 + 0.5; gl_Position = vec4(corner, 0.0, 1.0); }";
  // what the drawings share: uneven ground, and the net of foam with round holes in it.
  // `size` is the frame in pixels; one unit of `place` is the frame's height, so foam is as wide as it is tall.
  const SHARED = `
precision highp float;
varying vec2 at;
uniform vec2 size;
uniform float seconds;
float hash(vec2 p) { p = fract(p * vec2(123.34, 456.21)); p += dot(p, p + 45.32); return fract(p.x * p.y); }
float noise(vec2 p) {
  vec2 cell = floor(p), own = fract(p); own = own * own * (3.0 - 2.0 * own);
  return mix(mix(hash(cell), hash(cell + vec2(1, 0)), own.x), mix(hash(cell + vec2(0, 1)), hash(cell + vec2(1, 1)), own.x), own.y);
}
float cloud(vec2 p) { float sum = 0.0, part = 0.5; for (int turn = 0; turn < 5; turn++) { sum += part * noise(p); p = p * 2.03 + 17.1; part *= 0.5; } return sum; }
// a bubble's place in its cell; \`hash\` repeats its steps on whole numbers, which lays the bubbles in rows like a knitted net
float scatter(vec2 cell) { return fract(sin(dot(cell, vec2(127.1, 311.7))) * 43758.5453); }
// how near a point is to the wall between two bubbles: 1 on the wall, 0 in a hole; \`thick\` is the wall's width
float foamNet(vec2 p, float thick) {
  vec2 cell = floor(p), own = fract(p); float near = 8.0, next = 8.0;
  for (int down = -1; down <= 1; down++) for (int across = -1; across <= 1; across++) {
    vec2 step = vec2(across, down), spot = step + vec2(scatter(cell + step), scatter(cell + step + 71.0)) - own;
    float far = dot(spot, spot);
    if (far < near) { next = near; near = far; } else if (far < next) { next = far; }
  }
  return 1.0 - smoothstep(thick * 0.35, thick, sqrt(next) - sqrt(near));
}
// foam as it floats: drawn-out white strands that tear into patches, with small bubbles in them; \`much\` 0 is a few threads, 1 a closed white blanket
float foamPatch(vec2 p, float much) {
  vec2 bent = p + 0.11 * vec2(cloud(p * 5.0 + 3.0) - 0.5, cloud(p * 5.0 + 31.0) - 0.5) + 0.035 * vec2(cloud(p * 19.0 + 7.0) - 0.5, cloud(p * 19.0 + 53.0) - 0.5);
  float strand = 1.0 - abs(2.0 * cloud(bent * 11.0) - 1.0) * 2.2;
  float fine = 1.0 - abs(2.0 * cloud(bent * 27.0 + 9.0) - 1.0) * 2.2;
  float body = max(strand, 0.86 * fine) + 0.30 * (cloud(p * 4.0 + 90.0) - 0.5);
  float white = smoothstep(1.02 - 0.95 * much, 1.24 - 0.80 * much, body);
  float holes = foamNet(p * 88.0 + 4.0 * bent, 0.55) * 0.6 + foamNet(p * 170.0, 0.6) * 0.4;
  return white * mix(0.45 + 0.55 * holes, 1.0, much * much) * smoothstep(0.16, 0.42, much);
}
// what is left of it on the sand: soft patches of froth whose holes, large and small, open wider as it dries
float bubblePatch(vec2 p, float much) {
  vec2 bent = p + 0.030 * vec2(cloud(p * 14.0 + 3.0) - 0.5, cloud(p * 14.0 + 31.0) - 0.5);
  float patches = smoothstep(0.72 - 0.42 * much, 0.96 - 0.36 * much, cloud(p * vec2(9.0, 6.0) + 2.0 * cloud(p * 5.0)) + 0.22 * (cloud(p * 48.0) - 0.5));
  float large = foamNet(bent * 30.0, 0.20 + 0.75 * much * patches), small = foamNet(bent * 96.0 + 5.0, 0.35 + 0.60 * much * patches);
  return patches * (0.12 + 0.88 * large * (0.45 + 0.55 * small)) * (0.80 + 0.35 * cloud(p * 130.0));
}
`;

  // The beach seen from above. `photo` stands above the line `shore` (from the lower edge, in shares of the height), its lower edge buried in the sand; a
  // \`shore\` of 2 is sand alone. `pressed` holds what is pressed in: red the depth, blue the rim of pushed-up sand. `walk` moves the ground under the
  // frame, in frame heights. `waveTime` is the second of the wave since it entered at the lower edge (below 0: none yet), `reach` how high it runs up.
  const BEACH = `${SHARED}
uniform sampler2D photo, pressed, colour, relief;
uniform float shore, walkX, walkY, waveTime, reach, erasing;
const float UP = ${WAVE_SECONDS.up.toFixed(2)}, DOWN = ${WAVE_SECONDS.down.toFixed(2)}, LOW = -0.16;

float readLobes(float side) { return 0.10 * (cloud(vec2(side * 2.6, 3.0)) - 0.5) + 0.05 * (cloud(vec2(side * 8.0, 9.0)) - 0.5) + 0.012 * (noise(vec2(side * 60.0, 4.0)) - 0.5); }
float readRun(float t) { return t < UP ? 1.0 - (1.0 - t / UP) * (1.0 - t / UP) : 1.0 - pow(clamp((t - UP) / DOWN, 0.0, 1.0), 1.7); }

// where the wave stands and what it has done at a point: x how deep the point is in the water (below 0: dry of it), y seconds since the water left it
// (-1: it never came or is still there), z how far below the wave's highest line the point lies
vec3 readWave(vec2 place) {
  if (waveTime < 0.0) return vec3(-1.0, -1.0, -1.0);
  float side = place.x + 7.0, lobes = readLobes(side), top = reach + lobes;
  float run = readRun(waveTime);
  float ragged = waveTime > UP ? 0.05 * (cloud(vec2(side * 11.0, 20.0)) - 0.5) * (1.0 - run) : 0.0;
  float edge = LOW + (top - LOW) * run + ragged;
  float left = -1.0;
  if (waveTime > UP && place.y < top && place.y > edge) {
    float share = clamp((place.y - LOW) / (top - LOW), 0.0, 1.0);
    left = max(0.0, waveTime - UP - DOWN * pow(1.0 - share, 1.0 / 1.7));
  }
  return vec3(edge - place.y, left, waveTime > UP || place.y < edge ? top - place.y : -1.0);
}
// what the water leaves of a letter: a shallow, uneven ghost
float readKept(vec2 place, vec3 wave) {
  float washed = wave.x > 0.0 ? smoothstep(0.0, 0.10, wave.x) : wave.y >= 0.0 ? 1.0 : 0.0;
  return 1.0 - erasing * washed * (0.84 + 0.12 * cloud(place * 9.0));
}
float readHeight(vec2 spot, vec2 ground, float kept, float wetness) {
  vec4 press = texture2D(pressed, spot);
  float channels = wetness * 0.0010 * cloud(vec2(ground.x * 34.0 + 1.5 * cloud(ground * 7.0), ground.y * 6.0));
  // the wind has drawn low waves into the dry sand; water levels them
  float wind = (1.0 - wetness) * 0.00095 * sin(ground.y * 82.0 + 9.0 * cloud(ground * vec2(2.4, 1.6)) + 5.0 * ground.x) * smoothstep(0.30, 0.62, cloud(ground * 1.9 + 6.0));
  return 0.0046 * cloud(ground * vec2(2.4, 3.4)) + 0.00025 * noise(ground * 60.0) + channels + wind + kept * (0.0036 * press.b - 0.0125 * press.r * (0.94 + 0.12 * noise(ground * 70.0)));
}
void main() {
  vec2 place = vec2(at.x * size.x / size.y, at.y), ground = place + vec2(walkX, walkY);
  float mound = 0.020 * (cloud(vec2(ground.x * 5.0, 4.0)) - 0.5) + 0.010 * (cloud(vec2(ground.x * 22.0, 8.0)) - 0.5);
  float inland = shore + mound - place.y;
  float loose = scatter(floor(at * size / 2.0));                          // single grains lie on the photo beside its buried edge, none higher up
  float isSand = max(smoothstep(-0.0012, 0.0012, inland), step(-0.020, inland) * step(loose, 0.55 * smoothstep(-0.020, 0.0, inland)));

  vec3 wave = readWave(place);
  float wetness = max(smoothstep(-0.002, 0.004, wave.x), wave.y >= 0.0 ? 1.0 : 0.0);
  float kept = readKept(place, wave);

  // 1. The sand: its own photographed colour and grain, the relief of the ground, the letters and the footprints, all in one low sun.
  vec2 pixel = 1.3 / size;
  float here = readHeight(at, ground, kept, wetness);
  vec2 slope = vec2(readHeight(at + vec2(pixel.x, 0.0), ground + vec2(pixel.x * size.x / size.y, 0.0), kept, wetness) - here, readHeight(at + vec2(0.0, pixel.y), ground + vec2(0.0, pixel.y), kept, wetness) - here) / pixel.y;
  slope += vec2(0.0, 0.55) * smoothstep(0.030, 0.0, inland) * step(0.0, inland);    // the sand is heaped against the photo
  vec2 grainRelief = texture2D(relief, ground * 1.35).xy * 2.0 - 1.0;
  vec3 normal = normalize(vec3(-slope + grainRelief * mix(0.30, 0.12, wetness), 1.0));
  vec3 sun = normalize(vec3(-0.66, 0.58, 0.60));
  float light = max(dot(normal, sun), 0.0) / sun.z;
  vec3 dry = pow(texture2D(colour, ground * 1.35).rgb, vec3(0.82)) * vec3(1.58, 1.86, 2.52);
  dry *= 0.95 + 0.12 * cloud(ground * 2.3);
  dry *= 0.90 + 0.20 * hash(floor(ground * size.y / 1.6));                 // the single grains of the sand
  float depth = texture2D(pressed, at).r * kept;
  vec3 sand = dry * (0.36 + 0.66 * light);
  sand *= mix(vec3(1.0), vec3(0.60, 0.54, 0.50), depth * 0.80);

  // 2. What the water left: dark wet sand that shines while the last film runs off, then dries from the top; foam that thins out; a line at the highest place.
  if (wave.y >= 0.0) {
    float film = exp(-wave.y / 2.2);
    float damp = 0.80 + 0.20 * exp(-wave.y / 5.0);
    vec3 wetSand = sand * vec3(0.62, 0.52, 0.42);
    float flow = cloud(vec2(ground.x * 4.0, ground.y * 9.0 + seconds * 0.35) + 0.8 * cloud(ground * 6.0));
    wetSand = mix(wetSand, vec3(0.82, 0.89, 0.92), film * (0.10 + 0.46 * smoothstep(0.38, 0.74, flow)));
    wetSand += 0.55 * film * pow(max(dot(normalize(normal * vec3(0.6, 0.6, 1.0)), normalize(sun + vec3(0.0, 0.0, 1.0))), 0.0), 60.0);
    sand = mix(sand, wetSand, damp * smoothstep(0.0, 0.022, wave.z + 0.012 * (cloud(ground * 26.0) - 0.4)));
    float rest = bubblePatch(ground, exp(-wave.y / 1.8)) * exp(-wave.y / 2.6);
    float line = smoothstep(0.012, 0.002, abs(wave.z - 0.006)) * smoothstep(0.34, 0.56, cloud(ground * 34.0)) * (0.35 + 0.65 * foamNet(ground * 120.0, 0.6)) * exp(-wave.y / 7.0);
    sand = mix(sand, vec3(0.985, 0.985, 0.965), clamp(0.88 * rest + 0.80 * line, 0.0, 1.0));
  }

  // 3. The wave itself: clear over the sand at its edge, green-blue where it is deep, a thick white lip in front and a torn net of foam behind it.
  if (wave.x > -0.03) {
    float isUp = waveTime < UP ? 1.0 : 0.0;
    sand *= 1.0 - 0.32 * smoothstep(-0.016, 0.0, wave.x) * (1.0 - smoothstep(-0.001, 0.002, wave.x));
    float in_ = smoothstep(-0.001, 0.003, wave.x);
    float thick = 1.0 - exp(-wave.x / 0.17);
    vec2 push = 0.010 * vec2(cloud(place * 9.0 + seconds * 0.5) - 0.5, cloud(place * 9.0 - seconds * 0.45 + 40.0) - 0.5) * smoothstep(0.0, 0.08, wave.x);
    vec3 bottom = pow(texture2D(colour, (ground + push) * 1.35).rgb, vec3(0.82)) * vec3(1.58, 1.86, 2.52) * vec3(0.72, 0.70, 0.68);
    vec3 water = mix(bottom * mix(vec3(1.0), vec3(0.62, 1.00, 1.04), smoothstep(0.0, 0.08, wave.x)), vec3(0.20, 0.60, 0.62), 0.84 * thick);
    // small waves on the water: their near sides are darker, their far sides hold the light of the sky
    vec2 moved = vec2(place.x * 1.0 + 0.05 * cloud(place * 5.0), place.y - 0.03 * seconds);
    float swell = cloud(moved * vec2(8.0, 26.0) + 0.4 * seconds) - cloud(moved * vec2(8.0, 26.0) + 0.4 * seconds + vec2(0.0, 0.35));
    water *= 1.0 + 1.1 * swell * (0.3 + 0.7 * thick);
    water += vec3(0.62, 0.70, 0.70) * smoothstep(0.16, 0.34, swell) * (0.25 + 0.75 * thick);
    float strength = mix(0.55, 1.0, isUp);
    float lip = smoothstep(0.010 + 0.030 * strength * cloud(place * 17.0 + seconds * 0.4), 0.002, wave.x);
    float churn = smoothstep(0.17 * strength + 0.05, 0.0, wave.x);
    float floating = foamPatch(place * vec2(1.0, mix(0.62, 0.85, isUp)) + vec2(0.0, 0.04 * seconds), 0.86 * churn + 0.30 * exp(-wave.x / 0.22));
    float white = clamp(max(lip, floating), 0.0, 1.0);
    vec3 foam = vec3(0.97, 0.99, 0.985) * (0.80 + 0.30 * cloud(place * vec2(46.0, 62.0) + 1.2 * cloud(place * 20.0)));
    sand = mix(sand, mix(water, foam, white), in_);
  }

  // 4. The photo behind the heap of sand, with the shadow the sand throws on it.
  vec3 seen = texture2D(photo, at).rgb * (1.0 - 0.42 * smoothstep(-0.018, 0.0, inland));
  gl_FragColor = vec4(mix(seen, sand, isSand), 1.0);
}`;

  // Night and day on one photo: `nightAbove` and `nightBelow` say how much night lies on each photo, `dawn` (0 to 1) lets the morning light climb over
  // the photo `below` from its lower edge, and `share` (0 to 1) draws a line of sunlight across the frame that leaves the photo `below` behind it.
  const DAWN = `${SHARED}
uniform sampler2D above, below;
uniform float share, dawn, nightAbove, nightBelow;
vec3 darken(vec3 day, float night) {
  float grey = dot(day, vec3(0.3, 0.59, 0.11));
  vec3 dark = mix(vec3(grey), day, 0.3) * vec3(0.34, 0.52, 0.86) + vec3(0.02, 0.05, 0.12);
  return mix(day, dark, night);
}
void main() {
  vec2 place = vec2(at.x * size.x / size.y, at.y);
  vec3 day = texture2D(below, at).rgb;
  float climbing = 4.0 * dawn * (1.0 - dawn);
  float front = -0.25 + dawn * 1.75;
  float lit = smoothstep(front + 0.10, front - 0.42, at.y + 0.10 * (cloud(place * 3.0 + seconds * 0.05) - 0.5));
  vec3 morning = day * mix(vec3(1.0), vec3(1.16, 0.98, 0.80), climbing) + climbing * vec3(0.10, 0.05, 0.01);
  vec3 colour = mix(darken(day, nightBelow), morning, nightBelow > 0.0 ? lit : 1.0);
  vec2 fromSun = at - vec2(0.5, -0.12 + 0.10 * dawn);
  float angle = atan(fromSun.x * size.x / size.y, fromSun.y);
  float rays = smoothstep(0.42, 0.85, noise(vec2(angle * 13.0 + 7.0, seconds * 0.25))) * smoothstep(1.15, 0.1, length(fromSun));
  float glow = exp(-pow(length(fromSun * vec2(0.62, 1.0)) / 0.34, 2.0));
  vec3 sunlight = (vec3(1.0, 0.66, 0.34) * glow * 0.75 + vec3(1.0, 0.82, 0.55) * rays * 0.30) * climbing * step(0.001, nightBelow);
  colour = 1.0 - (1.0 - clamp(colour, 0.0, 1.0)) * (1.0 - clamp(sunlight, 0.0, 1.0));

  float across = (at.x * 0.45 + at.y) / 1.45;
  float line = -0.22 + share * 1.44;
  vec3 before = darken(texture2D(above, at).rgb, nightAbove);
  colour = mix(before, colour, smoothstep(line + 0.035, line - 0.035, across));
  float beam = share < 1.0 ? exp(-pow((across - line) / 0.055, 2.0)) + 0.45 * exp(-pow((across - line) / 0.16, 2.0)) : 0.0;
  colour = 1.0 - (1.0 - colour) * (1.0 - clamp(vec3(1.0, 0.90, 0.68) * beam, 0.0, 1.0));
  gl_FragColor = vec4(colour, 1.0);
}`;

  // The graphics chip's canvas and its two drawings: `draw(name, {textures, values})` gives the canvas with the picture on it. `textures` names each
  // picture ({source, isStill, isTiled}); a still one is sent to the chip once, a tiled one repeats beyond its edges.
  function makeSea({width, height}) {
    const canvas = makeCanvas(width, height);
    const gl = canvas.getContext("webgl", {preserveDrawingBuffer: true, antialias: false});
    if (!gl) {
      throw new Error("The sea look needs WebGL, and this browser gives none.");
    }
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
    gl.pixelStorei(gl.UNPACK_FLIP_Y_WEBGL, true);
    const programDict = {};
    const buildProgram = (fragment) => {
      const program = gl.createProgram();
      for (const [kind, text] of [[gl.VERTEX_SHADER, VERTEX], [gl.FRAGMENT_SHADER, fragment]]) {
        const part = gl.createShader(kind);
        gl.shaderSource(part, text);
        gl.compileShader(part);
        if (!gl.getShaderParameter(part, gl.COMPILE_STATUS)) {
          throw new Error(`The sea look's drawing does not compile: ${gl.getShaderInfoLog(part)}`);
        }
        gl.attachShader(program, part);
      }
      gl.bindAttribLocation(program, 0, "corner");
      gl.linkProgram(program);

      return {program, textureDict: {}};
    };
    const fragmentDict = {beach: BEACH, dawn: DAWN};
    const sendTexture = (one, {source, isStill = false}, unit) => {
      gl.activeTexture(gl.TEXTURE0 + unit);
      gl.bindTexture(gl.TEXTURE_2D, one.texture);
      if (isStill && one.sent === source) {
        return;
      }
      gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGB, gl.RGB, gl.UNSIGNED_BYTE, source);
      one.sent = source;
    };

    return {canvas, draw: (name, {textures, values}) => {
      programDict[name] ??= buildProgram(fragmentDict[name]);
      const {program, textureDict} = programDict[name];
      gl.useProgram(program);
      gl.enableVertexAttribArray(0);
      gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
      Object.entries(textures).forEach(([key, picture], unit) => {
        if (!textureDict[key]) {
          textureDict[key] = {texture: gl.createTexture(), sent: null};
          gl.activeTexture(gl.TEXTURE0 + unit);
          gl.bindTexture(gl.TEXTURE_2D, textureDict[key].texture);
          const wrap = picture.isTiled ? gl.REPEAT : gl.CLAMP_TO_EDGE;
          for (const [setting, value] of [[gl.TEXTURE_WRAP_S, wrap], [gl.TEXTURE_WRAP_T, wrap], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) {
            gl.texParameteri(gl.TEXTURE_2D, setting, value);
          }
        }
        sendTexture(textureDict[key], picture, unit);
        gl.uniform1i(gl.getUniformLocation(program, key), unit);
      });
      gl.uniform2f(gl.getUniformLocation(program, "size"), width, height);
      Object.entries(values).forEach(([key, value]) => gl.uniform1f(gl.getUniformLocation(program, key), value));
      gl.drawArrays(gl.TRIANGLES, 0, 3);

      return canvas;
    }};
  }

  // The beach of a page: `draw({photo, press, shore, walkX, walkY, wave, time})` gives the canvas with sand, water and what is pressed in. `wave` is
  // {start, reach} or null, `press` a sheet of `makePress`, `photo` a canvas as large as the frame (left out: sand alone). The wave washes out what is
  // pressed in; with `isErasing` false the words came after it and stay.
  async function makeBeach({width, height}) {
    const sea = makeSea({width, height});
    const [colour, relief] = await Promise.all([loadImage(SAND_PICTURES.colour), loadImage(SAND_PICTURES.relief)]);
    const nothing = makeCanvas(2, 2);

    return {draw: ({photo = null, press, shore = ONLY_SAND, walkX = 0, walkY = 0, wave = null, isErasing = true, time}) => sea.draw("beach", {
      textures: {photo: {source: photo ?? nothing}, pressed: {source: press}, colour: {source: colour, isStill: true, isTiled: true}, relief: {source: relief, isStill: true, isTiled: true}},
      values: {seconds: time, shore, walkX, walkY, waveTime: wave && time >= wave.start ? time - wave.start : NO_WAVE, reach: wave?.reach ?? 0, erasing: isErasing ? 1 : 0},
    })};
  }

  // How high the water of a wave stands at a second, from the lower edge in shares of the frame's height: its highest point across the frame at most.
  const WAVE_LOBES = 0.08;                 // the wave's tongues reach this much further than its middle line
  const findWaterTop = (wave, time) => {
    const since = time - wave.start;
    if (since < 0 || since > WAVE_SECONDS.up + WAVE_SECONDS.down) {
      return 0;
    }
    const run = since < WAVE_SECONDS.up ? 1 - (1 - since / WAVE_SECONDS.up) ** 2 : 1 - ((since - WAVE_SECONDS.up) / WAVE_SECONDS.down) ** 1.7;

    return Math.max(0, -0.16 + (wave.reach + WAVE_LOBES + 0.16) * run);
  };

  // What is pressed into one frame of sand. `add` takes a small sheet (red the depth, blue the rim) with its place and the second it sinks in;
  // `paint(time)` gives the frame's sheet with all that stands at that second.
  function makePress({width, height}) {
    const sheet = makeCanvas(width, height);
    const context = sheet.getContext("2d");
    const partList = [];

    return {
      add: (part) => partList.push(part),
      paint: (time) => {
        Object.assign(context, {globalCompositeOperation: "source-over", globalAlpha: 1, fillStyle: "#000"});
        context.fillRect(0, 0, width, height);
        context.globalCompositeOperation = "lighter";
        for (const {picture, left, top, start} of partList) {
          const share = ease((time - start) / LETTER_SECONDS);
          if (share > 0) {
            context.globalAlpha = share;
            context.drawImage(picture, left, top);
          }
        }

        return sheet;
      },
    };
  }

  // A small sheet for `makePress` from a shape: `trace(context)` draws the shape's path or letter with the given style; `soft` blurs its walls.
  const PRESS_MARGIN = 26;
  function makePressPart({width, height, fill, rim, soft = 2}) {
    const sheet = makeCanvas(width + 2 * PRESS_MARGIN, height + 2 * PRESS_MARGIN);
    const context = sheet.getContext("2d");
    context.translate(PRESS_MARGIN, PRESS_MARGIN);
    Object.assign(context, {filter: "blur(4px)", strokeStyle: "#0000ff", fillStyle: "#0000ff", lineWidth: 13, lineJoin: "round", globalCompositeOperation: "lighter"});
    rim(context);
    Object.assign(context, {filter: `blur(${soft}px)`, fillStyle: "#ff0000", strokeStyle: "#ff0000"});
    fill(context);

    return sheet;
  }

  // The letters of a line (`makePressedLine`) pressed one after the other from `start` on, over `seconds`.
  function pressLetters({press, text, size, left, top, start, seconds}) {
    const measure = makeCanvas(1, 1).getContext("2d");
    measure.font = `${size}px "${FONT}"`;
    const {fontBoundingBoxAscent: up, fontBoundingBoxDescent: down} = measure.measureText("Ag");
    const base = (size * readRowShare(FONT) - up - down) / 2 + up;
    let at = left;
    [...text].forEach((letter, number) => {
      const wide = measure.measureText(letter).width;
      if (letter !== " ") {
        const write = (method) => (context) => { context.font = `${size}px "${FONT}"`; context[method](letter, 0, base); };
        press.add({picture: makePressPart({width: wide, height: size * readRowShare(FONT), fill: write("fillText"), rim: write("strokeText")}),
                   left: at - PRESS_MARGIN, top: top - PRESS_MARGIN, start: start + (seconds * number) / text.length});
      }
      at += wide;
    });
  }

  // One bare footprint, heel, sole and five toes, `length` pixels long, turned by `turn` (0: walking up); a left foot is the right one mirrored.
  const TOE_LIST = [[0.27, -0.885, 0.128], [0.045, -0.925, 0.086], [-0.125, -0.875, 0.076], [-0.275, -0.80, 0.068], [-0.400, -0.70, 0.060]];
  function makeFootprint({length, isLeft, turn}) {
    const room = Math.ceil(length * 1.35);
    const draw = (method) => (context) => {
      context.save();
      context.translate(room / 2, room / 2 + 0.30 * length);
      context.rotate(turn);
      context.scale((isLeft ? 1 : -1) * length * 0.60, length * 0.86);     // the big toe lies on the inner side
      context.lineWidth = 0.06;
      context.beginPath();
      context.moveTo(-0.02, 0.27);
      context.bezierCurveTo(0.17, 0.27, 0.19, 0.04, 0.13, -0.16);
      context.bezierCurveTo(0.10, -0.32, 0.36, -0.42, 0.37, -0.62);
      context.bezierCurveTo(0.36, -0.84, 0.02, -0.86, -0.22, -0.74);
      context.bezierCurveTo(-0.44, -0.62, -0.36, -0.38, -0.27, -0.18);
      context.bezierCurveTo(-0.21, -0.02, -0.24, 0.27, -0.02, 0.27);
      context.closePath();
      for (const [x, y, radius] of TOE_LIST) {
        context.moveTo(x + radius, y);
        context.ellipse(x, y, radius * 0.86, radius * 1.12, 0, 0, 2 * Math.PI);
      }
      context[method]();
      context.restore();
    };

    return {picture: makePressPart({width: room, height: room, fill: draw("fill"), rim: draw("stroke"), soft: 7}), half: room / 2 + PRESS_MARGIN};
  }

  // Two pictures taken off the page's own canvas, for a change between two photos: `take(context, drawTop, drawBelow)` gives {above, below}.
  function makeSheets({width, height}) {
    const above = makeCanvas(width, height);
    const below = makeCanvas(width, height);
    const copy = (sheet, context, drawPicture) => {
      drawPicture();
      sheet.getContext("2d").drawImage(context.canvas, 0, 0);
    };

    return {take: (context, drawTop, drawBelow) => {
      copy(above, context, drawTop);
      copy(below, context, drawBelow);

      return {above: {source: above}, below: {source: below}};
    }};
  }

  const loadFont = async () => {
    await document.fonts.ready;
    await document.fonts.load(`40px "${FONT}"`);

    return FONT;
  };
  const makeSeaLine = ({className = "", ...line}) => makeLine({...line, font: FONT, className: `is-sea ${className}`.trim()});
  // the unseen twin of a pressed line: it stands where the letters are pressed, so the checks read the words of the page
  const makePressedLine = (line) => makeLine({...line, font: FONT, className: "is-pressed"});

  // The look of a photo run (`PosterKit.definePhotoRun`) with the place and the year of an event
  const SEA_LOOK = {
    ...POSTER_LOOK,
    labelList: [{key: "place", px: LABEL_PX.place}, {key: "year", px: LABEL_PX.year, alonePx: LABEL_PX.yearAlone, className: "is-sun"}],
    firstShare: 1,
    loadFont,
    printPhoto: (canvas) => canvas,
    makeLine: makeSeaLine,
    makeGrain: null,
  };

  // The photo above a line of sand: it covers `areaHeight` of the page from the top, its chin at `lowestChin` or higher as far as its edges allow.
  function placeAboveShore({picture, width, areaHeight, lowestChin}) {
    const {image, faceList} = picture;
    const scale = Math.max(width / image.naturalWidth, areaHeight / image.naturalHeight);
    const middle = PhotoCameraKit.aimAtFaces({faceList, aim: {x: faceList[0] ? faceList[0].x + faceList[0].w / 2 : 0.5, y: 0.45},
                                              shown: {x: width / (image.naturalWidth * scale), y: areaHeight / (image.naturalHeight * scale)}});
    const place = PhotoCameraKit.placePhoto({photoWidth: image.naturalWidth, photoHeight: image.naturalHeight, scale, middleX: middle.x, middleY: middle.y, areaWidth: width, areaHeight});
    const chin = Math.max(0, ...faceList.map((face) => (face.y + face.h) * place.height));

    return {...place, top: chin ? clamp(Math.min(place.top, lowestChin - chin), areaHeight - place.height, 0) : place.top};
  }

  // The words of one place in the sand, one under the other from `top` on: the main one as large as `mostSize` and the room allow, on up to two lines, and
  // a smaller one. `wordDict` ({main, small}) holds {text, action, key}; each comes back with its unseen line, its place and its size. The words stand in
  // the middle of `wide` or, with `isCentred` false, at `left`.
  function layWords({room, wordDict, left, wide, top, bottom, mostSize, smallSize = 84, isCentred = true}) {
    const {main, small} = wordDict;
    const smallPx = main ? smallSize : 1.8 * smallSize;
    const smallHeight = small ? smallPx * readRowShare(FONT) + findLineGap(FONT, mostSize, smallPx) : 0;
    const wordList = [];
    let row = top;
    const lay = (word, size) => {
      const line = makePressedLine({parent: room, text: word.text, font: FONT, size, width: wide});
      const own = {...word, line, left: Math.round(isCentred ? left + (wide - line.width) / 2 : left), top: Math.round(row)};
      Object.assign(line.element.style, {left: `${own.left}px`, top: `${own.top}px`});
      wordList.push(own);
      row += line.height;
    };
    if (main) {
      const {lineList, size} = breakLargest({text: main.text, font: FONT, width: wide, height: bottom - top - smallHeight, mostLines: 2, mostSize});
      lineList.forEach((text) => lay({...main, text}, size));
      row += small ? findLineGap(FONT, size, smallPx) : 0;
    }
    if (small) {
      lay(small, smallPx);
    }

    return wordList;
  }

  // The page of a tool whose photographs lie on one long beach: the first one lies there, and at each `show` the camera goes on over the sand to the next
  // one. data[listKey]: [{id, src, aim, <main>, <small>}]; events: show, <main>, <small> (each names one photograph). `direction` is where the next one
  // lies ("up" or "right"); `hasSteps`: bare footprints walk ahead of the camera to it.
  const BORDER = 24;
  const TILT_LIST = [-0.034, 0.028, -0.022, 0.036];
  const PRESS_SECONDS = 1.1;               // a title is pressed in this long
  const WORDS = {top: 1232, mostSize: 150};
  const FOOT = {length: 196, stride: 226, side: 47, standsAt: 640, pathX: 946};   // in pixels; the walker stops beside the photograph
  function defineBeachRun({toolName, listKey, mainKey, smallKey, direction, hasSteps = false, print, travelSeconds, pushShare = 0.05}) {
    D2V.defineTemplate(async ({timeline, kit}) => {
      kit.keepWholeFrame();
      const {width, height} = kit.frame();
      const data = timeline.data;
      const sceneEnd = timeline.duration || Math.max(...timeline.animations.map((one) => one.end));
      await loadFont();
      const beach = await makeBeach({width, height});
      const room = document.getElementById("room");
      const canvas = Object.assign(document.getElementById("picture"), {width, height});
      const context = canvas.getContext("2d");
      const eventList = timeline.events.map((event) => ({event, start: kit.findEventStart(timeline, event)}));
      const findStart = (action, id) => eventList.find((entry) => entry.event.action === action && entry.event.targets[0] === id)?.start;

      // 1. The photographs in the order they are shown.
      const stopList = [];
      const inner = {width: print.width - 2 * BORDER, height: print.height - 2 * BORDER};
      for (const [index, photo] of data[listKey].entries()) {
        const start = index === 0 ? -travelSeconds : findStart("show", photo.id);
        if (start === undefined) {
          kit.sayNote(`The photograph "${photo.id}" is never shown: give it a "show" on the word it belongs to.`);
          continue;
        }
        const picture = await PosterKit.makePhoto({kit, data, src: photo.src, aim: photo.aim, ...inner, push: pushShare, printPhoto: () => {}});
        stopList.push({photo, index, start, picture, tilt: TILT_LIST[index % TILT_LIST.length], sheet: makeCanvas(width, height), photoSheet: makeCanvas(inner.width, inner.height), press: makePress({width, height})});
      }
      stopList.sort((one, other) => one.start - other.start);

      // 2. Where each photograph and its words lie, and the words pressed into the sand at their own events.
      stopList.forEach((stop, number) => {
        const {photo, index} = stop;
        Object.assign(stop, {number, end: number + 1 < stopList.length ? stopList[number + 1].start + travelSeconds : sceneEnd});
        stop.middleX = hasSteps ? 44 + print.width / 2 : width / 2;       // the footprints pass on the right of the photographs
        const words = hasSteps ? {left: SAFE.side, wide: print.width - SAFE.side + 20} : {left: SAFE.side, wide: width - 2 * SAFE.side};
        const read = (key) => (photo[key] === undefined ? null : {text: String(photo[key]), action: key, key});
        stop.wordList = layWords({room, wordDict: {main: read(mainKey), small: read(smallKey)}, ...words, top: WORDS.top, bottom: SAFE.bottom, mostSize: WORDS.mostSize, isCentred: !hasSteps});
        stop.wordList.forEach((word, row) => {
          kit.registerText(`${photo.id}:${word.key}:${row + 1}`, word.line.element);
          kit.markField(word.line.element, `${listKey}.${index}.${word.key}`, `${listKey}.${index}.${word.key}`);
          word.start = findStart(word.action, photo.id) ?? Infinity;
          pressLetters({press: stop.press, text: word.text, size: word.line.size, left: word.left, top: word.top, start: word.start, seconds: PRESS_SECONDS});
        });
      });

      // 3. The footprints: from beside one photograph to beside the next, each pressed as the walker comes past.
      if (hasSteps) {
        const random = makeRandom(77);
        let made = 0;
        stopList.forEach((stop, number) => {
          const before = stopList[number - 1];
          const way = before ? height : height - FOOT.standsAt;
          const count = Math.round(way / FOOT.stride);
          for (let step = 0; step < count; step += 1) {
            const share = (step + 1) / count;
            const isLeft = made % 2 === 0;
            made += 1;
            // no two steps are alike: each lies a little beside its place and turns a little its own way
            const place = {x: FOOT.pathX + (isLeft ? -1 : 1) * FOOT.side + 10 * (random() - 0.5), y: FOOT.standsAt + way * (1 - share) + 18 * (random() - 0.5)};
            const start = (before ? stop.start : 0) + (step / count) * travelSeconds * 1.05;
            const {picture, half} = makeFootprint({length: FOOT.length, isLeft, turn: (isLeft ? -0.10 : 0.10) + 0.08 * (random() - 0.5)});
            // a footprint near the frame's edge lies on both frames
            stop.press.add({picture, left: place.x - half, top: place.y - half, start});
            before?.press.add({picture, left: place.x - half, top: place.y - half - height, start});
          }
        });
      }

      // 4. Drawing one moment. The picture depends only on the time, so a seek to any second draws the same.
      const drawStop = (stop, time) => {
        const page = stop.sheet.getContext("2d");
        const walk = direction === "up" ? {walkY: stop.number} : {walkX: (stop.number * width) / height};
        page.drawImage(beach.draw({press: stop.press.paint(time), ...walk, time}), 0, 0);
        stop.picture.draw(stop.photoSheet.getContext("2d"), clamp((time - stop.start) / (stop.end - stop.start)));
        page.save();
        page.translate(stop.middleX, print.middleY);
        page.rotate(stop.tilt);
        Object.assign(page, {shadowColor: "rgba(52, 32, 16, 0.62)", shadowBlur: 30, shadowOffsetX: 15, shadowOffsetY: 17, fillStyle: "#fbf8f0"});
        page.fillRect(-print.width / 2, -print.height / 2, print.width, print.height);
        page.shadowColor = "transparent";
        page.drawImage(stop.photoSheet, -inner.width / 2, -inner.height / 2);
        page.restore();

        return stop.sheet;
      };
      const drawMoment = (time) => {
        const number = Math.max(0, stopList.findLastIndex((stop) => time >= stop.start));
        const stop = stopList[number];
        const before = stopList[number - 1];
        const share = clamp((time - stop.start) / travelSeconds);
        const gone = ease(share);
        if (before && share < 1) {
          const [x, y] = direction === "up" ? [0, gone * height] : [-gone * width, 0];
          context.drawImage(drawStop(before, time), Math.round(x), Math.round(y));
          context.drawImage(drawStop(stop, time), Math.round(direction === "up" ? 0 : x + width), Math.round(direction === "up" ? y - height : 0));
        } else {
          context.drawImage(drawStop(stop, time), 0, 0);
        }
        kit.markField(canvas, `${listKey}.${stop.index}`, `${listKey}.${stop.index}.src`);
        stopList.forEach((other) => other.wordList.forEach(({line, start}) => {
          line.setShown(other === stop && (share >= 1 || !before) ? (time - start) / PRESS_SECONDS * (PRESS_SECONDS / PRINT_SECONDS) : 0);
        }));
        window.seaState = {time, shown: stop.photo.id, share, tilt: stop.tilt, inner, faceBoxes: stop.picture.listFaceBoxes(clamp((time - stop.start) / (stop.end - stop.start))),
                           words: stop.wordList.map(({key, top, left, line}) => ({key, top, bottom: top + line.height, left, right: left + line.width}))};
      };
      kit.onSeek(drawMoment);
      drawMoment(0);

      // 5. The layout report looks at each photograph once the camera rests on it and at each word once it is pressed.
      for (const {event, start} of eventList) {
        kit.addLayoutMoment(event.animation, Math.min(sceneEnd - 0.1, start + (event.action === "show" ? travelSeconds : PRESS_SECONDS) + 0.1));
      }
    });
  }

  window.SeaKit = {FONT, SEA_LOOK, WAVE_SECONDS, loadFont, makeSea, makeBeach, makeSheets, makeSeaLine, makePressedLine, makePress, pressLetters, layWords, placeAboveShore, findWaterTop, defineBeachRun,
                   readRowShare: () => readRowShare(FONT)};
})();
