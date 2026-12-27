// What happens to the letter at each moment: on the desk (`letter_desk`) how much of it is written, how far it is folded and where it flies off; over the sea
// (`letter_flight`) where the paper aeroplane is, how it leans, how much ice it carries and where the camera stands. No drawing here: the pages read it and
// its tests check it. Lengths are in widths of the sheet, x to the right, y up, z towards the viewer.
const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value)), ease = (value) => value * value * (3 - 2 * value), mix = (from, to, part) => from + (to - from) * part;
const goes = (time, start, seconds) => ease(clamp((time - start) / seconds)), NEVER = Infinity;
const makeRefuse = (tool) => (words) => { throw new Error(`${tool}: ${words}`); };
const findFirst = (events, action) => events.find((one) => one.action === action)?.start ?? NEVER;

export const DESK = {lifts: 0.7, folds: 3, flies: 1.5, high: 0.42, writesBeforeFold: 0.6};
export const FLIGHT = {speed: 5.2, high: 13, low: 5, ices: 2.6, fallsAtLeast: 1.4, fallsAtMost: 5, catches: 1.5, turns: 2, leaves: 7, far: 80, empty: 1.2};

// events: [{action, start, end}] in time order; `end` is the last word of the event's animation. lineCount: the letter's lines; already: those that stand at the start.
export function planDesk({events, lineCount, already = lineCount, sceneEnd}) {
  const refuse = makeRefuse("letter_desk"), write = events.find((one) => one.action === "write"), fold = findFirst(events, "fold"), fly = findFirst(events, "fly"), near = findFirst(events, "near");
  if (already > lineCount) { refuse(`${already} lines stand at the start and the letter has ${lineCount}: lower \`already\``); }
  if (already < lineCount && !write) { refuse("some lines of the letter are never written: give the scene a `write`, or leave `already` out"); }
  if (write && already >= lineCount) { refuse("a `write` with no line left to write: lower `already`"); }
  const writtenAt = write ? Math.min(write.end, fold - DESK.writesBeforeFold) : 0;
  if (write && writtenAt - write.start < 0.8) { refuse("the letter is folded before its words are written: put `fold` later"); }
  if (fly < NEVER && fly < fold + DESK.lifts + DESK.folds * 0.9) { refuse(`the letter flies before it is folded: put \`fly\` at least ${(DESK.lifts + DESK.folds * 0.9).toFixed(1)} s after \`fold\``); }
  if (fold < NEVER && fold + DESK.lifts + DESK.folds > sceneEnd + 0.1) { refuse(`the folding needs ${(DESK.lifts + DESK.folds).toFixed(1)} s and the scene ends before: put \`fold\` earlier`); }

  return {find: (time) => {
    const lifted = goes(time, fold, DESK.lifts), folded = clamp((time - fold - DESK.lifts * 0.6) / DESK.folds), gone = clamp((time - fly) / DESK.flies), away = gone * gone * (1.4 - 0.4 * gone);
    const written = write ? mix(already, lineCount, clamp((time - write.start) / (writtenAt - write.start))) / lineCount : 1, push = near < NEVER ? goes(time, near, Math.max(2, sceneEnd - near)) : 0;
    const drift = clamp(time / sceneEnd);
    return {written, folded: time < fold ? 0 : folded, gone,
            at: [0.25 * away, DESK.high * lifted + 1.5 * away, 0.05 * lifted - 3.4 * away], turn: {pitch: 0.12 * lifted * folded + 0.2 * away, yaw: mix(0.06, 0.02, lifted) - 0.12 * away, roll: -0.25 * away},
            eye: [mix(0.06, 0.3, lifted), mix(2.75, 2.7, lifted) - 0.08 * drift - 0.36 * push, mix(0.8, 1.55, lifted) - 0.12 * push], look: [0, 0.2 * lifted, mix(0.06, 0, lifted) - 0.08 * push], angle: 40};
  }};
}

