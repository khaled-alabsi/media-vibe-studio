"""Uploads a video to the owner's YouTube channel.

First run (once): .venv/Scripts/python scripts/youtube_upload.py login
  Opens Google's own page in the browser; the owner signs in and allows the upload. The refresh token is saved
  in temp/youtube/youtube-token.json, which git ignores, so it is never pushed.
Upload: .venv/Scripts/python scripts/youtube_upload.py upload <video.mp4> "<title>" "<description>" [public|unlisted|private]

The OAuth client file (downloaded from the Google Cloud console) is read from temp/youtube/client_secret.json.
"""

import sys
from pathlib import Path

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]
CLIENT_FILE = Path(__file__).resolve().parent.parent / "temp" / "youtube" / "client_secret.json"
TOKEN_FILE = Path(__file__).resolve().parent.parent / "temp" / "youtube" / "youtube-token.json"  # temp/ is git-ignored: never pushed


def login() -> None:
    flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_FILE), SCOPES)
    credentials = flow.run_local_server(port=0, open_browser=False)  # prints the Google address to open
    TOKEN_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")
    print(f"saved {TOKEN_FILE}")


def read_credentials() -> Credentials:
    credentials = Credentials.from_authorized_user_file(str(TOKEN_FILE), SCOPES)
    if not credentials.valid:
        credentials.refresh(Request())
        TOKEN_FILE.write_text(credentials.to_json(), encoding="utf-8")

    return credentials


def upload(video: Path, title: str, description: str, privacy: str) -> None:
    youtube = build("youtube", "v3", credentials=read_credentials())
    body = {"snippet": {"title": title, "description": description}, "status": {"privacyStatus": privacy}}
    request = youtube.videos().insert(part="snippet,status", body=body, media_body=MediaFileUpload(str(video), resumable=True))
    response = None
    while response is None:
        status, response = request.next_chunk()
        if status:
            print(f"uploaded {int(status.progress() * 100)} %")
    print(f"https://www.youtube.com/watch?v={response['id']}")


if __name__ == "__main__":
    if sys.argv[1] == "login":
        login()
    else:
        upload(Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5] if len(sys.argv) > 5 else "private")
