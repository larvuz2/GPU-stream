#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# What listens on the Unreal view's port (SELKIES_MODAL_UNREAL_VIEW_PORT, 8090),
# the second page of an Unreal session beside its desktop, which the launcher
# links to through Modal's tunnel and the session's secret path
# (`unreal_view_link`). The s6 service `unreal-view` runs this (view/run), and
# restarts it whenever it exits.
#
# The gateway (gateway.py) answers under that path alone: with the editor's
# player, which the signalling server serves on loopback once it runs
# (player/player.sh, SELKIES_MODAL_UNREAL_PLAYER_PORT), and with a page saying
# Unreal is not open yet until it does, which reloads into the player by
# itself. The editor's stream reaches the page once an editor runs
# (`selkies-modal-unreal-open`) and connects to that server.
set -u
port="${SELKIES_MODAL_UNREAL_VIEW_PORT:-8090}"
share="/usr/local/share/selkies-modal/unreal/view"
exec python3 -I "${share}/gateway.py" "${port}" "${share}/index.html" "${SELKIES_MODAL_UNREAL_PLAYER_PORT:-8091}"
