// The files of a music video as the page shows them: a sound with its player, a clip with its player and a download link, a picture.
// Each is asked for by its name in the music video, never by a path.
import {Text} from "@mantine/core";
import {buildFileAddress} from "./music_video_model.js";

// `onTime(seconds)` hears where the player is, so a chart can draw a line there.
export function SoundPlayer({folder, name, onTime}) {
  return (
    <audio className="music-sound" controls preload="metadata" aria-label={`Play ${name}`} src={buildFileAddress(folder, name)}
           onTimeUpdate={onTime ? (event) => onTime(event.currentTarget.currentTime) : undefined} />
  );
}

export function ClipPlayer({folder, name}) {
  const address = buildFileAddress(folder, name);
  return (
    <div className="music-clip">
      <video className="music-clip-video" controls playsInline preload="metadata" aria-label={`Play ${name}`} src={address} />
      <Text size="sm"><a href={address} download={name}>Download {name}</a></Text>
    </div>
  );
}

export function PictureThumb({folder, name}) {
  return <img className="music-picture" src={buildFileAddress(folder, name)} alt={`The picture ${name}`} loading="lazy" />;
}
