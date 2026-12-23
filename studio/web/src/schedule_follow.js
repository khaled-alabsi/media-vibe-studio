// A schedule whose tasks wait for each other stays true when one of them is changed on the picture. The contract names the boxes on the list of
// tasks: `schedule: {start: "start", length: "length", after: "after", inside: "span", unit: "unit", late: "delay"}`, where `after` holds the ids of
// the tasks a task waits for, `inside` the length of the timeline and `late` the action that makes a task take longer ([task id, days]).
// A task never starts before the ones it waits for end, the tasks that wait on a changed one move along, and the timeline grows to hold them.

const readList = (data, listKey) => (Array.isArray(data?.[listKey]) ? data[listKey] : []);

function findSchedule(schema) {
  const found = Object.entries(schema?.properties || {}).find(([, field]) => field.schedule !== undefined);
  return found ? {listKey: found[0], ...found[1].schedule} : null;
}

// Give me the ids of the tasks that wait on this one, directly or through others.
export function listWaitingIds(taskList, afterKey, id) {
  const found = new Set();
  const queue = [id];
  while (queue.length > 0) {
    const before = queue.shift();
    for (const task of taskList.filter((other) => (other[afterKey] || []).includes(before) && !found.has(other.id))) {
      found.add(task.id);
      queue.push(task.id);
    }
  }
  return found;
}

// Give me the tasks with each of `movedSet` starting no sooner than the ones it waits for end. As many rounds as there are tasks settle every chain; tasks that
// wait for each other in a circle stop there too, and the page says what is wrong.
function placeTasks(taskList, rule, movedSet) {
  const {start, length, after} = rule;
  let placed = taskList;
  for (let round = 0; round < taskList.length; round += 1) {
    const endOf = new Map(placed.map((task) => [task.id, task[start] + task[length]]));
    placed = placed.map((task) => {
      const earliest = Math.max(0, ...(task[after] || []).map((id) => endOf.get(id) ?? 0));
      return movedSet.has(task.id) && task[start] < earliest ? {...task, [start]: earliest} : task;
    });
  }
  return placed;
}

// Give me the last day any task ends on, the late runs of the animations counted.
function findLastDay(taskList, rule, animationList) {
  const placeOf = new Map(taskList.map((task) => [task.id, {start: task[rule.start], length: task[rule.length]}]));
  for (const {action, targets = []} of animationList.flatMap((animation) => animation.events || [])) {
    const [id, days] = targets;
    if (action !== rule.late || !placeOf.has(id) || !(Number(days) > 0)) {
      continue;
    }
    placeOf.get(id).length += Number(days);
    listWaitingIds(taskList, rule.after, id).forEach((waitingId) => { placeOf.get(waitingId).start += Number(days); });
  }
  return Math.ceil(Math.max(0, ...[...placeOf.values()].map(({start, length}) => start + length)));
}

// Give me the scene with its schedule true again after the task at `field` was changed, and what the note says of it: {scene, label}. `before` is the scene as
// it was. `isNew`: the task was added beside the one above it, and starts where that one ends. A tool with no schedule gives the scene back, with no words.
export function settleSchedule(entry, before, changed, field, {isNew = false} = {}) {
  const rule = findSchedule(entry?.dataSchema);
  const found = rule && new RegExp(`^${rule.listKey}\\.(\\d+)$`).exec(String(field));
  const given = found ? readList(changed.data, rule.listKey) : [];
  const place = Number(found?.[1]);
  if (!given[place]) {
    return {scene: changed, label: ""};
  }
  const {start, length, after, inside} = rule;
  const picked = given[place];
  const taskList = isNew && place > 0 ? given.map((task, at) => (at === place ? {...task, [start]: given[place - 1][start] + given[place - 1][length]} : task)) : given;

  // 1. The changed task and the ones that wait on it
  const placed = placeTasks(taskList, rule, new Set([picked.id, ...listWaitingIds(taskList, after, picked.id)]));
  const movedList = placed.filter((task, at) => at !== place && task[start] !== given[at][start]);

  // 2. The timeline, as long as the content lets it be
  const span = changed.data[inside];
  const most = entry.dataSchema.properties[inside]?.maximum ?? Infinity;
  const needed = Math.min(most, Math.max(span, findLastDay(placed, rule, changed.animations || [])));
  const scene = {...changed, data: {...changed.data, [inside]: needed, [rule.listKey]: placed}};

  // 3. The words of the note
  const nameKey = entry.dataSchema.properties[rule.listKey].shown_text;
  const nameOf = (task) => task[nameKey];
  const on = (day) => (changed.data[rule.unit] ? `on ${changed.data[rule.unit]} ${day}` : `at ${day}`);
  const old = readList(before?.data, rule.listKey).find((task) => task.id === picked.id);
  const now = placed[place];
  const endOf = (task) => task[start] + task[length];
  const heldBy = placed.find((task) => (now[after] || []).includes(task.id) && endOf(task) === now[start]);
  const isHeld = heldBy !== undefined && picked[start] < now[start] && old !== undefined && picked[start] !== old[start];      // pulled before the one it waits for
  const sentences = [
    isHeld ? `${nameOf(now)} waits for ${nameOf(heldBy)}, which ends ${on(endOf(heldBy))}`
      : old && now[length] !== old[length] ? `${nameOf(now)} ends ${on(endOf(now))}`
      : old && now[start] !== old[start] ? `${nameOf(now)} starts ${on(now[start])}` : "",
    movedList.length > 0 ? `${movedList.map(nameOf).join(" and ")} ${movedList.length === 1 ? "moves" : "move"} along` : "",
    needed !== span ? `The timeline now ends ${on(needed)}` : "",
  ];
  return {scene, label: sentences.filter((sentence) => sentence !== "").join(". ")};
}
