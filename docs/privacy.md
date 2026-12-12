# Privacy policy of the Media Vibe Studio uploader

The uploader is the program's scripts for YouTube ([`scripts/youtube_upload.py`](../scripts/youtube_upload.py)) and for
TikTok ([`scripts/tiktok_login.py`](../scripts/tiktok_login.py) and
[`scripts/tiktok_upload.py`](../scripts/tiktok_upload.py)). The owner of this project runs them on their own computers to publish videos to their own YouTube channels and TikTok account. They are not offered to other people as
a service.

## What it can reach

When a channel's owner signs in with Google and allows it, the uploader can use that channel through the YouTube
Data API to:

- upload videos and set their thumbnails,
- read and change a video's title, description, tags and visibility.

When a TikTok account's owner signs in and allows it, the uploader can use that account through TikTok's Login Kit and
Content Posting API to:

- read the account's display name, picture and its ID for this app,
- send videos to the account's inbox as drafts, which the owner checks and posts in TikTok.

## What it keeps

- The sign-in token Google or TikTok returns is saved in a file on the owner's own computers.
- A copy of each uploaded video, with its title, description, tags and visibility, is saved in the owner's own
  file storage.

## What it shares

Nothing. No data is sold, sent to other people or used for advertising. The only services the uploader sends data
to are Google (YouTube), TikTok and the owner's own file storage.

The use of data received from Google APIs follows the
[Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy),
including its Limited Use requirements. Using YouTube through the uploader is also subject to the
[YouTube Terms of Service](https://www.youtube.com/t/terms) and the
[Google Privacy Policy](https://policies.google.com/privacy).

## How to take the access back

For YouTube, remove the app under [your Google account's connections](https://myaccount.google.com/connections). For
TikTok, remove it in the TikTok app's settings, under the apps that can use your account. Then delete the token file.

## Questions

Open an [issue on this repository](https://github.com/khaled-alabsi/media-vibe-studio/issues).
