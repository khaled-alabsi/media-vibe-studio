// The top bar's "Make" menu: the ways to turn the project into a video. Export for the agent writes the request folder
// the media-vibe-studio skill reads; Fast preview makes a small MP4 with the quick voice and no avatar; Full video makes the
// whole video on the server, with the presenter's face talking. A finished video can be watched on the stage.
import {useState} from "react";
import {Button, Menu} from "@mantine/core";
import {ExportDialog} from "./ExportDialog.jsx";
import {FactCheckDialog} from "./FactCheckDialog.jsx";
import {FullVideoDialog} from "./FullVideoDialog.jsx";
import {Icon} from "./icons.jsx";
import {PictureCheckDialog} from "./PictureCheckDialog.jsx";
import {PreVideoDialog} from "./PreVideoDialog.jsx";
import {PreviewDialog} from "./PreviewDialog.jsx";
import {SampleDialog} from "./SampleDialog.jsx";
import {ShortDialog} from "./ShortDialog.jsx";
import {StoryCheckDialog} from "./StoryCheckDialog.jsx";
import {YouTubeDialog} from "./YouTubeDialog.jsx";
import {MOTION_MS} from "./theme.js";

const WAY_ICONS = {
  export: <path d="M5 4h9l5 5v11H5z M14 4v5h5 M9 14h6 M9 17h4" />,
  preview: <path d="M4 6h16v12H4z M10 9.500l5 2.500-5 2.500z" />,
  preVideo: <path d="M4 5h16v14H4z M8 9h8 M8 12h8 M8 15h5" />,
  full: <path d="M3 5h18v11H3z M9 20h6 M12 16v4 M10 8.500l5 2.500-5 2.500z" />,
  short: <path d="M8 3h8v18H8z M11 10l3 2-3 2z" />,
  sample: <path d="M6 4h12v16l-6-4-6 4z" />,
  facts: <path d="M5 4h10l4 4v12H5z M8.500 13l2.500 2.500 4.500-5" />,
  story: <path d="M2 12s3.500-6 10-6 10 6 10 6-3.500 6-10 6S2 12 2 12z M12 9.500a2.500 2.500 0 1 0 0 5 2.500 2.500 0 0 0 0-5z" />,
  pictures: <path d="M4 5h16v14H4z M4 16l4.500-4.500 3.500 3.500 3-3 5 5 M9 9.500h.010" />,
  youtube: <path d="M3 7h18v10H3z M12 4v9 M8.500 7.500L12 4l3.500 3.500" />,
};

function WayIcon({way}) {
  return <svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" focusable="false" fill="none" stroke="currentColor"
              strokeWidth="1.800" strokeLinejoin="round" strokeLinecap="round">{WAY_ICONS[way]}</svg>;
}

// `catalogue` names every tool (the check of what looks unfinished needs each tool's example); `sceneIndex` is the chosen scene, which the
// fast preview can make alone; `onOpenScene(index)` chooses a scene, and the dialog closes so the scene is in view.
export function MakeMenu({project, catalogue = {templates: []}, sceneIndex = 0, onSaveNow, onWatchOnStage, onOpenScene = () => {}}) {
  const [openWay, setOpenWay] = useState("");   // "export", "preview", "full", "short" or "sample" while its dialog is open
  const watch = (address) => {
    setOpenWay("");
    onWatchOnStage(address);
  };
  const openScene = (index) => {
    setOpenWay("");
    onOpenScene(index);
  };
  const checkProps = {entryList: catalogue.templates, onOpenScene: openScene};
  return (
    <>
      <Menu position="bottom-end" withinPortal transitionProps={{duration: MOTION_MS}}>
        <Menu.Target>
          <Button className="bar-icon-text" size="compact-md" leftSection={<Icon name="video" />} aria-label="Make the video" rightSection={<span aria-hidden="true">▾</span>}>Make</Button>
        </Menu.Target>
        <Menu.Dropdown>
          <Menu.Item leftSection={<WayIcon way="export" />} title="A folder an assistant turns into the video"
                     onClick={() => setOpenWay("export")}>Export for the agent</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="preVideo" />} title="Every line spoken over its picture, before anything is drawn"
                     onClick={() => setOpenWay("preVideo")}>Pre-video</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="preview" />} title="A small video in a few minutes: the quick voice, no faces"
                     onClick={() => setOpenWay("preview")}>Fast preview</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="full" />} title="The whole video at full size, with the talking faces"
                     onClick={() => setOpenWay("full")}>Full video</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="facts" />} title="Each spoken sentence checked against the sources you paste"
                     onClick={() => setOpenWay("facts")}>Check the facts</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="story" />} title="Where a viewer of the words loses the thread or stops watching"
                     onClick={() => setOpenWay("story")}>Read as a viewer</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="pictures" />} title="Whether each picture of a scene in the full video belongs to its sentence"
                     onClick={() => setOpenWay("pictures")}>Check the pictures</Menu.Item>
          <Menu.Divider />
          <Menu.Item leftSection={<WayIcon way="short" />} title="A new tall project from the scenes you tick, for YouTube Shorts"
                     onClick={() => setOpenWay("short")}>Make a Short from this video</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="sample" />} title="Show this finished video to every user as a sample to start from"
                     onClick={() => setOpenWay("sample")}>Keep as a sample</Menu.Item>
          <Menu.Item leftSection={<WayIcon way="youtube" />} title="Send the finished video to your YouTube channel, with its credits"
                     onClick={() => setOpenWay("youtube")}>Upload to YouTube</Menu.Item>
        </Menu.Dropdown>
      </Menu>
      {openWay === "short" && <ShortDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")}
                                           onOpenShort={(short) => { window.location.hash = `#/project/${short.folder}`; }} />}
      {openWay === "sample" && <SampleDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} />}
      {openWay === "facts" && <FactCheckDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} onOpenScene={openScene} />}
      {openWay === "story" && <StoryCheckDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} onOpenScene={openScene} />}
      {openWay === "pictures" && <PictureCheckDialog project={project} sceneIndex={sceneIndex} onSaveNow={onSaveNow}
                                                    onClose={() => setOpenWay("")} onOpenScene={openScene} />}
      {openWay === "youtube" && <YouTubeDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} />}
      {openWay === "export" &&<ExportDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")}
                                              onOpenPreview={() => setOpenWay("preview")} {...checkProps} />}
      {openWay === "preview" && <PreviewDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} onWatch={watch}
                                               scene={project.scenes[sceneIndex]} sceneIndex={sceneIndex} speechModels={catalogue.speechModels}
                                               {...checkProps} />}
      {openWay === "preVideo" && <PreVideoDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} onWatch={watch} />}
      {openWay === "full" && <FullVideoDialog project={project} onSaveNow={onSaveNow} onClose={() => setOpenWay("")} onWatch={watch}
                                              {...checkProps} />}
    </>
  );
}
