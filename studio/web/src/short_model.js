// The "Make a Short from this video" dialog's numbers: how long the ticked scenes speak, against the 3 minutes a Short may last.
import {estimateSceneSeconds} from "./project_model.js";

export const SHORT_LIMIT_SECONDS = 180;     // YouTube Shorts last at most 3 minutes; the page says so and never refuses

// Give me a length as a person says it: "45 s", "2 min 5 s".
export function sayDuration(seconds) {
  const whole = Math.max(0, Math.round(seconds));
  const minutes = Math.floor(whole / 60);
  return minutes === 0 ? `${whole} s` : `${minutes} min ${whole % 60} s`;
}

// Give me the spoken seconds of the scenes at these numbers (counted from 1), as the page estimates a scene.
export function sumSceneSeconds(project, numberList) {
  return numberList.reduce((total, number) => total + estimateSceneSeconds(project.scenes[number - 1]), 0);
}

// Give me the one line under the scene ticks: the kept length against the limit, and {isOver} when it passes the limit.
export function sayShortLength(seconds, keptCount) {
  if (keptCount === 0) {
    return {text: "No scene is ticked yet.", isOver: false};
  }
  const kept = sayDuration(seconds);
  const limit = sayDuration(SHORT_LIMIT_SECONDS);
  if (Math.round(seconds) > SHORT_LIMIT_SECONDS) {
    return {text: `The ticked scenes speak for about ${kept}, ${sayDuration(seconds - SHORT_LIMIT_SECONDS)} over the ${limit} a Short may last on YouTube.`, isOver: true};
  }
  return {text: `The ticked scenes speak for about ${kept}, within the ${limit} a Short may last on YouTube.`, isOver: false};
}
