// Putting a song and a video template together, and the videos made so far.
import {useState} from "react";
import {ActionIcon, Button, Checkbox, Menu, Text} from "@mantine/core";
import {IconDots, IconDownload, IconMovie, IconPlayerPlay} from "@tabler/icons-react";
import * as client from "../studio_client.js";
import {ChoiceSheet} from "../components/ChoiceSheet.jsx";
import {DeleteDialog} from "../components/NameDialog.jsx";
import {WorkLine} from "../components/SongList.jsx";
import {findPoster, useEffects} from "./VideoScreen.jsx";
import {useStudio} from "../studio_context.jsx";
import {describeDay, describeLength} from "../words.js";

const TALL_MOST_S = 179.5;    // the drawing ends a tall video here

function VideoCard({video}) {
  const studio = useStudio();
  const [isAsking, setIsAsking] = useState(false);
  const isLike = (entry) => entry.status === "done" && Boolean(entry.partSeconds) === Boolean(video.partSeconds);
  const size = `${video.shape === "tall" ? "Tall" : "Wide"}, ${video.partSeconds ? `${video.partSeconds} seconds to try` : "whole song"}`;
  return (
    <article className="card" aria-label={`${video.title}, ${size}`}>
      <header className="card-head">
        <div className="grows">
          <h3>{video.title}</h3>
          <Text className="note">{[size, video.template.name, describeDay(video.madeAt)].filter(Boolean).join(" · ")}</Text>
        </div>
        <Menu>
          <Menu.Target><ActionIcon title={`More for ${video.title}`} aria-label={`More for ${video.title}`}><IconDots size={18} /></ActionIcon></Menu.Target>
          <Menu.Dropdown><Menu.Item color="red" onClick={() => setIsAsking(true)}>Delete</Menu.Item></Menu.Dropdown>
        </Menu>
      </header>
      {video.status === "done" ? (
        <>
          <video className="result" data-shape={video.shape} controls playsInline preload="none" src={client.buildFileAddress("videos", video.id, "file")}
                 poster={client.buildFileAddress("videos", video.id, "poster")} aria-label={`Play ${video.title}`} />
          <Button size="md" component="a" href={client.buildFileAddress("videos", video.id, "download")} leftSection={<IconDownload size={18} />}>Download</Button>
        </>
      ) : (
        <WorkLine item={video} verb="The video is being drawn" now={studio.work.now} earlierList={studio.work.videos.filter(isLike)}
                  onAgain={async () => { await studio.attempt(() => client.runAgain("videos", video.id)); studio.refreshWork(); }} />
      )}
      <DeleteDialog isShown={isAsking} name={video.title} help="This video is gone for good. Its song stays." onClose={() => setIsAsking(false)}
                    onDone={async () => { await studio.attempt(() => client.deleteItem("videos", video.id)); studio.refreshWork(); }} />
    </article>
  );
}

export function BuildScreen() {
  const studio = useStudio();
  const {library, work, place, go, draftDict} = studio;
  const effectDict = useEffects();
  const [sending, setSending] = useState("");
  const songList = work.songs.filter((song) => song.status !== "failed" && song.mark !== "no");
  const song = songList.find((entry) => entry.id === place.songId) ?? songList[0];
  const template = library.videoTemplates.find((entry) => entry.id === place.templateId);
  const buildTemplateItem = (entry) => ({id: entry.id, name: entry.name, picture: findPoster(entry, effectDict)});
  const templateGroupList = [
    {title: "My templates", items: library.videoTemplates.filter((entry) => !entry.isBuiltIn).map(buildTemplateItem)},
    {title: "Endless dives", items: library.videoTemplates.filter((entry) => entry.isBuiltIn).map(buildTemplateItem)},
  ].filter((group) => group.items.length);
  const songGroupList = [{title: "My songs", items: songList.map((entry) => ({id: entry.id, name: entry.title, hint: [describeLength(entry.seconds), describeDay(entry.madeAt)].join(" · ")}))}];
  const isReady = song && template && place.shapes.length > 0;

  const build = async (isPart) => {
    setSending(isPart ? "part" : "whole");
    // what was changed on the template and not saved counts too
    const wish = {...template, ...draftDict[`video-${template.id}`], name: template.name};
    await studio.attempt(() => client.makeVideos({songId: song.id, template: wish, shapes: place.shapes, isPart}));
    await studio.refreshWork();
    setSending("");
  };

  return (
    <div className="two-columns">
      <div className="column">
        <div className="build-choices">
          <ChoiceSheet label="Song" emptyWords="Make a song first" groupList={songGroupList} value={song?.id} onPick={(item) => go({songId: item.id})} />
          <ChoiceSheet label="Video template" emptyWords="Pick a video template" groupList={templateGroupList} value={template?.id} onPick={(item) => go({templateId: item.id})} />
          {song && song.status !== "done" && <Text className="note">The song is still being made. The video starts by itself after it.</Text>}
          <Checkbox.Group label="Shape" value={place.shapes} onChange={(shapes) => go({shapes})} size="md">
            <div className="shape-row">
              <Checkbox size="md" value="tall" label="Tall, for a phone" />
              <Checkbox size="md" value="wide" label="Wide, for a television" />
            </div>
          </Checkbox.Group>
          {song?.seconds > TALL_MOST_S && place.shapes.includes("tall") && <Text className="note">The tall video ends at 2:59, since a Short must be under 3 minutes.</Text>}
        </div>
        <div className="action-bar build-bar">
          <Button size="lg" disabled={!isReady} loading={sending === "part"} leftSection={<IconPlayerPlay size={20} />} onClick={() => build(true)}>Try 10 seconds</Button>
          <Button size="lg" variant="filled" className="grows" disabled={!isReady} loading={sending === "whole"} leftSection={<IconMovie size={20} />} onClick={() => build(false)}>Build the video</Button>
        </div>
      </div>
      <div className="column">
        <h2 className="part-title first">My videos</h2>
        {!work.videos.length && <Text>Your videos stand here once you build one.</Text>}
        <div className="card-list">{work.videos.map((video) => <VideoCard key={video.id} video={video} />)}</div>
      </div>
    </div>
  );
}
