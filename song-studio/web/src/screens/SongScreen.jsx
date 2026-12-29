// Making a song: pick a style or a song template, change its boxes and words, and generate. The songs made so far stand beside it on a wide
// screen and behind a switch on a phone.
import {useEffect, useMemo, useState} from "react";
import {Accordion, Button, Menu, Modal, NumberInput, SegmentedControl, Slider, Switch, Text, TextInput} from "@mantine/core";
import {IconDeviceFloppy, IconMusic, IconPlus} from "@tabler/icons-react";
import * as client from "../studio_client.js";
import {ChoiceSheet} from "../components/ChoiceSheet.jsx";
import {DeleteDialog, NameDialog} from "../components/NameDialog.jsx";
import {LayerBox, SectionBox, TAG_LIST} from "../components/PartBox.jsx";
import {SongList} from "../components/SongList.jsx";
import {useStudio} from "../studio_context.jsx";
import {useIsWide} from "../use_is_phone.js";
import {describeLength} from "../words.js";

const DESCRIBE_AFTER_MS = 400;
const LENGTH_MARKS = [{value: 60, label: "1:00"}, {value: 180, label: "3:00"}, {value: 300, label: "5:00"}, {value: 600, label: "10:00"}];
const buildKey = () => `x${Math.random().toString(36).slice(2, 9)}`;

function moveItem(list, place, step) {
  const moved = [...list];
  [moved[place], moved[place + step]] = [moved[place + step], moved[place]];
  return moved;
}

// The prompt and the words as the server builds them, asked for a moment after the last change
function useDescription(wish, name) {
  const [described, setDescribed] = useState({prompt: "", lyrics: "", warnings: []});
  useEffect(() => {
    if (!wish) return undefined;
    let isLatest = true;
    const timer = setTimeout(() => {
      client.describeWish({...wish, fromName: name}).then((answer) => isLatest && setDescribed(answer)).catch(() => {});
    }, DESCRIBE_AFTER_MS);
    return () => { isLatest = false; clearTimeout(timer); };
  }, [wish, name]);
  return described;
}

