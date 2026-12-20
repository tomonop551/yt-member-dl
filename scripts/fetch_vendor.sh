#!/usr/bin/env bash
# .app に同梱する静的バイナリを scripts/../src/yt_member_dl/vendor/ に落とす。
# 対象は macOS Apple Silicon (arm64)。他プラットフォームは未対応。
set -euo pipefail
cd "$(dirname "$0")/.."
VENDOR=src/yt_member_dl/vendor
mkdir -p "$VENDOR"

FFMPEG_URL="https://github.com/eugeneware/ffmpeg-static/releases/latest/download/ffmpeg-darwin-arm64"
DENO_VER="$(curl -s https://api.github.com/repos/denoland/deno/releases/latest | grep -m1 '"tag_name"' | cut -d'"' -f4)"
DENO_URL="https://github.com/denoland/deno/releases/download/${DENO_VER}/deno-aarch64-apple-darwin.zip"

curl -sL -o "$VENDOR/ffmpeg" "$FFMPEG_URL"
chmod +x "$VENDOR/ffmpeg"
curl -sL -o /tmp/deno-$$.zip "$DENO_URL"
unzip -p /tmp/deno-$$.zip deno > "$VENDOR/deno"
rm -f /tmp/deno-$$.zip
chmod +x "$VENDOR/deno"

# 落ちてきただけのバイナリは quarantine 付きだと/Gatekeeper周りで予期せぬ挙動を
# 招くので、ビルドマシンのローカル用途では外しておく
xattr -d com.apple.quarantine "$VENDOR/ffmpeg" "$VENDOR/deno" 2>/dev/null || true

echo "vendor 完了:"
ls -lah "$VENDOR"
