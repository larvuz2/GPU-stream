#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Opens an Unreal project on this machine: in the Unreal Editor, which runs off
# screen and streams itself to the Unreal view, where the machine has a GPU, and
# otherwise in Moody's MCP daemon, the same engine with no picture:
#
#     selkies-modal-unreal-open PATH/TO/GAME.uproject [/Game/LEVEL] [--mode auto|editor|headless]
#
# LEVEL, where given, is the level the project opens on instead of its default
# one: the level a session ended on, which the next session reopens
# (`selkies-modal-keep --reopen`).
#
# `--mode` (`auto` unless given) chooses how it opens. `auto` is the editor on a
# machine whose GPU answers `nvidia-smi -L`, and the daemon otherwise; `editor`
# insists on the editor, and refuses on a machine with no GPU (status 4);
# `headless` is the daemon on any machine, a GPU one included, for tests and
# measurements. Which it chose is written to `/tmp/selkies-modal/unreal-mode`
# (`headless` or `editor`), which `readiness.py` and the Unreal tools read. Both
# run as the same job, record the same project, and serve Unreal MCP at the same
# address, so everything that reads, keeps, or reopens the project works the
# same way on either; only the picture differs.
#
# The daemon is Epic's command-line editor, `UnrealEditor-Cmd`, running the
# commandlet of Moody's `UnrealHeadlessMCP` plugin (`-run=McpDaemon`, in
# `unreal/plugin`, built into the engine by the image) under `-nullrhi`: no
# renderer, so no GPU, and about 3 GB of memory, with Python, Remote Control's
# plugin, and every one of Epic's MCP toolsets that needs no picture, and the
# plugin's `headless_*` tools beside them. It opens LEVEL (`-Map=`), else the
# project's editor startup level, else its game default level.
#
# It checks, in this order, and stops at the first that fails, with a status of
# its own and what the person can do, never presenting a project as open when
# it is not:
#
#   2  The argument is not a .uproject in the workspace, or LEVEL is not a
#      `/Game/...` package name.
#   6  The editor is open on another project already; a session keeps one.
#   3  The editor is not installed in this machine: its image was built before
#      the deployment kept Epic's Linux download for it (`editor_layer` in
#      sandbox.py).
#   4  `--mode editor` on a machine with no GPU, which the editor renders and
#      encodes on.
#   5  The project was saved by a newer Unreal than this editor, which does not
#      open it. An older one opens, and the editor upgrades what it saves.
#   1  The editor, or the build of the project's C++ before it, exited within
#      the first START_SECONDS, with the end of its log.
#   0  It is running: building the project's C++ modules first where it has
#      any, then the editor. It runs as the session job `unreal-editor`
#      (`selkies-modal-job status|log|stop unreal-editor`), and the project
#      is recorded at once as what the next session reopens
#      (`selkies-modal-keep --opened`). It is 0 as well, saying so, where the
#      editor is open on this project already, as it is once a session has
#      reopened the work the last one left. How far it is (building,
#      starting, answering) is `selkies-modal-unreal-mcp status`, which
#      waits for it with `--wait`.
#
# The editor counts as use of the session while it is at work on its own: while
# it starts (the build, then until it answers, for 20 minutes at most) and while
# it compiles shaders (its compilers using CPU, within an hour), each of which can
# take longer than the idle timeout (`editor_at_work`). An editor that is open and idle does not count, or a
# session with one would run until its lifetime ends whoever used it: the person
# in the Unreal view (view/gateway.py), the agent's commands, and jobs such as a
# render count instead.
#
# The editor is Epic's own, in /opt/unreal, started on the project with:
#
# - `-RenderOffScreen`: no window, since the GPU cannot present into the
#   session's display in a Sandbox (moody/UNREAL.md); "Run the Unreal Engine
#   application headless, without any visible rendering at all on the local
#   computer" (Epic's Pixel Streaming reference).
# - Editor streaming of the Pixel Streaming 2 plugin, to the signalling server
#   on loopback the Unreal view runs (player/player.sh). The 5.9 plugin reads
#   `-PixelStreamingURL=` and `-EditorPixelStreamingRes=` from the command line
#   (both are strings in its modules) and the rest as console variables, set
#   here through the engine's own `-ini:Engine:[ConsoleVariables]:` override:
#   `PixelStreaming2.Editor.StartOnLaunch` (needed with -RenderOffScreen),
#   `PixelStreaming2.Editor.UseRemoteSignallingServer` (the editor's embedded
#   viewer would take port 8080 on Linux, which is Selkies'),
#   `PixelStreaming2.SignallingURL`, and H.264, which every browser decodes.
# - Shader compilers on four fifths of the cores the machine shows
#   (`PercentageUnusedShaderCompilingThreads` of `[DevOptions.Shaders]`, in the
#   same override, each entry of which names its own section). The engine sizes
#   them from the cores it sees, which on Modal is the CPU limit: up to 12 it
#   leaves 3 unused, above that half by default. An Unreal machine's limit is
#   its tier's cores plus 16 (moody/control/launcher.py), so a Studio machine
#   sees 20 and runs 16 workers rather than 10, keeping about its tier's own
#   cores for the editor and the stream. The same slice of a cold build of the
#   engine's global shaders took 120 s with 8 cores seen (5 workers), 68 s with
#   20 (10 workers), and 48 s with 20 at this percentage (16 workers); the 16
#   workers held 5.1 GB together, and the editor 4 GB.
# - Its derived data cache (compiled shaders, cooked textures) as files in the
#   workspace (`-DDC=` the shipped engine and project paks, then `InstalledLocal`,
#   a FileSystem store, at `-LocalDataCachePath=`), so a later session reads
#   what an earlier one compiled. The installed graph's writable store is
#   instead Unreal Zen Storage, which the editor launches and reaches at
#   `localhost`; that resolves to [::1] first, which the Sandbox does not
#   route, so the editor finds no writable store and stops ("Unable to use
#   cache graph 'Installed' because it has no writable nodes available").
#   Where the machine holds the store of pre-built templates for this engine
#   (`templates.py`; `SELKIES_MODAL_UNREAL_TEMPLATE_STORE`, a folder per
#   engine version and changelist), its cache is the graph's last layer,
#   Unreal's `Shared` FileSystem node at `-SharedDataCachePath=`: what the
#   store's build compiled for the templates is read from there, and copied
#   into the workspace's cache as it is read, so a new project from a
#   template opens without compiling those shaders again. The store's folder
#   is not the session user's to write, which Unreal finds as it starts and
#   uses the node read only. `SELKIES_MODAL_UNREAL_DDC` puts the
#   workspace's layer elsewhere, as the store's build does, into the store.
#   The cache is not filled ahead of the editor with Epic's
#   `-run=DerivedDataCache -fill`, which was measured not to help: on the Third
#   Person template's map it compiled 3,537 shaders in 258 s, and the editor's
#   open of that map afterward compiled the same 334 shaders and took the same
#   1,197 entries from the cache as an open with no fill. The commandlet caches
#   each asset's cooked platform data; the editor compiles what it draws, and
#   what it has compiled is kept in the workspace, so the build is paid once
#   per map.
# - Unreal MCP, Epic's MCP server in the editor (experimental), which binds
#   127.0.0.1 and has no authentication, so nothing outside the machine reaches
#   it: `-ModelContextProtocolStartServer` and `-ModelContextProtocolPort`, the
#   flags of Epic's Unreal MCP page, which start the server whatever the
#   editor's auto-start preference says. It answers at
#   http://127.0.0.1:8000/mcp over streamable HTTP with the four tools of its
#   tool search, and about a hundred toolsets behind them (seen on 5.9 Preview
#   2); the agent reaches them through `selkies-modal-unreal-mcp` (mcp.py).
# - `-EnablePlugins`, which the engine's plugin manager reads, so the plugins
#   above, Python, the Remote Control API the Blender bridge calls, and Moody's
#   `UnrealHeadlessMCP` (its `headless_*` tools, in the editor as in the
#   daemon) run without changing the team's .uproject. The Unreal MCP plugin's
#   name is `ModelContextProtocol`, as its console commands are
#   (`ModelContextProtocol.*`).
# - `-MoodyFileRoot=`, the workspace, the one folder the `headless_*` tools
#   read files from.
#
# Neither the editor's MCP server nor its Remote Control server binds its port
# with SO_REUSEADDR, so each fails to bind, and never answers, while
# connections of an editor that just quit are still in TIME_WAIT on it (a
# minute; the Sandbox's /proc/net/tcp does not list them), as when the daemon
# is restarted on another project. Each port is bound the same way first, for
# up to `BIND_SECONDS`, until that succeeds (`port_free`).
#
# The bridge to Blender: the editor finds `init_unreal.py` and
# `send_to_blender.py` on UE_PYTHONPATH, and the Remote Control settings Send
# to Unreal needs are written into the project's Config folder where it has no
# such file of its own, and kept out of the team's repository by the clone's
# own `.git/info/exclude`, so the GitHub client never offers them as a change.
#
# A project with C++ modules is built first with Epic's Build.sh for its
# editor target, since an editor that finds its modules missing asks to build
# them in a window nobody can see off screen.
set -u

