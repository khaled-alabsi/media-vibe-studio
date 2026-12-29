// The songs made so far, the newest first: each with a player, the person's mark, and what can be done with it.
import {useState} from "react";
import {ActionIcon, Button, Loader, Menu, Text} from "@mantine/core";
import {IconDots, IconHeart, IconMovie, IconThumbDown, IconThumbUp} from "@tabler/icons-react";
import * as client from "../studio_client.js";
import {DeleteDialog, NameDialog} from "./NameDialog.jsx";
import {useStudio} from "../studio_context.jsx";
import {describeDay, describeLength, describeWork} from "../words.js";

const MARK_LIST = [["love", "Love", IconHeart], ["yes", "Yes", IconThumbUp], ["no", "No", IconThumbDown]];

export function WorkLine({item, verb, earlierList, now, onAgain}) {
  if (item.status === "failed") {
    return (
      <div className="problem">
        <Text>{item.reason || "It could not be made."}</Text>
        <Button onClick={onAgain}>Run again</Button>
      </div>
    );
  }
  return <div className="working" role="status"><Loader size="sm" /><Text>{describeWork(item, verb, now, earlierList)}</Text></div>;
}

function SongCard({song}) {
  const studio = useStudio();
  const [dialog, setDialog] = useState("");
  const change = async (changeDict) => {
    await studio.attempt(() => client.changeSong(song.id, changeDict));
    studio.refreshWork();
  };
  // The song's boxes and words become a song template's draft: they are his to change, and the song stays as it is
  const useAgain = async () => {
    const whole = await studio.attempt(() => client.readSong(song.id));
    if (!whole) return;
    const saved = await studio.attempt(() => client.saveNew("song-templates", {...whole, name: `${whole.title} (from the song)`}));
    if (!saved) return;
    await studio.refreshLibrary();
    studio.go({screen: "song", sourceId: saved.id});
  };
  const doneList = studio.work.songs.filter((entry) => entry.status === "done");
  const factList = [song.styleName, song.speed && `${song.speed} bpm`, describeLength(song.seconds), describeDay(song.madeAt)].filter(Boolean);
  return (
    <article className="card" aria-label={song.title}>
      <header className="card-head">
        <div className="grows">
          <h3>{song.title}</h3>
          <Text className="note">{factList.join(" · ")}</Text>
        </div>
        <Menu>
          <Menu.Target><ActionIcon title={`More for ${song.title}`} aria-label={`More for ${song.title}`}><IconDots size={18} /></ActionIcon></Menu.Target>
          <Menu.Dropdown>
            <Menu.Item onClick={useAgain}>Use these words and boxes again</Menu.Item>
            <Menu.Item onClick={() => setDialog("rename")}>Rename</Menu.Item>
            {song.status === "done" && <Menu.Item component="a" href={client.buildFileAddress("songs", song.id, "download")}>Download the song</Menu.Item>}
            {song.hasScore && <Menu.Item component="a" target="_blank" href={client.buildFileAddress("songs", song.id, "score")}>Read its score</Menu.Item>}
            <Menu.Item color="red" onClick={() => setDialog("delete")}>Delete</Menu.Item>
          </Menu.Dropdown>
        </Menu>
      </header>
      {song.status === "done" ? (
        <>
          <audio controls preload="none" src={client.buildFileAddress("songs", song.id, "file")} aria-label={`Play ${song.title}`} />
          <div className="card-actions">
            {MARK_LIST.map(([mark, words, Icon]) => (
              <Button key={mark} variant={song.mark === mark ? "filled" : "default"} aria-pressed={song.mark === mark} leftSection={<Icon size={16} />}
                      onClick={() => change({mark: song.mark === mark ? "" : mark})}>{words}</Button>
            ))}
            <Button className="grows" leftSection={<IconMovie size={16} />} onClick={() => studio.go({screen: "build", songId: song.id})}>Make its video</Button>
          </div>
        </>
      ) : (
        <WorkLine item={song} verb="The song is being made" now={studio.work.now} earlierList={doneList}
                  onAgain={async () => { await studio.attempt(() => client.runAgain("songs", song.id)); studio.refreshWork(); }} />
      )}
      <NameDialog isShown={dialog === "rename"} title="Rename the song" firstName={song.title} buttonWords="Rename" onClose={() => setDialog("")} onDone={(title) => change({title})} />
      <DeleteDialog isShown={dialog === "delete"} name={song.title} help="The song and its words are gone for good. Its videos stay." onClose={() => setDialog("")}
                    onDone={async () => { await studio.attempt(() => client.deleteItem("songs", song.id)); studio.refreshWork(); }} />
    </article>
  );
}

export function SongList() {
  const {work} = useStudio();
  const [areNoShown, setAreNoShown] = useState(false);
  const [noList, shownList] = [work.songs.filter((song) => song.mark === "no"), work.songs.filter((song) => song.mark !== "no")];
  if (!work.songs.length) return <Text>Your songs stand here once you generate one.</Text>;
  return (
    <div className="card-list">
      <Text className="note">Love, Yes and No are notes for you. They upload nothing.</Text>
      {shownList.map((song) => <SongCard key={song.id} song={song} />)}
      {noList.length > 0 && <Button size="md" onClick={() => setAreNoShown(!areNoShown)}>{areNoShown ? "Hide" : "Show"} the songs marked No ({noList.length})</Button>}
      {areNoShown && noList.map((song) => <SongCard key={song.id} song={song} />)}
    </div>
  );
}
