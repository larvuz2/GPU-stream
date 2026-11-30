#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Runs Epic's signalling server (Wilbur, `install.sh infrastructure`) for the
# Unreal view, as the s6 service `unreal-player` (player/run):
#
# - The editor's Pixel Streaming 2 connects as the streamer on loopback port
#   8888 (`-PixelStreamingURL`, open.sh).
# - The player page and its WebSocket are served on loopback port
#   SELKIES_MODAL_UNREAL_PLAYER_PORT (8091), which the view's gateway forwards
#   to under the session's secret path (view/gateway.py). Neither port is
#   exposed by the Sandbox; only the gateway's is.
# - The page is handed the session's TURN relay as its only ICE server
#   (`peerConnectionOptions`), with credentials minted from the session's
#   secret (`selkies-modal-turn-credentials`), and forces relay-only on its
#   own side (install.sh), since Modal carries no UDP. The editor gets the same
#   options, keeps its host candidates, and is reached through the relay.
#
# The relay's public address is known only to the launcher, which writes it to
# TURN_ADDRESS when it mints the view's link (`unreal_view_link`); until then
# the server waits, and the view's gateway shows its page meanwhile. The
# credentials last as long as a Sandbox may run.
set -u
export PATH="/opt/node/bin:${PATH}"
ROOT=/opt/pixelstreaming/SignallingWebServer
TURN_ADDRESS=/tmp/selkies-modal/unreal/turn-address
port="${SELKIES_MODAL_UNREAL_PLAYER_PORT:-8091}"
options="${XDG_RUNTIME_DIR:-/tmp/runtime-ubuntu}/unreal-peer-options.json"

until [ -s "${TURN_ADDRESS}" ]; do sleep 1; done
relay="$(cat "${TURN_ADDRESS}")"
server="$(selkies-modal-turn-credentials "${relay}" --ttl 86400)" || exit 1
umask 077
printf '{"iceServers": [%s]}\n' "${server}" > "${options}"
echo "[unreal-player] signalling on 8888 for the editor and ${port} for the page, through the relay at ${relay}" >&2
cd "${ROOT}" || exit 1
exec node dist/index.js --no_config --serve --http_root "${ROOT}/www" --homepage player.html \
  --player_port "${port}" --streamer_port 8888 --peer_options_file "${options}" \
  --log_folder "${XDG_RUNTIME_DIR:-/tmp/runtime-ubuntu}/unreal-wilbur" --console_messages basic
