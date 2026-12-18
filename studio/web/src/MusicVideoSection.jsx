// The start screen's place for music videos: the music videos the user made before, each opening its own page, and a box to start a new one.
import {useEffect, useState} from "react";
import {Button, Text, TextInput, Title, UnstyledButton} from "@mantine/core";
import * as api from "./api_client.js";
import {sayChangedAgo} from "./time_words.js";

export function MusicVideoSection({onOpen}) {
  const [musicVideoList, setMusicVideoList] = useState([]);
  const [name, setName] = useState("");
  const [problem, setProblem] = useState("");

  useEffect(() => {
    api.listMusicVideos().then(setMusicVideoList).catch((error) => setProblem(error.message));
  }, []);

  const create = async () => {
    try {
      const made = await api.createMusicVideo(name.trim());
      onOpen(made.folder);
    } catch (error) {
      setProblem(error.message);
    }
  };

  return (
    <section aria-label="Music videos" className="music-section">
      <Title order={2} size="h4">Music videos</Title>
      <Text size="sm" c="dimmed" mb="sm">
        Make a clip for a song: find its beats, make the singer, shots and scenes, and watch the clip. Each model shows its licence first.
      </Text>
      <form className="music-new" onSubmit={(event) => { event.preventDefault(); create(); }}>
        <TextInput label="Name of the new music video" id="new-music-video-name" name="music-video-name" value={name} required
                   placeholder="Bottles clip" onChange={(event) => setName(event.currentTarget.value)} />
        <Button type="submit" disabled={!name.trim()}>Start a music video</Button>
      </form>
      {problem && <Text c="red" role="alert" mt="sm">{problem}</Text>}
      {musicVideoList.length > 0 && (
        <ul className="project-grid music-list">
          {musicVideoList.map((summary) => (
            <li key={summary.folder}>
              <UnstyledButton className="project-tile" aria-label={`Open the music video ${summary.name}`} onClick={() => onOpen(summary.folder)}>
                <Text fw={600} className="project-tile-name">{summary.name}</Text>
                <Text size="sm" c="dimmed">
                  {summary.fileCount} file{summary.fileCount === 1 ? "" : "s"} · changed {sayChangedAgo(summary.updatedAt)}
                </Text>
              </UnstyledButton>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
