// The camera over one photo, for the templates that move through a photo as if it were filmed (`spotlight_photo`, `footage_mix`):
// where the photo stands in an area for a scale and a wanted middle, never so far that its edge shows, and the even-paced
// glide a footage move uses, which never stands still at its ends.
(function () {
  const clamp = (value, low, high) => Math.min(high, Math.max(low, value));
  const smoothstep = (share) => {
    const value = clamp(share, 0, 1);
    return value * value * (3 - 2 * value);
  };

  // The photo's place on one axis: the wanted middle (`middleShare` of the photo) in the area's middle, held back so the
  // photo's edge never shows when it is larger than the area; a photo smaller than the area stands in its middle.
  function placeAxis(areaSize, shownSize, middleShare) {
    const wanted = areaSize / 2 - middleShare * shownSize;
    return shownSize >= areaSize ? clamp(wanted, areaSize - shownSize, 0) : (areaSize - shownSize) / 2;
  }

  // The photo of `photoWidth` x `photoHeight` drawn at `scale` screen pixels per photo pixel, its point (`middleX`, `middleY`,
  // shares of the photo) brought as near the area's middle as its edges allow: {left, top, width, height} in the area's pixels.
  function placePhoto({photoWidth, photoHeight, scale, middleX, middleY, areaWidth, areaHeight}) {
    const width = photoWidth * scale;
    const height = photoHeight * scale;
    return {left: placeAxis(areaWidth, width, middleX), top: placeAxis(areaHeight, height, middleY), width, height};
  }

  // The photo's place on the way from one view to another: `share` of the way from `fromPlace` to `toPlace` (each {left, top, width,
  // height}). Every point of the photo travels in a straight line, and between two places that cover an area the photo covers it too.
  // Never mix a zoom and a middle apart and place the photo with them: held at its edge, a part then goes down first and up after.
  function mixPlaces(fromPlace, toPlace, share) {
    const mix = (key) => fromPlace[key] + (toPlace[key] - fromPlace[key]) * share;

    return {left: mix("left"), top: mix("top"), width: mix("width"), height: mix("height")};
  }

  // The scale a photo is drawn at so the chin of its `face` can stand at `lowestChinY` of the area or higher, for a board or a bar under
  // the face: `scale` when that is enough, else as much closer as it takes, at most `mostScale` and never so close that the head with
  // its hair is wider or taller than its room. A photo that cannot be brought that far keeps its chin lower: the tool looks at the place.
  function findScaleForChin({photoWidth, photoHeight, scale, mostScale, face, lowestChinY, areaWidth, areaHeight}) {
    const underChin = Math.max(1 - (face.y + face.h), 0.001);
    const neededScale = (areaHeight - lowestChinY) / (underChin * photoHeight);
    const headScale = Math.min(areaWidth / ((1 + 2 * FACE_SIDE_ROOM_SHARE) * face.w * photoWidth), lowestChinY / ((1 + HAIR_ROOM_SHARE) * face.h * photoHeight));

    return Math.max(scale, Math.min(neededScale, mostScale, headScale));
  }

  // `placePhoto` with the face's middle in the area's middle from left to right, moved up as far as the chin at `lowestChinY` asks and
  // the photo's lower edge allows.
  function placeWithChinAbove({photoWidth, photoHeight, scale, face, lowestChinY, areaWidth, areaHeight}) {
    const place = placePhoto({photoWidth, photoHeight, scale, middleX: face.x + face.w / 2, middleY: 0.5, areaWidth, areaHeight});
    const top = Math.min(place.top, Math.max(areaHeight - place.height, lowestChinY - (face.y + face.h) * place.height));

    return {...place, top};
  }

  // In the studio the photo of an opening (`src`) is pulled to a side, as far as it still fills the area: another point of it, `face.x`, then
  // stands in the middle. Up and down it stays where the chin asks. `readPlace()` gives the photo's place on the screen now, `draw(face)`
  // draws the moment on the screen with another face box.
  const LEAST_PULL_PX = 2;                 // a pull shorter than this is a click
  function pullPhotoSideways({kit, face, areaWidth, readPlace, draw}) {
    kit.setDragFilter(/^src$/);
    kit.onDrag((field, move) => {
      const place = readPlace();
      const left = clamp(place.left + move.dx, areaWidth - place.width, 0);
      if (Math.abs(move.dx) < LEAST_PULL_PX && Math.abs(move.dy) >= LEAST_PULL_PX) {
        return {note: "The photo moves to the sides only: its height follows the face"};
      }
      if (Math.abs(left - place.left) < LEAST_PULL_PX) {
        return {note: "The photo cannot move further to that side: it fills the picture"};
      }

      return {"face.x": Math.round(clamp((areaWidth / 2 - left) / place.width - face.w / 2, 0, 1 - face.w) * 1000) / 1000};
    }, (field, values) => {
      draw(values?.["face.x"] === undefined ? face : {...face, x: values["face.x"]});

      return true;
    });
  }

  // A footage move's share of its way at `share` of its time: half an even pace, half eased, so it starts and ends gently but
  // never stops; a camera that eases to a full stop reads as a still photo.
  function glideEvenly(share) {
    const value = clamp(share, 0, 1);
    return 0.5 * value + 0.5 * smoothstep(value);
  }

  const HAIR_ROOM_SHARE = 0.6;             // the room kept above a found face, as a share of the face's height
  const CHIN_ROOM_SHARE = 0.3;             // and below it
  const FACE_SIDE_ROOM_SHARE = 0.3;        // and at each side, as a share of its width

  const ROOM_STEP_LIST = [1, 0.75, 0.5, 0.25, 0]; // the shares of that room tried in turn when the frame cannot hold all of it

  // A face's box with its room (`roomShare` of it), in shares of the photo, cut to the photo's edges; for several faces, the
  // box round all of them.
  function findRoomBox(faceList, roomShare = 1) {
    const left = Math.max(0, Math.min(...faceList.map((face) => face.x - roomShare * FACE_SIDE_ROOM_SHARE * face.w)));
    const top = Math.max(0, Math.min(...faceList.map((face) => face.y - roomShare * HAIR_ROOM_SHARE * face.h)));
    const right = Math.min(1, Math.max(...faceList.map((face) => face.x + face.w * (1 + roomShare * FACE_SIDE_ROOM_SHARE))));
    const bottom = Math.min(1, Math.max(...faceList.map((face) => face.y + face.h * (1 + roomShare * CHIN_ROOM_SHARE))));

    return {left, top, right, bottom};
  }

  // The face of `faceList` nearest the point the plan aims the camera at (`move.from`): the one kept whole when not all fit.
  function findAimedFace(faceList, move) {
    const distanceToAim = (face) => Math.hypot(face.x + face.w / 2 - move.from.x, face.y + face.h / 2 - move.from.y);
    return faceList.reduce((found, face) => (distanceToAim(face) < distanceToAim(found) ? face : found));
  }

  // How much larger than just filling its frame a photo can be drawn (at most `wantedZoom`, at least 1) so the face its camera
  // is aimed at, with room for hair and chin, still fits at the end of a push in of `pushInShare`; `coverShown` is the share
  // of the photo ({x, y}) the frame shows when the photo just fills it. A close portrait is drawn less enlarged instead of
  // being refused.
  function findZoomThatHoldsFace({faceList, move, coverShown, wantedZoom, pushInShare}) {
    if (faceList.length === 0) {
      return wantedZoom;
    }
    const box = findRoomBox([findAimedFace(faceList, move)]);
    const fittingZoom = Math.min(coverShown.x / ((box.right - box.left) * (1 + pushInShare)),
                                 coverShown.y / ((box.bottom - box.top) * (1 + pushInShare)));

    return clamp(fittingZoom, 1, wantedZoom);
  }

  const RAISED_HAIR_SHARE = 0.25;          // a photo moved up for the subtitles keeps this share of the hair's room over each face

  // The share of an area, `areaHeight` high from the row `areaTop` of the frame, that the subtitles drawn into the picture cover: 0 when
  // the video draws none. `band` is the page kit's `findFilmBand(0)`.
  function findCoveredShare({band, areaTop, areaHeight}) {
    return band.hasCaptionStrip ? clamp((areaTop + areaHeight - (band.top + band.height)) / areaHeight, 0, 1) : 0;
  }

  // The middle of the camera down the photo, `middleY`, moved on down the photo (so the photo goes up on the screen) until every chin of
  // `faceList` stands above the lowest `coveredShare` of the area, never so far that a forehead with a little hair leaves the area at its
  // top; `shownY` is the share of the photo's height the area shows.
  function raiseFacesAbove({middleY, faceList, shownY, coveredShare}) {
    if (coveredShare === 0 || faceList.length === 0) {
      return middleY;
    }
    const neededY = findRoomBox(faceList, 0).bottom - shownY * (0.5 - coveredShare);
    const mostY = findRoomBox(faceList, RAISED_HAIR_SHARE).top + shownY / 2;

    return Math.max(middleY, Math.min(neededY, mostY));
  }

  // The camera's middle points of one photo's move (`from`, `to`, shares of the photo) moved as little as needed so no face is
  // ever cut by the frame while the camera travels and pushes in: every face whole when the frame holds them all; else the
  // face nearest the point the plan aims the camera at (`move.from`) whole, and each other face whole or wholly out, so the
  // plan, never a face's size, decides whose face is shown. `wideShown` and `closeShown` are the shares of the photo the
  // frame shows at the move's start and end ({x, y}); the kept faces stand above the lowest `coveredShare` of the frame, where drawn-in
  // subtitles lie, as far as `raiseFacesAbove` can. When no such place exists, {problem} says why, for a person to read.
  function findFaceHold({move, faceList, wideShown, closeShown, coveredShare = 0}) {
    if (faceList.length === 0) {
      return {from: move.from, to: move.to};
    }
    // 0. The room round the kept face: all of it when the frame holds it, else narrowed step by step down to the bare face, so
    //    a close portrait is drawn with less room instead of being refused.
    const isHeld = (box) => box.right - box.left <= closeShown.x && box.bottom - box.top <= closeShown.y;
    const aimed = findAimedFace(faceList, move);
    const roomShare = ROOM_STEP_LIST.find((share) => isHeld(findRoomBox([aimed], share))) ?? 0;
    const allBox = findRoomBox(faceList, roomShare);
    const aimedBox = findRoomBox([aimed], roomShare);
    const isAllHeld = isHeld(allBox);
    const keptBox = isAllHeld ? allBox : aimedBox;
    if (!isHeld(keptBox)) {
      const isTooWide = keptBox.right - keptBox.left > closeShown.x;
      const side = isTooWide ? "width" : "height";
      const faceShare = isTooWide ? keptBox.right - keptBox.left : keptBox.bottom - keptBox.top;
      return {problem: `the face its camera is aimed at, even with no room round it, is ${Math.round(100 * faceShare)}% `
                       + `of the photo's ${side} and the frame shows ${Math.round(100 * (isTooWide ? closeShown.x : closeShown.y))}% of it, so the face would be cut; choose a photo where `
                       + "the face is smaller, or show this one with a tool that draws a photo whole"};
    }
    // 1. Across: the kept box whole, then each face left out of it either whole or wholly out, which splits the room into
    //    parts. On a crowd no place may keep every face with all its room, so the room round every face narrows step by step
    //    (as it did for the kept face) until a place exists.
    const findPartList = (share) => {
      const shareKeptBox = findRoomBox(isAllHeld ? faceList : [aimed], share);
      let partList = [[shareKeptBox.right - closeShown.x / 2, shareKeptBox.left + closeShown.x / 2]];
      for (const face of isAllHeld ? [] : faceList.filter((one) => one !== aimed)) {
        const box = findRoomBox([face], share);
        const wholeFrom = box.right - closeShown.x / 2;
        const wholeTo = box.left + closeShown.x / 2;
        const outLeft = box.left - wideShown.x / 2;
        const outRight = box.right + wideShown.x / 2;
        const allowedList = [[-Infinity, outLeft], [outRight, Infinity]].concat(wholeFrom <= wholeTo ? [[wholeFrom, wholeTo]] : []);
        partList = partList.flatMap(([low, high]) => allowedList.map(([from, to]) => [Math.max(low, from), Math.min(high, to)]))
          .filter(([low, high]) => low <= high);
      }
      return {shareKeptBox, partList};
    };
    const fittingShare = ROOM_STEP_LIST.filter((share) => share <= roomShare).find((share) => findPartList(share).partList.length > 0);
    if (fittingShare === undefined) {
      return {problem: `its ${faceList.length} faces stand so that no place of the frame shows the face its camera is `
                       + "aimed at whole while every other face is whole or wholly out; aim the camera at another face, or choose a photo "
                       + "with fewer faces round it"};
    }
    const {shareKeptBox, partList} = findPartList(fittingShare);
    // 2. Down the photo: the kept box whole, its chins above the subtitles.
    const lowY = shareKeptBox.bottom - closeShown.y / 2;
    const highY = shareKeptBox.top + closeShown.y / 2;
    const keptFaceList = isAllHeld ? faceList : [aimed];
    // every face of the photo above the subtitles when one place does it, else the kept ones alone
    const findY = (wantedY) => {
      const middleY = clamp(wantedY, lowY, highY);
      const allRaisedY = raiseFacesAbove({middleY, faceList, shownY: closeShown.y, coveredShare});
      const isAllAbove = findRoomBox(faceList, 0).bottom - closeShown.y * (0.5 - coveredShare) <= allRaisedY;

      return isAllAbove ? allRaisedY : raiseFacesAbove({middleY, faceList: keptFaceList, shownY: closeShown.y, coveredShare});
    };
    // 3. Both points in the one part nearest the wanted start, so the travel between them never crosses a cut face.
    const nearestOf = (value) => partList.reduce((found, part) => {
      const distance = Math.abs(clamp(value, part[0], part[1]) - value);
      return !found || distance < found.distance ? {part, distance} : found;
    }, null).part;
    const part = nearestOf(move.from.x);
    const hold = (point) => ({x: clamp(point.x, part[0], part[1]), y: findY(point.y)});

    return {from: hold(move.from), to: hold(move.to)};
  }

  // `findFaceHold` for a tool that moves its camera: a photo whose kept face the frame cannot hold whole is refused by name,
  // `toolName` and `photoName` saying which.
  function holdFacesWhole({toolName, photoName, move, faceList, wideShown, closeShown, coveredShare = 0}) {
    const {from, to, problem} = findFaceHold({move, faceList, wideShown, closeShown, coveredShare});
    if (problem) {
      throw new Error(`${toolName}: ${photoName}: ${problem}`);
    }

    return {from, to};
  }

  // The point ({x, y}, shares of the photo) a tool that only fills its frame with a photo puts in the frame's middle, as near
  // the wanted point `aim` as whole faces allow; `shown` is the share of the photo the frame shows ({x, y}) when it is closest.
  // It never refuses a photo: when no place holds the face whole, the face's own middle is the point.
  function aimAtFaces({faceList, aim, shown}) {
    const move = {from: aim, to: aim};
    const {from, problem} = findFaceHold({move, faceList, wideShown: shown, closeShown: shown});
    if (!problem) {
      return from;
    }
    const face = findAimedFace(faceList, move);

    return {x: face.x + face.w / 2, y: face.y + face.h / 2};
  }

  window.PhotoCameraKit = {placeAxis, placePhoto, mixPlaces, findScaleForChin, placeWithChinAbove, pullPhotoSideways, glideEvenly, holdFacesWhole, aimAtFaces, findZoomThatHoldsFace,
                           findCoveredShare, raiseFacesAbove, ROOM_STEP_LIST};
})();
