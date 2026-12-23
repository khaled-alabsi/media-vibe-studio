// The picker of tools: each tool is a card with a small picture of its example and its purpose in one line, sorted into
// use cases (maths graphs, statistics, machine learning, processes, software and the rest, listed in
// `agent-context/tool_groups.json`), with a search box. `title` and
// `hint` say what a pick does: a new scene, or a new tool for this scene.
import {useState} from "react";
import {Button, Modal, Text, TextInput, UnstyledButton} from "@mantine/core";
import {useMediaQuery} from "@mantine/hooks";
import {Thumb} from "./Thumb.jsx";
import {findExampleFrame, isMadeForFrame, sayFrameNote} from "./frame_shape.js";
import {buildSceneFromTemplate, sayToolName, splitShortText} from "./project_model.js";
import {makeCardProps} from "./refused_card.js";
import {MOTION_MS} from "./theme.js";
import {groupTools, listGroupNames, listGroupTools} from "./tool_groups.js";
import {isNamedBySearch, rankToolMatch, searchWordsOf} from "./tool_search.js";
import {listCardEntries, listCards, listKindEntries} from "./tool_families.js";

const PHONE_QUERY = "(max-width: 820px)";
const ALL_GROUPS = "All";

// Give me the first part of a tool's help text, with "…" when there is more.
export function shortUse(text) {
  const {short, rest} = splitShortText(text);
  return `${short}${rest ? "…" : ""}`;
}

// A tool made for the other frame shows its example in that frame, says so, and cannot be chosen.
// `title` and `hint` are the card's own where one tool stands as several cards; `label` is its name for a screen reader.
function ToolCard({entry, title = sayToolName(entry.name), hint = entry.hint, label = `Tool ${entry.name}`, isCurrent, look, onPick}) {
  const exampleFrame = findExampleFrame(entry, look.resolution);
  const frameNote = sayFrameNote(entry, look.resolution);
  const item = {scene: buildSceneFromTemplate(entry, "example", "", exampleFrame), resolution: exampleFrame,
                style: look.style, colours: look.colours};
  return (
    <li>
      <UnstyledButton className={isCurrent ? "tool-row chosen" : "tool-row"} aria-label={label} {...makeCardProps(frameNote, () => onPick(entry))}>
        <Thumb item={item} className="tool-thumb" label={`Example of ${title}`} />
        <strong>{title}</strong>
        <small>{hint || shortUse(entry.useFor)}</small>
        {entry.notice && <small className="tool-notice">{entry.notice}</small>}
        {frameNote && <small className="tool-notice">{frameNote}</small>}
      </UnstyledButton>
    </li>
  );
}

// tools that do the same job: one card with the picture of one of them, and each of them as a style under it
function FamilyCard({entry, family, title = family.name, memberList, current, look, onPick}) {
  const exampleFrame = findExampleFrame(entry, look.resolution);
  const item = {scene: buildSceneFromTemplate(entry, "example", "", exampleFrame), resolution: exampleFrame,
                style: look.style, colours: look.colours};
  const otherFrameList = memberList.filter((member) => !isMadeForFrame(member, look.resolution));
  return (
    <li className={family.tools.includes(current) ? "tool-row tool-family chosen" : "tool-row tool-family"}>
      <UnstyledButton className="tool-family-picture" aria-label={`${family.name}, drawn as ${sayToolName(entry.name)}`}
                      {...makeCardProps(sayFrameNote(entry, look.resolution), () => onPick(entry))}>
        <Thumb item={item} className="tool-thumb" label={`Example of ${sayToolName(entry.name)}`} />
        <strong>{title}</strong>
      </UnstyledButton>
      <small>{entry.hint || shortUse(entry.useFor)}</small>
      <div className="tool-styles" role="group" aria-label={`Styles of ${family.name}`}>
        {memberList.map((member) => (
          <Button key={member.name} size="compact-sm" variant={member.name === current ? "filled" : "default"} aria-label={`Tool ${member.name}`}
                  title={member.hint || shortUse(member.useFor)} data-disabled={otherFrameList.includes(member) || undefined}
                  {...makeCardProps(sayFrameNote(member, look.resolution), () => onPick(member))}>{sayToolName(member.name)}</Button>
        ))}
      </div>
      {otherFrameList.map((member) => (
        <small key={member.name} className="tool-notice">{`${sayToolName(member.name)}: ${sayFrameNote(member, look.resolution)}`}</small>
      ))}
    </li>
  );
}

