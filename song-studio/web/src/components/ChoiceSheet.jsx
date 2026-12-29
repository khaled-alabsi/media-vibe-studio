// One wide button that names the current choice; a tap opens a sheet with every item under its group and a search at the top. The search never
// takes the cursor by itself, since a phone would push its keyboard over the list.
import {useState} from "react";
import {Drawer, Text, TextInput, UnstyledButton} from "@mantine/core";
import {IconChevronDown, IconSearch} from "@tabler/icons-react";
import {useIsPhone} from "../use_is_phone.js";

export function ChoiceList({groupList, value, onPick}) {
  const [search, setSearch] = useState("");
  const wanted = search.trim().toLowerCase();
  const shownList = groupList
    .map((group) => ({...group, items: group.items.filter((item) => `${item.name} ${item.hint ?? ""}`.toLowerCase().includes(wanted))}))
    .filter((group) => group.items.length);
  return (
    <>
      <TextInput className="sheet-search" name="search" aria-label="Search" placeholder="Search" size="md" leftSection={<IconSearch size={18} />}
                 value={search} onChange={(event) => setSearch(event.currentTarget.value)} />
      {!shownList.length && <Text p="md">Nothing here has “{search}” in its name.</Text>}
      {shownList.map((group) => (
        <section key={group.title} aria-label={group.title}>
          <h3 className="sheet-group">{group.title}</h3>
          {group.items.map((item) => (
            <UnstyledButton key={item.id} className="sheet-item" data-chosen={item.id === value || undefined} onClick={() => onPick(item)}>
              {item.picture && <img src={item.picture} alt="" loading="lazy" />}
              <span>
                <span className="sheet-item-name">{item.name}</span>
                {item.hint && <span className="sheet-item-hint">{item.hint}</span>}
              </span>
            </UnstyledButton>
          ))}
        </section>
      ))}
    </>
  );
}

export function ChoiceSheet({label, emptyWords, groupList, value, onPick, renderButton}) {
  const isPhone = useIsPhone();
  const [isShown, setIsShown] = useState(false);
  const chosen = groupList.flatMap((group) => group.items).find((item) => item.id === value);
  const open = () => setIsShown(true);
  return (
    <>
      {renderButton ? renderButton(open) : (
        <UnstyledButton className="choice-button" onClick={open} aria-haspopup="dialog">
          {chosen?.picture && <img src={chosen.picture} alt="" />}
          <span className="choice-words">
            <span className="choice-label">{label}</span>
            <span className="choice-name">{chosen?.name ?? emptyWords}</span>
          </span>
          <IconChevronDown size={20} aria-hidden="true" />
        </UnstyledButton>
      )}
      <Drawer opened={isShown} onClose={() => setIsShown(false)} title={label} position={isPhone ? "bottom" : "right"} size={isPhone ? "88%" : 420}
              closeButtonProps={{"aria-label": "Close", "data-autofocus": true}}>
        <ChoiceList groupList={groupList} value={value} onPick={(item) => { setIsShown(false); onPick(item); }} />
      </Drawer>
    </>
  );
}
