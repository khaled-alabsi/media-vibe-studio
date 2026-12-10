// Where a person gives a picture or a recording: drop it on the box or tap the box to choose a file. A chosen file shows beside
// a button that takes it away. A file another tool handed over ("Cut out" on a drawn picture) arrives the same way.
import {ActionIcon, Text} from "@mantine/core";
import {Dropzone} from "@mantine/dropzone";
import {IconPhotoUp, IconUpload, IconX} from "@tabler/icons-react";
import {formatBytes} from "../model_kinds.js";
import {useObjectUrl} from "../use_media.js";

export const PICTURE_TYPE_LIST = ["image/png", "image/jpeg", "image/webp"];
export const AUDIO_TYPE_LIST = ["audio/wav", "audio/x-wav", "audio/mpeg", "audio/mp4", "audio/webm", "audio/ogg", "audio/flac", "audio/x-m4a"];

function Preview({file, isPicture}) {
  const url = useObjectUrl(isPicture ? file : null);
  return (
    <div className="file-preview">
      {isPicture && url ? <img src={url} alt="The chosen picture" /> : <IconPhotoUp size={24} aria-hidden="true" />}
      <div className="file-preview-text">
        <Text size="sm" className="file-name">{file.name}</Text>
        <Text size="xs" ff="monospace" c="dimmed">{formatBytes(file.size)}</Text>
      </div>
    </div>
  );
}

export function FilePicker({id, name, label, noun, file, onFile, acceptList, isPicture = false}) {
  return (
    <div className="file-picker">
      <label className="field-label" htmlFor={id}>{label}</label>
      <Dropzone onDrop={(fileList) => onFile(fileList[0])} accept={acceptList} maxFiles={1} multiple={false}
                inputProps={{id, name}} className="dropzone" aria-label={label}>
        {file ? (
          <Preview file={file} isPicture={isPicture} />
        ) : (
          <div className="dropzone-empty">
            <IconUpload size={22} aria-hidden="true" />
            <Text size="sm">Drop a {noun} here, or tap to choose one</Text>
          </div>
        )}
      </Dropzone>
      {file && (
        <ActionIcon variant="default" size={32} className="file-remove" onClick={() => onFile(null)} aria-label={`Remove the ${noun}`}>
          <IconX size={16} />
        </ActionIcon>
      )}
    </div>
  );
}