// a tool of several kinds: one card, whose picture picks the kind it shows, with each kind as a button under it
function KindCard({entry, kindList, isCurrent, look, onPick}) {
  const item = {scene: buildSceneFromTemplate(kindList[0].entry, "example", "", look.resolution), resolution: look.resolution,
                style: look.style, colours: look.colours};
  return (
    <li className={isCurrent ? "tool-row tool-family chosen" : "tool-row tool-family"}>
      <UnstyledButton className="tool-family-picture" aria-label={`${entry.example.card_name}, starting as ${kindList[0].title}`} onClick={() => onPick(kindList[0].entry)}>
        <Thumb item={item} className="tool-thumb" label={`Example of ${entry.example.card_name}`} />
        <strong>{entry.example.card_name}</strong>
        <small>{entry.hint || shortUse(entry.useFor)}</small>
      </UnstyledButton>
      <div className="tool-styles" role="group" aria-label={`Kinds of ${entry.example.card_name}`}>
        {kindList.map((kind) => (
          <Button key={kind.title} size="compact-sm" variant="default" aria-label={`Tool ${entry.name} ${kind.title}`}
                  onClick={() => onPick(kind.entry)}>{kind.title}</Button>
        ))}
      </div>
    </li>
  );
}

// a ready-made scene: its own picture, its name and what it is for
function ReadySceneCard({template, look, onPick}) {
  const item = {scene: {...template.scene, id: "example"}, resolution: look.resolution, style: look.style, colours: look.colours,
                sceneTemplate: template.folder};
  return (
    <li>
      <UnstyledButton className="tool-row" aria-label={`Ready-made scene ${template.name}`} onClick={() => onPick(template)}>
        <Thumb item={item} className="tool-thumb" label={`Picture of ${template.name}`} />
        <strong>{template.name}</strong>
        <small>{template.hint}</small>
      </UnstyledButton>
    </li>
  );
}

