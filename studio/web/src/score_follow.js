// A score decides more than its own number: the words on the badge, the tick or the cross, the length of a bar, the BEST tag and the side that
// is lit as the winner. Each of them follows a changed score as long as it said the same as the score before the change. What a person set
// against the score stays as they set it.
import {readTypedNumber} from "./picture_typing.js";

const FILL_SLACK = 0.011;           // a bar's share is written with two digits, so 12 of 14 stands as 0.86

const readNumbersIn = (text) => (String(text ?? "").match(/\d+(?:\.\d+)?/g) || []).map(Number);

// Give me the places of the largest numbers of a list, or of the smallest; none when a number is missing.
function findBestPlaces(numberList, isLessBetter = false) {
  if (numberList.length === 0 || numberList.some((number) => typeof number !== "number")) {
    return [];
  }
  const best = isLessBetter ? Math.min(...numberList) : Math.max(...numberList);
  return numberList.flatMap((number, place) => (number === best ? [place] : []));
}

const isSame = (one, other) => JSON.stringify(one) === JSON.stringify(other);
const holdsAll = (numberList) => numberList.length > 0 && numberList.every((number) => typeof number === "number");

// ---- the one thing that is lit ----

// Give me the animations with the winner's light moved from `oldId` to `newId`. A scene that lights several, one after another, tells of each
// of them, so nothing moves there.
function moveLight(animationList, isMoved, newId) {
  const litList = animationList.flatMap((animation) => animation.events || []).filter((event) => event.action === "highlight");
  if (litList.length !== 1 || litList[0].targets?.length !== 1 || !isMoved(litList[0].targets[0])) {
    return animationList;
  }
  return animationList.map((animation) => ((animation.events || []).includes(litList[0])
    ? {...animation, events: animation.events.map((event) => (event === litList[0] ? {...event, targets: [newId]} : event))} : animation));
}

// ---- contenders with a score each (versus, lineup, face_off) ----

// The words of a badge that name the score ("13 of 14 work") say the new one; a score typed into those words is the score.
function followWords(before, side, mostScore) {
  const isScoreChanged = before.score !== side.score || before.score_of !== side.score_of;
  const oldNumbers = readNumbersIn(before.result);
  if (isScoreChanged && before.result === side.result && side.score !== undefined) {
    const isNamed = isSame(oldNumbers, [before.score, before.score_of]) || isSame(oldNumbers, [before.score]);
    const written = [side.score, side.score_of ?? before.score_of];
    let place = 0;
    return isNamed ? {...side, result: side.result.replace(/\d+(?:\.\d+)?/g, () => String(written[place++]))} : side;
  }
  if (isScoreChanged || before.result === side.result || side.score === undefined) {
    return side;
  }
  const [score, of, ...rest] = readNumbersIn(side.result);
  const isWhole = (number) => Number.isInteger(number) && number <= mostScore;
  if (!isWhole(score) || rest.length > 0 || !/^\d/.test(side.result.trim())) {
    return side;
  }
  if (of !== undefined) {
    return side.score_of !== undefined && isWhole(of) && of > 0 && score <= of ? {...side, score, score_of: of} : side;
  }
  return oldNumbers[0] === before.score && score <= (side.score_of ?? mostScore) ? {...side, score} : side;
}

