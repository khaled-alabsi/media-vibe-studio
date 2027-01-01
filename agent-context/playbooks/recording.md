# Playbook: recording

Fits: the owner's own screen recording of a game or an app, with his voice, turned into a video where his avatar and
his cloned voice say his own words, made clearer. Not for a game a model built and the agent played
(`game-benchmarking`).

Every video of this playbook is made by its own workflow (`recording.workflow.json`), which replaces the usual steps:
import, enhance, cloned voice, avatar, recording video. What each step is told is under its own heading below.
`mvs workflow --playbook recording` prints the steps.

Every video of this playbook:

- Shows the avatar in a small circle at the top or on the left, never full screen. The owner: "It should be in a
  circle and somewhere top or left, but never show it in full screen. Never show the speaker in full screen because
  the quality is not that good, so showing it in small screen will hide many details."
- Uses the owner's chosen avatar: the klein close-up picture of him, made to talk by cropping the face, running
  FlashHead on it and pasting it back into the picture.

Styles: none yet.

## Import

- The recording's picture, game sound and voice are read and cut where the game ends and the desktop shows, and his
  voice is written down with the time of every word (`mvs import-recording`).

## Enhance

- His words are made clearer, keeping his points and their order.

## Cloned voice

- His cloned voice speaks each enhanced line at the time he said it. His own voice recording is never heard in the
  video.

## Avatar

- His avatar picture is made to talk to the new voice.

## Recording video

- The avatar is laid over the game film, with the game's own sound under the new voice.
