#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

# Runs a long command in a session in the background, as a job an agent starts
# and checks on rather than waits for:
#
#     selkies-modal-job start shot010 -- nuke-run -x shot010.nk 1-48
#     selkies-modal-job status [NAME]
#     selkies-modal-job wait NAME [--timeout SECONDS]
#     selkies-modal-job log NAME
#     selkies-modal-job stop NAME
#
# A job's command finds its job's name in `SELKIES_MODAL_JOB`: nobody waits on
# it, so a tool that stops itself where it would run long under a caller does
# not (`selkies-modal-blender-tool`).
#
# `selkies-modal exec` would hold the caller for as long as the render runs, and
# the session's idle timeout (session.sh) would end it while nobody touches the
# page. A job is detached from the command that started it and counts as use of
# the session for as long as it runs, so it is not cut short. Its output,
# status, and exit code are files in the workspace (`jobs/NAME`), which a
# machine that ends with the session leaves behind for the next to read.
#
# `wait` holds until a job of this machine ends, or `--timeout` seconds pass
# (`WAIT_SECONDS` unless given, under the agent's own limit on one command),
# and prints its status line as `status` does: exit 0 for done, 1 for failed or
# stopped, 2 where there is no such job here, and 124 where it still runs, so
# one command takes the place of a loop of `sleep` and `status`. It looks at
# the job every `WAIT_POLL_SECONDS`, a local check that costs nothing. A wait
# that ends with the job still running also says how long it has run, where
# its record holds when it started, and the last `WAIT_LOG_LINES` lines of its
# log, so the caller learns how far it is.
#
# `stop` asks the job's process group to end (SIGTERM), gives it
# `STOP_GRACE_SECONDS`, then kills what is left (SIGKILL), and returns once
# the group is gone: an editor hung on its game thread ignores the first. A job
# that is not running here is signaled nothing and keeps its recorded state, so
# a crash's `failed (exit 134)` is still read after a stop; that its record
# says `running` is required too, since the number of a job that has ended may
# have been given to another process since.
#
# A job that runs as long as the session itself, such as the Unreal Editor,
# would keep the session from ever ending that way, so it is started with
# SELKIES_MODAL_JOB_COUNTS=no and counts only for what it marks as use itself
# (unreal/open.sh counts the editor while it starts and no longer).
#
# A job is running only on the machine that started it: its record names that
# machine (`machine`, Modal's task id, else the kernel's boot id) beside its
# process id, since the workspace outlives the machine and a later machine
# numbers its own processes afresh. `status` says so of a record another
# machine wrote: one it left running reads "not running here (started on
# another machine)", never "running", and one it finished carries "on another
# machine" after its state, so a machine never takes yesterday's job for its
# own. Another job of the same name may start, whatever process now has its
# old number.
#
# The records are kept per project (`<project folder>/.moody/jobs`) on a machine
# of a project (SELKIES_MODAL_PROJECT, as `selkies-modal-project` reads it), and
# in the workspace's `jobs` otherwise. Every machine of one account shares that
# account's workspace, so a second project's Unreal machine would otherwise
# replace the first's `unreal-editor` record as its own editor started.

set -u

workspace="${SELKIES_MODAL_WORKSPACE:?the image sets it}"
project="${SELKIES_MODAL_PROJECT:-}"
case "/${project}/" in
  //* | */../* | */./*) JOBS="${workspace}/jobs" ;;
  *) JOBS="${workspace}/${project%/}/.moody/jobs" ;;
esac
mkdir -p "${JOBS}"

# How long `wait` holds unless told, and how often it looks
WAIT_SECONDS=240
WAIT_POLL_SECONDS=2
# How much of its log a wait that timed out shows: enough to see what the job is doing
WAIT_LOG_LINES=5
# How long a stopped job's processes have to end on SIGTERM before they are killed: an editor closing its files
STOP_GRACE_SECONDS=10

usage() {
  echo "usage: selkies-modal-job start NAME -- COMMAND... | status [NAME] | wait NAME [--timeout S] | log NAME | stop NAME" >&2
  exit 2
}

machine() {
  printf '%s' "${MODAL_TASK_ID:-$(cat /proc/sys/kernel/random/boot_id 2> /dev/null)}"
}

# Whether the job in $1 was started on this machine
here() {
  [ "$(cat "$1/machine" 2> /dev/null)" = "$(machine)" ]
}

# Whether the job in $1 runs: started on this machine, and its process alive. One that has ended and waits to
# be collected (a zombie) still answers a signal, and a job just stopped is one until the machine's first
# process collects it.
alive() {
  [ -f "$1/pid" ] && here "$1" && case "$(ps -o stat= -p "$(cat "$1/pid")" 2> /dev/null)" in '' | Z*) false ;; esac
}

# Whether a process of the group led by $1 lives (a zombie has already ended)
group_alive() {
  ps -eo pgid=,stat= | awk -v group="$1" '$1 == group && $2 !~ /^Z/ { found = 1 } END { exit !found }'
}

# Wait up to $2 seconds for the group led by $1 to end; fails where it has not
group_ends() {
  local deadline=$((SECONDS + $2))
  while group_alive "$1"; do
    [ "${SECONDS}" -lt "${deadline}" ] || return 1
    sleep 0.2
  done
}

valid_name() {
  case "$1" in '' | *[!A-Za-z0-9._-]*) echo "selkies-modal-job: a job name is letters, digits, . _ -" >&2; exit 2 ;; esac
}

