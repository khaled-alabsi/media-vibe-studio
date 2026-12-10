// Hooks for a file in the browser: its address while it is shown, and a sound's playing state.
import {useCallback, useEffect, useRef, useState} from "react";

// Give me an address a picture, sound or video tag can show a Blob from; it is freed when the Blob changes or the part goes.
export function useObjectUrl(blob) {
  const [url, setUrl] = useState("");
  useEffect(() => {
    if (!blob) {
      setUrl("");
      return undefined;
    }
    const made = URL.createObjectURL(blob);
    setUrl(made);
    return () => URL.revokeObjectURL(made);
  }, [blob]);
  return url;
}

// A sound's playing state: `audioProps` goes on an <audio> tag; the rest says where the sound is and moves it.
export function useAudioPlayer(blob) {
  const url = useObjectUrl(blob);
  const audioRef = useRef(null);
  const [state, setState] = useState({isPlaying: false, currentTime: 0, duration: 0});

  const audioProps = {
    ref: audioRef,
    src: url || undefined,
    preload: "metadata",
    onPlay: () => setState((before) => ({...before, isPlaying: true})),
    onPause: () => setState((before) => ({...before, isPlaying: false})),
    onEnded: () => setState((before) => ({...before, isPlaying: false, currentTime: 0})),
    onTimeUpdate: (event) => {
      const {currentTime} = event.currentTarget;   // read now: React clears currentTarget before a state update runs
      setState((before) => ({...before, currentTime}));
    },
    onLoadedMetadata: (event) => {
      const {duration} = event.currentTarget;
      setState((before) => ({...before, duration: Number.isFinite(duration) ? duration : before.duration}));
    },
  };

  const toggle = () => {
    const audio = audioRef.current;
    if (!audio) {
      return;
    }
    if (audio.paused) {
      if (globalThis.navigator?.audioSession) {
        globalThis.navigator.audioSession.type = "playback";   // an iPhone plays it with the silent switch on, as a video does
      }
      audio.play?.();
    } else {
      audio.pause();
    }
  };

  const seek = (seconds) => {
    if (audioRef.current) {
      audioRef.current.currentTime = seconds;
      setState((before) => ({...before, currentTime: seconds}));
    }
  };

  // the same function on every render: the waveform's decoding waits on it, and a new one each time decoded the sound
  // again on every render, so the waveform flashed
  const setDuration = useCallback((duration) => setState((before) => ({...before, duration})), []);
  return {...state, audioProps, toggle, seek, url, setDuration};
}
