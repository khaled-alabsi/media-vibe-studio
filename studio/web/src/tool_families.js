import {sayToolName} from "./project_model.js";
import {isNamedBySearch} from "./tool_search.js";

// Tools that do the same job are one tool with looks: the picker shows each family as one card, with every tool of it as a look on that
// card, and the form of a scene offers the looks of its tool. The first one named is the look a new scene starts with.
export const TOOL_FAMILIES = [
  {name: "Compare", tools: ["versus", "face_off", "duel_rows", "lineup", "score_screen"]},
  {name: "Conversation", tools: ["hosts", "dialogue", "retro_dialogue"]},
  {name: "Title card", tools: ["chapter", "split_title", "kinetic_text"]},
  {name: "Idea and its parts", tools: ["tree", "mind_map", "breakdown"]},
  {name: "Boxes with arrows", tools: ["flowchart", "process_path", "state_machine"]},
  {name: "Road with stops", tools: ["agenda", "board_path", "cycle"]},
  {name: "What a computer holds", tools: ["hardware_stack", "pc_build", "laptop_xray"]},
  {name: "Recording", tools: ["screen_recording", "arcade_machine", "game_cabinet"]},
  {name: "Places", tools: ["map", "globe", "place_dive"]},
  {name: "In memory", tools: ["memorial_photo", "memorial_fade", "comic_farewell", "jewel_farewell", "popup_farewell", "train_farewell", "sea_farewell", "march_farewell", "sheet_farewell", "cell_farewell", "hall_farewell", "recital_farewell", "highway_farewell"]},
  {name: "Somebody's works", tools: ["lobby_wall", "video_shelf", "film_archive", "film_cans", "record_crate", "gold_disc_wall", "poster_wall", "sound_wave", "sea_prints"]},
  {name: "A life in pictures", tools: ["film_reel", "year_ruler", "tour_photos", "sketch_strip", "role_run", "comic_page", "comic_roles", "comic_photo",
                                       "jewel_necklace", "jewel_roles", "jewel_photo", "popup_life", "popup_roles", "popup_photo", "train_life", "train_roles", "train_photo",
                                       "poster_fold", "poster_tear", "poster_column", "sound_bars", "sound_rings", "sound_string", "thread_cloth", "book_pages", "card_table", "gramophone_table", "sea_shore", "sea_steps", "sea_dawn", "march_walk",
                                       "highway_life", "highway_roles", "highway_photo"]},
  {name: "Look here on a photo", tools: ["spotlight_photo", "brush_photo", "face_tour", "depth_photo"]},
  {name: "Somebody's words", tools: ["transcript_quote", "clipping_photo", "poster_quote", "sound_quote", "sea_sand", "march_quote", "sheet_quote", "cell_quote", "hall_quote", "recital_quote", "thread_quote", "book_quote", "card_quote", "gramophone_quote", "boardgame_quote", "medal_quote", "hands_quote", "workshop_quote", "verse_quote", "wardrobe_quote", "musicbox_quote", "comic_quote", "jewel_quote", "popup_quote", "train_quote", "highway_quote"]},
  {name: "Who is it", tools: ["set_take", "stage_bar", "poster_print", "march_rise", "sheet_secret", "cell_wall", "hall_doors", "recital_opening"]},
  {name: "Bar chart", tools: ["bar_panels", "racing_bars"]},
  {name: "Flow of amounts", tools: ["sankey", "funnel"]},
  {name: "Table", tools: ["results_table", "heat_map"]},
  {name: "List", tools: ["data_structure", "linked_list"]},
];

// Give me the family of a tool, or null when it stands alone.
export function findFamily(toolName) {
  return TOOL_FAMILIES.find((family) => family.tools.includes(toolName)) || null;
}

// Give me the catalogue's entries of the looks a scene with this tool can take, its own among them; none when there is no other.
export function listLooks(entryList, toolName) {
  const nameList = findFamily(toolName)?.tools ?? [];
  const lookList = nameList.map((name) => entryList.find((entry) => entry.name === name)).filter(Boolean);
  return lookList.length > 1 ? lookList : [];
}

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

// A tool that draws two different things (a room of things, or 1 in 3 dots) stands in the picker as a card for each: give me {title, hint, entry} per
// card, first the tool's own (named by `example.card_name` where it has one), then its `example.other_cards`; none for any other tool.
export function listCardEntries(entry) {
  const {card_name: ownTitle, other_cards: otherList = [], ...example} = entry.example || {};
  if (otherList.length === 0) {
    return [];
  }
  const own = {title: ownTitle ?? sayToolName(entry.name), hint: entry.example.card_hint ?? entry.hint, entry: ownTitle ? {...entry, sceneName: ownTitle} : entry};
  return [own, ...otherList.map(({title, hint, data, events}) => ({title, hint, entry: {...entry, sceneName: title, example: {...example, starts_with: undefined, data, events}}}))];
}

// Give me the groups of the picker as cards: a card is one tool, or a family with every look of it in `entryList` (the whole
// catalogue), also where the group holds only some of them. A family stands where its first tool of the groups stands. Its picture is the look
// `current` when that is the scene's tool, else the family's first look, or the one that stands first in a search's answer (`isSearch`).
// The card's `title` is the family's name, or the look's own where the words of the `search` name that look and not the family.
export function listCards(groupList, current, entryList, {isSearch = false, search = ""} = {}) {
  const placedList = new Set();
  return groupList
    .map((group) => ({
      name: group.name,
      cards: group.entries.flatMap((entry) => {
        const lookList = listLooks(entryList, entry.name);
        if (lookList.length === 0) {
          return [{entry, family: null, memberList: []}];
        }
        const family = findFamily(entry.name);
        if (placedList.has(family.name)) {
          return [];
        }
        placedList.add(family.name);
        const shown = isSearch ? entry : lookList.find((look) => look.name === current) || lookList[0];
        const isLookNamed = isNamedBySearch(sayToolName(shown.name), search) && !isNamedBySearch(family.name, search);
        return [{entry: shown, family, memberList: lookList, title: isLookNamed ? sayToolName(shown.name) : family.name}];
      }),
    }))
    .filter((group) => group.cards.length > 0);
}
