"""ダウンロード層。UI の存在を知らない。

入力層は DownloadRequest を渡すだけ、結果は DownloadResult を受け取る。
この層の外部依存は yt-dlp / ffmpeg のみで、将来 GUI が増えても変わらない。
"""

import os
from collections.abc import Callable

from yt_dlp import YoutubeDL

from .models import AuthConfig, AuthMethod, DownloadRequest, DownloadResult
from .runtime_paths import bundled_binary


def build_ydl_opts(req: DownloadRequest) -> dict:
    """アプリ層の値を yt-dlp のオプション辞書へ翻訳する純関数。

    ここに yt-dlp の知識を集約し、他のレイヤを仕様に縛られないようにする。
    """
    opts: dict = {
        "outtmpl": os.path.join(req.output_dir, "%(id)s.%(ext)s"),
        "format": "bestvideo*+bestaudio/best",
        "merge_output_format": "mp4",
        "noplaylist": True,  # チャンネル/再生リストURLが来ても単一動画として扱う
        # yt-dlp は既定で deno のみ。node 等も探索させないとJS解決が出来ず
        # 高品質フォーマットが一切見えない（2025以降の仕様で必須級）
        "js_runtimes": _js_runtimes(),
        "quiet": True,
        "no_warnings": True,
    }
    ffmpeg = bundled_binary("ffmpeg")
    if ffmpeg:
        opts["ffmpeg_location"] = os.path.dirname(ffmpeg)
    _apply_auth(opts, req.auth)
    return opts


def _js_runtimes() -> dict:
    """同梱 deno があればそれを、無ければ PATH 探索に任せる。"""
    deno = bundled_binary("deno")
    if deno:
        return {"deno": {"path": deno}}
    return {"node": {}, "deno": {}, "bun": {}}


def _apply_auth(opts: dict, auth: AuthConfig) -> None:
    # メンバーシップ限定は「署名済みセグメントURL」を認証付きで解決するため、
    # 解決そのものは遅くならず、ブラウザの生Cookieを渡すのが唯一の安定解。
    match auth.method:
        case AuthMethod.BROWSER_COOKIES:
            if not auth.browser:
                raise ValueError("browser を指定してください")
            opts["cookiesfrombrowser"] = (auth.browser,)
        case AuthMethod.COOKIES_FILE:
            if not auth.cookies_file:
                raise ValueError("cookies_file パスを指定してください")
            opts["cookiefile"] = auth.cookies_file
        case AuthMethod.ANONYMOUS:
            pass  # 認証情報を一切渡さないだけ。プレイヤークライアントは既定任せ


def download(
    req: DownloadRequest,
    on_progress: Callable[[str], None] | None = None,
) -> DownloadResult:
    """単一動画をダウンロードして結果を返す。

    on_progress は UI 層が進捗表示を差し込めるフック（現状は stderr 出力）。
    """
    opts = build_ydl_opts(req)
    if on_progress is not None:
        opts["progress_hooks"] = [lambda d: on_progress(_render(d))]

    with YoutubeDL(opts) as ydl:
        info = ydl.extract_info(req.url, download=True)

    return DownloadResult(
        video_id=info["id"],
        title=info.get("title") or info["id"],
        filepath=info.get("filepath"),
    )


def _render(progress: dict) -> str:
    """yt-dlp の progress_hook 引数から1行の進捗文言を作る。"""
    if progress.get("status") == "finished":
        return "変換・結合中…"
    total = progress.get("total_bytes") or progress.get("total_bytes_estimate") or 0
    done = progress.get("downloaded_bytes") or 0
    pct = f"{done / total * 100:.1f}%" if total else f"{done / 1024 / 1024:.1f}MB"
    return f"{pct}"
