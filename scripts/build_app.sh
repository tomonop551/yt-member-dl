#!/usr/bin/env bash
# macOS .app バンドルをビルドするスクリプト。
# 成果物: dist/YT Member Downloader.app と dist/yt-member-dl-macos-arm64.zip
# 前提: src/yt_member_dl/vendor/ に ffmpeg と deno が置いてあること
#       （scripts/fetch_vendor.sh が取得する）
set -euo pipefail
cd "$(dirname "$0")/.."

APP_NAME="YT Member Downloader"
VENDOR=src/yt_member_dl/vendor

for b in ffmpeg deno; do
  [ -x "$VENDOR/$b" ] || { echo "エラー: $VENDOR/$b が無い。先に scripts/fetch_vendor.sh を実行して"; exit 1; }
done

uv run pyinstaller --noconfirm --clean \
  --windowed \
  --name "$APP_NAME" \
  --add-binary "$VENDOR/ffmpeg:." \
  --add-binary "$VENDOR/deno:." \
  --collect-all yt_dlp \
  scripts/app_entry.py

codesign --force --deep --sign - "dist/$APP_NAME.app"
codesign --verify --verbose=1 "dist/$APP_NAME.app"

ditto -c -k --keepParent "dist/$APP_NAME.app" "dist/yt-member-dl-macos-arm64.zip"
ls -lah dist/yt-member-dl-macos-arm64.zip
