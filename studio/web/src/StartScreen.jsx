// The first screen: a large card to make a new project (Short or Long, its name, and the tool of its first scene) at the top,
// then a row of the video styles' templates and a row of samples to start from (a picture of the finished video and its title), then the projects made before as cards with
// a picture of their first scene, the one changed last first.
import {useEffect, useRef, useState} from "react";
import {Button, Radio, Stack, Text, TextInput, Title, UnstyledButton} from "@mantine/core";
import * as api from "./api_client.js";
import {ColorSchemeMenu} from "./ColorSchemeMenu.jsx";
import {CHALKBOARD_TOOL, startProject} from "./first_scene_model.js";
import {InfoButton} from "./InfoButton.jsx";
import {Logo} from "./Logo.jsx";
import {MusicVideoSection} from "./MusicVideoSection.jsx";
import {Thumb} from "./Thumb.jsx";
import {sayChangedAgo} from "./time_words.js";
import {ToolPicker} from "./ToolPicker.jsx";
import {UserMenu} from "./UserMenu.jsx";

const KIND_LIST = [
  {kind: "short", title: "Short", text: "Tall 1080 × 1920, at most 3 minutes (a longer video is not a Short on YouTube), for phones: Shorts, Reels, TikTok. The avatar opens large, then sits in a small circle."},
  {kind: "long", title: "Long", text: "Wide 1920 × 1080, minutes long, for YouTube and lessons, with chapters. The avatar sits in a circle in a corner."},
];
const SEARCH_FROM_COUNT = 9;     // a search box shows once there are more projects than this

