"""Cookieの自動検出。ユーザーに何か入力させることなく、ブラウザの
既存セッションから認証情報を拾うのが設計方針（ログインUIは作らない）。

yt-dlp の cookiesfrombrowser はブラウザのCookieストアを直接読むため、
手動で cookies.txt を書き出す必要はない。macOS の Chrome/Edge では
初回にキーチェーンの許可ダイアログが出得るが、それはOS側の承認であり、
アプリに認証情報を入力させることには当たらない。
"""

from pathlib import Path

from .models import AuthConfig, AuthMethod

# 判定順: 登録済みの可能性が高い順。Safariは暗号化仕様の変更に弱いため最後
_CANDIDATES: tuple[tuple[str, Path], ...] = (
    ("chrome", Path("~/Library/Application Support/Google/Chrome").expanduser()),
    ("edge", Path("~/Library/Application Support/Microsoft Edge").expanduser()),
    ("brave", Path("~/Library/Application Support/BraveSoftware/Brave-Browser").expanduser()),
    ("firefox", Path("~/Library/Application Support/Firefox").expanduser()),
    ("safari", Path("~/Library/Containers/com.apple.Safari").expanduser()),
)


def installed_browsers() -> list[str]:
    """マシン上にインストール済みと見なせるブラウザ名のリスト。"""
    return [name for name, root in _CANDIDATES if root.is_dir()]


def auto_auth() -> AuthConfig:
    """最も有望なブラウザを選ぶ。1つも無ければ無認証。"""
    browsers = installed_browsers()
    if not browsers:
        return AuthConfig(AuthMethod.ANONYMOUS)
    return AuthConfig(AuthMethod.BROWSER_COOKIES, browser=browsers[0])
