# Publish on YouTube

Help for picking the hour, the title and the settings of a video you upload to YouTube, and for staying inside YouTube's
limits. Upload only a video the user asked you to upload.

## Channels

Every upload goes to one channel, picked with `YT_CHANNEL`, and `agent-context/youtube/channels.json` says what each
channel takes. The upload script refuses a video the channel does not take.

| Channel | `YT_CHANNEL` | Takes |
| --- | --- | --- |
| MediaVibeStudios | (empty) | any video |
| The Atlas of Everything | `culture-media-studios` | any video |
| الاطلس العربي (Arabic Atlas) | `arabic-atlas` | only Arabic videos of the styles `who-is-place`, `who-is-place_long_15`, `quotation`, `star-trek` and `stargate`, each ending with the channel's end logo |
| MediaVibeStudios Türkçe | `media-vibe-studios-tr` | only Turkish videos of the styles `who-is-place`, `who-is-place_long_15`, `quotation`, `star-trek` and `stargate`, with no end logo |

- Give every upload to a channel with a language or styles its video's own: `YT_LANGUAGE="ar"` and
  `YT_STYLE="who-is-place"`, the style being the project's `videoStyle`.
- End every Arabic Atlas video with the channel's end logo, the Atlas of Everything logo assembling with the name
  "الأطلس العربي" under it, 4.5 seconds: the wide one after a long video, the Short one after a Short. Add it before the
  upload with `--channel arabic-atlas` on the tool of the private repository, from the program folder:
  `.venv/Scripts/python <private repository>/works/atlas-end-logo/append_end_logo.py <video.mp4> <video-with-logo.mp4> --channel arabic-atlas`.
  Then upload the new file with `YT_END_LOGO="yes"`. The upload script refuses an Arabic Atlas video without it.
- Draw an Arabic channel's art with whole words or a picture, never letter abbreviations or monograms like "أع", which
  an Arabic reader cannot read as a name.
- Keep a channel's art (banner, profile picture, animated logo, description and the scripts that draw them) in
  `temp/youtube/channel-art/` and in the owner's Nextcloud, `media archive/youtube/channel-art/<channel>/`.
- To add a channel, make its login (`docs/youtube-token.md`) and add it to `channels.json` with its language and styles
  (`null` for no limit).

## When to publish

YouTube says the publish time "is not known to impact a video's long-term performance"
([YouTube Help](https://support.google.com/youtube/answer/141805)). A good hour only helps the first views, and a weak
video stays weak at any hour.

Start with the hours below, in the local time of the viewers, and move to the channel's own hours as soon as YouTube
Analytics shows them under **Audience**, **When your viewers are on YouTube**. They come from
[Buffer's study of 1.8 million videos](https://buffer.com/resources/best-time-to-post-on-youtube/).

| Day       | Short               | Long video            |
| --------- | ------------------- | --------------------- |
| Monday    | 20:00, 17:00, 18:00 | 9:00, 22:00, 7:00     |
| Tuesday   | 20:00, 21:00, 19:00 | 9:00, 11:00, 8:00     |
| Wednesday | 19:00, 20:00, 21:00 | 7:00, 15:00, 17:00    |
| Thursday  | 19:00, 20:00, 21:00 | 17:00, 18:00, 7:00    |
| Friday    | 16:00, 18:00, 19:00 | 12:00, 11:00, 15:00   |
| Saturday  | 19:00, 11:00, 18:00 | 12:00, 10:00, 15:00   |
| Sunday    | 19:00, 20:00, 17:00 | 10:00, 9:00, 12:00    |

- **Best for a Short:** Friday from 16:00 to 19:00. On other days take the evening, and avoid 12:00 to 17:00.
- **Best for a long video:** Sunday at 10:00. On other days take the morning, from 8:00 to 11:00.
- **How often:** publish when a video is good. YouTube found no link between the time between uploads and the growth in
  views.

## What brings views

- **Show the subject in the first second.** For a short video, YouTube gives more weight to the share of it that people
  watch, and for a long one to the minutes they watch.
- **Cut what does not hold the viewer.** A Short of 40 seconds watched to its end beats one of 3 minutes left halfway.
- **Put the words people search for at the start of the title**, like the person's or the thing's name.
- **Use two or three fitting hashtags in the description.** YouTube shows up to three of them by the title.
- **Leave out `#Shorts`.** YouTube makes a tall or square video of up to 3 minutes a Short by itself.

## Limits

| What             | Limit                                                                              |
| ---------------- | ---------------------------------------------------------------------------------- |
| Short            | tall or square, up to 3 minutes; anything longer becomes a normal video            |
| Title            | 100 characters, without `<` and `>`                                                |
| Description      | 5,000 characters, without `<` and `>`                                              |
| Tags             | 500 characters together                                                            |
| Hashtags         | with more than 60, YouTube ignores all of them                                     |
| Song in a Short  | most songs of YouTube's own library up to 90 seconds, some only 60 or 30           |

**A Short of more than 1 minute with a copyright claim is blocked in every country**
([YouTube Help](https://support.google.com/youtube/answer/15424877)). Use only music and pictures whose licence allows
it, and name each one in the description.

## Rules that can cost the channel its money

- **Say when AI made something that looks real.** Set **AI use** to Yes for a realistic scene that never happened, or a
  real person shown doing or saying something they did not. A drawn or clearly unreal picture needs no label, and the
  label does not lower the reach ([YouTube Help](https://support.google.com/youtube/answer/14328491)).
- **Give every video its own story.** YouTube pays nothing to a channel whose videos look made from one template, with
  little changing between them ([YouTube Help](https://support.google.com/youtube/answer/1311392)). Change the opening,
  the pictures and the order of a series, and say something of your own in each video.

## How to upload

`scripts/youtube_upload.py` uploads a video, and the top of the file shows each command. Its last argument is a publish
time in UTC, for the hours above. Give the video's style as `YT_STYLE`: a Short goes into the playlist that
`agent-context/youtube/channels.json` names for its style (`shorts_playlists`), and one with no style is refused. `docs/youtube-token.md` says how to make the login.
