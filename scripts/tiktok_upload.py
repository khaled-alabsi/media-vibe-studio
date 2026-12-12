"""Sends a video to the owner's TikTok inbox, where the owner adds the caption and posts it.

Make the login once: scripts/tiktok_login.py login
Upload: .venv/bin/python scripts/tiktok_upload.py upload <video.mp4>
Status: .venv/bin/python scripts/tiktok_upload.py status <publish id>

TikTok takes no caption, cover, label or publish time with such a video: the owner sets them in the TikTok app. What to
write there is in skill/media-vibe-studio/references/publish-on-tiktok.md. Send a video with no logo and no watermark,
since TikTok's rules forbid both. On Windows the Python is .venv/Scripts/python.
"""

import json
import ssl
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

import certifi

import tiktok_login

START_ADDRESS = "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/"  # TikTok's docs, "Upload"
STATUS_ADDRESS = "https://open.tiktokapis.com/v2/post/publish/status/fetch/"     # TikTok's docs, "Get Post Status"
WHOLE_MAX_BYTES = 64_000_000                                                     # TikTok's docs: "greater than 64 MB must be uploaded in multiple chunks"
CHUNK_BYTES = 10_000_000                                                         # our choice, inside TikTok's 5 to 64 MB
CHUNK_TIMEOUT_SECONDS = 600                                                      # our choice: 10 MB on a slow line
STATUS_PAUSE_SECONDS = 5                                                         # our choice, under TikTok's 30 questions a minute
STATUS_MAX_QUESTIONS = 60                                                        # our choice: 5 minutes; TikTok needs seconds for 512 MB
CONTENT_TYPE_DICT = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm"}  # the three TikTok takes


class TikTokUploadError(Exception):
    """The video could not be sent; the text gives TikTok's reason."""


def _post_json(address: str,
               access_token: str,
               body: dict) -> dict:
    """Give me TikTok's answer to a question about an upload."""

    request = urllib.request.Request(url=address,
                                     data=json.dumps(body).encode(),
                                     headers={"Authorization": f"Bearer {access_token}",
                                              "Content-Type": "application/json; charset=UTF-8"})

    return tiktok_login.send_request(request)


def _put_chunk(upload_url: str,
               headers: dict,
               body: bytes) -> int:
    """Send one piece of the film and give me TikTok's status number."""

    request = urllib.request.Request(url=upload_url, data=body, headers=headers, method="PUT")
    context = ssl.create_default_context(cafile=certifi.where())
    try:
        with urllib.request.urlopen(request, timeout=CHUNK_TIMEOUT_SECONDS, context=context) as response:
            return response.status
    except urllib.error.HTTPError as error:
        # the caller names the refusal with its number
        return error.code


def _read_data(answer: dict) -> dict:
    """Give me the answer's content, or refuse an answer that says something went wrong."""

    error = answer.get("error", {})
    if error.get("code") != "ok":
        raise TikTokUploadError(f"TikTok refused: {error.get('code')}: {error.get('message')}")

    return answer["data"]


def plan_chunks(video_bytes: int) -> tuple[int, list[tuple[int, int]]]:
    """Give me the size of a piece, and the first and last byte of every piece."""

    chunk_bytes = video_bytes if video_bytes <= WHOLE_MAX_BYTES else CHUNK_BYTES
    chunk_count = video_bytes // chunk_bytes
    range_list = [(index * chunk_bytes, (index + 1) * chunk_bytes - 1) for index in range(chunk_count)]
    # the last piece also takes the bytes left over, as TikTok asks
    range_list[-1] = (range_list[-1][0], video_bytes - 1)

    return chunk_bytes, range_list


def start_upload(access_token: str,
                 video_bytes: int,
                 post: Callable[..., dict] = _post_json) -> tuple[str, str]:
    """Announce the film to TikTok and give me its publish id and the address to send it to."""

    chunk_bytes, range_list = plan_chunks(video_bytes)
    body = {"source_info": {"source": "FILE_UPLOAD", "video_size": video_bytes, "chunk_size": chunk_bytes,
                            "total_chunk_count": len(range_list)}}
    data = _read_data(post(address=START_ADDRESS, access_token=access_token, body=body))

    return data["publish_id"], data["upload_url"]