function followSides(entry, scene, data) {
  const sideSchema = entry.dataSchema.properties.sides.items.properties;
  const beforeById = new Map(scene.data.sides.map((side) => [side.id, side]));
  const isChanged = data.sides.some((side) => ["score", "score_of", "result"].some((key) => beforeById.has(side.id) && beforeById.get(side.id)[key] !== side[key]));
  if (!isChanged) {
    return null;
  }
  // 1. each side's own words and the number tried
  let sides = data.sides.map((side) => {
    const before = beforeById.get(side.id);
    const worded = before ? followWords(before, side, sideSchema.score.maximum) : side;
    const isPastEnd = worded.score_of !== undefined && worded.score > worded.score_of && worded.score !== before?.score;
    return isPastEnd ? {...worded, score_of: worded.score} : worded;
  });
  // sides measured against the same number stay so: a score past it raises it for all of them
  const raised = sides.find((side) => side.score_of > beforeById.get(side.id)?.score_of && side.score_of === side.score);
  const sharedTotal = raised && beforeById.get(raised.id).score_of;
  sides = sides.map((side) => (raised && side !== raised && side.score_of === sharedTotal ? {...side, score_of: raised.score_of} : side));
  const readScores = (list) => list.map((side) => side.score);
  const [oldScores, newScores] = [readScores(scene.data.sides), readScores(sides)];
  if (!holdsAll(newScores) || isSame(oldScores, newScores)) {
    return {data: {...data, sides}, animations: scene.animations};
  }
  // 2. the tick or the cross
  const [oldBest, newBest] = [findBestPlaces(oldScores), findBestPlaces(newScores)];
  const isGood = (side) => (side.result_kind ?? "good") === "good";
  const isAgreed = oldBest.length > 0 && scene.data.sides.every((side, place) => isGood(side) === oldBest.includes(place));
  const isWinnerCrossed = newBest.some((place) => !isGood(sides[place]));
  const isTickKept = data.sides.every((side) => side.result_kind === beforeById.get(side.id)?.result_kind);
  if (sideSchema.result_kind && isTickKept && (isAgreed || isWinnerCrossed)) {
    sides = sides.map((side, place) => {
      const isBest = newBest.includes(place);
      return isGood(side) === isBest || (isBest === false && !isAgreed && oldBest.length > 0) ? side : {...side, result_kind: isBest ? "good" : "bad"};
    });
  }
  // 3. the winner that is lit; before the first scores the light is the winner's only where the tool crowns one
  const crownsOne = entry.actions.highlight?.max_targets === 1;
  const oldWinnerSet = new Set(oldBest.length > 0 ? oldBest.map((place) => scene.data.sides[place].id) : crownsOne ? sides.map((side) => side.id) : []);
  const newWinners = newBest.map((place) => sides[place].id);
  const animations = newWinners.length === 1 ? moveLight(scene.animations, (id) => oldWinnerSet.has(id), newWinners[0]) : scene.animations;
  return {data: {...data, sides}, animations};
}

// ---- a score screen's rows ----

// Give me how full each bar of a row is by its texts: "12 / 14" by itself, plain numbers against the largest of them. Null when the row's texts
// are not all of one kind.
function measureRow(values) {
  const fractions = values.map(({text}) => /^\s*(\d+(?:\.\d+)?)\s*(?:\/|of)\s*(\d+(?:\.\d+)?)\s*$/i.exec(text ?? ""));
  if (fractions.every((found) => found && Number(found[2]) > 0)) {
    return fractions.map(([, part, whole]) => Math.min(1, Number(part) / Number(whole)));
  }
  const numbers = values.map(({text}) => readTypedNumber(text ?? "")).map((number) => (number === null ? null : Number(number)));
  const largest = Math.max(...numbers);
  return numbers.every((number) => number !== null && number >= 0) && largest > 0 ? numbers.map((number) => number / largest) : null;
}

function followRow(before, row) {
  const isTextChanged = before && before.values.length === row.values.length && row.values.some((value, place) => value.text !== before.values[place].text);
  const hasRange = row.values.some((value) => value.range);
  const shares = isTextChanged && !hasRange ? measureRow(row.values) : null;
  if (!shares) {
    return row;
  }
  const oldShares = measureRow(before.values);
  // a row whose old texts were no numbers (half typed, or "-") says nothing against its bars
  const isBarAgreed = before.values.some((value) => value.fill !== undefined)
    && (oldShares === null || before.values.every((value, place) => value.fill === undefined || Math.abs(value.fill - oldShares[place]) <= FILL_SLACK));
  const taggedList = before.values.flatMap((value, place) => (value.best ? [place] : []));
  const isTaggedBy = (isLessBetter) => isSame(findBestPlaces(oldShares ?? [], isLessBetter), taggedList);
  const isTagFollowing = taggedList.length > 0 && (oldShares === null || isTaggedBy(false) || isTaggedBy(true));
  const bestPlaces = findBestPlaces(shares, oldShares !== null && !isTaggedBy(false) && isTaggedBy(true));
  return {...row, values: row.values.map((value, place) => {
    const {best, ...plain} = value;
    return {...plain, ...(isBarAgreed ? {fill: Math.round(shares[place] * 100) / 100} : {}),
            ...(isTagFollowing ? (bestPlaces.includes(place) ? {best: true} : {}) : best === undefined ? {} : {best})};
  })};
}

// Give me the text with the first place that writes `oldName` as words of its own ("Ana", not the "Ana" of "Anabel") writing `newName`.
function renameIn(text, oldName, newName) {
  const plain = oldName.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  return text.replace(new RegExp(`(?<![\\p{L}\\p{N}])${plain}(?![\\p{L}\\p{N}])`, "u"), () => newName);
}

