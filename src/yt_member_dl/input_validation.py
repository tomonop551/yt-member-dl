"""入力検証の純ロジック。UI 形態（CLI/GUI）に依存しない。

「生の文字列 → DownloadRequest」までを担当し、ダウンロードは知らない。
"""

import re
from urllib.parse import parse_qs, urlparse

from .models import AuthConfig, DownloadRequest

_VIDEO_ID = re.compile(r"^[A-Za-z0-9_-]{11}$")
_SHORTS_HOSTS = {"youtu.be"}


class InvalidVideoUrl(ValueError):
    """単一動画URLとして解釈できない入力。UI はこのメッセージをそのまま出せる。"""


class CollectionUrl(ValueError):
    """動画ではなくチャンネル/再生リストのURL。UI は一覧選択フローへ分岐できる。"""


def extract_video_id(url: str) -> str:
    """YouTube の単一動画URLから video_id を取り出す。

    watch?v= / youtu.be / Shorts / Live を受け、再生リストやチャンネル
    ハブURL（動画IDを持たないもの）は Reject する。
    """
    raw = url.strip()
    if not raw:
        raise InvalidVideoUrl("URLを入力してください")
    # 「youtube.com/watch...」のようにスキームが無い入力も許す
    if "://" not in raw:
        raw = "https://" + raw
    parsed = urlparse(raw)
    host = (parsed.hostname or "").lower().removeprefix("www.")
    qs = parse_qs(parsed.query)

    if host in _SHORTS_HOSTS:
        candidate = parsed.path.lstrip("/").split("/")[0]
    elif host.endswith(("youtube.com", "youtube-nocookie.com")):
        parts = [p for p in parsed.path.split("/") if p]
        if parsed.path.startswith("/watch"):
            candidate = (qs.get("v") or [""])[0]
        elif len(parts) >= 2 and parts[0] in {"shorts", "live", "embed"}:
            candidate = parts[1]
        else:
            raise CollectionUrl(
                "チャンネル/再生リストのURLです。一覧から選んでダウンロードできます"
            )
    else:
        raise InvalidVideoUrl("YouTube のURLではありません")

    if not _VIDEO_ID.match(candidate):
        raise InvalidVideoUrl("動画IDを特定できませんでした。URLを確認してください")
    return candidate


def make_request(
    url: str,
    auth: AuthConfig,
    output_dir: str,
) -> DownloadRequest:
    video_id = extract_video_id(url)
    return DownloadRequest(
        url=url.strip(), video_id=video_id, auth=auth, output_dir=output_dir
    )
