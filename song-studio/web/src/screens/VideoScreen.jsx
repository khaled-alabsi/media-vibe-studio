// Picking what a song's video shows: a wall of pictures, and behind each its moving loop with everything one can change.
import {useMemo, useState} from "react";
import {Accordion, ActionIcon, Button, Drawer, Menu, NumberInput, SegmentedControl, Slider, Text, TextInput, UnstyledButton} from "@mantine/core";
import {IconCheck, IconDeviceFloppy, IconPlus, IconSearch, IconTrash} from "@tabler/icons-react";
import * as client from "../studio_client.js";
import {ChoiceSheet} from "../components/ChoiceSheet.jsx";
import {DeleteDialog, NameDialog} from "../components/NameDialog.jsx";
import {useStudio} from "../studio_context.jsx";
import {useIsPhone} from "../use_is_phone.js";

const SMEAR_LIST = [{value: "1", label: "Sharp"}, {value: "2", label: "Smooth"}, {value: "4", label: "Very smooth"}];
// name, what it is called, lowest, highest, step, the value that changes nothing
const LOOK_LIST = [["hue", "Turn all colours", -180, 180, 5, 0], ["saturation", "Strength of the colours", 0, 3, 0.1, 1], ["contrast", "Contrast", 0.5, 2, 0.05, 1],
                   ["brightness", "Brightness", -0.5, 0.5, 0.05, 0], ["grain", "Film grain", 0, 40, 1, 0]];

export const findPoster = (template, effectDict) => {
  const loopId = effectDict[template.effects[0]]?.loopId;
  return loopId ? client.buildFileAddress("videos", loopId, "poster") : null;
};
export const useEffects = () => {
  const {library} = useStudio();
  return useMemo(() => Object.fromEntries(library.effects.map((effect) => [effect.id, effect])), [library]);
};

function TemplateEditor({template, onClose}) {
  const studio = useStudio();
  const effectDict = useEffects();
  const draftId = `video-${template.id}`;
  const draft = studio.draftDict[draftId];
  const wish = draft ?? template;
  const [dialog, setDialog] = useState("");
  const change = (changeDict) => studio.changeDraft(draftId, {...wish, ...changeDict});
  const save = async (item, isNew) => {
    const saved = await studio.attempt(() => (isNew ? client.saveNew : client.saveOver)("video-templates", item));
    if (!saved) return;
    await studio.refreshLibrary();
    studio.dropDraft(draftId);
    studio.go({templateId: saved.id});
    if (isNew) onClose();
  };
  const loopId = effectDict[wish.effects[0]]?.loopId;
  const effectGroupList = [{title: "Effects", items: studio.library.effects.filter((effect) => !wish.effects.includes(effect.id))
    .map((effect) => ({id: effect.id, name: effect.name, picture: findPoster({effects: [effect.id]}, effectDict)}))}];

  return (
    <div className="editor">
      {loopId && <video key={loopId} className="loop" src={client.buildFileAddress("videos", loopId, "file")} poster={client.buildFileAddress("videos", loopId, "poster")}
                        autoPlay muted loop playsInline aria-label={`${template.name}, moving`} />}
      {!loopId && <Text className="note">This one has no moving picture yet.</Text>}
      <div className="editor-parts">
        <Text className="sentence">{effectDict[wish.effects[0]]?.description}</Text>
        {wish.effects.length > 1 && (
          <>
            <h3 className="field-title">Effects, taking turns</h3>
            {wish.effects.map((effect) => (
              <div key={effect} className="effect-row">
                <span className="grows">{effectDict[effect]?.name ?? effect}</span>
                <ActionIcon color="red" variant="filled" title={`Delete ${effectDict[effect]?.name}`} aria-label={`Delete ${effectDict[effect]?.name}`}
                            onClick={() => change({effects: wish.effects.filter((entry) => entry !== effect)})}><IconTrash size={18} /></ActionIcon>
              </div>
            ))}
            <Text className="note">Each change comes at a new part of the song, with a short white flash. A dive is then no longer one flight without a cut.</Text>
          </>
        )}
        <ChoiceSheet label="Add another effect" groupList={effectGroupList} onPick={(item) => change({effects: [...wish.effects, item.id]})}
                     renderButton={(open) => <Button size="md" leftSection={<IconPlus size={18} />} onClick={open}>Add another effect</Button>} />
        <h3 className="field-title">Fast movement</h3>
        <SegmentedControl fullWidth size="md" data={SMEAR_LIST} value={String(wish.smear)} onChange={(value) => change({smear: Number(value)})} aria-label="Fast movement" />
        {wish.smear > 1 && <Text className="note">The drawing takes about {wish.smear} times as long.</Text>}
        <Accordion variant="separated" keepMounted={false}>
          <Accordion.Item value="look">
            <Accordion.Control><span className="box-title">Colours</span></Accordion.Control>
            <Accordion.Panel>
              {LOOK_LIST.map(([name, words, lowest, highest, step, plain]) => (
                <div key={name} className="look-row">
                  <span>{words}: {wish.look[name]}{wish.look[name] === plain && " (unchanged)"}</span>
                  <Slider min={lowest} max={highest} step={step} label={null} size="lg" thumbSize={26} value={wish.look[name]} thumbLabel={words}
                          onChange={(value) => change({look: {...wish.look, [name]: Number(value.toFixed(2))}})} />
                </div>
              ))}
              <Text className="note">“Try 10 seconds” on the Build screen shows the colours.</Text>
            </Accordion.Panel>
          </Accordion.Item>
        </Accordion>
        {wish.effects.some((effect) => effectDict[effect]?.hasSeed) && (
          <NumberInput size="md" name="video-seed" label="Start number" description="Another number gives other forms and colours. Empty: a new one each time." min={0} max={999999}
                       allowDecimal={false} hideControls value={wish.seed ?? ""} onChange={(value) => change({seed: value === "" ? null : Number(value)})} />
        )}
      </div>
      <div className="action-bar in-sheet">
        <Button size="lg" variant="filled" className="grows" leftSection={<IconCheck size={20} />} onClick={() => { onClose(); studio.go({screen: "build", templateId: template.id}); }}>Use this</Button>
        <Menu position="top-end">
          <Menu.Target><Button size="lg" leftSection={<IconDeviceFloppy size={20} />}>Save</Button></Menu.Target>
          <Menu.Dropdown>
            {!template.isBuiltIn && <Menu.Item disabled={!draft} onClick={() => save({...wish, id: template.id, name: template.name}, false)}>Save over “{template.name}”</Menu.Item>}
            <Menu.Item onClick={() => setDialog("new")}>Save as new video template</Menu.Item>
            <Menu.Divider />
            <Menu.Item disabled={!draft} onClick={() => studio.dropDraft(draftId)}>Undo all my changes</Menu.Item>
            {!template.isBuiltIn && <Menu.Item onClick={() => setDialog("rename")}>Rename this template</Menu.Item>}
            {!template.isBuiltIn && <Menu.Item color="red" onClick={() => setDialog("delete")}>Delete this template</Menu.Item>}
          </Menu.Dropdown>
        </Menu>
      </div>
      <NameDialog isShown={dialog === "new"} title="Save as new video template" firstName={`My ${template.name.toLowerCase()}`} buttonWords="Save the template" onClose={() => setDialog("")}
                  onDone={(name) => save({...wish, name, isBuiltIn: false}, true)} />
      <NameDialog isShown={dialog === "rename"} title="Rename this template" firstName={template.name} buttonWords="Rename" onClose={() => setDialog("")}
                  onDone={async (name) => { await studio.attempt(() => client.saveOver("video-templates", {...template, name})); studio.refreshLibrary(); }} />
      <DeleteDialog isShown={dialog === "delete"} name={template.name} help="The videos made with it stay as they are." onClose={() => setDialog("")}
                    onDone={async () => {
                      onClose();
                      await studio.attempt(() => client.deleteItem("video-templates", template.id));
                      studio.dropDraft(draftId);
                      studio.go({templateId: null});
                      studio.refreshLibrary();
                    }} />
    </div>
  );
}

