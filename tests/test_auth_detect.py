"""auto_auth(): 入力0で認証設定が決まる仕様。"""

from pathlib import Path

from yt_member_dl import auth_detect
from yt_member_dl.models import AuthMethod


def test_picks_first_installed(monkeypatch, tmp_path: Path):
    fake = tmp_path / "edge"
    fake.mkdir()
    monkeypatch.setattr(
        auth_detect,
        "_CANDIDATES",
        (("chrome", tmp_path / "nope"), ("edge", fake), ("firefox", tmp_path / "nope2")),
    )
    auth = auth_detect.auto_auth()
    assert auth.method is AuthMethod.BROWSER_COOKIES
    assert auth.browser == "edge"


def test_falls_back_to_anonymous(monkeypatch, tmp_path):
    monkeypatch.setattr(auth_detect, "_CANDIDATES", (("chrome", tmp_path / "nope"),))
    assert auth_detect.auto_auth().method is AuthMethod.ANONYMOUS
