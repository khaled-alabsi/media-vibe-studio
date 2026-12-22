// Which animation the picture has to stand at so that the thing a person edits, or has just added, is on it: the one on the screen
// when it shows the thing, else the first that does. The thing is found by the marks a tool's page puts on what it draws.

// Give me the place of the animation a thing just added came with (its tool brings its things in one by one), or -1 when the change of the
// content made none.
export function findNewAnimation(oldScene, newScene) {
  const isGrown = oldScene.template === newScene.template && oldScene.data !== newScene.data && newScene.animations.length > oldScene.animations.length;
  return isGrown ? newScene.animations.findIndex((animation, place) => JSON.stringify(animation) !== JSON.stringify(oldScene.animations[place])) : -1;
}

// Give me the marked elements a box of the form belongs to: those that draw the text of the very box at `path` ("nodes.2.label"),
// else those of the nearest item around it ("nodes.2"); none when the page marked nothing of it.
export function findMarksOfPath(markList, path) {
  const ownTextList = markList.filter((element) => element.getAttribute("data-field-text") === path);
  if (ownTextList.length > 0) {
    return ownTextList;
  }
  const isAround = (field) => path === field || path.startsWith(`${field}.`);
  const fieldList = markList.map((element) => element.getAttribute("data-field")).filter(isAround);
  const nearest = fieldList.reduce((longest, field) => (field.length > longest.length ? field : longest), "");
  return nearest === "" ? [] : markList.filter((element) => element.getAttribute("data-field") === nearest);
}

// Is the picked thing at `field` marked on the page and nowhere on the picture now? Its bar then stands over another thing, and its trash would take
// one nobody sees. A thing the page marks nothing of stays picked: nobody can tell where it is.
export function isPickHidden(markList, field, isShown) {
  const ownList = markList.filter((element) => element.getAttribute("data-field") === field);
  return ownList.length > 0 && !ownList.some(isShown);
}

// Give me where the thing the box at `path` belongs to is on the picture for a moment only (a race's period that runs by), as the tool's page
// named it: {place, time}, the animation's place and the second. `momentList` holds {field, animation counted from 1, time}. The animation on
// the screen comes first, then the first one after it, then the first before it; null when the page named no moment for the thing.
export function findFieldMoment(momentList, path, animationIndex) {
  const ownList = momentList.filter(({field}) => path === field || path.startsWith(`${field}.`))
    .map(({animation, time}) => ({place: animation - 1, time}));
  return ownList.find(({place}) => place === animationIndex) || ownList.find(({place}) => place > animationIndex) || ownList[0] || null;
}

// Give me the place of the animation to show: `animationIndex` when one of the marks is shown there or in no animation at all, else the
// first animation after it that shows one, else the first before it. `secondList` holds the second each animation is shown at;
// `seek` moves the page to a second, and the page stands where it stood when the answer comes.
export async function findShowingAnimation({markList, secondList, animationIndex, seek, isShown}) {
  if (markList.length === 0 || markList.some(isShown)) {
    return animationIndex;
  }
  const placeList = secondList.map((_, place) => place);
  const otherList = [...placeList.slice(animationIndex + 1), ...placeList.slice(0, animationIndex)];
  let found = animationIndex;
  for (const place of otherList) {
    await seek(secondList[place]);
    if (markList.some(isShown)) {
      found = place;
      break;
    }
  }
  await seek(secondList[animationIndex]);
  return found;
}