function TemplateWall({title, templateList, chosenId, onOpen}) {
  const effectDict = useEffects();
  if (!templateList.length) return null;
  return (
    <section aria-label={title}>
      <h2 className="part-title">{title}</h2>
      <div className="wall">
        {templateList.map((template) => {
          const poster = findPoster(template, effectDict);
          return (
            <UnstyledButton key={template.id} className="tile" data-chosen={template.id === chosenId || undefined} onClick={() => onOpen(template.id)}>
              {poster ? <img src={poster} alt="" loading="lazy" /> : <span className="tile-empty">No picture yet</span>}
              <span className="tile-name">{template.name}</span>
            </UnstyledButton>
          );
        })}
      </div>
    </section>
  );
}

export function VideoScreen() {
  const {library, place} = useStudio();
  const isPhone = useIsPhone();
  const effectDict = useEffects();
  const [search, setSearch] = useState("");
  const [openId, setOpenId] = useState(null);
  const wanted = search.trim().toLowerCase();
  const shownList = library.videoTemplates.filter((template) => `${template.name} ${template.effects.map((effect) => effectDict[effect]?.description).join(" ")}`.toLowerCase().includes(wanted));
  const opened = library.videoTemplates.find((template) => template.id === openId);
  return (
    <>
      <TextInput size="md" name="template-search" aria-label="Search the video templates" placeholder="Search: ice, fire, eyes, metal" leftSection={<IconSearch size={18} />}
                 value={search} onChange={(event) => setSearch(event.currentTarget.value)} />
      {!library.videoTemplates.length && <Text mt="md">The templates come from the computer that draws the videos. It has not answered yet.</Text>}
      {library.videoTemplates.length > 0 && !shownList.length && <Text mt="md">No template shows “{search}”.</Text>}
      <TemplateWall title="My templates" templateList={shownList.filter((template) => !template.isBuiltIn)} chosenId={place.templateId} onOpen={setOpenId} />
      <TemplateWall title="Endless dives" templateList={shownList.filter((template) => template.isBuiltIn)} chosenId={place.templateId} onOpen={setOpenId} />
      <Drawer opened={Boolean(opened)} onClose={() => setOpenId(null)} title={opened?.name} position={isPhone ? "bottom" : "right"} size={isPhone ? "94%" : 560}
              closeButtonProps={{"aria-label": "Close", "data-autofocus": true}} classNames={{body: "editor-body"}}>
        {opened && <TemplateEditor key={opened.id} template={opened} onClose={() => setOpenId(null)} />}
      </Drawer>
    </>
  );
}
