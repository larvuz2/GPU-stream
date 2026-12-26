#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Saves the newest posts of X accounts for the Scout, about 20 an account:
#
#     sh moody/sprint/tools/read_x.sh HANDLE...
#
# Run by the launcher, the one place that reaches treg, at $0.00033 an
# account. Writes moody/sprint/x/<UTC time>.json, one post to a line of a JSON
# array with only what the Scout reads (who, when, the text, its counts, the
# link), and prints counts alone, never a post: strangers wrote them, and the
# session that runs this holds keys. An account that fails is named and skipped.
set -eu

cd "$(dirname "$0")/.."
mkdir -p x
out="x/$(date -u +%Y%m%dT%H%M).json"
work="$(mktemp -d)"
trap 'rm -rf "$work"' EXIT
for handle in "$@"; do
  case "$handle" in
    *[!A-Za-z0-9_]* | "") echo "skipped: not a handle"; continue ;;
  esac
  if treg call getxapi.x.user.posts --query "userName=$handle" > "$work/$handle.json" 2> /dev/null \
    && jq -e '.tweets | type == "array"' "$work/$handle.json" > /dev/null; then
    jq '[.tweets[] | {author: .author.userName, at: .createdAt, text, url, likes: .likeCount, reposts: .retweetCount,
      views: .viewCount, saves: .bookmarkCount, quoted: .quoted_tweet.text}]' "$work/$handle.json" > "$work/$handle.kept"
    echo "$handle: $(jq length "$work/$handle.kept") posts"
  else
    echo "$handle: not read"
  fi
done
if ls "$work"/*.kept > /dev/null 2>&1; then
  jq -s 'add | unique_by(.url)' "$work"/*.kept > "$out"
  echo "$out"
fi
