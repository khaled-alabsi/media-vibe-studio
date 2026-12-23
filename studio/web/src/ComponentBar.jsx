// The component bar over the live view, in two groups. "In this scene": the parts the chosen scene is made of (words,
// picture, avatar), each with its own icon and colour; tap one, or drag it onto the scene, to add it, and its settings open
// on the right (on a phone, in the Details tab). "New scene": a tool of the bar adds a new scene with that tool after the
// chosen one, each with a small picture of its example; the tools the project uses most come first. The chosen scene's own
// tool changes only through "Change tool". The bar is one row at every width and scrolls sideways when it is longer.
import {Button} from "@mantine/core";
import {listBarTools} from "./bar_tools.js";
import {isMadeForFrame} from "./frame_shape.js";
import {Icon} from "./icons.jsx";
import {Thumb} from "./Thumb.jsx";
import {buildSceneFromTemplate, saySceneTool} from "./project_model.js";

export const DRAG_TYPE = "application/x-mvs-component";   // what a dragged component carries, read by the scene's drop

// Give me the component a drop or a tap carries: {kind: "avatar"} | {kind: "words"} | {kind: "tool", tool: <name>}.
export function readComponent(text) {
  try {
    const component = JSON.parse(text);
    return component && typeof component.kind === "string" ? component : null;
  } catch (error) {
    return null;
  }
}

const PART_ICONS = {
  words: <path d="M4 6h16M4 12h16M4 18h10" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" />,
  picture: <><rect x="3.5" y="5" width="17" height="14" rx="2" fill="none" stroke="currentColor" strokeWidth="2" /><path d="M5 17l5-5 3 3 2-2 4 4" fill="none" stroke="currentColor" strokeWidth="2" strokeLinejoin="round" /></>,
  avatar: <><circle cx="12" cy="9" r="4" fill="none" stroke="currentColor" strokeWidth="2" /><path d="M4.5 20c1-4 4-5.5 7.500-5.500S18.500 16 19.500 20" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" /></>,
};

function PartIcon({part}) {
  return <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false">{PART_ICONS[part]}</svg>;
}

function Chip({component, label, title, onAdd, icon, thumb}) {
  const onDragStart = (event) => {
    event.dataTransfer.setData(DRAG_TYPE, JSON.stringify(component));
    event.dataTransfer.effectAllowed = "copy";
  };
  return (
    <Button className={`component-chip${thumb ? " tool-chip" : " part-chip"}`} variant="default"
            size="compact-md" draggable title={title} aria-label={`Add ${label}`} leftSection={icon || thumb}
            onDragStart={onDragStart} onClick={() => onAdd(component)}>
      {label}
    </Button>
  );
}

// `project` gives the tools its scenes use; the examples are drawn the way the project draws its scenes.
export function ComponentBar({catalogue, project, onAdd, onPickTool}) {
  const fittingList = catalogue.templates.filter((entry) => isMadeForFrame(entry, project.resolution));
  const toolList = listBarTools(project, fittingList.map((entry) => entry.name));
  const findEntry = (name) => catalogue.templates.find((entry) => entry.name === name);
  const thumbOf = (name) => (
    <Thumb className="chip-thumb" label="" item={{scene: buildSceneFromTemplate(findEntry(name), "example", name, project.resolution),
                                                resolution: project.resolution, style: project.style, colours: project.styleColours || {}}} />
  );
  return (
    <div className="component-bar" role="toolbar" aria-label="Components">
      <span className="bar-group-label">In this scene</span>
      <Chip component={{kind: "words"}} label="Voice" icon={<PartIcon part="words" />}
            title="What the voice says in each animation, and its mood" onAdd={onAdd} />
      <Chip component={{kind: "picture"}} label="Picture" icon={<PartIcon part="picture" />}
            title="A picture the picture model draws from your words" onAdd={onAdd} />
      <Chip component={{kind: "avatar"}} label="Avatar" icon={<PartIcon part="avatar" />}
            title="The presenter's face in a circle" onAdd={onAdd} />
      <span className="bar-gap" aria-hidden="true"></span>
      <span className="bar-group-label">New scene</span>
      <Button className="component-chip more" variant="default" size="compact-md" leftSection={<Icon name="tools" />}
              onClick={onPickTool}>All tools…</Button>
      {toolList.map((name) => (
        <Chip key={name} component={{kind: "tool", tool: name}} label={saySceneTool({template: name, data: findEntry(name).example?.data})} title={findEntry(name).hint || findEntry(name).useFor}
              thumb={thumbOf(name)} onAdd={onAdd} />
      ))}
    </div>
  );
}
