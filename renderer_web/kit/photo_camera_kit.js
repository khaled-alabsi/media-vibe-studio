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

  // A footage move's share of its way at `share` of its time: half an even pace, half eased, so it starts and ends gently but
  // never stops; a camera that eases to a full stop reads as a still photo.
  function glideEvenly(share) {
    const value = clamp(share, 0, 1);
    return 0.5 * value + 0.5 * smoothstep(value);
  }

  const HAIR_ROOM_SHARE = 0.6;             // the room kept above a found face, as a share of the face's height
  const CHIN_ROOM_SHARE = 0.3;             // and below it
  const FACE_SIDE_ROOM_SHARE = 0.3;        // and at each side, as a share of its width

  // A face's box with its room, in shares of the photo, cut to the photo's edges; for several faces, the box round all of them.
  function findRoomBox(faceList) {
    const left = Math.max(0, Math.min(...faceList.map((face) => face.x - FACE_SIDE_ROOM_SHARE * face.w)));
    const top = Math.max(0, Math.min(...faceList.map((face) => face.y - HAIR_ROOM_SHARE * face.h)));
    const right = Math.min(1, Math.max(...faceList.map((face) => face.x + face.w * (1 + FACE_SIDE_ROOM_SHARE))));
    const bottom = Math.min(1, Math.max(...faceList.map((face) => face.y + face.h * (1 + CHIN_ROOM_SHARE))));

    return {left, top, right, bottom};
  }

  // The camera's middle points of one photo's move (`from`, `to`, shares of the photo) moved as little as needed so no face is
  // ever cut by the frame while the camera travels and pushes in: every face whole when the frame holds them all; else the
  // largest whole and each other face whole or wholly out. `wideShown` and `closeShown` are the shares of the photo the frame
  // shows at the move's start and end ({x, y}). A photo whose largest face the frame cannot hold whole is refused by name,
  // `toolName` and `photoName` saying which.
  function holdFacesWhole({toolName, photoName, move, faceList, wideShown, closeShown}) {
    if (faceList.length === 0) {
      return {from: move.from, to: move.to};
    }
    const allBox = findRoomBox(faceList);
    const largest = faceList.reduce((found, face) => (face.w * face.h > found.w * found.h ? face : found));
    const largestBox = findRoomBox([largest]);
    const isAllHeld = allBox.right - allBox.left <= closeShown.x && allBox.bottom - allBox.top <= closeShown.y;
    const keptBox = isAllHeld ? allBox : largestBox;
    if (keptBox.right - keptBox.left > closeShown.x || keptBox.bottom - keptBox.top > closeShown.y) {
      throw new Error(`${toolName}: ${photoName}: its largest face, with room for hair and chin, is ${Math.round(100 * (keptBox.right - keptBox.left))}% `
                      + `of the photo's width and the frame shows ${Math.round(100 * closeShown.x)}% of it, so the face would be cut; choose a photo where `
                      + "the face is smaller, or show this one with a tool that draws a photo whole");
    }
    // 1. Down the photo: the kept box whole.
    const lowY = keptBox.bottom - closeShown.y / 2;
    const highY = keptBox.top + closeShown.y / 2;
    // 2. Across: the kept box whole, then each face left out of it either whole or wholly out, which splits the room into parts.
    let partList = [[keptBox.right - closeShown.x / 2, keptBox.left + closeShown.x / 2]];
    for (const face of isAllHeld ? [] : faceList.filter((one) => one !== largest)) {
      const box = findRoomBox([face]);
      const wholeFrom = box.right - closeShown.x / 2;
      const wholeTo = box.left + closeShown.x / 2;
      const outLeft = box.left - wideShown.x / 2;
      const outRight = box.right + wideShown.x / 2;
      const allowedList = [[-Infinity, outLeft], [outRight, Infinity]].concat(wholeFrom <= wholeTo ? [[wholeFrom, wholeTo]] : []);
      partList = partList.flatMap(([low, high]) => allowedList.map(([from, to]) => [Math.max(low, from), Math.min(high, to)]))
        .filter(([low, high]) => low <= high);
    }
    // 3. Both points in the one part nearest the wanted start, so the travel between them never crosses a cut face.
    const nearestOf = (value) => partList.reduce((found, part) => {
      const distance = Math.abs(clamp(value, part[0], part[1]) - value);
      return !found || distance < found.distance ? {part, distance} : found;
    }, null).part;
    const part = nearestOf(move.from.x);
    const hold = (point) => ({x: clamp(point.x, part[0], part[1]), y: clamp(point.y, lowY, highY)});

    return {from: hold(move.from), to: hold(move.to)};
  }

  window.PhotoCameraKit = {placeAxis, placePhoto, glideEvenly, holdFacesWhole};
})();
