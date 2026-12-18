// A song drawn as its loudness over time, with its strong beats as small ticks along the bottom, each drop (a loud jump that gets an
// effect) as a line with its effect's name, each scene of the clip as a band with its kind, and a line where the player is. It draws
// what the beats file holds and the spec says; a person reads the same facts as sentences under it.
import {buildLoudnessPath, calculateSceneEnds, findSharePercent, sayClock} from "./music_video_model.js";

const PLOT_WIDTH = 1000;      // the drawing's own units: the curve is stretched to the chart's width
const PLOT_HEIGHT = 100;
const AXIS_STEP_COUNT = 4;    // the time under the chart is written at this many places along it

// `beats` is the beats file's content; `spec` (optional) gives the scenes and drops to draw, else the beats file's own drops.
export function SongChart({beats, spec = null, playSecond = null, label}) {
  const seconds = spec ? spec.duration : beats.seconds;
  const sceneList = spec ? calculateSceneEnds(spec) : [];
  const dropList = spec ? spec.drops || [] : beats.drops || [];
  const axisList = Array.from({length: AXIS_STEP_COUNT + 1}, (_, step) => (seconds * step) / AXIS_STEP_COUNT);
  return (
    <figure className="song-chart" role="img" aria-label={label}>
      <div className="song-chart-plot">
        {sceneList.map((scene, index) => (
          <span key={`${scene.start}-${scene.kind}`} className="song-chart-scene" data-odd={index % 2 === 1}
                style={{left: `${findSharePercent(scene.start, seconds)}%`, width: `${findSharePercent(scene.end, seconds) - findSharePercent(scene.start, seconds)}%`}}>
            {scene.kind}
          </span>
        ))}
        <svg className="song-chart-curve" viewBox={`0 0 ${PLOT_WIDTH} ${PLOT_HEIGHT}`} preserveAspectRatio="none" aria-hidden="true">
          <path d={buildLoudnessPath(beats.loudness || [], PLOT_WIDTH, PLOT_HEIGHT)} />
          {(beats.strong_beats || []).map((beat) => (
            <line key={beat} className="song-chart-tick" x1={(beat / seconds) * PLOT_WIDTH} x2={(beat / seconds) * PLOT_WIDTH}
                  y1={PLOT_HEIGHT - 8} y2={PLOT_HEIGHT} />
          ))}
        </svg>
        {dropList.map((drop) => (
          <span key={`${drop.at}-${drop.effect}`} className="song-chart-drop" style={{left: `${findSharePercent(drop.at, seconds)}%`}}>
            <span className="song-chart-drop-name">{drop.effect}</span>
          </span>
        ))}
        {playSecond !== null && <span className="song-chart-play" style={{left: `${findSharePercent(playSecond, seconds)}%`}} />}
      </div>
      <figcaption className="song-chart-axis" aria-hidden="true">
        {axisList.map((second) => <span key={second}>{sayClock(second)}</span>)}
      </figcaption>
    </figure>
  );
}
