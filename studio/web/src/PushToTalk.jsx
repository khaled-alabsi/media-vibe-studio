// Push to talk: a button the person holds while they speak. The browser records the microphone, the studio writes the sound down as text
// (Whisper on the server), and the text is added to the box the button belongs to. The page says in plain words when the microphone is
// refused, missing, or not offered because the page is not on https.
import {useEffect, useRef, useState} from "react";
import {Button, Text} from "@mantine/core";
import * as api from "./api_client.js";
import {sayMicrophoneProblem} from "./microphone_words.js";

const MIN_RECORDING_MS = 400;   // a shorter hold is a tap, not speech
const SOUND_TYPES = ["audio/webm;codecs=opus", "audio/webm", "audio/mp4", "audio/ogg;codecs=opus"];   // the forms the server reads, best first

// Give me the words that tell the person why the microphone cannot start, from the browser's own error (or none, when it offers no microphone).
const sayProblem = (error) => sayMicrophoneProblem(error, window.isSecureContext, Boolean(navigator.mediaDevices && navigator.mediaDevices.getUserMedia));

function MicrophoneIcon() {
  return <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false" fill="none" stroke="currentColor"
              strokeWidth="1.800" strokeLinejoin="round" strokeLinecap="round">
    <rect x="9" y="3" width="6" height="11" rx="3" /><path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
  </svg>;
}

// `targetName` is what the spoken words go into, in the person's words ("the idea"); `language` the project's ("en", "de", "tr");
// `onText(text)` gets the words written down, to be added to the box.
export function PushToTalk({targetName, language, onText}) {
  const [phase, setPhase] = useState("idle");        // idle, asking (the browser asks for the microphone), recording, writing
  const [problem, setProblem] = useState("");
  const recorder = useRef(null);
  const stream = useRef(null);
  const isHeld = useRef(false);                       // is the button still held? it can be let go before the microphone starts
  const startedAt = useRef(0);
  const isCurrent = useRef(true);

  useEffect(() => {
    isCurrent.current = true;
    return () => {
      isCurrent.current = false;
      isHeld.current = false;
      if (recorder.current && recorder.current.state !== "inactive") {
        recorder.current.onstop = null;
        recorder.current.stop();
      }
      stream.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const finish = async (chunkList, type) => {
    stream.current?.getTracks().forEach((track) => track.stop());
    stream.current = null;
    recorder.current = null;
    if (!isCurrent.current) {
      return;
    }
    if (Date.now() - startedAt.current < MIN_RECORDING_MS || chunkList.length === 0) {
      setProblem("Hold the button the whole time you speak, then let go.");
      setPhase("idle");
      return;
    }
    setPhase("writing");
    try {
      const {text} = await api.transcribeAudio(new Blob(chunkList, {type}), language);
      if (isCurrent.current) {
        if (text.trim()) {
          onText(text.trim());
        } else {
          setProblem("The studio heard no words. Hold the button, speak, then let go.");
        }
      }
    } catch (error) {
      if (isCurrent.current) {
        setProblem(error.message);
      }
    }
    if (isCurrent.current) {
      setPhase("idle");
    }
  };

  const start = async (event) => {
    if (phase !== "idle") {
      return;
    }
    if (event.pointerId !== undefined) {              // a finger or a mouse keeps the button until it lets go, even off the button
      event.currentTarget.setPointerCapture(event.pointerId);
    }
    isHeld.current = true;
    setProblem("");
    if (!window.isSecureContext || !navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
      setProblem(sayProblem(null));
      isHeld.current = false;
      return;
    }
    if (typeof MediaRecorder === "undefined") {
      setProblem("This browser cannot record sound. Type the words instead, or use a current Chrome, Edge, Firefox or Safari.");
      isHeld.current = false;
      return;
    }
    setPhase("asking");
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({audio: true});
    } catch (error) {
      isHeld.current = false;
      if (isCurrent.current) {
        setProblem(sayProblem(error));
        setPhase("idle");
      }
      return;
    }
    if (!isHeld.current || !isCurrent.current) {      // let go while the browser was asking: nothing was said
      stream.current.getTracks().forEach((track) => track.stop());
      stream.current = null;
      if (isCurrent.current) {
        setProblem("Hold the button the whole time you speak, then let go.");
        setPhase("idle");
      }
      return;
    }
    try {
      const type = SOUND_TYPES.find((one) => MediaRecorder.isTypeSupported(one)) || "";
      const chunkList = [];
      const made = new MediaRecorder(stream.current, type ? {mimeType: type} : undefined);
      made.ondataavailable = (answer) => answer.data.size > 0 && chunkList.push(answer.data);
      made.onstop = () => finish(chunkList, made.mimeType || type || "audio/webm");
      recorder.current = made;
      startedAt.current = Date.now();
      made.start();
      setPhase("recording");
    } catch (error) {
      // the recorder could not start: give the microphone back, so its light goes out and the button works again
      stream.current.getTracks().forEach((track) => track.stop());
      stream.current = null;
      recorder.current = null;
      isHeld.current = false;
      if (isCurrent.current) {
        setProblem(sayProblem(error));
        setPhase("idle");
      }
    }
  };

  const stop = () => {
    isHeld.current = false;
    if (recorder.current && recorder.current.state === "recording") {
      recorder.current.stop();
    }
  };

  const sayPhase = {
    asking: "Waiting for the browser to start the microphone. Keep holding the button.",
    recording: "Listening. Let go of the button when you are done.",
    writing: "Writing down what you said.",
  }[phase];
  return (
    <div className="push-to-talk">
      <Button variant={phase === "recording" ? "filled" : "default"} className="talk-button" leftSection={<MicrophoneIcon />}
              aria-label={`Hold to speak into ${targetName}`} aria-pressed={phase === "recording"} disabled={phase === "writing"}
              loading={phase === "writing"} onPointerDown={start} onPointerUp={stop} onPointerCancel={stop}
              onContextMenu={(event) => event.preventDefault()}
              onKeyDown={(event) => { if ((event.key === " " || event.key === "Enter") && !event.repeat) { event.preventDefault(); start({currentTarget: event.currentTarget}); } }}
              onKeyUp={(event) => { if (event.key === " " || event.key === "Enter") { stop(); } }}>
        {phase === "recording" ? "Listening" : "Hold to speak"}
      </Button>
      <span className="talk-status" aria-live="polite">{sayPhase && <Text size="sm" c="dimmed" component="span">{sayPhase}</Text>}</span>
      {problem && <Text size="sm" c="red" role="alert">{problem}</Text>}
    </div>
  );
}