function SongForm({source, kind, onMade}) {
  const studio = useStudio();
  const draftId = `song-${source.id}`;
  const draft = studio.draftDict[draftId];
  const wish = draft ?? source;
  const [dialog, setDialog] = useState("");
  const [isSending, setIsSending] = useState(false);
  const described = useDescription(wish, source.name);
  const change = (changeDict) => studio.changeDraft(draftId, {...wish, ...changeDict});
  const changeEntry = (field, id, changeDict) => change({[field]: wish[field].map((entry) => (entry.id === id ? {...entry, ...changeDict} : entry))});
  const firstSoundLayer = wish.layers.find((layer) => layer.id === "first-sound" && layer.isOn !== false);

  const generate = async () => {
    setIsSending(true);
    const {id: _, name: __, madeAt: ___, ...body} = wish;
    const styleName = kind === "styles" ? source.name : source.styleName;
    const song = await studio.attempt(() => client.makeSong({...body, styleName}));
    setIsSending(false);
    if (song) {
      await studio.refreshWork();
      onMade();
    }
  };
  const save = async (targetKind, item, isNew) => {
    const saved = await studio.attempt(() => (isNew ? client.saveNew : client.saveOver)(targetKind, item));
    if (!saved) return;
    await studio.refreshLibrary();
    studio.dropDraft(draftId);
    studio.go({sourceId: saved.id});
  };
  const styleName = kind === "styles" ? source.name : source.styleName;
  const isTemplate = kind === "song-templates";
  const kindWords = isTemplate ? "song template" : "style";

  return (
    <div className="song-form">
      <h2 className="part-title">The sound</h2>
      <Accordion multiple variant="separated" chevronPosition="right" keepMounted={false}>
        {wish.layers.map((layer, place) => (
          <LayerBox key={layer.id} layer={layer} isInstrumental={wish.isInstrumental} place={place} count={wish.layers.length} onChange={(changeDict) => changeEntry("layers", layer.id, changeDict)}
                    onMove={(step) => change({layers: moveItem(wish.layers, place, step)})}
                    onDelete={() => change({layers: wish.layers.filter((entry) => entry.id !== layer.id)})} />
        ))}
      </Accordion>
      <Button className="add-button" size="md" leftSection={<IconPlus size={18} />}
              onClick={() => change({layers: [...wish.layers, {id: buildKey(), title: "New box", text: "", pattern: "{}", choices: [], isOn: true}]})}>
        Add a box
      </Button>

      <h2 className="part-title">The words</h2>
      <Switch className="words-switch" size="md" label="No words: only music" checked={wish.isInstrumental} onChange={(event) => change({isInstrumental: event.currentTarget.checked})} />
      <Accordion multiple variant="separated" chevronPosition="right" keepMounted={false}>
        {wish.sections.map((section, place) => (
          <SectionBox key={section.id} section={section} firstSound={firstSoundLayer?.text} isInstrumental={wish.isInstrumental} place={place} count={wish.sections.length}
                      onChange={(changeDict) => changeEntry("sections", section.id, changeDict)}
                      onMove={(step) => change({sections: moveItem(wish.sections, place, step)})}
                      onCopy={() => change({sections: wish.sections.toSpliced(place + 1, 0, {...section, id: buildKey()})})}
                      onDelete={() => change({sections: wish.sections.filter((entry) => entry.id !== section.id)})} />
        ))}
      </Accordion>
      <Menu position="top-start">
        <Menu.Target><Button className="add-button" size="md" leftSection={<IconPlus size={18} />}>Add a section</Button></Menu.Target>
        <Menu.Dropdown className="long-menu">
          {TAG_LIST.map((tag) => <Menu.Item key={tag} onClick={() => change({sections: [...wish.sections, {id: buildKey(), tag, words: ""}]})}>{tag}</Menu.Item>)}
        </Menu.Dropdown>
      </Menu>

      <h2 className="part-title">Length: {describeLength(wish.seconds)}</h2>
      <Slider className="length" min={30} max={600} step={10} marks={LENGTH_MARKS} label={null} size="lg" thumbSize={26} value={wish.seconds}
              onChange={(seconds) => change({seconds})} thumbLabel="Length in seconds" />

      <TextInput size="md" name="song-title" label="Name of the song" placeholder="The first line of the chorus" value={wish.title ?? ""}
                 onChange={(event) => change({title: event.currentTarget.value})} />
      <Accordion className="more" variant="separated" keepMounted={false}>
        <Accordion.Item value="more">
          <Accordion.Control><span className="box-title">What the model reads, and the start number</span></Accordion.Control>
          <Accordion.Panel>
            <Text className="field-title">Prompt</Text>
            <p className="reads" data-testid="prompt">{described.prompt}</p>
            <Text className="field-title">Words</Text>
            <p className="reads" data-testid="lyrics">{described.lyrics}</p>
            <NumberInput mt="sm" size="md" name="song-seed" label="Start number" description="The same number with the same boxes gives the same song. Empty: a new one each time."
                         min={0} max={999999} allowDecimal={false} hideControls value={wish.seed ?? ""} onChange={(value) => change({seed: value === "" ? null : Number(value)})} />
          </Accordion.Panel>
        </Accordion.Item>
      </Accordion>

      {described.warnings.length > 0 && (
        <section className="warnings" aria-label="Worth a second look">
          <h3>Worth a second look</h3>
          <ul>{described.warnings.map((warning) => <li key={warning}>{warning}</li>)}</ul>
        </section>
      )}
      <Text className="note credit">The songs are made with <a href="https://acemusic.ai" target="_blank" rel="noreferrer">ACE Music</a>.</Text>

      <div className="action-bar">
        <Button size="lg" variant="filled" className="grows" leftSection={<IconMusic size={20} />} loading={isSending} onClick={generate}>Generate the song</Button>
        <Menu position="top-end">
          <Menu.Target><Button size="lg" leftSection={<IconDeviceFloppy size={20} />}>Save</Button></Menu.Target>
          <Menu.Dropdown>
            <Menu.Item disabled={!draft} onClick={() => save(kind, {...wish, id: source.id, name: source.name}, false)}>Save over “{source.name}”</Menu.Item>
            <Menu.Item onClick={() => setDialog("styles")}>Save as new style</Menu.Item>
            <Menu.Item onClick={() => setDialog("song-templates")}>Save as new song template</Menu.Item>
            <Menu.Divider />
            <Menu.Item disabled={!draft} onClick={() => studio.dropDraft(draftId)}>Undo all my changes</Menu.Item>
            <Menu.Item onClick={() => setDialog("rename")}>Rename this {kindWords}</Menu.Item>
            <Menu.Item color="red" onClick={() => setDialog("delete")}>Delete this {kindWords}</Menu.Item>
          </Menu.Dropdown>
        </Menu>
      </div>

      <NameDialog isShown={dialog === "styles"} title="Save as new style" help="A style is a sound to start many songs from." firstName={`${styleName || source.name} 2`}
                  buttonWords="Save the style" onClose={() => setDialog("")} onDone={(name) => save("styles", {...wish, title: "", name}, true)} />
      <NameDialog isShown={dialog === "song-templates"} title="Save as new song template" help="A song template is one song with its words, to make it again or change it."
                  firstName={wish.title || `${source.name} song`} buttonWords="Save the template" onClose={() => setDialog("")}
                  onDone={(name) => save("song-templates", {...wish, name, styleName}, true)} />
      <NameDialog isShown={dialog === "rename"} title={`Rename this ${kindWords}`} firstName={source.name} buttonWords="Rename" onClose={() => setDialog("")}
                  onDone={async (name) => { await studio.attempt(() => client.saveOver(kind, {...source, name})); studio.refreshLibrary(); }} />
      <DeleteDialog isShown={dialog === "delete"} name={source.name} help="The songs made from it stay as they are." onClose={() => setDialog("")}
                    onDone={async () => {
                      await studio.attempt(() => client.deleteItem(kind, source.id));
                      studio.dropDraft(draftId);
                      studio.go({sourceId: null});
                      studio.refreshLibrary();
                    }} />
    </div>
  );
}

