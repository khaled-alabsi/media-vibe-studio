# Publish on TikTok

Help for picking the hour, the caption and the settings of a video you send to TikTok, and for staying inside TikTok's
limits. Send only a video the user asked you to send.

## When to post

The two large studies disagree, so no hour is certain. Start with Buffer's hours, in the local time of the viewers, and
move to the account's own hours as soon as TikTok's analytics show when its followers are active.

| Day       | [Buffer](https://buffer.com/resources/best-time-to-post-on-tiktok/), 7.1 million posts | [Sprout Social](https://sproutsocial.com/insights/best-times-to-post-on-tiktok/), 307,000 profiles |
| --------- | ------------------- | -------------- |
| Monday    | 13:00, 11:00, 8:00  | 15:00 to 17:00 |
| Tuesday   | 6:00, 22:00, 7:00   | 14:00 to 18:00 |
| Wednesday | 22:00, 6:00, 21:00  | 13:00 to 20:00 |
| Thursday  | 13:00, 22:00, 6:00  | 13:00 to 17:00 |
| Friday    | 18:00, 22:00, 20:00 | 15:00 to 17:00 |
| Saturday  | 17:00, 16:00, 15:00 | no good hour   |
| Sunday    | 9:00, 13:00, 12:00  | no good hour   |

- **Best by Buffer:** Sunday at 9:00, and Saturday is its strongest day.
- **Where both agree:** Thursday at 13:00.
- **To find your own hour:** post at two different hours for a few weeks and compare the views.

## What brings views

- **Win the first 3 seconds.** TikTok's own advice is a question, a moving picture, or the result shown first.
- **Keep people to the end.** Cut slow parts, since TikTok names the average watch time and the share of viewers who
  finish as the numbers to look at.
- **Go over 1 minute when the story holds.** TikTok's reward programme pays only for original videos longer than that.
- **Write the subject's name in the caption's first words**, because people also find videos by search.
- **Use 2 or 3 fitting hashtags.** Guides report that TikTok allows 5 in a post, which TikTok itself has not announced.

## Limits

TikTok's website takes a video of up to 60 minutes and 30 GB, with a caption of 4,000 characters. A draft sent by
`scripts/tiktok_upload.py` has tighter ones:

| What           | Limit of a draft                                                        |
| -------------- | ----------------------------------------------------------------------- |
| Waiting drafts | 5 in 24 hours; post or delete some before you send the next             |
| Length         | 10 minutes; every account can post 3 minutes, some 5 or 10              |
| File           | 4 GB, as mp4, mov or webm                                               |
| Picture        | 360 to 4096 pixels on each side, 23 to 60 frames a second               |
| Caption        | none is sent; you paste it on the phone                                 |

They come from TikTok's [upload page](https://developers.tiktok.com/doc/content-posting-api-reference-upload-video) and
its [transfer guide](https://developers.tiktok.com/doc/content-posting-api-media-transfer-guide).

## Earning money

TikTok pays for views through its Creator Rewards Program. These are the conditions on its
[support page](https://www.tiktok.com/support/faq_detail?id=7581821550694013452&category=web_monetization):

| What     | Condition                                                                              |
| -------- | -------------------------------------------------------------------------------------- |
| Account  | personal, with a real name and birth date, owned by someone who is 18 or older         |
| Reach    | 10,000 followers, and 100,000 video views in the last 30 days                          |
| Video    | original, at least 1 minute long, and uploaded after you joined                        |
| Payment  | starts when a video has 1,000 views from the "For You" feed, each longer than 5 seconds |

Apply in the TikTok app: **Profile**, the menu, **TikTok Studio**, then **Creator Rewards Program**. TikTok answers in
about 3 days. To hear when an account qualifies, switch on the notice at the end of the program list on the
[monetization page](https://www.tiktok.com/tiktokstudio/monetization).

TikTok does not pay for a video that only shows photos, or that joins other people's pictures and clips without new
ideas of your own. A film made from archive photos therefore needs its own story, drawings and animation.

## Rules that can cost the account

- **Send the video without a logo, a watermark or a link in the picture.** TikTok's
  [guidelines](https://developers.tiktok.com/doc/content-sharing-guidelines) forbid them on a video sent by a program,
  and can delete the video or switch off the account.
- **Switch on "AI-generated content" when AI made a picture, a voice or a scene that looks or sounds real.** TikTok
  demands the label, can remove a video without it, and says the label does not lower the reach.
- **Name the sources.** When the list of credits is too long for a caption, link the place that holds all of them.

## How to send and post

One command posts the film with its caption, tags and cover through TikTok's website. Sign in once with
`node scripts/tiktok_post.mjs login`, write the caption into a text file, and post:

```bash
node scripts/tiktok_post.mjs post film.mp4 caption.txt cover.png
```

Use `try` in place of `post` to fill in the page without posting, and add `--ai-label` when the rule above asks for the
label. TikTok shows a new video only to its owner until its review ends, which can take a few minutes. The command
prints no link, since a video in review has none yet: find it in TikTok Studio's list by its caption. Before the post,
the command compares the cover TikTok shows with yours, fills in a fresh page when they differ, and posts nothing when
TikTok still shows another picture on the third page.

The command opens a visible Chrome window that carries none of the marks of a browser driven by a program. Keep it that
way: TikTok showed videos posted from a hidden, program-marked browser to nobody, each public with 0 views, while the
same kind of video posted from a visible, unmarked window got views.

Add `--at 2026-12-15T21:00:00Z` to plan the post instead: TikTok keeps the video and makes it public at that time. It
takes a time at least 15 minutes and at most 30 days ahead, with minutes in steps of 5. Open the picture
the command names, `temp/tiktok/last-page-<caption file's name>.png`, and check that the list shows the video with its
time. The command also says whether the list shows the post; when it does not, look at TikTok Studio's list yourself, and
never post the video a second time before you did.

TikTok's terms restrict automated use of its website, and a change of the page can stop the command. The way TikTok
offers to programs is a draft, which leaves the last steps to the phone. Make its login once with
`.venv/bin/python scripts/tiktok_login.py login`, and send the film:

```bash
.venv/bin/python scripts/tiktok_upload.py upload film.mp4
```

The video lands in the account's inbox. Give the user the caption to copy, and these steps:

1. Open TikTok, then **Inbox**, and tap the message about the video.
2. Paste the caption and choose a cover.
3. Under **More options**, switch on **AI-generated content** when the rule above asks for it.
4. Post it, or schedule it for a good hour.