export function StartScreen({user, catalogue, onOpen, onOpenMusicVideo, onLogOut}) {
  const [name, setName] = useState("");
  const [topic, setTopic] = useState("");   // what the video is about: when it is written, the new project opens with a plan of its scenes
  const [kind, setKind] = useState("short");
  const [hasPresenter, setHasPresenter] = useState(true);   // false: no scene of the new project shows a face
  const [projectList, setProjectList] = useState([]);
  const [sampleList, setSampleList] = useState([]);   // the finished videos kept as samples, which any user can start from
  const [templateList, setTemplateList] = useState([]);   // the templates the video styles bring, which any user can start from
  const [search, setSearch] = useState("");
  const [problem, setProblem] = useState("");
  const [isPickingTool, setIsPickingTool] = useState(false);   // the tool picker for the first scene is open

  useEffect(() => {
    api.listProjects().then(setProjectList).catch((error) => setProblem(error.message));
    api.listSamples().then(setSampleList).catch((error) => setProblem(error.message));
    api.listVideoTemplates().then(setTemplateList).catch((error) => setProblem(error.message));
  }, []);

  // `isDraft`: the project opens with the "Draft for me" dialog, the topic written in it and nothing drafted yet.
  // `entry`: the tool of the first scene (the catalogue's entry); with none the project opens on the title card the server makes.
  const isCreating = useRef(false);   // a second press while the project is being made would make a second project
  const create = async (isDraft, entry = null) => {
    if (isCreating.current) {
      return;
    }
    isCreating.current = true;
    try {
      let made = await api.createProject(name.trim(), kind);
      if (entry || !hasPresenter) {
        // the editor counts its saves from the saved copy's count; the copy from before this save made its first save
        // warn that another window had changed the project
        const started = startProject(made, entry, hasPresenter);
        const saved = await api.saveProject(started);
        made = {...started, revision: saved.revision};
      }
      onOpen(made, topic.trim(), isDraft);
    } catch (error) {
      setProblem(error.message);
    } finally {
      isCreating.current = false;
    }
  };
  const chalkboardEntry = catalogue.templates.find((entry) => entry.name === CHALKBOARD_TOOL);
  const pickerLook = {resolution: catalogue.kinds[kind].resolution, style: catalogue.styles.includes("dark") ? "dark" : catalogue.styles[0],
                      colours: {}};

  const open = async (folder) => {
    try {
      onOpen(await api.loadProject(folder));
    } catch (error) {
      setProblem(error.message);
    }
  };

  // `startProjectFrom` (a sample's or a template's call) makes the user's own project from `source` (a sample's folder, a template's
  // list entry) at once, and it opens; what it was made from stays as it was
  const openNewFrom = async (startProjectFrom, source) => {
    if (isCreating.current) {
      return;
    }
    isCreating.current = true;
    try {
      onOpen(await startProjectFrom(source));
    } catch (error) {
      setProblem(error.message);
    } finally {
      isCreating.current = false;
    }
  };

  const words = search.trim().toLowerCase();
  const shownList = projectList.filter((summary) => summary.name.toLowerCase().includes(words));
  return (
    <main className="start-page">
      <header className="start-header on-stage">
        <Logo size={48} />
        <div className="start-header-end">
          <UserMenu user={user} onLogOut={onLogOut} />
          <ColorSchemeMenu />
        </div>
      </header>
      <div className="start-body">
        <form className="new-project" onSubmit={(event) => { event.preventDefault(); create(false); }}>
          <Title order={2} size="h3">New project</Title>
          <div className="new-project-fields">
            <TextInput label="Name" id="new-project-name" name="project-name" aria-label="Project name" value={name} required
                       placeholder="How a heart pumps blood" onChange={(event) => setName(event.currentTarget.value)} />
            <TextInput id="new-project-topic" name="video-topic" aria-label="What the video is about" value={topic}
                       label={<span className="label-with-info">What is the video about?
                         <InfoButton name="What is the video about?">Optional. Write it and the model plans the scenes for you to change. Or press Draft for me to add notes, or to speak.</InfoButton></span>}
                       placeholder="Why the heart has four chambers, and what each one does"
                       onChange={(event) => setTopic(event.currentTarget.value)} />
            <Radio.Group label="Kind of video" name="video-kind" value={kind} onChange={setKind}>
              <div className="kind-choice">
                {KIND_LIST.map((entry) => (
                  <span key={entry.kind} className="label-with-info">
                    <Radio value={entry.kind} label={entry.title} />
                    <InfoButton name={`${entry.title} video`}>{entry.text}</InfoButton>
                  </span>
                ))}
              </div>
            </Radio.Group>
            <Radio.Group label="Presenter" name="video-presenter" value={hasPresenter ? "face" : "none"}
                         onChange={(value) => setHasPresenter(value === "face")}>
              <div className="kind-choice">
                <Radio value="face" label="A talking face" />
                <Radio value="none" label="No face, only the voice" />
              </div>
            </Radio.Group>
          </div>
          <div className="first-scene" role="group" aria-label="First scene">
            <Text size="sm" fw={500}>First scene</Text>
            <div className="chips first-scene-choice">
              <Button aria-label="Start with a chalkboard" disabled={!name.trim() || !chalkboardEntry}
                      onClick={() => create(false, chalkboardEntry)}>Chalkboard</Button>
              <Button variant="default" aria-label="Start with another tool" disabled={!name.trim()}
                      onClick={() => setIsPickingTool(true)}>Another tool…</Button>
            </div>
            <Text size="sm" c="dimmed">Press one to make the project at once. Create project below starts with a title card.</Text>
          </div>
          <div className="chips">
            <Button type="submit" disabled={!name.trim()}>{topic.trim() ? "Create and plan the scenes" : "Create project"}</Button>
            <Button variant="default" disabled={!name.trim()} onClick={() => create(true)}
                    title="Create the project, then tell the model your idea, by typing or by speaking, and it drafts the scenes">Draft for me</Button>
          </div>
        </form>
        <TemplateSection templateList={templateList}
                         onStart={(template) => openNewFrom((picked) => api.startFromVideoTemplate(picked.styleName, picked.tasteName), template)} />
        <SampleSection sampleList={sampleList} onStart={(folder) => openNewFrom(api.startFromSample, folder)} />
        <MusicVideoSection onOpen={onOpenMusicVideo} />
        {projectList.length >= SEARCH_FROM_COUNT && (
          <TextInput type="search" id="search-projects" name="search-projects" aria-label="Search projects" placeholder="Search your projects" value={search}
                     onChange={(event) => setSearch(event.currentTarget.value)} />
        )}
        <ProjectSection title="Your projects" summaryList={shownList.filter((summary) => summary.owner === user)} onOpen={open} />
        <ProjectSection title="Shared with you" summaryList={shownList.filter((summary) => summary.owner !== user)} onOpen={open} />
        {words && shownList.length === 0 && <Text c="dimmed">No project is named like “{search.trim()}”.</Text>}
        {problem && <Stack><Text c="red" role="alert">{problem}</Text></Stack>}
      </div>
      {isPickingTool && <ToolPicker catalogue={catalogue} current="" look={pickerLook} title="Choose the first scene's tool"
                                    hint="The project opens on a scene with this tool's example."
                                    onPick={(entry) => { setIsPickingTool(false); create(false, entry); }}
                                    onClose={() => setIsPickingTool(false)} />}
    </main>
  );
}

