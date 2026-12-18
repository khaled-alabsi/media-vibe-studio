// What a part of the music video place needs to start a tool: a function that sends the tool's request, says that it is sending,
// and keeps the reason in plain words when the studio refused it, to show beside the buttons.
import {useState} from "react";

// `startJob(request)` is the page's own: it sends the request and rejects with the studio's words when the studio refuses it.
export function useJobStarter(startJob) {
  const [problem, setProblem] = useState("");
  const [isStarting, setIsStarting] = useState(false);
  const start = async (request) => {
    setProblem("");
    setIsStarting(true);
    try {
      await startJob(request);
    } catch (error) {
      setProblem(error.message);
    }
    setIsStarting(false);
  };
  return {start, problem, isStarting};
}
