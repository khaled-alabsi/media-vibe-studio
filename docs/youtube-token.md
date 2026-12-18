# Make a YouTube token for a channel

A YouTube token lets `scripts/youtube_upload.py` upload to one channel without signing in again. Each
channel has its own token.

## What you need

- The Google account that owns the channel, and the channel itself.
- An OAuth client file, saved as `temp/youtube/client_secret.json`. One file works for every channel.

## Get the client file, once

1. In the [Google Cloud console](https://console.cloud.google.com/), create a project and enable
   **YouTube Data API v3**.
2. Under **Google Auth Platform**, set up the app with the user type **External**.
3. Under **Clients**, create a client of the type **Desktop app**, and download its file.

## Let the account use the app

While the app's publishing status is **Testing**, add the channel's account under **Audience**,
**Test users**, **Add users**. Without this, Google answers "Access blocked" and "Error 403:
access_denied".

A token made while the app is in **Testing** stops working after 7 days. To remove that limit:

1. On the **Branding** page, fill in the home page, the privacy policy link (this repository's page is
   [privacy.md](privacy.md)) and the domain of both under **Authorised domains**. **Publish app** stays grey until
   then.
2. Under **Audience**, press **Publish app**, then **Confirm**.
3. Make the token again. A token made before publishing keeps the 7-day limit.

The console's address takes the project's ID, which is the `project_id` in the client file, not its name.

## Make the token

Pick a short name for the channel and run the login from the repository's folder. In PowerShell:

```powershell
$env:YT_CHANNEL = "my-second-channel"
.venv\Scripts\python.exe scripts\youtube_upload.py login
```

In bash, the same is `YT_CHANNEL=my-second-channel .venv/bin/python scripts/youtube_upload.py login`.

The script prints a Google address and waits. Open it in a private window, then:

1. Choose the account that owns the channel.
2. On "Google hasn't verified this app", press **Continue**.
3. Select both YouTube permissions and press **Continue**.

The token is saved as `temp/youtube/youtube-token-my-second-channel.json`. Without `YT_CHANNEL` the
script uses `temp/youtube/youtube-token.json`.

## List the channel

Add the channel to `agent-context/youtube/channels.json` under the same short name, with its title, its language
(`"ar"`, or `null` for any) and the styles it takes (a list, or `null` for any). The upload script refuses a channel
that is not listed, and a video whose language or style the channel does not take.

## Use the channel

Set the same `YT_CHANNEL` for every command that should go to this channel, such as `upload`,
`thumbnail`, `update` and `privacy`. Clear it to go back to your first channel:

```powershell
Remove-Item Env:YT_CHANNEL
```