// The templates of the video styles and of their tastes: a picture of each one's first scene, its title, and a click makes the user's own
// project with every scene of the style, naming the style and the taste, ready for the user's pictures and words.
function TemplateSection({templateList, onStart}) {
  if (templateList.length === 0) {
    return null;
  }
  return (
    <section aria-label="Start from a template">
      <Title order={2} size="h4">Start from a template</Title>
      <Text size="sm" c="dimmed" mb="sm">You get every scene of the video. Put your pictures in place of the grey cards and write your words.</Text>
      <ul className="project-grid">
        {templateList.map((template) => (
          <li key={`${template.styleName}/${template.tasteName}`}>
            <UnstyledButton className="project-tile" aria-label={`Start from the template ${template.title}`} onClick={() => onStart(template)}>
              <span className="project-thumb-box">
                <Thumb className="project-thumb" label={`First scene of the template ${template.title}`}
                       item={{scene: template.firstScene, resolution: template.resolution, style: template.firstScene.style || template.style,
                              colours: template.styleColours, videoTemplate: template.styleName, videoTemplateTaste: template.tasteName}} />
              </span>
              <Text fw={600} className="project-tile-name">{template.title}</Text>
              <Text size="sm" c="dimmed">{template.kind === "short" ? "Short" : "Long"} · {template.sceneCount} scene{template.sceneCount === 1 ? "" : "s"}</Text>
            </UnstyledButton>
          </li>
        ))}
      </ul>
    </section>
  );
}

// The finished videos kept as samples: a picture of each, its title, and a click makes the user's own project from it.
function SampleSection({sampleList, onStart}) {
  if (sampleList.length === 0) {
    return null;
  }
  return (
    <section aria-label="Start from a sample">
      <Title order={2} size="h4" mb="sm">Start from a sample</Title>
      <ul className="project-grid">
        {sampleList.map((sample) => (
          <li key={sample.folder}>
            <UnstyledButton className="project-tile" aria-label={`Start from ${sample.title}`} onClick={() => onStart(sample.folder)}>
              <span className="project-thumb-box">
                <img className="sample-thumb" src={api.sampleThumbnailAddress(sample.folder)} alt={`A picture of ${sample.title}`} loading="lazy" />
              </span>
              <Text fw={600} className="project-tile-name">{sample.title}</Text>
              <Text size="sm" c="dimmed">{sample.kind === "short" ? "Short" : "Long"} · {sample.sceneCount} scene{sample.sceneCount === 1 ? "" : "s"}</Text>
            </UnstyledButton>
            {sample.youtube && <Text size="sm" mt={4}><a href={sample.youtube} target="_blank" rel="noreferrer">Watch it on YouTube</a></Text>}
          </li>
        ))}
      </ul>
    </section>
  );
}

function ProjectSection({title, summaryList, onOpen}) {
  if (summaryList.length === 0) {
    return null;
  }
  return (
    <section aria-label={title}>
      <Title order={2} size="h4" mb="sm">{title}</Title>
      <ul className="project-grid">
        {summaryList.map((summary) => (
          <li key={summary.folder}>
            <UnstyledButton className="project-tile" aria-label={`Open ${summary.name}`} onClick={() => onOpen(summary.folder)}>
              <span className="project-thumb-box">
                {summary.firstScene && (
                  <Thumb className="project-thumb" label={`First scene of ${summary.name}`}
                         item={{scene: summary.firstScene, resolution: summary.resolution, style: summary.firstScene.style || summary.style,
                                colours: summary.styleColours, folder: summary.folder}} />
                )}
              </span>
              <Text fw={600} className="project-tile-name">{summary.name}</Text>
              <Text size="sm" c="dimmed">
                {summary.kind === "short" ? "Short" : "Long"} · {summary.sceneCount} scene{summary.sceneCount === 1 ? "" : "s"}
                {title === "Shared with you" ? ` · by ${summary.owner}` : ""} · changed {sayChangedAgo(summary.updatedAt)}
              </Text>
            </UnstyledButton>
          </li>
        ))}
      </ul>
    </section>
  );
}
