// The boxes of a song: one for each part of the style (genre, first sound, drums) and one for each section of the words. A closed box shows
// its name and its text; an open one is edited in place.
import {Accordion, ActionIcon, Autocomplete, Button, Group, Switch, Text, Textarea, TextInput} from "@mantine/core";
import {IconArrowDown, IconArrowUp, IconCopy, IconTrash} from "@tabler/icons-react";

export const TAG_LIST = ["Verse 1", "Verse 2", "Pre-Chorus", "Chorus", "Final Chorus", "Bridge", "Build", "Drop", "Breakdown", "Instrumental", "Guitar Solo", "Climax", "Outro"];
const FIRST_SOUND_MARK = "{first sound}";

function MoveButtons({name, place, count, onMove}) {
  return (
    <>
      <ActionIcon onClick={() => onMove(-1)} disabled={place === 0} title={`Move ${name} up`} aria-label={`Move ${name} up`}><IconArrowUp size={18} /></ActionIcon>
      <ActionIcon onClick={() => onMove(1)} disabled={place === count - 1} title={`Move ${name} down`} aria-label={`Move ${name} down`}><IconArrowDown size={18} /></ActionIcon>
    </>
  );
}

const DeleteButton = ({name, onDelete}) => (
  <ActionIcon color="red" variant="filled" onClick={onDelete} title={`Delete ${name}`} aria-label={`Delete ${name}`}><IconTrash size={18} /></ActionIcon>
);

export function LayerBox({layer, isInstrumental, place, count, onChange, onMove, onDelete}) {
  const isOn = layer.isOn !== false;
  const isSilent = isInstrumental && layer.id === "voice";
  const [before, after] = (layer.pattern ?? "{}").split("{}");
  const choiceList = (layer.choices ?? []).filter((choice) => choice !== layer.text);
  return (
    <Accordion.Item value={layer.id} data-off={!isOn || isSilent || undefined}>
      <Accordion.Control>
        <span className="box-title">{layer.title}</span>
        <span className="box-text">{isSilent ? "left out: only music" : isOn ?(layer.text && `${layer.text}${layer.id === "speed" ? after : ""}`) || "empty" : "left out"}</span>
      </Accordion.Control>
      <Accordion.Panel>
        <Textarea name={`layer-${layer.id}`} aria-label={layer.title} autosize minRows={2} size="md" value={layer.text}
                  onChange={(event) => onChange({text: event.currentTarget.value})} />
        {(before || after) && <Text className="note">The model reads: {before}{layer.text || "…"}{after}</Text>}
        {choiceList.length > 0 && (
          <div className="choices" role="group" aria-label={`Ready texts for ${layer.title}`}>
            {choiceList.map((choice) => <Button key={choice} className="choice" onClick={() => onChange({text: choice, isOn: true})}>{choice}</Button>)}
          </div>
        )}
        <TextInput mt="sm" name={`layer-name-${layer.id}`} label="Name of this box" value={layer.title} onChange={(event) => onChange({title: event.currentTarget.value})} />
        <Group mt="sm" gap="xs">
          <Switch className="grows" size="md" label="In the song" checked={isOn} onChange={(event) => onChange({isOn: event.currentTarget.checked})} />
          <MoveButtons name={layer.title} place={place} count={count} onMove={onMove} />
          <DeleteButton name={layer.title} onDelete={onDelete} />
        </Group>
      </Accordion.Panel>
    </Accordion.Item>
  );
}

export function SectionBox({section, firstSound, isInstrumental, place, count, onChange, onMove, onCopy, onDelete}) {
  const tag = firstSound ? section.tag.replace(FIRST_SOUND_MARK, firstSound) : section.tag.replace(/\s*-?\s*\{first sound\}/, "");
  return (
    <Accordion.Item value={section.id}>
      <Accordion.Control>
        <span className="box-title">{tag || "No name"}</span>
        {!isInstrumental && <span className="box-text box-words">{section.words || "no words"}</span>}
      </Accordion.Control>
      <Accordion.Panel>
        <Autocomplete name={`section-tag-${section.id}`} label="What happens here" size="md" data={TAG_LIST} value={section.tag} onChange={(value) => onChange({tag: value})} />
        {section.tag.includes(FIRST_SOUND_MARK) && <Text className="note">{FIRST_SOUND_MARK} is the text of the box “First sound”.</Text>}
        {!isInstrumental && (
          <Textarea mt="sm" name={`section-words-${section.id}`} label="Words" autosize minRows={3} size="md" value={section.words}
                    onChange={(event) => onChange({words: event.currentTarget.value})} />
        )}
        <Group mt="sm" gap="xs" justify="flex-end">
          <ActionIcon onClick={onCopy} title={`Copy ${tag}`} aria-label={`Copy ${tag}`}><IconCopy size={18} /></ActionIcon>
          <MoveButtons name={tag} place={place} count={count} onMove={onMove} />
          <DeleteButton name={tag} onDelete={onDelete} />
        </Group>
      </Accordion.Panel>
    </Accordion.Item>
  );
}
