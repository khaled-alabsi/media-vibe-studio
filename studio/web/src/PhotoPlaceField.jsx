// A place on a photo or a recording, shown on the photo itself: a frame pulled by its middle and made larger at its corners, a point, or a line at
// a height. A click on the photo brings the place there, the arrow keys step it, and the faces the program finds are frames to click. The
// rules are in `photo_place.js`; the numbers stay in the form, behind "Exact numbers".
import {useEffect, useRef, useState} from "react";
import {Slider, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {isRecordingFile} from "./own_files.js";
import * as place from "./photo_place.js";
import {PROJECT_PREFIX, findPictureAddress} from "./picture_choice.js";
import {useUndoMark} from "./undo_mark.js";

const PULL_START_PX = 3;               // a press that moves less than this, in screen pixels, is a click and pulls nothing
const STEP = 0.01;                     // one arrow key: a hundredth of the photo
const LARGE_STEP = 0.05;               // the same with Shift
const CORNER_LIST = [["nw", "top left"], ["ne", "top right"], ["sw", "bottom left"], ["se", "bottom right"]];
const ARROW_SHIFTS = {ArrowLeft: [-1, 0], ArrowRight: [1, 0], ArrowUp: [0, -1], ArrowDown: [0, 1]};
const LEAD_SECONDS = 2;                // how far after its start a recording is shown at first: a screen recording often begins black
const SAME_FACE_SHARE = 0.02;         // a face this near the frame on every side is the frame: it is not offered again

const facesByAddress = new Map();      // the faces of a photo, asked for once while the page is open

// Give me the faces of the photo in the box's value; none for a recording, the example's photo, or when the server cannot look.
function useFaces(photo, folder) {
  const address = findPictureAddress(photo, folder);
  const isAsked = photo.startsWith(PROJECT_PREFIX) && !isRecordingFile(photo);
  const [found, setFound] = useState({address: "", faceList: []});
  useEffect(() => {
    if (!isAsked) {
      return undefined;
    }
    let isShown = true;
    if (!facesByAddress.has(address)) {
      facesByAddress.set(address, api.findPictureFaces(folder, photo.slice(PROJECT_PREFIX.length)).then((answer) => answer.faces, () => {
        facesByAddress.delete(address);        // asked again next time; without faces the place is pulled by hand
        return [];
      }));
    }
    facesByAddress.get(address).then((faceList) => { if (isShown) setFound({address, faceList}); });
    return () => { isShown = false; };
  }, [address, isAsked]);
  return isAsked && found.address === address ? found.faceList : [];
}

const toPercent = (share) => `${share * 100}%`;
const toBoxStyle = ({x, y, width, height}) => ({left: toPercent(x), top: toPercent(y), width: toPercent(width), height: toPercent(height)});

// `record` holds the place's numbers under `keys` (`findPlaceKeys`); `photo` is the value of the photo's box; `area` the part of it the numbers are
// shares of; `second` where the scene starts in a recording; `neighbourList` the other places on the same photo; `onChange` takes the record with new numbers.
export function PhotoPlaceField({label, schema, record, keys, photo, second, folder, area, neighbourList, onChange}) {
  const markUndo = useUndoMark();
  const areaRef = useRef(null);
  const pullRef = useRef(null);
  const wasPulledRef = useRef(false);
  const [draft, setDraft] = useState(null);         // the record while a pull goes on: it is written once, when the place is let go
  const faceList = useFaces(photo, folder);
  const address = findPictureAddress(photo, folder);

  // the second of a recording the place is pulled on: only the view here moves, never the scene
  const videoRef = useRef(null);
  const [length, setLength] = useState(0);
  const [shownSecond, setShownSecond] = useState(second);
  const showSecond = (next) => {
    setShownSecond(next);
    if (videoRef.current) {
      videoRef.current.currentTime = next;
    }
  };

  const isFrame = keys.width !== undefined;
  const isHeight = keys.x === undefined;
  const now = place.readPlace(schema, draft ?? record, keys);
  const write = (next, words) => { markUndo(words); onChange(next); };
  const noun = isFrame ? "Frame" : isHeight ? "Height" : "Point";

  // 1. A pull with the mouse or a finger, of the whole place or of one corner.
  const readShift = (event) => {
    const box = areaRef.current.getBoundingClientRect();
    return [(event.clientX - pullRef.current.x) / box.width, (event.clientY - pullRef.current.y) / box.height];
  };
  const pullTo = (event) => {
    const [across, down] = readShift(event);
    const {corner} = pullRef.current;
    return corner ? place.resizePlace(schema, record, keys, corner, across, down) : place.movePlace(schema, record, keys, across, down);
  };
  const makePullHandlers = (corner) => ({
    onPointerDown: (event) => {
      event.stopPropagation();
      event.currentTarget.setPointerCapture(event.pointerId);
      pullRef.current = {x: event.clientX, y: event.clientY, corner, isMoving: false};
      wasPulledRef.current = false;
    },
    onPointerMove: (event) => {
      const pull = pullRef.current;
      if (!pull || (!pull.isMoving && Math.hypot(event.clientX - pull.x, event.clientY - pull.y) < PULL_START_PX)) {
        return;
      }
      pull.isMoving = true;
      wasPulledRef.current = true;
      setDraft(pullTo(event));
    },
    onPointerUp: (event) => {
      const isMoved = pullRef.current?.isMoving === true;
      const next = isMoved ? pullTo(event) : null;
      pullRef.current = null;
      setDraft(null);
      if (next) {
        write(next, corner ? "Frame made larger or smaller" : `${noun} moved`);
      }
    },
    onPointerCancel: () => { pullRef.current = null; setDraft(null); },
  });

  // 2. A click on the photo beside the place brings the place there.
  const onPhotoClick = (event) => {
    if (wasPulledRef.current) {            // the let-go of a pull ends in a click of its own, in some browsers on the photo under it
      return;
    }
    const box = areaRef.current.getBoundingClientRect();
    write(place.centrePlace(schema, record, keys, (event.clientX - box.left) / box.width, (event.clientY - box.top) / box.height), `${noun} moved`);
  };
  const onKeyDown = (event) => {
    const shift = ARROW_SHIFTS[event.key];
    if (!shift) {
      return;
    }
    event.preventDefault();
    event.stopPropagation();
    const step = event.shiftKey ? LARGE_STEP : STEP;
    onChange(place.movePlace(schema, record, keys, shift[0] * step, shift[1] * step));
  };

  // 3. A face the frame already stands on is not offered.
  const isOnFace = (face) => isFrame && ["x", "y"].every((side) => Math.abs(face[side] - now[side]) < SAME_FACE_SHARE)
    && Math.abs(face.w - now.width) < SAME_FACE_SHARE && Math.abs(face.h - now.height) < SAME_FACE_SHARE;
  const offeredFaceList = isHeight ? [] : faceList.filter((face) => !isOnFace(face));
  // a face inside the frame covers the frame's middle: pulled, it pulls the frame, and a click on it takes the face
  const isFaceInFrame = (face) => isFrame && face.x + face.w > now.x && face.x < now.x + now.width && face.y + face.h > now.y && face.y < now.y + now.height;
  const onFaceClick = (event, face) => {
    event.stopPropagation();
    if (!wasPulledRef.current) {
      write(place.putPlaceOnFace(schema, record, keys, face), "Put on the face");
    }
  };
  const isCut = area.width < 1 || area.height < 1;

  const line = isFrame ? "Pull the frame to move it, a corner to make it larger. A click on the photo brings it there."
    : isHeight ? "Pull the line up or down to the part that stays in view."
      : keys.scale ? "Pull the point to the part that stays in view, or click there." : "Pull the point, or click the place on the photo.";
  const shapeClass = isFrame ? "is-frame" : isHeight ? "is-height" : "is-point";
  return (
    <div className="photo-place" role="group" aria-label={`${label}: place on the photo`}>
      <div className="photo-place-photo">
        {isRecordingFile(address)
          ? <video ref={videoRef} src={address} muted playsInline preload="metadata"
                   onLoadedMetadata={(event) => { setLength(event.currentTarget.duration); showSecond(Math.min(second + LEAD_SECONDS, event.currentTarget.duration / 2)); }} />
          : <img src={address} alt="" draggable={false} />}
        <div className={isCut ? "photo-place-area is-cut" : "photo-place-area"} ref={areaRef} style={toBoxStyle(area)}
             onPointerDown={() => { wasPulledRef.current = false; }} onClick={onPhotoClick}>
          {neighbourList.map((neighbour, index) => <span key={index} className="photo-place-neighbour" style={toBoxStyle(neighbour)} />)}
          <button type="button" className={`photo-place-mark ${shapeClass}`} style={isFrame ? toBoxStyle(now) : {left: isHeight ? 0 : toPercent(now.x), top: toPercent(now.y)}}
                  aria-label={`${label}: ${isFrame ? "frame" : isHeight ? "height" : "point"}, moved with the arrow keys`}
                  onClick={(event) => event.stopPropagation()} onKeyDown={onKeyDown} {...makePullHandlers("")} />
          {offeredFaceList.map((face, index) => (
            <button type="button" key={`face-${index}`} className="photo-place-face" title="Use this face" aria-label={`${label}: use face ${index + 1}`}
                    style={toBoxStyle({x: face.x, y: face.y, width: face.w, height: face.h})}
                    onClick={(event) => onFaceClick(event, face)} {...(isFaceInFrame(face) ? makePullHandlers("") : {})} />
          ))}
          {isFrame && CORNER_LIST.map(([corner, words]) => (
            <span key={corner} className={`photo-place-corner is-${corner}`} title={`Pull the ${words} corner`} data-corner={corner}
                  style={{left: toPercent(corner.endsWith("w") ? now.x : now.x + now.width), top: toPercent(corner.startsWith("n") ? now.y : now.y + now.height)}}
                  onClick={(event) => event.stopPropagation()} {...makePullHandlers(corner)} />
          ))}
        </div>
      </div>
      {length > 0 && (
        <div className="photo-place-second">
          <Text size="xs">Recording at {shownSecond.toFixed(1)} s</Text>
          <Slider size="md" min={0} max={length} step={0.1} value={shownSecond} label={null} onChange={showSecond} thumbLabel={`${label}: second of the recording shown here`} />
        </div>
      )}
      <Text size="xs" c="dimmed">{line}{offeredFaceList.length > 0 ? " The dashed boxes are faces: click one to use it." : ""}</Text>
    </div>
  );
}