def send_chunks(video: Path,
                range_list: list[tuple[int, int]],
                upload_url: str,
                put: Callable[..., int] = _put_chunk) -> None:
    """Send the film, piece after piece."""

    video_bytes = video.stat().st_size
    with video.open("rb") as file:
        for number, (first, last) in enumerate(range_list, start=1):
            body = file.read(last - first + 1)
            headers = {"Content-Type": CONTENT_TYPE_DICT[video.suffix.lower()], "Content-Length": str(len(body)),
                       "Content-Range": f"bytes {first}-{last}/{video_bytes}"}
            status = put(upload_url=upload_url, headers=headers, body=body)
            if status not in (201, 206):
                raise TikTokUploadError(f"TikTok refused piece {number} of {len(range_list)} with status {status}")
            print(f"sent {number} of {len(range_list)}", flush=True)


def wait_for_inbox(publish_id: str,
                   access_token: str,
                   post: Callable[..., dict] = _post_json,
                   pause: Callable[[float], None] = time.sleep) -> str:
    """Wait until the film is in the inbox, and give me the last status TikTok named."""

    status = ""
    for question in range(STATUS_MAX_QUESTIONS):
        if question:
            pause(STATUS_PAUSE_SECONDS)
        data = _read_data(post(address=STATUS_ADDRESS, access_token=access_token, body={"publish_id": publish_id}))
        status = data["status"]
        if status == "FAILED":
            raise TikTokUploadError(f"TikTok could not take the film: {data.get('fail_reason')}")
        if status in ("SEND_TO_USER_INBOX", "PUBLISH_COMPLETE"):
            break

    return status


def _read_token() -> str:
    """Give me the saved login's token, renewed when it has run out."""

    return tiktok_login.read_access_token(token_file=tiktok_login.TOKEN_FILE,
                                          client=tiktok_login.read_client(client_file=tiktok_login.CLIENT_FILE),
                                          now=time.time())


def print_status(publish_id: str,
                 access_token: str) -> None:
    """Wait for the film and print where it is."""

    status = wait_for_inbox(publish_id=publish_id, access_token=access_token)
    text_dict = {"SEND_TO_USER_INBOX": "the film is in the TikTok inbox: open TikTok on the phone, Inbox, to post it",
                 "PUBLISH_COMPLETE": "the film is posted"}
    print(text_dict.get(status, f"TikTok is still working on the film ({status}): ask again with `status {publish_id}`"))


def upload(video: Path) -> None:
    """Send the film to the owner's TikTok inbox."""

    if video.suffix.lower() not in CONTENT_TYPE_DICT or not video.is_file():
        raise TikTokUploadError(f"{video} is not an mp4, mov or webm file")
    access_token = _read_token()
    print(f"TikTok account: {tiktok_login.read_account_name(access_token)}")
    video_bytes = video.stat().st_size
    publish_id, upload_url = start_upload(access_token=access_token, video_bytes=video_bytes)
    print(f"publish id: {publish_id}", flush=True)
    _, range_list = plan_chunks(video_bytes)
    send_chunks(video=video, range_list=range_list, upload_url=upload_url)
    print_status(publish_id=publish_id, access_token=access_token)


def main() -> int:
    """Run the command named on the command line."""

    if len(sys.argv) != 3 or sys.argv[1] not in ("upload", "status"):
        print("usage: tiktok_upload.py upload <video.mp4> | status <publish id>", file=sys.stderr)

        return 2
    try:
        if sys.argv[1] == "upload":
            upload(Path(sys.argv[2]))
        else:
            print_status(publish_id=sys.argv[2], access_token=_read_token())
    except (TikTokUploadError, tiktok_login.TikTokLoginError) as error:
        print(error, file=sys.stderr)

        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