ENGINE=/opt/unreal
EDITOR_BINARY="${ENGINE}/Engine/Binaries/Linux/UnrealEditor"
BUILD="${ENGINE}/Engine/Build/BatchFiles/Linux/Build.sh"
SHARE=/usr/local/share/selkies-modal/unreal
SIGNALLING_URL=ws://127.0.0.1:8888
MCP_PORT=8000
RESOLUTION=1920x1080
DAEMON_BINARY="${ENGINE}/Engine/Binaries/Linux/UnrealEditor-Cmd"
PLUGINS=PixelStreaming2,PythonScriptPlugin,RemoteControl,ModelContextProtocol,UnrealHeadlessMCP
DAEMON_PLUGINS=PythonScriptPlugin,RemoteControl,ModelContextProtocol,UnrealHeadlessMCP,GLTFExporter
# The percentage of the cores it sees that the engine leaves unused by shader compilers, above 12 cores
UNUSED_SHADER_PERCENT=20
JOB=unreal-editor
# The editor's derived data (its compiled shaders above all), in the workspace, so a later session reads what
# an earlier one compiled
DDC="${SELKIES_MODAL_UNREAL_DDC:-${SELKIES_MODAL_WORKSPACE:-${HOME}/workspace}/.unreal/DerivedDataCache}"
# The store of pre-built templates, a folder per engine, whose cache for this engine is read as a shared layer
TEMPLATE_STORE="${SELKIES_MODAL_UNREAL_TEMPLATE_STORE:-/opt/unreal-templates}"
START_SECONDS=20
REMOTE_CONTROL=http://127.0.0.1:30010
# The project the session's editor was started on, which tells a second open of it from one of another
OPEN_PROJECT=/tmp/selkies-modal/unreal-project
# How it was opened: `editor` or `headless`
OPEN_MODE=/tmp/selkies-modal/unreal-mode
# How long a port an editor just let go of is waited for
BIND_SECONDS=70

