// A scene's look, chosen from pictures: the scene drawn in each look, the chosen one marked with the primary colour's edge,
// a button to use the chosen look for every scene, and the accent colour (the colour of what matters in the drawing), which
// the project can change for all its looks.
import {Button, Checkbox, ColorInput, NativeSelect, Text, UnstyledButton} from "@mantine/core";
import {Thumb} from "./Thumb.jsx";

const LOOK_NAMES = {dark: "Night", black: "Film black", blueprint: "Blueprint", chalkboard: "Chalkboard", whiteboard: "Whiteboard", neon: "Neon arcade", arcade: "Candy arcade"};   // "dark" is a look of the video, not the page's colour scheme
const HEX_COLOUR = /^#[0-9a-fA-F]{6}$/;
const OLD_SCREEN = "old_screen";               // a scene or the project drawn on an old tube television
const SCREEN_FILTER_OFF = "off";               // a scene that keeps its picture plain whatever the project says

// Give me a look's name as the page says it.
export function sayLookName(look) {
  return LOOK_NAMES[look] || look || "the studio's default";
}

export function LookCards({project, scene, catalogue, onChange, onProjectChange}) {
  const chosen = scene.style || "";
  const shownLook = chosen || project.style;
  const colours = project.styleColours || {};
  // A catalogue from a server that sends no colours of the looks, or a look it holds no colours of, gives no own accent: the page still opens.
  const ownAccent = ((catalogue.styleColours || {})[shownLook] || {}).accent || "";
  const cardList = [{value: "", label: `Same as the project (${sayLookName(project.style)})`, look: project.style},
                    ...(catalogue.styles || []).map((look) => ({value: look, label: sayLookName(look), look}))];
  const changeAccent = (text) => {
    if (HEX_COLOUR.test(text)) {
      onProjectChange({...project, styleColours: {...colours, accent: text.toLowerCase()}});
    }
  };
  return (
    <>
      <div className="look-cards" role="radiogroup" aria-label="Look of this scene">
        {cardList.map((card) => (
          <UnstyledButton key={card.value || "project"} role="radio" aria-checked={chosen === card.value} aria-label={`Look: ${card.label}`}
                          className={chosen === card.value ? "look-card chosen" : "look-card"}
                          onClick={() => onChange({...scene, style: card.value || undefined})}>
            <Thumb className="look-thumb" label={`This scene in the look ${card.label}`}
                   item={{scene, resolution: project.resolution, style: card.look, colours, folder: project.folder}} />
            <Text size="sm" fw={600}>{card.label}</Text>
          </UnstyledButton>
        ))}
      </div>
      <Button size="compact-md" variant="default" disabled={chosen === ""}
              onClick={() => onProjectChange({...project, style: chosen, scenes: project.scenes.map((each) => ({...each, style: undefined}))})}>
        Use this look for all scenes
      </Button>
      <ColorInput label="Accent colour, for all scenes" aria-label="Accent colour" name="accent-colour" format="hex" withEyeDropper={false}
                  value={colours.accent || ownAccent} onChange={changeAccent}
                  description="The colour of what matters in the drawing: the live view, the pictures and the Fast preview show it; the Full video keeps the look's own accent." />
      {colours.accent && (
        <Button size="compact-sm" variant="subtle" onClick={() => onProjectChange({...project, styleColours: {...colours, accent: undefined}})}>
          Back to the look's own accent
        </Button>
      )}
      <Checkbox label="Old screen filter, for all scenes" aria-label="Old screen filter for all scenes" name="old-screen-all"
                checked={project.screenFilter === OLD_SCREEN}
                onChange={(event) => onProjectChange({...project, screenFilter: event.currentTarget.checked ? OLD_SCREEN : undefined})}
                description="Draws the scenes as an old tube television shows them: faint lines across the picture, colours that bleed a little, a fine grille and darker corners. The live view shows the plain picture; the Fast preview and the Full video show the filter." />
      <NativeSelect label="Old screen filter, this scene" aria-label="Old screen filter of this scene" name="old-screen-scene"
                    value={scene.screenFilter || ""}
                    data={[{value: "", label: project.screenFilter === OLD_SCREEN ? "Same as the project (on)" : "Same as the project (off)"},
                           {value: OLD_SCREEN, label: "On"}, {value: SCREEN_FILTER_OFF, label: "Off"}]}
                    onChange={(event) => onChange({...scene, screenFilter: event.currentTarget.value || undefined})} />
    </>
  );
}
