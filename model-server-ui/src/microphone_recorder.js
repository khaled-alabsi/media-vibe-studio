// Recording from the microphone: `start()` asks the browser for the microphone and begins, `stop()` ends and gives the recording
// as a Blob (WebM). `mediaDevices` and `MediaRecorderClass` are seams for tests.

export function createMicrophoneRecorder({mediaDevices = globalThis.navigator?.mediaDevices, MediaRecorderClass = globalThis.MediaRecorder} = {}) {
  let recorder = null;
  let stream = null;
  let chunkList = [];

  async function start() {
    if (!mediaDevices || !mediaDevices.getUserMedia || !MediaRecorderClass) {
      const error = new Error("no microphone support");
      error.name = "NotSupportedError";
      throw error;
    }
    stream = await mediaDevices.getUserMedia({audio: true});
    chunkList = [];
    recorder = new MediaRecorderClass(stream);
    recorder.ondataavailable = (event) => {
      if (event.data && event.data.size > 0) {
        chunkList.push(event.data);
      }
    };
    recorder.start();
  }

  function stop() {
    return new Promise((resolve) => {
      recorder.onstop = () => {
        stream.getTracks().forEach((track) => track.stop());
        resolve(new Blob(chunkList, {type: recorder.mimeType || "audio/webm"}));
      };
      recorder.stop();
    });
  }

  return {start, stop, isRecording: () => Boolean(recorder) && recorder.state === "recording"};
}

// Give me the sentence for an error the microphone raised.
export function describeMicrophoneError(error) {
  if (error && error.name === "NotAllowedError") {
    return "The browser did not allow the microphone. Allow it for this page and try again.";
  }
  if (error && error.name === "NotFoundError") {
    return "No microphone was found on this device.";
  }
  if (error && error.name === "NotSupportedError") {
    return "This browser cannot record here. A microphone needs a secure address (https or localhost).";
  }
  return `The microphone did not start: ${error && error.message ? error.message : "unknown error"}.`;
}
