// What happens on the dusty stage at each moment (`dust_steps`): when the filmed dancer is seen and which second of her clip shows, where the lamp stands, which
// steps lie in the dust, and how far the curtain is up. No drawing here: the page reads it and its tests check it.
const clamp = (value, low = 0, high = 1) => Math.min(high, Math.max(low, value)), ease = (value) => value * value * (3 - 2 * value);
const refuse = (words) => { throw new Error(`dust_steps: ${words}`); };

export const STAGE = {comes: 0.9, goes: 1.6, lights: 1.2, settles: 2.6, step: 0.24, rises: 5.2, nears: 6, reach: 0.72};
const NEVER = Infinity;

// events: [{action, start}] in time order. clipSeconds: how long her clip still runs from its start second, 0 when the scene has none.
export function planStage({events, clipSeconds = 0, hasCurtain = false, sceneEnd}) {
  const first = (action) => events.find((one) => one.action === action)?.start ?? NEVER;
  const [dance, vanish, settle, follow, light, rise, near] = ["dance", "vanish", "settle", "follow", "light", "rise", "near"].map(first);
  if (dance < NEVER && !clipSeconds) { refuse("somebody dances and the scene has no `clip` of the dancer: give it one"); }
  if (dance < NEVER && hasCurtain) { refuse("the dancer would stand behind the shut curtain: give the curtain a scene of its own"); }
  if (vanish < NEVER && vanish < dance + STAGE.comes) { refuse("the dancer vanishes before she is there: put `vanish` after `dance`"); }
  const gone = vanish < NEVER ? vanish + STAGE.goes : sceneEnd;
  if (dance < NEVER && gone - dance > clipSeconds) { refuse(`her clip has ${clipSeconds.toFixed(1)} s and she is seen for ${(gone - dance).toFixed(1)} s: put \`vanish\` earlier, or take a longer clip`); }
  if (follow < NEVER && follow < gone - STAGE.goes * 0.5) { refuse("somebody follows her steps while she still dances: put `follow` after `vanish`"); }
  if (rise < NEVER && !hasCurtain) { refuse("a curtain rises that the scene does not have: set `curtain` to true"); }
  if (hasCurtain && rise === NEVER) { refuse("the curtain never rises: give the scene a `rise` at the word that lifts it"); }
  const goes = (time, start, seconds) => ease(clamp((time - start) / seconds)), hasDancer = dance < NEVER;

  return {find: (time) => ({
    second: hasDancer ? clamp(time - dance, 0, clipSeconds) : 0,
    there: hasDancer ? goes(time, dance, STAGE.comes) * (1 - goes(time, vanish, STAGE.goes)) : 0,
    lamp: Math.max(goes(time, light, STAGE.lights), hasDancer ? goes(time, dance - 0.3, STAGE.comes) : 0),
    fade: 0.78 * Math.max(goes(time, settle, STAGE.settles), goes(time, follow - 0.4, STAGE.settles)),
    followed: Math.max(0, (time - follow) / STAGE.step),
    lifted: hasCurtain ? goes(time, rise, STAGE.rises) : 0,
    near: goes(time, near, STAGE.nears),
  })};
}

// Where the lamp stands: with the dancer, and never so far aside that the picture cuts its light.
export const holdLamp = ({x, z}) => ({x: clamp(x, -STAGE.reach, STAGE.reach), z});
