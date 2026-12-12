#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Keeps the work of every application open in the session as it ends, and
# opens it again as the next session of the same project starts:
#
#     selkies-modal-keep                           # as the session ends (session.sh)
#     selkies-modal-keep --reopen                  # as a session starts (an autostart)
#     selkies-modal-keep --opened PROJECT [LEVEL]  # as the editor opens a project (unreal/open.sh)
#
# A person who leaves for two weeks comes back to the work as it was: the next
# session opens the same files, on the same level, with nothing lost. A session
# ends in three ways, by its idle timeout, by a stop, and at the end of its
# lifetime, and session.sh runs this in each before the Sandbox goes, since the
# Sandbox's own disk goes with it. Everything kept is written into the project
# folder (`craft/project.sh`) on the workspace Volume, so it stays with its
# project: another project's machine never opens it, and several machines of
# one person run side by side without taking each other's work.
#
# Each application keeps what only it can write:
#
# - The Unreal Editor saves every change it holds unsaved, a level that never
#   had a file under `/Game/Moody/Kept` (`selkies-modal-unreal-tool keep`), and
#   quits, so its next start has no recovery to offer. The project and level it
#   was on go in `.moody/open.json`, and `--reopen` opens the editor on them.
#   On a machine with no GPU the daemon that stands in for the editor
#   (`unreal/open.sh`) does the same through its MCP server, and `--reopen`
#   there starts the daemon, so a project moves between the two with its level.
# - Blender, wherever it runs (as the session's application, or beside the
#   Unreal Editor), quits, which has it write the scene it is on as its own
#   recovery reads it back (`quit.blend`), kept under this Sandbox's name in the
#   project's recovery folder; the next Blender of the project opens it, unsaved
#   changes and all (blender/session.py).
# - CADCraft saves each drawing with unsaved changes (cadcraft/keep.sh), and its
#   next start opens the newest.
# - Nuke saves its script (nuke/menu.py, asked through a request file), and its
#   next start opens it (nuke/autostart).
# - FilmCraft, PhotoCraft, SoundCraft, VectorCraft, and LightCraft keep their
#   own: their recovery folders are in the project folder and their autostarts
#   reopen what they hold, so nothing is asked of them here. The Cut Room and
#   HyperFrames keep nothing open; their work is files.
#
# A keep while the editor runs but cannot be asked (its Remote Control not up
# yet) leaves the project recorded at its open in place rather than writing no
# project over it.
#
# What the editor is open on is recorded as it opens, too (`--opened`), not only
# as the session ends: a machine that never got to keep its work (a crash, a
# limit Modal enforced, an image from before keeping) still has the next one
# reopen the project, on the level it opened with. Keeping at the end then
# writes the level it was on. The record keeps what else it holds (the
# desktop's apps, when it was last kept).
#
# The desktop of an Unreal session also reopens the GitHub client and Blender
# where they were open. Firefox does not: its profile cannot live on the
# Volume, so its tabs and sign-ins are each session's own.
#
# Prints one line per thing kept or reopened, and what could not be. The status
# is 0 when every application kept its work, 1 otherwise; whatever one fails
# to keep, the others still keep theirs.
set -u

folder="$(selkies-modal-project)" || exit 1
record="${folder}/.moody/open.json"
recovery="${folder}/.blender/autosave"
REMOTE_CONTROL=http://127.0.0.1:30010
MCP_URL=http://127.0.0.1:8000/mcp
OPEN_MODE="${SELKIES_MODAL_UNREAL_OPEN_MODE:-/tmp/selkies-modal/unreal-mode}"
NUKE_REQUEST=/tmp/selkies-modal/nuke-keep

say() {
  echo "selkies-modal-keep: $*"
}

# Whether a process of exactly this name runs in the session.
running() {
  pgrep -x "$1" > /dev/null 2>&1
}

