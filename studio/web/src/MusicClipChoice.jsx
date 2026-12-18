// The singer clips a clip is made from, ticked in the order they take turns, each with the colour of the glass and the light round it.
import {Checkbox, Text, TextInput} from "@mantine/core";
import {KIND_CLOSED, KIND_SINGING, listFiles, sayFile} from "./music_video_model.js";

// `chosenList` is the names ticked in turn, `tintDict` the colours the person picked by name; a clip with none takes the next of the contract's colours.
export function ClipChoice({fileList, chosenList, tintDict, contract, onToggle, onTint}) {
  const clipList = listFiles(fileList, KIND_SINGING, KIND_CLOSED);
  if (clipList.length === 0) {
    return <Text size="sm" c="dimmed">No singer clip is here yet. Make her clips in the Singer part.</Text>;
  }
  return (
    <ul className="music-join-list" aria-label="The singer clips the scenes use, in turn">
      {clipList.map((entry) => {
        const position = chosenList.indexOf(entry.name);
        const tint = tintDict[entry.name] ?? contract.defaultTintList[Math.max(position, 0) % contract.defaultTintList.length];
        return (
          <li key={entry.name} className="music-join-row">
            <Checkbox label={sayFile(entry)} name={`plan-clip-${entry.name}`} checked={position >= 0} onChange={() => onToggle(entry.name)} />
            {position >= 0 && (
              <TextInput type="color" label={`The colour of the glass and the light round ${entry.name}`} name={`plan-tint-${entry.name}`} value={tint}
                         onChange={(event) => onTint(entry.name, event.currentTarget.value)} />
            )}
          </li>
        );
      })}
    </ul>
  );
}

// Give me the colours of the clips ticked, in turn: the one the person picked, else the next of the contract's.
export function listTints(chosenList, tintDict, contract) {
  return chosenList.map((name, position) => tintDict[name] ?? contract.defaultTintList[position % contract.defaultTintList.length]);
}
