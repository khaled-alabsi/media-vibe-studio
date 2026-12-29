// Asks for a name, or for a yes before something is deleted.
import {useEffect, useState} from "react";
import {Button, Group, Modal, Text, TextInput} from "@mantine/core";

export function NameDialog({isShown, title, help, firstName, buttonWords, onClose, onDone}) {
  const [name, setName] = useState(firstName);
  useEffect(() => { if (isShown) setName(firstName); }, [isShown, firstName]);
  const finish = (event) => {
    event.preventDefault();
    if (!name.trim()) return;
    onClose();
    onDone(name.trim());
  };
  return (
    <Modal opened={isShown} onClose={onClose} title={title} closeButtonProps={{"aria-label": "Close"}}>
      <form onSubmit={finish}>
        {help && <Text mb="sm">{help}</Text>}
        <TextInput name="item-name" label="Name" size="md" value={name} onChange={(event) => setName(event.currentTarget.value)} data-autofocus />
        <Group justify="flex-end" mt="md">
          <Button size="md" onClick={onClose}>Cancel</Button>
          <Button size="md" variant="filled" type="submit" disabled={!name.trim()}>{buttonWords}</Button>
        </Group>
      </form>
    </Modal>
  );
}

export function DeleteDialog({isShown, name, help, onClose, onDone}) {
  return (
    <Modal opened={isShown} onClose={onClose} title={`Delete “${name}”?`} closeButtonProps={{"aria-label": "Close"}}>
      <Text>{help}</Text>
      <Group justify="flex-end" mt="md">
        <Button size="md" onClick={onClose} data-autofocus>Keep it</Button>
        <Button size="md" variant="filled" color="red" onClick={() => { onClose(); onDone(); }}>Delete</Button>
      </Group>
    </Modal>
  );
}
