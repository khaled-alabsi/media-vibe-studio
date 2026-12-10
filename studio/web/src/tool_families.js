// Tools that do the same job. The picker shows each family as one card, with every tool of it as a style on that card;
// the first one named is the card's picture.
export const TOOL_FAMILIES = [
  {name: "Compare", tools: ["versus", "face_off", "duel_rows", "lineup", "score_screen"]},
  {name: "Conversation", tools: ["dialogue", "retro_dialogue", "hosts"]},
  {name: "Section title", tools: ["chapter", "split_title"]},
  {name: "Tree", tools: ["tree", "mind_map", "breakdown"]},
  {name: "Steps", tools: ["process_path", "board_path", "cycle"]},
  {name: "Computer memory", tools: ["pc_build", "hardware_stack", "laptop_xray"]},
  {name: "Game", tools: ["arcade_machine", "game_cabinet"]},
  {name: "Map", tools: ["map", "globe"]},
];

// A tool that does several jobs by its `kind` box offers each as a card of its own: give me {title, entry} per kind its
// example names (`example.by_kind`), the entry drawn with that kind's content and actions and naming a new scene by the
// kind; none for any other tool.
export function listKindEntries(entry) {
  const example = entry.example || {};
  return Object.entries(example.by_kind || {}).map(([kind, data]) => {
    const title = entry.dataSchema.properties.kind.enum_titles[kind];
    const events = example.starts_by_kind[kind].map((action, at) => ({animation: at + 1, action}));
    return {title, entry: {...entry, sceneName: title, example: {...example, data, events}}};
  });
}

// Give me the groups of the picker as cards: a card is one tool, or a family with every tool of it the groups hold. A
// family stands where its first tool stands; `current` is the card's tool when it belongs to the family.
export function listCards(groupList, current) {
  const entryDict = Object.fromEntries(groupList.flatMap((group) => group.entries).map((entry) => [entry.name, entry]));
  const placedList = new Set();
  return groupList
    .map((group) => ({
      name: group.name,
      cards: group.entries.flatMap((entry) => {
        const family = TOOL_FAMILIES.find((candidate) => candidate.tools.includes(entry.name));
        const memberList = family ? family.tools.map((name) => entryDict[name]).filter(Boolean) : [];
        if (memberList.length < 2) {
          return [{entry, family: null, memberList: []}];
        }
        if (placedList.has(family.name)) {
          return [];
        }
        placedList.add(family.name);
        return [{entry: memberList.find((member) => member.name === current) || memberList[0], family, memberList}];
      }),
    }))
    .filter((group) => group.cards.length > 0);
}
