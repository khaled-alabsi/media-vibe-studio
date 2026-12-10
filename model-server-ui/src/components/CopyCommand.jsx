// A command to type on the server's machine, with a button that copies it.
import {ActionIcon, Code, CopyButton, Group, Tooltip} from "@mantine/core";
import {IconCheck, IconCopy} from "@tabler/icons-react";

export function CopyCommand({command}) {
  return (
    <Group gap="xs" wrap="nowrap" className="copy-command">
      <Code className="copy-command-text">{command}</Code>
      <CopyButton value={command} timeout={1600}>
        {({copied, copy}) => (
          <Tooltip label={copied ? "Copied" : "Copy the command"} withArrow>
            <ActionIcon variant="default" size={32} onClick={copy} aria-label="Copy the command">
              {copied ? <IconCheck size={16} /> : <IconCopy size={16} />}
            </ActionIcon>
          </Tooltip>
        )}
      </CopyButton>
    </Group>
  );
}