say() {
  echo "selkies-modal-unreal-open: $*" >&2
}

# The field of a .uproject, which Unreal may write with a byte order mark
descriptor_field() {
  python3 -I -c '
import json, sys
value = json.load(open(sys.argv[1], encoding="utf-8-sig")).get(sys.argv[2])
print(value if isinstance(value, str) else len(value or []))
' "$1" "$2" 2> /dev/null
}

# How long an editor counts as use while it starts (until it answers), and while its shaders compile after
EDITOR_START_SECONDS=1200
EDITOR_WORK_SECONDS=3600

# Waits until a port of 127.0.0.1 can be bound, as the editor binds it, for BIND_SECONDS at most
port_free() {
  local _
  for _ in $(seq 1 "${BIND_SECONDS}"); do
    python3 -I -c 'import socket, sys; socket.socket().bind(("127.0.0.1", int(sys.argv[1])))' "$1" 2> /dev/null && return 0
    sleep 1
  done
  return 1
}

# Whether the editor takes a connection on its MCP or Remote Control port: it has started
editor_answers() {
  (exec 3<> "/dev/tcp/127.0.0.1/${MCP_PORT}") 2> /dev/null ||
    [ "$(curl -s -o /dev/null -m 3 -w '%{http_code}' "${REMOTE_CONTROL}/remote/info")" != 000 ]
}

