"""チャンネル/再生リストからの一覧取得。UI 層は VideoEntry だけを見る。"""

from dataclasses import dataclass

from yt_dlp import YoutubeDL

from .downloader import build_ydl_opts
from .models import DownloadRequest


@dataclass(frozen=True)
class VideoEntry:
    index: int  # 一覧での並び順（1始まり）。選択UIのキーになる
    video_id: str
    title: str
    url: str
    duration: int | None  # 秒


def list_channel_videos(
    url: str,
    req: DownloadRequest,
    browser_probe_opts: dict | None = None,
) -> list[VideoEntry]:
    """チャンネル/再生リストURLから動画一覧をダウンロードせずに取得する。

    req の認証設定（ブラウザCookie等）をそのまま使って列挙するのが要点。
    """
    opts = build_ydl_opts(req)
    opts["noplaylist"] = False
    opts["extract_flat"] = "in_playlist"  # URL解決だけ先に済ませ高速化
    opts["simulate"] = True
    if browser_probe_opts:
        opts.update(browser_probe_opts)

    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)

    raw = info.get("entries") or []
    entries: list[VideoEntry] = []
    for i, e in enumerate(raw, start=1):
        if not e or not e.get("id"):
            continue
        entries.append(
            VideoEntry(
                index=i,
                video_id=e["id"],
                title=e.get("title") or e["id"],
                url=f"https://www.youtube.com/watch?v={e['id']}",
                duration=e.get("duration"),
            )
        )
    return entries


def pick(entries: list[VideoEntry], choice: str) -> list[VideoEntry]:
    """ユーザー選択を解釈する純関数。'1,3,5' / 'all' / '2-4' に対応。"""
    text = choice.strip().lower()
    if text in {"all", "a", "*"}:
        return entries
    picked: dict[int, VideoEntry] = {}
    by_index = {e.index: e for e in entries}
    for token in text.split(","):
        token = token.strip()
        if not token:
            continue
        if "-" in token:
            lo_s, _, hi_s = token.partition("-")
            try:
                lo, hi = int(lo_s), int(hi_s)
            except ValueError:
                raise ValueError(f"番号の指定が不正です: {token}")
            if lo > hi:  # "4-2" のような逆順指定も受け付ける
                lo, hi = hi, lo
            for n in range(lo, hi + 1):
                if n in by_index:
                    picked[n] = by_index[n]
        else:
            try:
                n = int(token)
            except ValueError:
                raise ValueError(f"番号の指定が不正です: {token}")
            if n not in by_index:
                raise ValueError(f"{n} に対応する動画がありません")
            picked[n] = by_index[n]
    if not picked:
        raise ValueError("少なくとも1つ選んでください")
    return [picked[n] for n in sorted(picked)]