// Give me the places of the players that are best in the most rows by their tags.
function findLeaders(rows, playerCount) {
  const countList = Array.from({length: playerCount}, (_, place) => rows.filter((row) => row.values[place]?.best).length);
  const most = Math.max(...countList);
  return most > 0 ? countList.flatMap((count, place) => (count === most ? [place] : [])) : [];
}

// The closing line names a player ("Model A wins on score."): it takes a player's new name, and the new leader's where it named the old one
// and nobody else. A line that was written anew stays as it is.
function followClosingLine(before, data) {
  const line = data.banner?.text;
  if (typeof line !== "string" || line !== before.banner?.text) {
    return data;
  }
  const oldNameById = new Map(before.players.map((player) => [player.id, player.name]));
  const renamed = data.players.filter((player) => player.name && oldNameById.get(player.id) && oldNameById.get(player.id) !== player.name)
    .reduce((text, player) => renameIn(text, oldNameById.get(player.id), player.name), line);
  const [oldLeaders, newLeaders] = [findLeaders(before.rows, before.players.length), findLeaders(data.rows, data.players.length)];
  const isSamePlayers = isSame(before.players.map((player) => player.id), data.players.map((player) => player.id));
  const namedList = data.players.flatMap((player, place) => (player.name && renameIn(renamed, player.name, "\u0000") !== renamed ? [place] : []));
  const isLeaderMoved = isSamePlayers && oldLeaders.length === 1 && newLeaders.length === 1 && oldLeaders[0] !== newLeaders[0] && isSame(namedList, oldLeaders);
  const text = isLeaderMoved ? renameIn(renamed, data.players[oldLeaders[0]].name, data.players[newLeaders[0]].name) : renamed;
  return text === line ? data : {...data, banner: {...data.banner, text}};
}

function followScreen(entry, scene, data) {
  const beforeById = new Map(scene.data.rows.map((row) => [row.id, row]));
  const followed = {...data, rows: data.rows.map((row) => followRow(beforeById.get(row.id), row))};
  return {data: followClosingLine(scene.data, followed), animations: scene.animations};
}

// ---- blocks of numbers ----

// The BEST tag follows the number it was given for: the changed number, when the tagged block held the best of it before.
function followBlocks(entry, scene, data) {
  // numbers written with a unit ("45%") are compared where every block has the same one: 900K and 45% have no order
  const readColumn = (blockList, place) => {
    const numberList = blockList.map((block) => block.numbers?.[place]);
    const unitSet = new Set(numberList.map((number) => (number?.text ?? "").replace(/[\d.,\s]+/g, "")));
    return numberList.map((number) => {
      const written = number?.text === undefined ? number?.value : readTypedNumber(number.text);
      return unitSet.size > 1 || written === null || written === undefined ? undefined : Number(written);
    });
  };
  const isSameList = isSame(scene.data.blocks.map((block) => block.id), data.blocks.map((block) => block.id));
  const columnCount = Math.max(0, ...data.blocks.map((block) => block.numbers?.length ?? 0));
  let animations = scene.animations;
  for (let place = 0; isSameList && place < columnCount; place += 1) {
    const [before, after] = [readColumn(scene.data.blocks, place), readColumn(data.blocks, place)];
    if (isSame(before, after) || !holdsAll(before) || !holdsAll(after)) {
      continue;
    }
    for (const isLessBetter of [false, true]) {
      const oldBest = findBestPlaces(before, isLessBetter).map((at) => data.blocks[at].id);
      const newBest = findBestPlaces(after, isLessBetter);
      if (oldBest.length < before.length && newBest.length === 1) {
        const moved = moveLight(animations, (id) => oldBest.includes(id), data.blocks[newBest[0]].id);
        if (moved !== animations) {
          return {data, animations: moved};
        }
      }
    }
  }
  return {data, animations};
}

// tool -> the list that holds its numbers, and how what they decide follows them
const FOLLOWERS = {
  versus: {listKey: "sides", follow: followSides},
  lineup: {listKey: "sides", follow: followSides},
  face_off: {listKey: "sides", follow: followSides},
  score_screen: {listKey: "rows", follow: followScreen},
  stat_blocks: {listKey: "blocks", follow: followBlocks},
};

// Give me the changed scene with everything a changed score decides brought in line with it. `oldScene` is the scene before the change.
export function followScores(entry, oldScene, scene) {
  const follower = FOLLOWERS[entry.name];
  if (!follower || !Array.isArray(oldScene.data?.[follower.listKey]) || !Array.isArray(scene.data?.[follower.listKey])) {
    return scene;
  }
  const followed = follower.follow(entry, {data: oldScene.data, animations: scene.animations}, scene.data);
  return followed ? {...scene, ...followed} : scene;
}