# Whether the open editor, or the daemon that stands in for it where the machine has no GPU, can be asked to save:
# the editor through its Remote Control, the daemon through its MCP server (`unreal/open.sh`).
unreal_answers() {
  [ "$(curl -s -o /dev/null -m 3 -w '%{http_code}' "${REMOTE_CONTROL}/remote/info")" = 200 ] && return 0
  [ "$(cat "${OPEN_MODE}" 2> /dev/null)" = headless ] || return 1
  curl -s -o /dev/null -m 3 -X POST -H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' \
    -d '{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-06-18","capabilities":{},"clientInfo":{"name":"moody-keep","version":"1"}}}' \
    "${MCP_URL}"
}

# Saves the editor's unsaved work and has it quit, waiting for its job to end; prints the open project and level as JSON.
keep_unreal() {
  [ "$(selkies-modal-job status unreal-editor 2> /dev/null | cut -f 2)" = running ] && unreal_answers || return 2
  local answer
  answer="$(timeout 120 selkies-modal-unreal-tool keep --quit 2> /dev/null | tail -n 1)" || return 1
  jq -ce '{project, level}' <<< "${answer}" || return 1
}

# Has Blender quit, keeping the scene it writes on its way out under this Sandbox's name.
keep_blender() {
  running blender || return 2
  echo 'bpy.ops.wm.quit_blender()' | timeout 20 selkies-modal-blender 10 > /dev/null 2>&1 || return 1
  for _ in $(seq 1 50); do
    running blender || break
    sleep 0.2
  done
  [ -f "${recovery}/quit.blend" ] || return 1
  rm -f "${recovery}"/resume-*.blend
  mv "${recovery}/quit.blend" "${recovery}/resume-${MODAL_SANDBOX_ID}.blend"
}

# Has Nuke save its script (nuke/menu.py watches for the request and answers beside it).
keep_nuke() {
  [ "${SELKIES_MODAL_APP-}" = nuke ] && pgrep -f '/Nuke[0-9]+\.[0-9]+( |$)' > /dev/null 2>&1 || return 2
  rm -f "${NUKE_REQUEST}.done"
  : > "${NUKE_REQUEST}"
  for _ in $(seq 1 40); do
    [ -f "${NUKE_REQUEST}.done" ] && break
    sleep 0.5
  done
  [ -f "${NUKE_REQUEST}.done" ] || return 1
  [ "$(head -c 2 "${NUKE_REQUEST}.done")" = ok ]
}

keep() {
  local status=0 unreal="null" desktop=() kept
  # An editor still running here keeps the project it was recorded opening on (`--opened`), even where it cannot be
  # asked to save and name its level (its Remote Control not up yet), so the next machine still reopens it
  if [ -f "${record}" ] && [ "$(selkies-modal-job status unreal-editor 2> /dev/null | cut -f 2)" = running ]; then
    unreal="$(jq -c '.unreal // null' "${record}" 2> /dev/null || echo null)"
  fi
  local engine="the Unreal Editor"
  [ "$(cat "${OPEN_MODE}" 2> /dev/null)" = headless ] && engine="Unreal Engine"
  if kept="$(keep_unreal)"; then
    unreal="${kept}"
    say "${engine} saved its work and quit on $(jq -r .level <<< "${unreal}")"
  elif [ $? -eq 1 ]; then
    say "${engine} did not save its work; its own autosave is what the project has"
    status=1
  fi
  if [ "${SELKIES_MODAL_APP-}" != blender ] && running blender; then
    desktop+=(blender)
  fi
  if running desktop-plus; then
    desktop+=(github)
  fi
  if keep_blender; then
    say "Blender kept its scene"
  elif [ $? -eq 1 ]; then
    say "Blender did not keep its scene; its last auto-save is what the project has"
    status=1
  fi
  if [ "${SELKIES_MODAL_APP-}" = cadcraft ]; then
    timeout 20 selkies-modal-run selkies-modal-cadcraft-keep || {
      say "CADCraft did not save its drawings; its last autosave is what the project folder has"
      status=1
    }
  fi
  if keep_nuke; then
    say "Nuke saved its script"
  elif [ $? -eq 1 ]; then
    say "Nuke did not save its script; its last auto-save is what the workspace has"
    status=1
  fi
  mkdir -p "${record%/*}"
  jq -n --argjson unreal "${unreal}" --arg app "${SELKIES_MODAL_APP-}" \
    --args '{app: $app, unreal: $unreal, desktop: $ARGS.positional, kept_at: (now | todate)}' "${desktop[@]}" \
    > "${record}.part" && mv "${record}.part" "${record}"
  return "${status}"
}

# Records the project the editor just opened, and its level where given, keeping the rest of the record.
opened() {
  local project=$1 level=${2-} earlier='{}'
  [ -f "${record}" ] && earlier="$(cat "${record}")"
  mkdir -p "${record%/*}"
  jq -n --argjson earlier "${earlier}" --arg app "${SELKIES_MODAL_APP-}" --arg project "${project}" --arg level "${level}" '
    $earlier + {
      app: $app,
      unreal: {project: $project, level: (if $level == "" then null else $level end)},
      desktop: ($earlier.desktop // []),
      opened_at: (now | todate)
    }' > "${record}.part" && mv "${record}.part" "${record}"
}

# Opens what the project's last session of this application left open, of what no autostart opens itself.
reopen() {
  [ -f "${record}" ] || return 0
  [ "$(jq -r '.app // ""' "${record}")" = "${SELKIES_MODAL_APP-}" ] || return 0
  local project level
  project="$(jq -r '.unreal.project // empty' "${record}")"
  level="$(jq -r '.unreal.level // empty' "${record}")"
  if [ -n "${project}" ] && [ -f "${project}" ]; then
    if selkies-modal-unreal-open "${project}" ${level:+"${level}"} > /dev/null; then
      say "reopened $(basename "${project}" .uproject) on ${level:-its default level}"
    else
      say "$(basename "${project}" .uproject) did not reopen; selkies-modal-unreal-open says why"
    fi
  fi
  if jq -e '.desktop | index("blender")' "${record}" > /dev/null; then
    setsid selkies-modal-unreal-blender > /dev/null 2>&1 < /dev/null &
    say "reopened Blender"
  fi
  if jq -e '.desktop | index("github")' "${record}" > /dev/null; then
    setsid selkies-modal-unreal-github > /dev/null 2>&1 < /dev/null &
    say "reopened the GitHub client"
  fi
}

case "${1-}" in
  "") keep ;;
  --reopen) reopen ;;
  --opened)
    [ -n "${2-}" ] || {
      echo "usage: selkies-modal-keep --opened PROJECT [LEVEL]" >&2
      exit 2
    }
    opened "$2" "${3-}"
    ;;
  *)
    echo "usage: selkies-modal-keep [--reopen | --opened PROJECT [LEVEL]]" >&2
    exit 2
    ;;
esac
