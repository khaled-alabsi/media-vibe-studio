// The night train, for the tools of its look (`train_roles`, `train_photo`, `train_life`, `train_quote`, `train_farewell`): the filmed
// train between two stations, a photo as the station outside the window that a passing lamp lights, raindrops on the glass, the
// carriage's ceiling lamps mirrored in it, and the enamel signs. The films lie in assets/night-train/ and are drawn by
// scripts/night-train/; every picture of them is a key picture, so a page can stand at any second.
(function () {
  const FULL_TURN = Math.PI * 2;
  const FILM_FOLDER = "../../assets/night-train/";
  const FILM_RATE = 30;
  const RIDE_LIST = ["mills", "valley", "river", "palms", "city", "desert", "snow"];   // the countries between two stations; `tunnel` stands only before a death
  const LOAD_LIMIT_MS = 20000;
  const SEEK_LIMIT_MS = 5000;
  const SIGN_FACE = "Limelight";
  const QUOTE_FACE = "Playfair Display";
  const CREAM = "#f6ecd2";
  const NIGHT = "#060a16";
  const COME_SECONDS = 1.1;                // the station's light crosses the window in this long ...
  const ARRIVE_SECONDS = 1.7;              // ... and the glass is clear after this
  const LEAVE_SECONDS = 0.75;              // the light stays behind in this long when the train goes on
  const RIDE_SECONDS = 1.9;                // from the moment the train leaves to the next station's light
  const LEAST_STAY_SECONDS = 2.5;          // a photo stands at least this long before the train leaves it
  const SIGN_COME_SECONDS = 1.1;
  const SIGN_GO_SECONDS = 0.8;
  const LIGHT_EDGE_PX = 240;               // the soft edge of the station's light
  const ARRIVE_BLUR_PX = 30;
  const PUSH_IN_SHARE = 0.06;              // a photo is this much larger at its end than at its start
  const REST_MIDDLE = {x: 0.5, y: 0.42};   // the point of a photo that rests in the frame's middle, moved only to keep a face whole
  const SIGN_ROOM_PX = 24;                 // the room kept between a sign and a face
  const FACE_LOOK_COUNT = 6;               // at how many moments of a sign's stay its place is compared with the faces

  const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value));
  const mix = (from, to, share) => from + (to - from) * share;
  const findShare = (time, start, seconds) => clamp((time - start) / seconds);
  const smoothstep = (share) => {
    const value = clamp(share);

    return value * value * (3 - 2 * value);
  };
  const settle = (share) => 1 - (1 - clamp(share)) ** 3;   // comes fast and rests
  const hasten = (share) => clamp(share) ** 3;             // starts slowly and leaves fast
  const toPictureUrl = (source) => (source.startsWith("/") && location.protocol === "file:" ? `file://${source}` : source);
  const makeRandom = (seed) => () => {
    seed = (seed * 16807) % 2147483647;

    return seed / 2147483647;
  };
  function makeLayer(width, height) {
    const canvas = Object.assign(document.createElement("canvas"), {width, height});
    const context = canvas.getContext("2d");
    context.imageSmoothingQuality = "high";

    return {canvas, context};
  }

  // Load a picture's file, and give it back with its shape: {image, width, height}.
  async function loadPicture(source) {
    const image = new Image();
    image.src = toPictureUrl(source);
    await image.decode();

    return {image, width: image.naturalWidth, height: image.naturalHeight};
  }
  // The faces the program found on the photo `source` (`photo_faces` of the scene's data).
  const listFaces = (data, source) => (data.photo_faces || []).find((one) => one.src === source)?.faces || [];

  // ---- the films
  function waitForEvent(target, name, limitMs, message) {
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => reject(new Error(message)), limitMs);
      target.addEventListener(name, () => {
        clearTimeout(timer);
        resolve();
      }, {once: true});
    });
  }
  async function loadFilm(name) {
    const video = Object.assign(document.createElement("video"), {muted: true, playsInline: true, preload: "auto", src: `${FILM_FOLDER}${name}.mp4`});
    if (video.readyState < 2) {
      await waitForEvent(video, "loadeddata", LOAD_LIMIT_MS, `the night train's film ${name} did not load`);
    }

    return {name, video, pictureCount: Math.round(video.duration * FILM_RATE)};
  }
  // which picture of the film stands at this second of it: the last one stays
  const findPicture = (film, second) => clamp(Math.round(second * FILM_RATE), 0, film.pictureCount - 1);
  // Bring the film to its picture at `second`; the page draws it after the promise.
  async function seekFilm(film, second) {
    const middle = (findPicture(film, second) + 0.5) / FILM_RATE;
    if (Math.abs(film.video.currentTime - middle) < 0.001) {
      return;
    }
    const arrived = waitForEvent(film.video, "seeked", SEEK_LIMIT_MS, `the night train's film ${film.name} did not reach second ${second.toFixed(2)}`);
    film.video.currentTime = middle;
    await arrived;
  }
  // The film's picture over the whole frame, with a glow round every lamp in it.
  function drawFilm(context, film, width, height) {
    context.drawImage(film.video, 0, 0, width, height);
    context.save();
    context.globalCompositeOperation = "screen";
    context.globalAlpha = 0.55;
    context.filter = "brightness(0.62) contrast(3.2) blur(26px)";
    context.drawImage(film.video, 0, 0, width, height);
    context.restore();
  }

  // ---- the night outside where no film stands: a dark sky and far lights that pass
  const nightRandom = makeRandom(7);
  const farLightList = Array.from({length: 46}, () => ({x: nightRandom() * 2600, y: 0.4 + nightRandom() * 0.27, size: 3 + nightRandom() * 8, speed: 60 + nightRandom() * 170, isWarm: nightRandom() > 0.3}));
  function drawNight(context, width, height, time) {
    const sky = context.createLinearGradient(0, 0, 0, height);
    [[0, NIGHT], [0.5, "#101b33"], [0.66, "#1a2540"], [0.7, "#0a0f1c"], [1, "#04060c"]].forEach(([at, colour]) => sky.addColorStop(at, colour));
    context.fillStyle = sky;
    context.fillRect(0, 0, width, height);
    for (const light of farLightList) {
      const [x, y] = [((light.x - time * light.speed) % 2600 + 2600) % 2600 - 200, light.y * height];
      const glow = context.createRadialGradient(x, y, 0, x, y, light.size * 5);
      glow.addColorStop(0, light.isWarm ? "rgba(255,205,130,0.95)" : "rgba(190,215,255,0.8)");
      glow.addColorStop(0.25, light.isWarm ? "rgba(255,180,90,0.4)" : "rgba(150,190,255,0.3)");
      glow.addColorStop(1, "rgba(0,0,0,0)");
      context.fillStyle = glow;
      context.fillRect(x - light.size * 5, y - light.size * 5, light.size * 10, light.size * 10);
    }
  }

  // ---- the raindrops on the glass: few, uneven, a part of them in loose groups, one in ten running down. The glass of a drop only tints:
  // the photo in it is too faint and too blurred for a face to be read there
  const DROP_POINT_COUNT = 8;
  const DROP_BLUR_PX = 16;
  const DROP_PHOTO_SHARE = 0.4;
  function makeDrops(picture, width, height, seed) {
    const random = makeRandom(seed);
    random();
    const findBell = () => random() + random() + random() - 1.5;
    const groupList = Array.from({length: 3}, () => ({x: random() * width, y: random() * height, reach: 90 + random() * 260}));
    const dropList = Array.from({length: 34 + Math.floor(random() * 22)}, () => {
      const group = random() < 0.4 ? groupList[Math.floor(random() * groupList.length)] : null;
      const isRunning = random() < 0.1;

      return {x: group ? group.x + findBell() * group.reach : random() * width, y: group ? group.y + findBell() * group.reach * 1.5 : random() * height,
              radius: isRunning ? 11 + random() * 12 : 3.5 + random() ** 4.5 * 44, isRunning, speed: 110 + random() * 420, pace: 1.5 + random() * 2.5, leave: random(),
              tall: 0.85 + random() * 0.65, turn: (random() - 0.5) * 0.8, edgeList: Array.from({length: DROP_POINT_COUNT}, () => 0.88 + random() * 0.24)};
    });
    // the view as a drop shows it: small, upside down, blurred
    const {canvas, context} = makeLayer(120, 214);
    const scale = Math.max(120 / picture.width, 214 / picture.height);
    context.translate(120, 214);
    context.rotate(Math.PI);
    context.filter = `blur(${DROP_BLUR_PX}px)`;
    context.drawImage(picture.image, (120 - picture.width * scale) / 2, (214 - picture.height * scale) / 2, picture.width * scale, picture.height * scale);

    return {dropList, view: canvas};
  }
  function traceDrop(context, x, y, drop) {
    const turn = drop.isRunning ? 0 : drop.turn;
    const pointList = drop.edgeList.map((edge, number) => {
      const angle = number / DROP_POINT_COUNT * FULL_TURN;
      const [across, down] = [Math.cos(angle) * edge * drop.radius, Math.sin(angle) * edge * drop.radius * (drop.isRunning ? 1.5 : drop.tall)];

      return [x + across * Math.cos(turn) - down * Math.sin(turn), y + across * Math.sin(turn) + down * Math.cos(turn)];
    });
    const findMiddle = (number) => {
      const [one, other] = [pointList[number % DROP_POINT_COUNT], pointList[(number + 1) % DROP_POINT_COUNT]];

      return [(one[0] + other[0]) / 2, (one[1] + other[1]) / 2];
    };
    context.beginPath();
    context.moveTo(...findMiddle(0));
    for (let number = 1; number <= DROP_POINT_COUNT; number += 1) {
      context.quadraticCurveTo(...pointList[number % DROP_POINT_COUNT], ...findMiddle(number));
    }
    context.closePath();
  }
  // `wet` goes from 1 to 0 as the glass clears; `age` is the time since the station came.
  function drawDrops(context, {dropList, view}, wet, age) {
    for (const drop of dropList) {
      const alpha = clamp((wet - drop.leave * 0.8) / 0.2);
      if (alpha <= 0) {
        continue;
      }
      const ran = drop.isRunning ? drop.speed * (age + 1 + Math.sin(age * drop.pace) / drop.pace * 0.9) : 0;
      const y = drop.y * (drop.isRunning ? 0.7 : 1) + ran;
      const findWander = (at) => (drop.isRunning ? 11 * Math.sin(at / 83 + drop.leave * 9) + 5 * Math.sin(at / 31) : 0);
      const x = drop.x + findWander(y);
      const {radius} = drop;
      context.save();
      context.globalAlpha = alpha;
      const tail = Math.min(ran, 260);
      for (let back = radius; back < tail; back += 6) {
        const half = radius * 0.3 * (1 - back / tail);
        context.fillStyle = `rgba(215,228,245,${0.2 * (1 - back / tail)})`;
        context.fillRect(drop.x + findWander(y - back) - half, y - back, half * 2, 6);
      }
      traceDrop(context, x, y, drop);
      context.save();
      context.clip();
      context.globalAlpha = alpha * DROP_PHOTO_SHARE;
      context.drawImage(view, x - radius * 1.6, y - radius * 2.2, radius * 3.2, radius * 4.4);
      context.globalAlpha = alpha;
      const shade = context.createLinearGradient(x, y - radius, x, y + radius * 1.2);
      [[0, "rgba(0,0,0,0.42)"], [0.4, "rgba(0,0,0,0.05)"], [1, "rgba(255,255,255,0.3)"]].forEach(([at, colour]) => shade.addColorStop(at, colour));
      context.fillStyle = shade;
      context.fillRect(x - radius * 2, y - radius * 2, radius * 4, radius * 4);
      context.restore();
      context.fillStyle = "rgba(255,255,255,0.8)";
      context.beginPath();
      context.arc(x - radius * 0.3, y - radius * 0.45, Math.max(1.2, radius * 0.14), 0, FULL_TURN);
      context.fill();
      context.restore();
    }
  }

  // ---- the glass: the carriage's three ceiling lamps mirrored in it (`lampList`, each 0 to 1), and the window's dark edge
  function drawGlass(context, width, height, time, lampList = [1, 1, 1]) {
    lampList.forEach((lit, number) => {
      const [x, y] = [width * (0.231 + number * 0.269), 74 + 5 * Math.sin(time * 1.6 + number)];
      const glow = context.createRadialGradient(x, y, 0, x, y, 150);
      [[0, `rgba(255,226,170,${0.75 * lit})`], [0.16, `rgba(255,196,110,${0.34 * lit})`], [1, "rgba(255,180,90,0)"]].forEach(([at, colour]) => glow.addColorStop(at, colour));
      context.save();
      context.globalCompositeOperation = "screen";
      context.fillStyle = glow;
      context.fillRect(x - 150, y - 150, 300, 300);
      context.restore();
    });
    const shade = context.createRadialGradient(width / 2, height / 2, height * 0.323, width / 2, height / 2, height * 0.646);
    shade.addColorStop(0, "rgba(4,6,14,0)");
    shade.addColorStop(1, "rgba(4,6,14,0.72)");
    context.fillStyle = shade;
    context.fillRect(0, 0, width, height);
  }

  // ---- a photo that fills the window as the station outside
  // Prepare the photo of `source`: its shape, its faces, and where it stands in the frame at a share of its stay (`findPlace`).
  async function loadStation({kit, data, source, toolName, photoName, width, height}) {
    const picture = await loadPicture(source);
    const baseScale = kit.findCoverScale(picture.width, picture.height, width, height, source);
    const faceList = listFaces(data, source);
    const findShown = (scale) => ({x: Math.min(1, width / (picture.width * scale)), y: Math.min(1, height / (picture.height * scale))});
    const {to: middle} = PhotoCameraKit.holdFacesWhole({toolName, photoName, move: {from: REST_MIDDLE, to: REST_MIDDLE}, faceList,
                                                        wideShown: findShown(baseScale), closeShown: findShown(baseScale * (1 + PUSH_IN_SHARE))});
    const findPlace = (share) => PhotoCameraKit.placePhoto({photoWidth: picture.width, photoHeight: picture.height, scale: baseScale * (1 + PUSH_IN_SHARE * share),
                                                            middleX: middle.x, middleY: middle.y, areaWidth: width, areaHeight: height});

    return {...picture, faceList, findPlace};
  }
  const findFaceBoxes = (faceList, place) => faceList.map((face) => ({left: place.left + face.x * place.width, top: place.top + face.y * place.height,
                                                                     right: place.left + (face.x + face.w) * place.width, bottom: place.top + (face.y + face.h) * place.height}));

  // Draw one station over what already stands on the canvas: its light crosses the window from right to left as it comes (`came`, 0 to
  // 1) while the glass clears (`clear`), and once more as it stays behind (`left`). `layer` is a canvas of the frame's size to work on.
  function drawStation(context, layer, station, {place, came, clear, left}, width, height) {
    const {canvas, context: own} = layer;
    own.globalCompositeOperation = "source-over";
    own.clearRect(0, 0, width, height);
    own.filter = clear < 1 ? `blur(${(ARRIVE_BLUR_PX * (1 - clear)).toFixed(2)}px)` : "none";
    own.drawImage(station.image, place.left, place.top, place.width, place.height);
    own.filter = "none";
    if (came < 1 || left > 0) {
      const edge = mix(width + LIGHT_EDGE_PX, -LIGHT_EDGE_PX, left > 0 ? left : came);
      const mask = own.createLinearGradient(edge - LIGHT_EDGE_PX / 2, 0, edge + LIGHT_EDGE_PX / 2, 0);
      mask.addColorStop(0, left > 0 ? "#000" : "rgba(0,0,0,0)");
      mask.addColorStop(1, left > 0 ? "rgba(0,0,0,0)" : "#000");
      own.globalCompositeOperation = "destination-in";
      own.fillStyle = mask;
      own.fillRect(0, 0, width, height);
    }
    context.drawImage(canvas, 0, 0);
    // the platform's lamp that brings the light, or takes it along
    const passed = left > 0 ? left : came;
    if (passed > 0 && passed < 1) {
      const [x, y] = [mix(width + 420, -420, passed), height * 0.219];
      const lamp = context.createRadialGradient(x, y, 0, x, y, 760);
      [[0, "rgba(255,238,200,0.95)"], [0.07, "rgba(255,214,140,0.62)"], [0.35, "rgba(255,176,84,0.2)"], [1, "rgba(255,160,70,0)"]].forEach(([at, colour]) => lamp.addColorStop(at, colour));
      context.save();
      context.globalCompositeOperation = "screen";
      context.fillStyle = lamp;
      context.fillRect(0, 0, width, height);
      context.restore();
    }
  }

  // The journey past the stations of a scene. Each stop is {station, start} in time order, with `ride`, a film, where the train is seen on
  // its way to it: the stop before then leaves RIDE_SECONDS earlier. A stop with no `ride` follows the one before directly, in the light
  // of the next lamp. A first stop with a `ride` opens the scene on the train. The answer's `draw(time)` brings the films to their
  // pictures, draws the moment, and tells which stop stands there.
  function makeJourney({context, width, height, stopList, sceneEnd}) {
    const layer = makeLayer(width, height);
    stopList.forEach((stop, number) => {
      const next = stopList[number + 1];
      if (next?.ride && next.start - RIDE_SECONDS - stop.start < LEAST_STAY_SECONDS) {
        next.ride = null;                  // a photo seen this shortly is not left for a ride: the next one follows it directly
      }
      stop.leave = next?.ride ? next.start - RIDE_SECONDS : Infinity;
      stop.end = next ? next.start : sceneEnd;
      stop.rideStart = stop.ride ? (number > 0 ? stopList[number - 1].leave : stop.start - RIDE_SECONDS) : null;
    });
    const findState = (time) => {
      const number = stopList.reduce((found, stop, index) => (stop.start <= time ? index : found), -1);
      const stop = stopList[number] || null;
      const share = stop ? findShare(time, stop.start, Math.max(0.1, Math.min(stop.leave + LEAVE_SECONDS, stop.end + COME_SECONDS) - stop.start)) : 0;
      const left = stop ? smoothstep(findShare(time, stop.leave, LEAVE_SECONDS)) : 0;

      return {number, stop, next: stopList[number + 1] || null, came: stop ? smoothstep(findShare(time, stop.start, COME_SECONDS)) : 0, left,
              clear: stop ? smoothstep(findShare(time, stop.start + 0.25, ARRIVE_SECONDS - 0.25)) : 0, place: stop ? stop.station.findPlace(share) : null};
    };
    // the stop whose film is seen now: the next one's when the train has left, this one's while its light still comes in
    const findRidden = ({stop, next, came, left}) => {
      if (!stop || left > 0) {
        return next?.ride ? next : null;
      }

      return came < 1 && stop.ride ? stop : null;
    };
    const drawUnder = (state, ridden, time) => {
      const before = stopList[state.number - 1];
      if (ridden) {
        drawFilm(context, ridden.ride, width, height);
      } else if (state.came < 1 && before && before.leave === Infinity) {
        const place = before.station.findPlace(1);
        context.drawImage(before.station.image, place.left, place.top, place.width, place.height);
      } else {
        drawNight(context, width, height, time);
      }
    };

    return {
      findState,
      async draw(time) {
        const state = findState(time);
        const ridden = findRidden(state);
        if (ridden) {
          await seekFilm(ridden.ride, time - ridden.rideStart);
        }
        context.setTransform(1, 0, 0, 1, 0, 0);
        context.globalAlpha = 1;
        context.globalCompositeOperation = "source-over";
        if (state.came < 1 || state.left > 0) {
          drawUnder(state, ridden, time);
        }
        if (state.stop) {
          drawStation(context, layer, state.stop.station, state, width, height);
        }

        return {...state, rideName: ridden ? ridden.ride.name : null, inside: state.stop ? state.came * (1 - state.left) : 0};
      }};
  }

  // Choose a film for each stop that needs one: the one it names, else the next of the list no stop of the scene uses.
  async function loadRides(stopList, needsRide) {
    const usedList = stopList.map((stop) => stop.rideName).filter(Boolean);
    const freeList = RIDE_LIST.filter((name) => !usedList.includes(name));
    for (const [number, stop] of stopList.entries()) {
      const name = stop.rideName || (needsRide(stop, number) ? freeList.shift() : null);
      stop.ride = name ? await loadFilm(name) : null;
    }
  }

  // ---- the enamel signs
  // A sign in letters of `sizePx`, or in the largest smaller ones with which it is at most `mostWidth` wide.
  function makeSign(parent, text, sizePx, mostWidth) {
    const element = Object.assign(document.createElement("div"), {className: "train-sign", textContent: text});
    parent.append(element);
    let size = sizePx;
    element.style.fontSize = `${size}px`;
    while (element.offsetWidth > mostWidth && size > 24) {
      size -= 2;
      element.style.fontSize = `${size}px`;
    }

    return element;
  }
  // The sign at its moment: it runs in from the right with the train's last metres and leaves to the left with its first ones.
  function placeSign(element, {left, top, come, go, width}) {
    const shift = (1 - settle(come)) * width - hasten(go) * width * 1.1;
    element.style.visibility = come > 0 && go < 1 ? "visible" : "hidden";
    element.style.transform = `translate(${left + shift}px, ${top}px)`;
  }
  // The first height of `topList` at which a box of this size lies on no face of the station while it stands from `from` to `until`;
  // undefined when there is none. `findPlaceAt(time)` gives the photo's place.
  function findFreeTop({station, findPlaceAt, from, until, box, topList}) {
    const isOnFace = (top) => Array.from({length: FACE_LOOK_COUNT}, (_, number) => mix(from, until, number / (FACE_LOOK_COUNT - 1)))
      .some((time) => findFaceBoxes(station.faceList, findPlaceAt(time)).some((face) => face.left < box.left + box.width + SIGN_ROOM_PX && face.right > box.left - SIGN_ROOM_PX
        && face.top < top + box.height + SIGN_ROOM_PX && face.bottom > top - SIGN_ROOM_PX));

    return topList.find((top) => !isOnFace(top));
  }

  // the letters are there before anything is measured
  async function loadLetters() {
    await Promise.all([document.fonts.load(`100px "${SIGN_FACE}"`), document.fonts.load(`700 100px "${QUOTE_FACE}"`)]);
  }

  window.TrainKit = {RIDE_LIST, FILM_RATE, SIGN_FACE, QUOTE_FACE, CREAM, NIGHT, COME_SECONDS, ARRIVE_SECONDS, LEAVE_SECONDS, RIDE_SECONDS, SIGN_COME_SECONDS, SIGN_GO_SECONDS, REST_MIDDLE,
                     clamp, mix, findShare, smoothstep, settle, hasten, makeLayer, loadPicture, listFaces, loadFilm, findPicture, seekFilm, drawFilm, drawNight, makeDrops, drawDrops,
                     drawGlass, loadStation, findFaceBoxes, drawStation, makeJourney, loadRides, makeSign, placeSign, findFreeTop, loadLetters};
})();
