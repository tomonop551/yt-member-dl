"""パッケージ公開API。UI適配層（cli.py 等）から見るのはここまで。"""

from .downloader import download
from .input_validation import InvalidVideoUrl, make_request
from .models import AuthConfig, AuthMethod, DownloadRequest, DownloadResult

__all__ = [
    "AuthConfig",
    "AuthMethod",
    "DownloadRequest",
    "DownloadResult",
    "InvalidVideoUrl",
    "download",
    "make_request",
]
