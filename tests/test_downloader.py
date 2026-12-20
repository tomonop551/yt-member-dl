"""ダウンロード層の仕様: アプリ層の値が yt-dlp オプションへどう翻訳されるか。"""

import pytest

from yt_member_dl.downloader import build_ydl_opts
from yt_member_dl.models import AuthConfig, AuthMethod, DownloadRequest


def _req(auth: AuthConfig, out: str = "downloads") -> DownloadRequest:
    return DownloadRequest(
        url="https://www.youtube.com/watch?v=dQw4w9WgXcQ",
        video_id="dQw4w9WgXcQ",
        auth=auth,
        output_dir=out,
    )


def test_browser_auth_maps_to_cookiesfrombrowser():
    opts = build_ydl_opts(_req(AuthConfig(AuthMethod.BROWSER_COOKIES, browser="chrome")))
    assert opts["cookiesfrombrowser"] == ("chrome",)
    assert "cookiefile" not in opts


def test_cookies_file_auth_maps_to_cookiefile():
    opts = build_ydl_opts(_req(AuthConfig(AuthMethod.COOKIES_FILE, cookies_file="c.txt")))
    assert opts["cookiefile"] == "c.txt"
    assert "cookiesfrombrowser" not in opts


def test_anonymous_never_touches_cookies():
    opts = build_ydl_opts(_req(AuthConfig(AuthMethod.ANONYMOUS)))
    assert "cookiefile" not in opts and "cookiesfrombrowser" not in opts


def test_missing_auth_detail_raises():
    with pytest.raises(ValueError):
        build_ydl_opts(_req(AuthConfig(AuthMethod.BROWSER_COOKIES)))
    with pytest.raises(ValueError):
        build_ydl_opts(_req(AuthConfig(AuthMethod.COOKIES_FILE)))


def test_playlist_is_disabled_and_output_uses_id():
    opts = build_ydl_opts(_req(AuthConfig(AuthMethod.ANONYMOUS), out="out"))
    assert opts["noplaylist"] is True
    assert opts["outtmpl"].startswith("out")
    assert "%(id)s" in opts["outtmpl"]
