"""CLI 適配層。ここは薄い。引数を解析してアプリ層に渡すだけ。

将来の GUI 実装も cli.py と同じ位置に立ち、同じ make_request /
list_channel_videos / download を使う。UI 固有コードはここまでに留める。
"""

import argparse
import os
import sys
from pathlib import Path

from .auth_detect import auto_auth
from .catalog import VideoEntry, list_channel_videos, pick
from .downloader import download
from .input_validation import CollectionUrl, InvalidVideoUrl, make_request
from .models import AuthConfig, AuthMethod, DownloadRequest


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="yt-member-dl",
        description="YouTube の動画をダウンロードする（メンバーシップ限定・チャンネル選択対応）",
    )
    p.add_argument("url", help="動画またはチャンネル/再生リストのURL")
    p.add_argument(
        "-b",
        "--browser",
        default="auto",
        help="Cookieを借用するブラウザ (auto/chrome/safari/firefox/edge/brave/none)。既定は自動検出",
    )
    p.add_argument(
        "-c",
        "--cookies-file",
        help="ブラウザではなく cookies.txt を使う（指定時は --browser より優先）",
    )
    p.add_argument(
        "-s",
        "--select",
        help="チャンネル/再生リストURL指定時の選ぶ番号 ('1,3' / '2-5' / 'all')",
    )
    p.add_argument(
        "-o",
        "--output-dir",
        default=str(Path.home() / "Downloads" / "yt-member-dl"),
        help="保存先ディレクトリ（デフォルト: ~/Downloads/yt-member-dl）",
    )
    return p


def _auth_from_args(args: argparse.Namespace) -> AuthConfig:
    if args.cookies_file:
        return AuthConfig(AuthMethod.COOKIES_FILE, cookies_file=args.cookies_file)
    if args.browser.lower() == "none":
        return AuthConfig(AuthMethod.ANONYMOUS)
    if args.browser.lower() == "auto":
        return auto_auth()
    return AuthConfig(AuthMethod.BROWSER_COOKIES, browser=args.browser)


def _fmt_duration(seconds: int | None) -> str:
    if not seconds:
        return "--:--"
    m, s = divmod(int(seconds), 60)
    h, m = divmod(m, 60)
    return f"{h}:{m:02d}:{s:02d}" if h else f"{m}:{s:02d}"


def _choose(entries: list[VideoEntry], select: str | None) -> list[VideoEntry]:
    """一覧を表示して選ぶ番号を得る。GUI ならここがチェックボックスになる。"""
    print(f"\n{len(entries)} 本の動画が見つかりました:")
    for e in entries:
        print(f"  [{e.index:>3}] {_fmt_duration(e.duration)}  {e.title}")
    if select is None:
        select = input("\nダウンロードする番号 (例: 1,3 / 2-5 / all): ").strip()
    return pick(entries, select)


def _download_one(req: DownloadRequest, url: str, video_id: str) -> bool:
    r = DownloadRequest(url=url, video_id=video_id, auth=req.auth, output_dir=req.output_dir)
    try:
        result = download(
            r,
            on_progress=lambda s: print(f"\r{s}", end="", flush=True, file=sys.stderr),
        )
    except Exception as e:  # noqa: BLE001 (1本失敗でも一覧の続きは諦めない)
        print(f"\n失敗 [{video_id}]: {e}", file=sys.stderr)
        return False
    print(f"\n完了: {result.title}")
    return True


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    os.makedirs(args.output_dir, exist_ok=True)
    auth = _auth_from_args(args)

    try:
        req = make_request(args.url, auth, args.output_dir)
    except CollectionUrl:
        # チャンネル/再生リストURL → 一覧取得 → 選択 → 各本をダウンロード
        try:
            probe = DownloadRequest(
                url=args.url.strip(), video_id="", auth=auth,
                output_dir=args.output_dir,
            )
            entries = list_channel_videos(args.url.strip(), probe)
            targets = _choose(entries, args.select)
        except InvalidVideoUrl as e:
            print(f"入力エラー: {e}", file=sys.stderr)
            return 2
        ok = all(_download_one(probe, e.url, e.video_id) for e in targets)
        print(f"\n{len(targets)} 本中 {'全部' if ok else '一部'} 完了")
        return 0 if ok else 1
    except InvalidVideoUrl as e:
        print(f"入力エラー: {e}", file=sys.stderr)
        return 2

    ok = _download_one(req, req.url, req.video_id)
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
