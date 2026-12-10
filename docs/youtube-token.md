# Make a YouTube token for a channel

A YouTube token lets `scripts/youtube_upload.py` upload to one channel without signing in again.

## What you need

- The Google account that owns the channel, or that will own it.
- An OAuth client file from the Google Cloud console, saved as `temp/youtube/client_secret.json`.
  One client file works for every channel.

## Keep the token of your other channel

`youtube_upload.py login` writes to `temp/youtube/youtube-token.json` and replaces what is there.
Copy that file under another name before you sign in to a second channel.

## Sign in to the account

Sign in to YouTube with the channel's account in a private window, or in any browser that is not
signed in to another Google account.
