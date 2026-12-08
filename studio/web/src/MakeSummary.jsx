// What a way of making the video makes, shown above its start button: a row of the scenes' pictures (a face mark on the
// scenes that have an avatar) and one line with the numbers the page already knows: how many scenes, how long, the voice's
// language, how many scenes carry a face and, for the full video, how long the faces take to make.
import {Text} from "@mantine/core";
import {Thumb} from "./Thumb.jsx";
import {estimateProjectSeconds, estimateSceneSeconds, formatSeconds} from "./project_model.js";

const LANGUAGE_NAMES = {en: "English", de: "German", tr: "Turkish"};
const FACE_SECONDS_PER_VIDEO_SECOND = 20;    // the full video's own text: the talking faces take about 20 seconds for each second of video

const SHORT_LIMIT_SECONDS = 180;   // a YouTube Short may run at most 3 minutes

const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

// Give me a length in seconds as "3 min 20 s".
export function sayWorkTime(seconds) {
  const rounded = Math.round(seconds);
  const minutes = Math.floor(rounded / 60);
  return minutes ? `${minutes} min ${rounded % 60} s` : `${rounded} s`;
}

// `way` is "preview" (a quick look, no faces) or "full" (the faces are made too).
export function MakeSummary({project, way}) {
  const faceSceneList = project.scenes.filter((scene) => scene.avatar && scene.avatar.shape !== "none");
  const faceSeconds = faceSceneList.reduce((sum, scene) => sum + estimateSceneSeconds(scene), 0);
  // the narrator the project chose ("am_eric" says "Eric", "velvet:alba" says "Alba"), named after the language; English only has the choice
  const chosen = project.language === "en" && project.voice ? project.voice.split(":").pop().split("_").pop() : "";
  const voiceName = chosen ? `: ${chosen.charAt(0).toUpperCase()}${chosen.slice(1)}` : "";
  const partList = [plural(project.scenes.length, "scene"), formatSeconds(estimateProjectSeconds(project)),
                    `${LANGUAGE_NAMES[project.language] || project.language} voice${voiceName}`];
  if (way === "full") {
    partList.push(faceSceneList.length ? `${plural(faceSceneList.length, "scene")} with a face` : "no scene with a face");
    if (faceSceneList.length) {
      partList.push(`the faces take about ${sayWorkTime(faceSeconds * FACE_SECONDS_PER_VIDEO_SECOND)}`);
    }
  } else {
    partList.push("no faces");
  }
  return (
    <div className="make-summary" data-testid="make-summary">
      <ol className="make-scenes" aria-label="Scenes">
        {project.scenes.map((scene, index) => {
          const hasFace = way === "full" && faceSceneList.includes(scene);
          return (
            <li key={scene.id} className={hasFace ? "has-face" : ""}>
              <Thumb className="make-thumb" label={`Scene ${index + 1}${hasFace ? ", with a face" : ""}`}
                     item={{scene, resolution: project.resolution, style: scene.style || project.style, colours: project.styleColours || {}, folder: project.folder}} />
              {hasFace && (
                <svg className="face-mark" viewBox="0 0 24 24" width="14" height="14" role="img" aria-label="Has a face">
                  <circle cx="12" cy="9" r="4" fill="none" stroke="currentColor" strokeWidth="2.5" />
                  <path d="M4.500 21c1-4.500 4-6 7.500-6s6.500 1.500 7.500 6" fill="none" stroke="currentColor" strokeWidth="2.500" strokeLinecap="round" />
                </svg>
              )}
            </li>
          );
        })}
      </ol>
      <Text size="sm" data-testid="make-summary-line">{partList.join(" · ")}</Text>
      {project.kind === "short" && estimateProjectSeconds(project) > SHORT_LIMIT_SECONDS && (
        <Text size="sm" c="red" data-testid="make-short-limit">This is more than 3 minutes: YouTube does not take it as a Short.</Text>
      )}
    </div>
  );
}