export function SongScreen() {
  const {library, work, place, go} = useStudio();
  const isWide = useIsWide();
  const [view, setView] = useState("make");
  const groupList = useMemo(() => [
    {title: "Music styles", items: library.styles.map((style) => ({id: style.id, name: style.name, hint: (style.layers.find((layer) => layer.id === "genre") ?? style.layers[0])?.text}))},
    {title: "Song templates", items: library.songTemplates.map((template) => ({id: template.id, name: template.name, hint: template.styleName}))},
  ].filter((group) => group.items.length), [library]);
  const style = library.styles.find((entry) => entry.id === place.sourceId);
  const template = library.songTemplates.find((entry) => entry.id === place.sourceId);
  const source = style ?? template ?? library.styles[0];

  const form = (
    <div className="column">
      <ChoiceSheet label="Music style or song template" emptyWords="Pick a style" groupList={groupList} value={source?.id} onPick={(item) => go({sourceId: item.id})} />
      {source
        ? <SongForm key={source.id} source={source} kind={template ? "song-templates" : "styles"} onMade={() => { setView("list"); window.scrollTo(0, 0); }} />
        : <Text mt="md">There is no style yet. Run the server's import command to read yours in.</Text>}
    </div>
  );
  const list = <div className="column"><h2 className="part-title first">My songs</h2><SongList /></div>;
  if (isWide) return <div className="two-columns">{form}{list}</div>;
  return (
    <>
      <SegmentedControl className="view-switch" fullWidth size="md" value={view} onChange={setView} aria-label="Make a song or see my songs"
                        data={[{value: "make", label: "Make a song"}, {value: "list", label: `My songs (${work.songs.length})`}]} />
      {view === "make" ? form : list}
    </>
  );
}
