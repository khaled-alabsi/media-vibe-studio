# Privacy policy of the Media Vibe Studio uploader

The uploader is [`scripts/youtube_upload.py`](../scripts/youtube_upload.py). The owner of this project runs it on
their own computers to publish videos to their own YouTube channels. It is not offered to other people as a
service.

## What it can reach

When a channel's owner signs in with Google and allows it, the uploader can use that channel through the YouTube
Data API to:

- upload videos and set their thumbnails,
- read and change a video's title, description, tags and visibility.

## What it keeps

- The sign-in token Google returns is saved in a file on the owner's own computers.
- A copy of each uploaded video, with its title, description, tags and visibility, is saved in the owner's own
  file storage.

## What it shares

Nothing. No data is sold, sent to other people or used for advertising. The only services the uploader sends data
to are Google (YouTube) and the owner's own file storage.

The use of data received from Google APIs follows the
[Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy),
including its Limited Use requirements. Using YouTube through the uploader is also subject to the
[YouTube Terms of Service](https://www.youtube.com/t/terms) and the
[Google Privacy Policy](https://policies.google.com/privacy).

## How to take the access back

Remove the app under [your Google account's connections](https://myaccount.google.com/connections), and delete
the token file.

## Questions

Open an [issue on this repository](https://github.com/khaled-alabsi/media-vibe-studio/issues).
