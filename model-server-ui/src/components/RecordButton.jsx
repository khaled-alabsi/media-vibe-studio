// A button that records from the microphone: press to start, press again to stop; `onRecorded(file)` gets the recording.
// The record button is the one place the accent colour (vermilion) is used besides problems.
import {useRef, useState} from "react";
import {Button, Text} from "@mantine/core";
import {IconMicrophone, IconPlayerStopFilled} from "@tabler/icons-react";
import {createMicrophoneRecorder, describeMicrophoneError} from "../microphone_recorder.js";
import {formatClock} from "../waveform.js";
import {useElapsedSeconds} from "../use_request.js";

export function RecordButton({onRecorded, createRecorder = createMicrophoneRecorder}) {
  const recorderRef = useRef(null);
  const [startedAt, setStartedAt] = useState(null);
  const [problem, setProblem] = useState("");
  const seconds = useElapsedSeconds(startedAt);
  const isRecording = startedAt !== null;

  const toggle = async () => {
    setProblem("");
    if (isRecording) {
      const blob = await recorderRef.current.stop();
      setStartedAt(null);
      onRecorded(new File([blob], "recording.webm", {type: blob.type}));
      return;
    }
    try {
      recorderRef.current = createRecorder();
      await recorderRef.current.start();
      setStartedAt(Date.now());
    } catch (error) {
      setProblem(describeMicrophoneError(error));
    }
  };

  return (
    <div className="record-field">
      <Button type="button" className="record-button" data-recording={isRecording || undefined}
              leftSection={isRecording ? <IconPlayerStopFilled size={18} /> : <IconMicrophone size={18} />} onClick={toggle}>
        {isRecording ? `Stop recording, ${formatClock(seconds)}` : "Record from the microphone"}
      </Button>
      {problem && <Text size="sm" c="red" role="alert" mt={6}>{problem}</Text>}
    </div>
  );
}