// The aeroplane over the sea. With `fall` it carries ice, spins down and is caught over the waves; with `leave` it flies away until only the sea is left.
export function planFlight({events, sceneEnd}) {
  const refuse = makeRefuse("letter_flight"), [ice, fall, caught, leave] = ["ice", "fall", "catch", "leave"].map((action) => findFirst(events, action));
  if (fall < NEVER && caught === NEVER) { refuse("the aeroplane falls and nobody catches it: give the scene a `catch` at the word that saves it"); }
  if (caught < NEVER && fall === NEVER) { refuse("a `catch` with no `fall` before it"); }
  if (fall < NEVER && caught - fall < FLIGHT.fallsAtLeast) { refuse(`the fall lasts ${(caught - fall).toFixed(1)} s, too short to be seen: put at least ${FLIGHT.fallsAtLeast} s between \`fall\` and \`catch\``); }
  if (fall < NEVER && caught - fall > FLIGHT.fallsAtMost) { refuse(`the fall lasts ${(caught - fall).toFixed(1)} s, so it hangs in the air: put at most ${FLIGHT.fallsAtMost} s between \`fall\` and \`catch\``); }
  if (leave < NEVER && fall < NEVER) { refuse("one scene shows the fall and the leaving: give the leaving a scene of its own"); }
  if (leave < NEVER && sceneEnd - leave < 3) { refuse(`the aeroplane leaves ${(sceneEnd - leave).toFixed(1)} s before the scene ends: put \`leave\` at least 3 s before its end`); }
  const leaves = Math.min(FLIGHT.leaves, sceneEnd - leave - FLIGHT.empty);

  return {find: (time) => {
    const falling = fall < NEVER ? clamp((time - fall) / (caught - fall)) : 0, saved = goes(time, caught, FLIGHT.catches), after = Math.max(0, time - caught);
    const drop = mix(0.35, 1, falling) * falling, sway = (speed, phase) => Math.sin(time * speed + phase);
    const high = fall < NEVER ? mix(FLIGHT.high, FLIGHT.low, drop) - 0.5 * Math.sin(Math.PI * clamp(after / 1.2)) + 0.8 * goes(time, caught + 0.8, 5) : FLIGHT.high + 0.22 * sway(0.9, 0);
    const run = -FLIGHT.speed * time + (fall < NEVER ? 0.6 * FLIGHT.speed * (Math.min(time, caught) - Math.min(time, fall)) : 0);
    const gone = leave < NEVER ? clamp((time - leave) / leaves) : 0, ahead = FLIGHT.far * gone ** 2.6, tilt = falling * (1 - saved);
    const at = [0.12 * sway(0.7, 1) + 1.4 * gone * gone, high + 1.4 * gone, run - ahead];
    const rough = ice < NEVER ? goes(time, ice, 1.5) * (1 - 0.6 * saved) : 0;
    const turnAround = 2 * Math.PI * FLIGHT.turns * falling ** 1.5;                                  // whole turns, so the aeroplane is caught heading where it was going
    return {
      ice: ice < NEVER ? 0.92 * goes(time, ice, FLIGHT.ices) * (1 - 0.35 * goes(time, caught + 0.6, 4)) : 0, falling, saved, gone, at,
      seen: 1 - ease(clamp((gone - 0.45) / 0.55)),
      turn: {pitch: 0.05 + 0.03 * sway(1.1, 2) - 0.6 * tilt + 0.22 * Math.sin(Math.PI * saved), yaw: 0.14 + 0.05 * sway(0.6, 0) + turnAround - 0.2 * gone, roll: 0.13 * sway(0.8, 0.5) + 0.12 * rough * sway(6.3, 0) + 0.5 * tilt},
      eye: [0.5 - 0.2 * gone, Math.max(high + 1.45 + 0.55 * tilt, 6.2), run + 2.75 + 0.5 * tilt], look: [0.1 * at[0], mix(high - 0.05, high + 0.8, ease(clamp(gone * 1.6))) - 0.5 * tilt, run - 0.7], angle: 42,
      lean: 0.05 * sway(0.5, 0) + 0.1 * tilt + 0.012 * rough * sway(17, 1),
    };
  }};
}