# The CPU time, in clock ticks, the shader compilers have used so far
shader_ticks() {
  local pid total=0 fields
  for pid in $(pgrep -f "Binaries/Linux/ShaderCompileWorker" 2> /dev/null); do
    { read -r -a fields < "/proc/${pid}/stat"; } 2> /dev/null || continue
    total=$((total + fields[13] + fields[14]))
  done
  printf '%s' "${total}"
}

# Marks the session as in use every 10 s while the editor, the process $1, starts or compiles shaders,
# until it ends. The editor takes this shell's process when it execs, so $1 is this shell's.
#
# Starting is until the editor answers, for `EDITOR_START_SECONDS` at most; compiling is while the
# shader compilers use CPU, for `EDITOR_WORK_SECONDS` at most. A compiler stays alive, idle, for about
# 20 s after its last job (the engine's `WorkerTimeToLive`), so its being there says nothing; and an
# editor that hangs before it answers must not keep a machine billed to its lifetime.
editor_at_work() {
  local editor=$1 began=${SECONDS} ticks last=0
  while kill -0 "${editor}" 2> /dev/null; do
    ticks="$(shader_ticks)"
    if { [ $((SECONDS - began)) -lt "${EDITOR_START_SECONDS}" ] && ! editor_answers; } ||
      { [ $((SECONDS - began)) -lt "${EDITOR_WORK_SECONDS}" ] && [ "${ticks}" -gt "${last}" ]; }; then
      touch "${SELKIES_MODAL_ACTIVITY_FILE:-/tmp/selkies-modal/activity}" 2> /dev/null
    fi
    last=${ticks}
    sleep "${SELKIES_MODAL_ACTIVITY_SECONDS:-10}"
  done
}

# The job itself, as `selkies-modal-job` runs it: the C++ build where there is
# one, then the editor, or the daemon, in this process's place.
if [ "${1-}" = "--run" ]; then
  editor_at_work "$$" &
  mode=$2
  project=$3
  level=${4-}
  name="$(basename "${project}" .uproject)"
  if [ "$(descriptor_field "${project}" Modules)" != 0 ]; then
    echo "Building ${name}'s C++ modules for this editor"
    "${BUILD}" "${name}Editor" Linux Development "-Project=${project}" -WaitMutex || exit
  fi
  export UE_PYTHONPATH="${SHARE}${UE_PYTHONPATH:+:${UE_PYTHONPATH}}"
  graph="ProjectPak,InstalledProjectPak,EnginePak=InstalledEnginePak,InstalledLocal"
  shared=()
  key="$(jq -r '"\(.MajorVersion).\(.MinorVersion).\(.PatchVersion)-\(.Changelist)"' "${ENGINE}/Engine/Build/Build.version" 2> /dev/null)"
  store_cache="${TEMPLATE_STORE}/${key}/DerivedDataCache"
  if [ -n "${key}" ] && [ -d "${store_cache}" ] && [ "$(realpath -m "${store_cache}")" != "$(realpath -m "${DDC}")" ]; then
    graph="${graph},Shared"
    shared=("-SharedDataCachePath=${store_cache}")
  fi
  root="${SELKIES_MODAL_WORKSPACE:-${HOME}/workspace}"
  port_free "${MCP_PORT}"
  if [ "${mode}" = headless ]; then
    exec "${DAEMON_BINARY}" "${project}" -run=McpDaemon -nullrhi ${level:+"-Map=${level}"} "-Port=${MCP_PORT}" \
      -unattended -nop4 -nosplash -nosound -stdout -FullStdOutLogOutput \
      "-DDC=(${graph})" \
      "-LocalDataCachePath=${DDC}" \
      "${shared[@]}" \
      "-MoodyFileRoot=${root}" \
      "-EnablePlugins=${DAEMON_PLUGINS}"
  fi
  port_free "${REMOTE_CONTROL##*:}"
  exec "${EDITOR_BINARY}" "${project}" ${level:+"${level}"} \
    -RenderOffScreen \
    "-EditorPixelStreamingRes=${RESOLUTION}" \
    "-PixelStreamingURL=${SIGNALLING_URL}" \
    "-ini:Engine:[ConsoleVariables]:PixelStreaming2.Editor.StartOnLaunch=true,[ConsoleVariables]:PixelStreaming2.Editor.UseRemoteSignallingServer=true,[ConsoleVariables]:PixelStreaming2.SignallingURL=${SIGNALLING_URL},[ConsoleVariables]:PixelStreaming2.Encoder.Codec=H264,[DevOptions.Shaders]:PercentageUnusedShaderCompilingThreads=${UNUSED_SHADER_PERCENT}" \
    "-DDC=(${graph})" \
    "-LocalDataCachePath=${DDC}" \
    "${shared[@]}" \
    -ModelContextProtocolStartServer \
    "-ModelContextProtocolPort=${MCP_PORT}" \
    "-MoodyFileRoot=${root}" \
    "-EnablePlugins=${PLUGINS}"
