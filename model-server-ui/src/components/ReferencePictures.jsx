// Pictures the new picture keeps a person, a thing or a look from: drop them on the box or tap it to choose, up to the
// most a drawing takes. Each chosen picture shows as a small square with a button that takes it away.
import {ActionIcon, Text} from "@mantine/core";
import {Dropzone} from "@mantine/dropzone";
import {IconUpload, IconX} from "@tabler/icons-react";
import {PICTURE_TYPE_LIST} from "./FilePicker.jsx";
import {useObjectUrl} from "../use_media.js";

// Give me the pictures after adding `added` to `pictureList`, never more than `most`.
export function addPictures(pictureList, added, most) {
  return [...pictureList, ...added].slice(0, most);
}

function Thumbnail({picture, number, onRemove}) {
  const url = useObjectUrl(picture);
  return (
    <li className="reference-item">
      {url && <img src={url} alt={`Reference picture ${number}`} />}
      <ActionIcon variant="default" size={28} className="reference-remove" onClick={onRemove}
                  aria-label={`Remove reference picture ${number}`}>
        <IconX size={14} />
      </ActionIcon>
    </li>
  );
}

export function ReferencePictures({id, pictureList, onChange, most}) {
  const isFull = pictureList.length >= most;
  return (
    <div className="reference-pictures">
      <span className="field-label" id={`${id}-label`}>Reference pictures ({pictureList.length} of {most})</span>
      <Text size="xs" c="dimmed">The new picture keeps the person, thing or look these show.</Text>
      {pictureList.length > 0 && (
        <ul className="reference-list" aria-labelledby={`${id}-label`}>
          {pictureList.map((picture, index) => (
            <Thumbnail key={`${index}-${picture.name}-${picture.size}`} picture={picture} number={index + 1}
                       onRemove={() => onChange(pictureList.filter((_, other) => other !== index))} />
          ))}
        </ul>
      )}
      {!isFull && (
        <Dropzone onDrop={(fileList) => onChange(addPictures(pictureList, fileList, most))} accept={PICTURE_TYPE_LIST}
                  multiple inputProps={{id, name: "image[]"}} className="dropzone" aria-label="Add reference pictures">
          <div className="dropzone-empty">
            <IconUpload size={22} aria-hidden="true" />
            <Text size="sm">Drop pictures here, or tap to choose them</Text>
          </div>
        </Dropzone>
      )}
    </div>
  );
}
