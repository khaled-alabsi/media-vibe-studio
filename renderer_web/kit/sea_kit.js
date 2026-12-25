// The sea-and-daylight look of a singer's video (`sea_shore`, `sea_wave`, `sea_dawn`, `sea_prints`, `sea_sand`): a photo lies like a beach seen from
// above, clear water runs over it and leaves the next one, words are pressed into pale sand, and a dawn turns a night into day. The water, the sand and
// the light are drawn by the graphics chip, one picture for one second, so a seek to any second draws the same. It is a look of `poster_kit.js`, whose
// page must load first: the photos, their faces, the places of the words and the run from one photo to the next come from there.
(function () {
  const {makeCanvas, makeLine, readRowShare, clamp, POSTER_LOOK} = PosterKit;
  const FONT = "Lilita One";
  const LABEL_PX = {place: 124, year: 124, yearAlone: 220};

  const VERTEX = "attribute vec2 corner; varying vec2 at; void main() { at = corner * 0.5 + 0.5; gl_Position = vec4(corner, 0.0, 1.0); }";
  // what the three drawings share: uneven ground, white lace with holes in it (foam) and the moving lines of sunlight under clear water.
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
float lace(vec2 p) {
  vec2 cell = floor(p), own = fract(p); float near = 8.0, next = 8.0;
  for (int down = -1; down <= 1; down++) for (int across = -1; across <= 1; across++) {
    vec2 step = vec2(across, down), spot = step + vec2(hash(cell + step), hash(cell + step + 71.0)) - own;
    float far = dot(spot, spot);
    if (far < near) { next = near; near = far; } else if (far < next) { next = far; }
  }
  return 1.0 - smoothstep(0.02, 0.16, sqrt(next) - sqrt(near));
}
float sunLines(vec2 p, float t) {
  vec2 spot = mod(p * 6.2831, 6.2831) - 250.0, bent = spot; float sum = 1.0;
  for (int turn = 0; turn < 5; turn++) {
    float own = (t + 23.0) * (1.0 - 3.5 / float(turn + 1));
    bent = spot + vec2(cos(own - bent.x) + sin(own + bent.y), sin(own - bent.y) + cos(own + bent.x));
    sum += 1.0 / length(vec2(spot.x / (sin(bent.x + own) / 0.005), spot.y / (cos(bent.y + own) / 0.005)));
  }
  return clamp(pow(abs(1.17 - pow(sum / 5.0, 1.4)), 8.0), 0.0, 1.0);
}
vec2 pullLace(vec2 p) { return p * vec2(1.0, 0.62) + 0.075 * vec2(cloud(p * 8.0 + 5.0), cloud(p * 8.0 + 60.0)) + 0.02 * vec2(cloud(p * 30.0), cloud(p * 30.0 + 8.0)); }
`;

  // One wave: it comes from the side `turn` names (0: the lower edge), covers the photo `above`, and runs back from the photo `below`. `share` runs from
  // 0 to 1; before and after, the water stands `restBefore` and `restAfter` of the frame's height deep in the picture (below 0: out of it).
  const WAVE = `${SHARED}
uniform sampler2D above, below;
uniform float share, turn, restBefore, restAfter;
void main() {
  vec2 place = vec2(at.x * size.x / size.y, at.y);
  float wide = size.x / size.y;
  vec2 way = vec2(sin(turn), cos(turn));
  float low = min(0.0, way.x * wide) + min(0.0, way.y), span = max(0.0, way.x * wide) + max(0.0, way.y) - low;
  float along = dot(place, way) - low, side = dot(place, vec2(way.y, -way.x)) + 3.0;
  bool isComing = share < 0.5;
  float run = isComing ? smoothstep(0.0, 1.0, share * 2.0) : 1.0 - smoothstep(0.0, 1.0, share * 2.0 - 1.0);
  float edge = mix(isComing ? restBefore : restAfter, span + 0.22, run) + 0.008 * sin(seconds * 1.4);
  edge += 0.055 * sin(side * 9.0 + 1.3 + seconds * 0.35) * (0.55 + 0.45 * run) + 0.09 * (cloud(vec2(side * 5.0, 3.0 + seconds * 0.16)) - 0.5) + 0.02 * (cloud(vec2(side * 24.0, seconds * 0.4)) - 0.5);
  float depth = edge - along;
  float wet = smoothstep(-0.001, 0.004, depth);

  vec2 push = 0.014 * smoothstep(0.0, 0.25, depth) * vec2(cloud(place * 7.0 + seconds * 0.5) - 0.5, cloud(place * 7.0 - seconds * 0.45 + 40.0) - 0.5) * 2.0;
  vec2 look = clamp(at + push, 0.0, 1.0);
  vec3 ground = isComing ? texture2D(above, look).rgb : texture2D(below, look).rgb;
  // the ground the wave has just left shines for a moment
  float left = isComing ? 0.0 : smoothstep(0.32, 0.0, -depth) * (1.0 - wet) * run;
  ground = mix(ground, ground * vec3(0.80, 0.90, 0.92) + 0.05, left * 0.75);

  vec3 shallow = vec3(0.36, 0.86, 0.83), deep = vec3(0.02, 0.56, 0.66);
  float thick = smoothstep(0.0, 0.55, depth);
  vec3 water = mix(shallow, deep, thick);
  // while the wave stands over the whole photo the photo is gone under it: there the one is changed for the other
  float hidden = smoothstep(0.03, 0.42, depth) * smoothstep(0.55, 1.0, run);
  vec3 under = mix(ground * mix(vec3(1.0), shallow * 1.12, 0.55 * smoothstep(0.0, 0.12, depth)), water, max(0.62 * thick, hidden));
  under += vec3(0.95, 1.0, 0.92) * (0.42 + 0.10 * thick) * sunLines(place * 2.1 + 0.25 * vec2(cloud(place * 3.0), cloud(place * 3.0 + 20.0)), seconds * 0.8) * smoothstep(0.02, 0.25, depth);
  vec3 colour = mix(ground, under, wet);

  colour *= 1.0 - 0.28 * smoothstep(0.022, 0.0, -depth) * (1.0 - wet);
  float lip = smoothstep(0.0, 0.005, depth) * smoothstep(0.035 + 0.03 * cloud(place * 14.0), 0.008, depth);
  float thin = smoothstep(0.34, 0.02, depth) * wet;
  vec2 pulled = pullLace(place);
  float torn = smoothstep(0.38, 0.66, cloud(place * vec2(9.0, 6.0) + vec2(0.0, seconds * 0.3)) + thin * 0.34);
  float web = max(lace(pulled * 30.0), 0.7 * lace(pulled * 58.0 + 11.0) * smoothstep(0.45, 0.62, cloud(place * 13.0))) * torn * thin;
  float bubbles = lace(place * 70.0) * smoothstep(0.12, 0.02, depth) * wet;
  float old = smoothstep(0.045, 0.0, abs(depth - 0.40 - 0.16 * cloud(vec2(side * 6.0, 8.0)))) * lace(pulled * 44.0) * smoothstep(0.42, 0.62, cloud(place * 9.0 + 3.0)) * run;
  colour = mix(colour, vec3(1.0, 1.0, 0.985), clamp(lip * 0.97 + web * 0.85 + bubbles * 0.5 + old * 0.7, 0.0, 1.0));
  gl_FragColor = vec4(colour, 1.0);
}`;

  // Pale sand in low morning sun with words pressed into it, and, above the waterline `shore` (from the lower edge, in shares of the height), a photo
  // whose lowest part lies under a thin sheet of clear water. `share` presses the letters one after the other; a `shore` of 2 is sand alone.
  // `chin` is where the lowest face ends, from the lower edge: foam and water stay under it.
  const SAND = `${SHARED}
uniform sampler2D photo, pressed;
uniform float share, shore, chin;
vec2 readPress(vec2 spot) {
  vec4 one = texture2D(pressed, spot);
  float come = smoothstep(one.g * 0.86, one.g * 0.86 + 0.14, share);
  return vec2(one.r, one.b) * come;
}
float readHeight(vec2 spot, vec2 place) {
  vec2 press = readPress(spot);
  return 0.0040 * noise(place * vec2(5.0, 11.0) + 0.6 * cloud(place * 4.0)) + 0.0004 * cloud(place * 150.0) + 0.0030 * press.y - 0.0105 * press.x * (0.92 + 0.16 * cloud(place * 60.0));
}
void main() {
  vec2 place = vec2(at.x * size.x / size.y, at.y);
  float wave = 0.022 * sin(place.x * 11.0 + 0.7) + 0.03 * (cloud(vec2(place.x * 6.0, 4.0)) - 0.5) + 0.006 * sin(seconds * 1.1 + place.x * 5.0);
  float inland = shore + wave - place.y;
  vec2 pixel = 1.4 / size;
  float here = readHeight(at, place);
  vec2 slope = vec2(readHeight(at + vec2(pixel.x, 0.0), place + vec2(pixel.x * size.x / size.y, 0.0)) - here, readHeight(at + vec2(0.0, pixel.y), place + vec2(0.0, pixel.y)) - here) / pixel.y;
  vec3 normal = normalize(vec3(-slope, 1.0));
  vec3 sun = normalize(vec3(-0.62, 0.66, 0.62));
  float light = max(dot(normal, sun), 0.0) / sun.z;
  vec2 press = readPress(at);
  float grain = hash(floor(at * size / 1.5));
  vec3 dry = mix(vec3(0.94, 0.87, 0.80), vec3(0.99, 0.95, 0.90), cloud(place * 5.0));
  dry *= 0.93 + 0.12 * grain; dry = mix(dry, vec3(0.45, 0.33, 0.24), 0.55 * step(0.987, grain)); dry = mix(dry, vec3(1.0), 0.6 * step(grain, 0.008));
  float damp = smoothstep(0.13 + 0.05 * cloud(vec2(place.x * 5.0, 2.0)), 0.0, inland);
  vec3 sand = dry * mix(vec3(1.0), vec3(0.70, 0.66, 0.64), damp) * (0.30 + 0.72 * light);
  sand = mix(sand, sand * vec3(0.52, 0.45, 0.42), press.x * 0.85);
  sand += damp * 0.10 * pow(max(dot(normal, normalize(sun + vec3(0.0, 0.0, 1.0))), 0.0), 40.0);

  float sea = -inland;
  float wet = smoothstep(chin, chin - 0.03, at.y);                          // nothing of the water reaches over the chin
  vec2 push = 0.010 * wet * smoothstep(0.16, 0.0, sea) * vec2(cloud(place * 9.0 + seconds * 0.4) - 0.5, cloud(place * 9.0 - seconds * 0.35 + 40.0) - 0.5) * 2.0;
  vec3 seen = texture2D(photo, clamp(at + push, 0.0, 1.0)).rgb;
  float over = wet * smoothstep(0.13, 0.02, sea);
  seen = mix(seen, seen * vec3(0.42, 0.80, 0.80) + vec3(0.02, 0.13, 0.14), over * 0.8);
  vec3 colour = mix(seen, sand, smoothstep(-0.001, 0.0015, inland));
  float lip = smoothstep(-0.003, 0.003, sea) * smoothstep(0.018 + 0.02 * cloud(place * 16.0), 0.004, sea);
  float web = wet * lace(pullLace(place) * 38.0) * smoothstep(0.11, 0.01, sea) * step(0.0, sea) * smoothstep(0.36, 0.62, cloud(place * vec2(9.0, 7.0)) + 0.16);
  colour *= 1.0 - 0.25 * smoothstep(0.012, 0.0, inland) * step(0.0, inland);
  colour = mix(colour, vec3(1.0, 1.0, 0.985), clamp(lip * 0.96 + web * 0.8, 0.0, 1.0));
  gl_FragColor = vec4(colour, 1.0);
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

  // The graphics chip's canvas and its three drawings: `draw(name, {textures, values})` gives the canvas with the picture on it. `textures` names each
  // picture ({source, isStill}); a still one is sent to the chip once.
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
    const fragmentDict = {wave: WAVE, sand: SAND, dawn: DAWN};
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
          for (const [setting, value] of [[gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE], [gl.TEXTURE_MIN_FILTER, gl.LINEAR]]) {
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

  // The words of a sand page as one picture the sand is pressed by: red holds the letters, green the turn each letter comes at (0 first, 1 last), blue the
  // rim of pushed-up sand. rowList: [{text, size, left, top}], `top` the upper edge of the row's box in the page.
  function pressRows({rowList, width, height}) {
    const total = Math.max(1, rowList.reduce((sum, row) => sum + row.text.length, 0));
    const paint = (drawLetter, ground = "#000") => {
      const context = makeCanvas(width, height).getContext("2d", {willReadFrequently: true});
      context.fillStyle = ground;
      context.fillRect(0, 0, width, height);
      let count = 0;
      for (const row of rowList) {
        context.font = `${row.size}px "${FONT}"`;
        const {fontBoundingBoxAscent: up, fontBoundingBoxDescent: down} = context.measureText("Ag");
        const base = row.top + (row.size * readRowShare(FONT) - up - down) / 2 + up;
        let {left} = row;
        for (const letter of row.text) {
          drawLetter(context, letter, left, base, count / total);
          left += context.measureText(letter).width;
          count += 1;
        }
      }

      return context.getImageData(0, 0, width, height);
    };
    const joined = paint((context, letter, left, base) => { Object.assign(context, {filter: "blur(1.8px)", fillStyle: "#fff"}); context.fillText(letter, left, base); });
    // outside the letters nothing comes before the end
    const turns = paint((context, letter, left, base, turn) => {
      const grey = Math.round(turn * 255);
      Object.assign(context, {strokeStyle: `rgb(${grey}, ${grey}, ${grey})`, fillStyle: `rgb(${grey}, ${grey}, ${grey})`, lineWidth: 24, lineJoin: "round"});
      context.strokeText(letter, left, base);
      context.fillText(letter, left, base);
    }, "#fff");
    const rims = paint((context, letter, left, base) => { Object.assign(context, {filter: "blur(4px)", strokeStyle: "#fff", lineWidth: 12, lineJoin: "round"}); context.strokeText(letter, left, base); });
    for (let at = 0; at < joined.data.length; at += 4) {
      joined.data[at + 1] = turns.data[at];
      joined.data[at + 2] = rims.data[at];
    }
    const sheet = makeCanvas(width, height);
    sheet.getContext("2d").putImageData(joined, 0, 0);

    return sheet;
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

  // The photo above a waterline: it covers `areaHeight` of the page from the top, its chin at `lowestChin` or higher as far as its edges allow.
  function placeAboveShore({picture, width, areaHeight, lowestChin}) {
    const {image, faceList} = picture;
    const scale = Math.max(width / image.naturalWidth, areaHeight / image.naturalHeight);
    const middle = PhotoCameraKit.aimAtFaces({faceList, aim: {x: faceList[0] ? faceList[0].x + faceList[0].w / 2 : 0.5, y: 0.45},
                                              shown: {x: width / (image.naturalWidth * scale), y: areaHeight / (image.naturalHeight * scale)}});
    const place = PhotoCameraKit.placePhoto({photoWidth: image.naturalWidth, photoHeight: image.naturalHeight, scale, middleX: middle.x, middleY: middle.y, areaWidth: width, areaHeight});
    const chin = Math.max(0, ...faceList.map((face) => (face.y + face.h) * place.height));

    return {...place, top: chin ? clamp(Math.min(place.top, lowestChin - chin), areaHeight - place.height, 0) : place.top};
  }

  window.SeaKit = {FONT, SEA_LOOK, loadFont, makeSea, makeSheets, makeSeaLine, makePressedLine, pressRows, placeAboveShore, readRowShare: () => readRowShare(FONT)};
})();