// `look` is {resolution, style, colours} of the project: the examples are drawn the way the project's scenes are.
// `readyScenes` (a new scene only) are the ready-made scenes, already in the order they are offered in.
export function ToolPicker({catalogue, current, title, hint, look, readyScenes = [], onPickReady, onPick, onClose}) {
  const [search, setSearch] = useState("");
  const [groupName, setGroupName] = useState(ALL_GROUPS);
  const isPhone = useMediaQuery(PHONE_QUERY);
  const words = search.trim().toLowerCase();
  // a tool whose name holds the words comes before one whose description only mentions them (`tool_search.js`)
  const rankOf = (entry) => rankToolMatch({name: sayToolName(entry.name), description: `${entry.hint ?? ""} ${entry.useFor ?? ""}`,
                                          words: searchWordsOf(entry.name)}, words);
  const nameMatchList = catalogue.templates.filter((entry) => rankOf(entry) === 2);
  const textMatchList = catalogue.templates.filter((entry) => rankOf(entry) === 1);
  const matchList = words ? [...nameMatchList, ...textMatchList] : catalogue.templates;
  const readyList = words ? readyScenes.filter((template) => `${template.name} ${template.hint}`.toLowerCase().includes(words)) : readyScenes;
  const groupList = groupTools(matchList);
  // under "All" each tool stands once, at its home use case; a use case's chip shows every tool that serves it
  const shownGroupList = groupName === ALL_GROUPS ? groupList : [listGroupTools(matchList, groupName)].filter((group) => group.entries.length > 0);
  // a search lists the best match first, whatever the group; with no search the tools stand in their groups
  const isFlat = Boolean(words);
  const flatList = isFlat ? matchList.filter((entry) => shownGroupList.some((group) => group.entries.includes(entry))) : [];
  const cardGroupList = listCards(isFlat ? [{name: "", entries: flatList}] : shownGroupList, current, catalogue.templates, {isSearch: isFlat, search: words});
  const drawCards = (cardList) => cardList.map((card) => (card.family
    ? <FamilyCard key={card.family.name} {...card} current={current} look={look} onPick={onPick} /> : cardOf(card.entry)));
  const cardOf = (entry) => {
    const ownCardList = listCardEntries(entry);
    if (ownCardList.length > 0) {
      const cardList = ownCardList.map((card, at) => ({...card, label: at === 0 ? undefined : `Tool ${entry.name} ${card.title}`}));
      // in a search the card that has the words in its own name stands before the other one
      const rankOfCard = (card) => rankToolMatch({name: card.title, description: card.hint ?? ""}, words);
      return (isFlat ? [...cardList].sort((one, other) => rankOfCard(other) - rankOfCard(one)) : cardList)
        .map((card) => <ToolCard key={card.title} {...card} isCurrent={entry.name === current} look={look} onPick={onPick} />);
    }
    const kindList = listKindEntries(entry);
    return kindList.length > 0
      ? <KindCard key={entry.name} entry={entry} kindList={kindList} isCurrent={entry.name === current} look={look} onPick={onPick} />
      : <ToolCard key={entry.name} entry={entry} isCurrent={entry.name === current} look={look} onPick={onPick} />;
  };
  // a search that names a tool shows the tool first, the ready-made scenes that mention it after it
  const isToolNamed = nameMatchList.some((entry) => isNamedBySearch(sayToolName(entry.name), words));
  const readySection = readyList.length > 0 && (
    <section aria-label="Ready-made scenes">
      <Text className="tool-group-title" fw={600} size="sm" c="dimmed">Ready-made scenes</Text>
      <ul className="tool-list">{readyList.map((template) => <ReadySceneCard key={template.folder} template={template} look={look} onPick={onPickReady} />)}</ul>
    </section>
  );
  return (
    <Modal opened onClose={onClose} title={title} size={900} fullScreen={Boolean(isPhone)}
           classNames={{content: "tool-picker-content", body: "tool-picker-body"}}
           transitionProps={{duration: MOTION_MS}} closeButtonProps={{"aria-label": "Close"}}>
      <Text size="sm" c="dimmed" mb="xs">{hint}</Text>
      <TextInput type="search" id="search-tools" name="search-tools" placeholder="Search: chart, map, board…" aria-label="Search tools" value={search}
                 onChange={(event) => { setSearch(event.currentTarget.value); setGroupName(ALL_GROUPS); }}    // a new search looks in every kind
                 data-autofocus />
      <div className="chips tool-groups" role="group" aria-label="Kinds of tool">
        {[ALL_GROUPS, ...listGroupNames(catalogue.templates)].map((name) => (
          <Button key={name} size="compact-sm" variant={name === groupName ? "filled" : "default"} aria-pressed={name === groupName}
                  onClick={() => setGroupName(name)}>{name}</Button>
        ))}
      </div>
      <div className="tool-sections">
        {!isToolNamed && readySection}
        {isFlat ? cardGroupList.map((group) => <ul key="found" className="tool-list">{drawCards(group.cards)}</ul>) : cardGroupList.map((group) => (
          <section key={group.name} aria-label={group.name}>
            <Text className="tool-group-title" fw={600} size="sm" c="dimmed">{group.name}</Text>
            <ul className="tool-list">{drawCards(group.cards)}</ul>
          </section>
        ))}
        {isToolNamed && readySection}
        {matchList.length === 0 && <Text c="dimmed" mt="sm">No tool matches “{search.trim()}”.</Text>}
      </div>
    </Modal>
  );
}
