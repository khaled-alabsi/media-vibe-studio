// A sound as a result: play and pause, the sound's waveform (a tap on it jumps there), its length, and a download.
// Other buttons (for example "Use as narration for a presenter clip") are given as children and stand beside the download.
import {useEffect, useState} from "react";
import {ActionIcon, Button, Text} from "@mantine/core";
import {IconDownload, IconPlayerPause, IconPlayerPlay} from "@tabler/icons-react";
import {formatBytes} from "../model_kinds.js";
import {useAudioPlayer} from "../use_media.js";
import {calculateSeekRatio, decodeWaveform, formatClock} from "../waveform.js";
import {StagePlate} from "./ToolFrame.jsx";

export const BAR_COUNT = 96;
const SEEK_STEP = 0.05;

export function Waveform({peakList, progress, onSeek, duration}) {
  const bars = peakList && peakList.length > 0 ? peakList : new Array(BAR_COUNT).fill(0.04);
  const seekFromClick = (event) => {
    const box = event.currentTarget.getBoundingClientRect();
    onSeek(calculateSeekRatio(event.clientX, box.left, box.width));
  };
  const seekFromKey = (event) => {
    if (event.key === "ArrowRight") {
      onSeek(Math.min(1, progress + SEEK_STEP));
    } else if (event.key === "ArrowLeft") {
      onSeek(Math.max(0, progress - SEEK_STEP));
    }
  };
  return (
    <svg className="waveform" viewBox={`0 0 ${bars.length} 40`} preserveAspectRatio="none" role="slider" tabIndex={0}
         aria-label="Playback position" aria-valuemin={0} aria-valuemax={Math.round(duration * 10) / 10}
         aria-valuenow={Math.round(progress * duration * 10) / 10} onClick={seekFromClick} onKeyDown={seekFromKey}>
      {bars.map((peak, index) => {
        const height = Math.max(1.5, peak * 36);
        return <rect key={index} x={index + 0.15} y={20 - height / 2} width={0.7} height={height}
                     className={index / bars.length < progress ? "wave-bar wave-bar-played" : "wave-bar"} />;
      })}
    </svg>
  );
}

// The play button, the waveform and the clock of one sound. `player` comes from useAudioPlayer(blob).
export function AudioPlayerRow({blob, player}) {
  const [wave, setWave] = useState({peakList: [], duration: 0});
  const {setDuration} = player;

  useEffect(() => {
    let isCurrent = true;
    setWave({peakList: [], duration: 0});
    if (!blob || !(globalThis.AudioContext ?? globalThis.webkitAudioContext)) {
      return undefined;
    }
    decodeWaveform(blob, BAR_COUNT)
      .then((decoded) => {
        if (isCurrent) {
          setWave(decoded);
          setDuration(decoded.duration);
        }
      })
      .catch(() => {
        // a sound the browser cannot decode still plays; only its picture is missing
      });
    return () => { isCurrent = false; };
  }, [blob, setDuration]);

  const duration = player.duration || wave.duration;
  const progress = duration > 0 ? Math.min(1, player.currentTime / duration) : 0;
  return (
    <div className="audio-row">
      <audio {...player.audioProps} />
      <ActionIcon variant="default" size={44} onClick={player.toggle} aria-label={player.isPlaying ? "Pause" : "Play"}>
        {player.isPlaying ? <IconPlayerPause size={22} /> : <IconPlayerPlay size={22} />}
      </ActionIcon>
      <Waveform peakList={wave.peakList} progress={progress} duration={duration}
                onSeek={(ratio) => duration > 0 && player.seek(ratio * duration)} />
      <Text className="clock" ff="monospace" size="sm">{formatClock(player.currentTime)} / {formatClock(duration)}</Text>
    </div>
  );
}

export function AudioResult({blob, title = "Sound", fileName = "sound.wav", children}) {
  const player = useAudioPlayer(blob);
  return (
    <StagePlate title={title} facts={`${formatClock(player.duration)} · ${formatBytes(blob.size)} · WAV`}>
      <AudioPlayerRow blob={blob} player={player} />
      <div className="result-actions">
        <Button component="a" href={player.url} download={fileName} variant="default" leftSection={<IconDownload size={18} />}>
          Download .wav
        </Button>
        {children}
      </div>
    </StagePlate>
  );
}
