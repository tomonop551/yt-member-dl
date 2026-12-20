"""実行環境のパス解決。開発時（uv run）と .app 同梱時（PyInstaller）を吸収する。

同梱バイナリ（ffmpeg/ffprobe/deno）は .app/Contents/Resources に置いてあり、
PyInstaller の onedir モードでは sys._MEIPASS がそこを指す。開発時は
PATH 上のもの（Homebrew 等）にフォールバックする。
"""

import os
import sys
from pathlib import Path


def bundle_dir() -> Path | None:
    """.app 同梱モードなら Resources ディレクトリ、開発時なら None。"""
    if getattr(sys, "frozen", False):
        meipass = getattr(sys, "_MEIPASS", None)
        if meipass:
            return Path(meipass)
    return Path(__file__).parent / "vendor" if (Path(__file__).parent / "vendor" / "ffmpeg").exists() else None


def bundled_binary(name: str) -> str | None:
    """同梱バイナリの絶対パス。無ければ None（呼び出し側がPATH探索に任せる）。"""
    root = bundle_dir()
    if root is None:
        return None
    p = root / name
    return str(p) if p.is_file() and os.access(p, os.X_OK) else None