describe() {
  local dir=$1 name state
  name="$(basename "${dir}")"
  state="$(cat "${dir}/state" 2> /dev/null || echo unknown)"
  if ! here "${dir}"; then
    if [ "${state}" = running ]; then
      state="not running here (started on another machine)"
    else
      state="${state} on another machine"
    fi
  elif [ "${state}" = running ] && ! alive "${dir}"; then
    state="lost (its process ended without a status)"
  fi
  printf '%s\t%s\tstarted %s\t%s\n' "${name}" "${state}" "$(cat "${dir}/started" 2> /dev/null)" "$(cat "${dir}/command" 2> /dev/null)"
}

case "${1-}" in
  start)
    [ "${3-}" = "--" ] && [ "$#" -ge 4 ] || usage
    name=$2
    valid_name "${name}"
    shift 3
    dir="${JOBS}/${name}"
    if alive "${dir}"; then
      echo "selkies-modal-job: ${name} is already running" >&2
      exit 1
    fi
    rm -rf "${dir}"
    mkdir -p "${dir}"
    printf '%s\n' "$*" > "${dir}/command"
    date -u +%Y-%m-%dT%H:%M:%SZ > "${dir}/started"
    echo running > "${dir}/state"
    machine > "${dir}/machine"
    [ "${SELKIES_MODAL_JOB_COUNTS:-yes}" = no ] && echo no > "${dir}/counts"
    # In a session of its own (setsid), so it outlives the exec that started it
    setsid "$0" run "${dir}" "$@" < /dev/null > /dev/null 2>&1 &
    echo $! > "${dir}/pid"
    echo "started ${name}; its output is ${dir}/log"
    ;;
  status)
    if [ -n "${2-}" ]; then
      valid_name "$2"
      [ -d "${JOBS}/$2" ] || { echo "selkies-modal-job: no job named $2" >&2; exit 1; }
      describe "${JOBS}/$2"
    else
      for dir in "${JOBS}"/*/; do [ -d "${dir}" ] && describe "${dir%/}"; done
    fi
    ;;
  wait)
    valid_name "${2-}"
    dir="${JOBS}/$2"
    timeout=${WAIT_SECONDS}
    [ "${3-}" = "--timeout" ] && timeout=${4:?--timeout takes seconds}
    case "${timeout}" in '' | *[!0-9]*) echo "selkies-modal-job: --timeout is whole seconds" >&2; exit 2 ;; esac
    { [ -d "${dir}" ] && here "${dir}"; } || { echo "selkies-modal-job: no job named $2 on this machine" >&2; exit 2; }
    deadline=$((SECONDS + timeout))
    while alive "${dir}" && [ "$(cat "${dir}/state" 2> /dev/null)" = running ] && [ "${SECONDS}" -lt "${deadline}" ]; do
      sleep "${WAIT_POLL_SECONDS}"
    done
    describe "${dir}"
    case "$(cat "${dir}/state" 2> /dev/null)" in
      done) exit 0 ;;
      running)
        alive "${dir}" || exit 1
        # An empty time would read as today's midnight
        if [ -s "${dir}/started" ] && began="$(date -u -d "$(cat "${dir}/started")" +%s 2> /dev/null)"; then
          echo "running for $(($(date -u +%s) - began)) s; the end of its log:"
        else
          echo "running, since a time its record does not hold; the end of its log:"
        fi
        tail -n "${WAIT_LOG_LINES}" "${dir}/log" 2> /dev/null
        exit 124
        ;;
      *) exit 1 ;;
    esac
    ;;
  log)
    valid_name "${2-}"
    tail -n "${LINES:-40}" "${JOBS}/$2/log"
    ;;
  run)
    # The job itself, as `start` runs it: the command, counted as use while it runs unless started not to be
    dir=$2
    shift 2
    keeper=
    if [ "$(cat "${dir}/counts" 2> /dev/null)" != no ]; then
      # Only while this runner lives: a runner killed with its command leaves no loop behind counting forever
      runner=$$
      (while kill -0 "${runner}" 2> /dev/null && touch "${SELKIES_MODAL_ACTIVITY_FILE}"; do sleep 10; done) &
      keeper=$!
    fi
    # A command reads it to know that nobody waits on it, so it may take as long as it takes
    SELKIES_MODAL_JOB="${dir##*/}" "$@" > "${dir}/log" 2>&1
    status=$?
    [ -n "${keeper}" ] && kill "${keeper}" 2> /dev/null
    echo "${status}" > "${dir}/exit"
    if [ "${status}" -eq 0 ]; then echo "done" > "${dir}/state"; else echo "failed (exit ${status})" > "${dir}/state"; fi
    date -u +%Y-%m-%dT%H:%M:%SZ > "${dir}/ended"
    ;;
  stop)
    valid_name "${2-}"
    pid="$(cat "${JOBS}/$2/pid" 2> /dev/null)" || { echo "selkies-modal-job: no job named $2" >&2; exit 1; }
    # Only a job running on the machine that started it: elsewhere, or once it has ended, its number may be another process's
    if [ "$(cat "${JOBS}/$2/state" 2> /dev/null)" != running ] || ! alive "${JOBS}/$2"; then
      echo "$2 is not running here; its record stays as it is"
      describe "${JOBS}/$2"
      exit 0
    fi
    kill -- "-${pid}" 2> /dev/null || kill "${pid}" 2> /dev/null
    if ! group_ends "${pid}" "${STOP_GRACE_SECONDS}"; then
      kill -KILL -- "-${pid}" 2> /dev/null
      group_ends "${pid}" "${STOP_GRACE_SECONDS}" || { echo "selkies-modal-job: $2 did not end even when killed" >&2; exit 1; }
    fi
    echo "stopped" > "${JOBS}/$2/state"
    echo "stopped $2"
    ;;
  *) usage ;;
esac
