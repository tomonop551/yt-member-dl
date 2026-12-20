"""アプリ層と入出力層の契約。ここだけ見ればレイヤ間が繋がるようにする。"""

from dataclasses import dataclass
from enum import Enum


class AuthMethod(Enum):
    """メンバー限定動画を通すための認証手段。"""

    BROWSER_COOKIES = "browser"
    COOKIES_FILE = "cookies_file"
    ANONYMOUS = "anonymous"


@dataclass(frozen=True)
class AuthConfig:
    method: AuthMethod
    browser: str | None = None  # BROWSER_COOKIES のとき "chrome" 等
    cookies_file: str | None = None  # COOKIES_FILE のとき txt パス


@dataclass(frozen=True)
class DownloadRequest:
    """入力層が作る唯一の値。URL は検証済みの単一動画URLのみ。"""

    url: str
    video_id: str
    auth: AuthConfig
    output_dir: str


@dataclass(frozen=True)
class DownloadResult:
    video_id: str
    title: str
    filepath: str | None  # 既に手元にあってスキップした動画は None