fi

usage="usage: selkies-modal-unreal-open PATH/TO/GAME.uproject [/Game/LEVEL] [--mode auto|editor|headless]"
mode=auto
arguments=()
while [ "$#" -gt 0 ]; do
  case "$1" in
    --mode)
      [ "$#" -ge 2 ] || {
        echo "${usage}" >&2
        exit 2
      }
      mode=$2
      shift 2
      ;;
    --mode=*)
      mode=${1#--mode=}
      shift
      ;;
    *)
      arguments+=("$1")
      shift
      ;;
  esac
done
case "${mode}" in
  auto | editor | headless) ;;
  *)
    echo "${usage}" >&2
    exit 2
    ;;
esac
if [ "${#arguments[@]}" -lt 1 ] || [ "${#arguments[@]}" -gt 2 ]; then
  echo "${usage}" >&2
  exit 2
fi
set -- "${arguments[@]}"
level=${2-}
if [ -n "${level}" ] && [[ ! "${level}" =~ ^/Game/[A-Za-z0-9_/-]+$ ]]; then
  say "${level} is not a level's package name, such as /Game/Maps/Main"
  exit 2
fi
# Whether the project is in the workspace is decided on the paths with every link resolved, so a
# link cannot lead out of it; the path as given, made absolute, is the one shown and opened
workspace="$(realpath -e "${SELKIES_MODAL_WORKSPACE:-${HOME}}")" || exit 2
resolved="$(realpath -e -- "$1" 2> /dev/null)" || {
  say "$1 does not exist"
  exit 2
}
case "${resolved}" in
  "${workspace}"/*.uproject) ;;
  *)
    say "$1 is not a .uproject in the workspace (${SELKIES_MODAL_WORKSPACE:-${HOME}}); selkies-modal-unreal-projects lists them"
    exit 2
    ;;
esac
project="$(realpath -s -- "$1")"
[[ "${project}" == *.uproject ]] || project="${resolved}"
name="$(basename "${project}" .uproject)"
folder="$(dirname "${project}")"

if [ ! -x "${EDITOR_BINARY}" ]; then
  say "the Unreal Editor is not installed in this machine yet, so ${name} was not opened; the deployment adds it to every Unreal machine from Epic's Linux download (selkies-modal unreal-editor), and an Unreal engine started after that has it"
  exit 3
fi

if nvidia-smi -L > /dev/null 2>&1; then
  gpu=yes
else
  gpu=no
fi
if [ "${mode}" = editor ] && [ "${gpu}" = no ]; then
  say "this machine has no GPU, and the Unreal Editor renders and streams on one; start Unreal on a GPU, then open ${name} again"
  exit 4
fi
if [ "${mode}" = auto ]; then
  mode=editor
  [ "${gpu}" = yes ] || mode=headless
fi
if [ "${mode}" = headless ] && [ ! -x "${DAEMON_BINARY}" ]; then
  say "this machine's Unreal Engine has no command-line editor, so ${name} was not opened"
  exit 3
fi

engine="$(jq -r '"\(.MajorVersion).\(.MinorVersion)"' "${ENGINE}/Engine/Build/Build.version" 2> /dev/null)"
saved="$(descriptor_field "${project}" EngineAssociation)"
if [[ "${saved}" =~ ^[0-9]+\.[0-9]+$ ]]; then
  if [ "${saved}" != "${engine}" ] && [ "$(printf '%s\n%s\n' "${saved}" "${engine}" | sort -V | tail -n 1)" = "${saved}" ]; then
    say "${name} was saved with Unreal ${saved}, newer than this editor (${engine}), and Unreal does not open a project in an older editor"
    exit 5
  fi
  [ "${saved}" = "${engine}" ] ||
    say "${name} was saved with Unreal ${saved}; this editor is ${engine} and upgrades what it saves, which ${saved} cannot open again, so keep that work on a branch of its own"
else
  say "${name} names no released engine (${saved:-none}), as a source build's project does; opening it with ${engine}"
fi

# The Remote Control settings Send to Unreal needs, where the project has none of its own
config="${folder}/Config/DefaultRemoteControl.ini"
if [ ! -e "${config}" ]; then
  mkdir -p "${folder}/Config" && cp "${SHARE}/DefaultRemoteControl.ini" "${config}"
  top="$(git -C "${folder}" rev-parse --show-toplevel 2> /dev/null)"
  exclude="$(git -C "${folder}" rev-parse --path-format=absolute --git-path info/exclude 2> /dev/null)"
  if [ -n "${top}" ] && [ -n "${exclude}" ]; then
    entry="/$(realpath --relative-to="${top}" "${config}")"
    mkdir -p "$(dirname "${exclude}")"
    grep -qxF "${entry}" "${exclude}" 2> /dev/null || echo "${entry}" >> "${exclude}"
  fi
fi

if [ "$(selkies-modal-job status "${JOB}" 2> /dev/null | cut -f 2)" = running ]; then
  if [ "$(cat "${OPEN_PROJECT}" 2> /dev/null)" = "${project}" ]; then
    echo "${name} is open in Unreal Engine already (selkies-modal-job status ${JOB})."
    exit 0
  fi
  say "the Unreal Editor is open on $(cat "${OPEN_PROJECT}" 2> /dev/null || echo "another project"); a session keeps one editor, so close it first (selkies-modal-unreal-tool keep --quit) to open ${name}"
  exit 6
fi
SELKIES_MODAL_JOB_COUNTS=no selkies-modal-job start "${JOB}" -- "$0" --run "${mode}" "${project}" ${level:+"${level}"} > /dev/null || exit 1
printf '%s\n' "${project}" > "${OPEN_PROJECT}"
printf '%s\n' "${mode}" > "${OPEN_MODE}"
# Recorded as it opens, so a machine that ends without keeping its work still has the next reopen it
selkies-modal-keep --opened "${project}" ${level:+"${level}"} > /dev/null 2>&1 || say "what is open could not be recorded for the next session"
for _ in $(seq 1 "${START_SECONDS}"); do
  sleep 1
  case "$(selkies-modal-job status "${JOB}" | cut -f 2)" in
    running) ;;
    *)
      say "the editor ended as it started ($(selkies-modal-job status "${JOB}" | cut -f 2)); the end of its log:"
      LINES=30 selkies-modal-job log "${JOB}" >&2
      exit 1
      ;;
  esac
done

if [ "${mode}" = headless ]; then
  if [ "$(descriptor_field "${project}" Modules)" != 0 ]; then
    echo "${name} is building its C++ modules, which takes longest the first time, and then opens in Unreal Engine ${engine}; this machine shows no editor picture."
  else
    echo "${name} is opening in Unreal Engine ${engine}; this machine shows no editor picture."
  fi
  echo "It runs as the session job ${JOB}: selkies-modal-job status ${JOB}, selkies-modal-job log ${JOB}."
  echo "Unreal MCP: http://127.0.0.1:${MCP_PORT}/mcp (inside this machine only), with Moody's scene tools beside Epic's toolsets."
  exit 0
fi
if [ "$(descriptor_field "${project}" Modules)" != 0 ]; then
  echo "${name} is building its C++ modules, which takes longest the first time, and then opens in the Unreal Editor ${engine}."
else
  echo "${name} is opening in the Unreal Editor ${engine}."
fi
echo "It runs as the session job ${JOB}: selkies-modal-job status ${JOB}, selkies-modal-job log ${JOB}."
echo "Unreal MCP: http://127.0.0.1:${MCP_PORT}/mcp; Remote Control: http://127.0.0.1:30010 (inside this machine only)."
echo "The Unreal view shows the editor once it streams to ${SIGNALLING_URL}, which takes a while the first time while it compiles its shaders."
