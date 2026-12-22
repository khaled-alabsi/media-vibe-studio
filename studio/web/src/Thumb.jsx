// A small picture of a scene: the scene drawn by its tool's page on the server (never by a model), at the end of its first
// animation. It is asked for once the picture is on screen, a moment after the scene stops changing; the old picture stays
// until the new one arrives. Where the scene cannot be drawn, the place stays empty.
import {useEffect, useRef, useState} from "react";
import {readKnownThumbnail, requestThumbnail} from "./thumbnail_client.js";

const SETTLE_MS = 700;   // a scene being typed in is drawn again this long after its last change

// `item` is {scene, resolution, style, colours}. `frame` is the shape of the box when it is another than the picture's: the
// picture then stands whole in its middle.
export function Thumb({item, frame = item.resolution, className = "", label = "Picture of the scene"}) {
  const boxRef = useRef(null);
  const text = JSON.stringify(item);
  const [address, setAddress] = useState(() => readKnownThumbnail(item));
  const [state, setState] = useState(address ? "drawn" : "waiting");
  const [isSeen, setIsSeen] = useState(typeof IntersectionObserver === "undefined");

  useEffect(() => {
    if (isSeen) {
      return undefined;
    }
    const observer = new IntersectionObserver((entryList) => {
      if (entryList.some((entry) => entry.isIntersecting)) {
        setIsSeen(true);
      }
    });
    observer.observe(boxRef.current);
    return () => observer.disconnect();
  }, [isSeen]);

  useEffect(() => {
    if (!isSeen) {
      return undefined;
    }
    let isCurrent = true;
    const known = readKnownThumbnail(item);
    const timer = setTimeout(() => {
      requestThumbnail(item)
        .then((found) => { if (isCurrent) { setAddress(found); setState("drawn"); } })
        .catch(() => { if (isCurrent) setState("failed"); });
    }, known ? 0 : address ? SETTLE_MS : 0);
    return () => {
      isCurrent = false;
      clearTimeout(timer);
    };
  }, [text, isSeen]);

  const [width, height] = frame;
  return (
    <span ref={boxRef} className={`thumb ${className}`} data-thumb-state={state} data-thumb-shape={width < height ? "tall" : "wide"}
          style={{aspectRatio: `${width} / ${height}`}}>
      {address && <img src={address} alt={label} draggable={false} />}
    </span>
  );
}
