// photo_part_kit.js: a part of a photo made on the picture itself. In the studio a pull over the bare photo draws a dashed frame, and the let-go makes the
// part inside it: a new item of the scene's list, with the action that is about it in the animation on the screen.
const PhotoPartKit = (() => {
  const SMALLEST_SHARE = 0.03;             // a pull shorter than this share of the photo's width or height means no part
  const FACE_REACH = 2.5;                  // a frame up to this many times as wide as the face in it is drawn round that face
  const FRAME_LINE_PX = 5;

  const clampShare = (value) => Math.min(1, Math.max(0, value));
  const roundShare = (value) => Math.round(value * 1000) / 1000;

  // Give me the one face of `faceList` a drawn `box` means: its middle lies in the box, and the box is not much larger; null when it means none, or several.
  const findFaceIn = (box, faceList) => {
    const insideList = faceList.filter((face) => {
      const [middleX, middleY] = [face.x + face.w / 2, face.y + face.h / 2];
      return middleX >= box.x && middleX <= box.x + box.w && middleY >= box.y && middleY <= box.y + box.h;
    });
    return insideList.length === 1 && box.w <= insideList[0].w * FACE_REACH ? insideList[0] : null;
  };

  // Give me {read(move), draw(isShown)} for the pull. `parent` is the element that fills the frame; `readPhoto()` gives {rect, faceList}, where the photo
  // stands in the frame's pixels and the faces found on it; `readTime()` the second on the screen; `word` what a part is called ("Mark"); `action` the
  // action a new part comes with, `closingAction` the one that ends the scene with the whole photo;
  // `readOwnBoxes(face)` gives the part's other boxes, `face` the found face it stands on or null.
  const makePartPull = ({kit, timeline, parent, readPhoto, readTime, listKey, itemList, most, word, action, closingAction,
                         readOwnBoxes = (face) => (face ? {person: true} : {})}) => {
    let drawnBox = null;                   // the frame of the pull, in the frame's pixels
    let frameElement = null;

    const readBox = (move) => {
      const parentRect = parent.getBoundingClientRect();
      const pageScale = parentRect.width / parent.offsetWidth || 1;
      const {rect} = readPhoto();
      const toShare = (x, y) => ({x: clampShare(((x - parentRect.left) / pageScale - rect.left) / rect.width), y: clampShare(((y - parentRect.top) / pageScale - rect.top) / rect.height)});
      const [from, to] = [toShare(move.x - move.dx, move.y - move.dy), toShare(move.x, move.y)];
      const box = {x: Math.min(from.x, to.x), y: Math.min(from.y, to.y), w: Math.abs(to.x - from.x), h: Math.abs(to.y - from.y)};
      drawnBox = {left: rect.left + box.x * rect.width, top: rect.top + box.y * rect.height, width: box.w * rect.width, height: box.h * rect.height};
      return box;
    };

    const read = (move) => {
      const box = readBox(move);
      if (itemList.length >= most) {
        return {note: `Nothing was added: a scene takes ${most} at most`};
      }
      if (box.w < SMALLEST_SHARE || box.h < SMALLEST_SHARE) {
        return {note: `Nothing was added: pull a frame round what you mean`};
      }
      const face = findFaceIn(box, readPhoto().faceList);
      const place = face ? {x: clampShare(face.x), y: clampShare(face.y), w: Math.min(face.w, 1 - clampShare(face.x)), h: Math.min(face.h, 1 - clampShare(face.y))} : box;
      const takenList = itemList.map((item) => item.id);
      const id = Array.from({length: most + 1}, (_, index) => `${word.toLowerCase()}-${index + 1}`).find((candidate) => !takenList.includes(candidate));
      const item = {id, ...Object.fromEntries(Object.entries(place).map(([key, value]) => [key, roundShare(value)])), ...readOwnBoxes(face)};
      const second = readTime();
      const animation = timeline.animations.find((one) => second <= one.end) ?? timeline.animations.at(-1);
      const ownEventList = timeline.events.filter((event) => event.animation === animation.index);
      const isClosing = ownEventList.some((event) => event.action === closingAction);
      // in the closing view the part would be gone at once: with no step here the studio gives it an animation of its own before that view
      const steps = isClosing ? {show_animation: animation.index} : {[`animations.${animation.index - 1}.events.${ownEventList.length}`]: {action, targets: [id]}};

      return {[listKey]: [...itemList, item], ...steps, picks: `${listKey}.${itemList.length}`, note: `${face ? "A face" : word} added`};
    };

    const draw = (isShown) => {
      frameElement?.remove();
      frameElement = null;
      if (isShown && drawnBox) {
        frameElement = document.createElement("div");
        Object.assign(frameElement.style, {position: "absolute", zIndex: "5", boxSizing: "border-box", border: `${FRAME_LINE_PX}px dashed ${kit.resolveColour("accent", "#f6c453")}`,
                                           borderRadius: "10px", background: "rgba(255, 255, 255, 0.14)", pointerEvents: "none",
                                           ...Object.fromEntries(Object.entries(drawnBox).map(([key, value]) => [key, `${value}px`]))});
        parent.appendChild(frameElement);
      }

      return true;
    };

    return {read, draw};
  };

  return {makePartPull, findFaceIn};
})();
