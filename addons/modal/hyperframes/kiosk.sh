#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

# Shows one web page on the session's screen, installed as
# /usr/local/bin/selkies-modal-kiosk:
#
#     selkies-modal-kiosk NAME URL        show URL, in place of whatever page was shown
#     selkies-modal-kiosk NAME --close    take NAME's page off the screen, if NAME is who opened what is on it
#     selkies-modal-kiosk --home URL      make URL the page the window goes back to, and show it if no page is up
#
# The page is one the session serves to itself: the work page of a session
# with no application (work/work.py), a HyperFrames project's live preview
# (preview.sh), or the versions page of v2 (v2/versions.sh). Each command that
# shows one names itself, and the session has one browser window, which belongs
# to whoever asked last: showing a page ends the browser that showed the one
# before and starts another on the new page, so two commands never put two
# windows on the screen, and `--close` from a command whose page was replaced
# closes nothing, so stopping one page does not take another off the screen.
#
# The window has a home page where the session gave it one (`--home`): what a
# `--close` that closes puts up in place of the page, and what the next
# `--home` puts up where the browser is gone, whether it crashed, was closed
# from the screen, or failed to open another page. The work page's server asks
# every second (work/work.py), so the screen is never left empty for longer.
# Every command here holds one lock while it looks and acts, so that asking
# never lands between a page's browser ending and its successor starting.
#
# The browser is Chrome for Testing (hyperframes/install.sh), opened as one
# window with no browser chrome on the session's display, which the window
# manager makes fill the screen. Chrome keeps its own sandbox: a Modal Sandbox
# lets the session's user make the user namespaces it is built on, so no flag
# turns it off here. `--kiosk` shows the page with no window frame or address
# bar, and a browser ended by the next page says nothing of it
# (`--hide-crash-restore-bubble`). The screen is the page and nothing else, so
# the bar a Chrome for Testing otherwise puts over every window to say what it
# is, with a link to download another, is off (`--disable-infobars`).
#
# The browser that was showing is gone before the next one starts, since both
# keep one profile, a folder of the session's own that goes with it, and a
# Chrome that finds another still holding its profile hands that one the page
# and exits. Its process ID is only believed while it names that Chrome. A
# browser with no display to open on, as when the command is run outside the
# session's environment (`selkies-modal-run`), ends at once, so the new one is
# watched for half a second and its failure is the command's.

set -u

CHROME="/opt/hyperframes/chrome/chrome"
STATE="/tmp/selkies-modal"
PID_FILE="${STATE}/kiosk.pid"
OWNER_FILE="${STATE}/kiosk.owner"
PROFILE="${STATE}/kiosk-profile"
HOME_FILE="${STATE}/kiosk.home"
LOCK="${STATE}/kiosk.lock"

# Whether the browser this command started still runs.
showing() {
  local pid
  # Builtins alone: the work page's server asks every second whether it does
  { read -r pid < "${PID_FILE}"; } 2> /dev/null || return 1
  [ "/proc/${pid}/exe" -ef "${CHROME}" ]
}

# Ends that browser, if it still runs, and returns once it is gone.
close_browser() {
  local pid
  pid="$(cat "${PID_FILE}" 2> /dev/null)" || return 0
  showing || pid=""
  rm -f "${PID_FILE}" "${OWNER_FILE}"
  [ -n "${pid}" ] || return 0
  kill "${pid}" 2> /dev/null
  for _ in $(seq 1 50); do
    kill -0 "${pid}" 2> /dev/null || return 0
    sleep 0.1
  done
  kill -KILL "${pid}" 2> /dev/null
}

# Starts a browser on $2 for $1, once no other is up; fails where it does not stay open.
open_page() {
  local pid
  close_browser
  echo "$1" > "${OWNER_FILE}"
  # The browser outlives this command, so it must not take the lock with it
  setsid -f "$0" --browser "$2" > "${STATE}/kiosk.log" 2>&1 < /dev/null 9>&-
  for _ in $(seq 1 50); do
    [ -s "${PID_FILE}" ] && break
    sleep 0.1
  done
  pid="$(cat "${PID_FILE}" 2> /dev/null)"
  for _ in $(seq 1 5); do
    sleep 0.1
    if [ -z "${pid}" ] || ! kill -0 "${pid}" 2> /dev/null; then
      echo "selkies-modal-kiosk: the browser did not stay open; it said:" >&2
      tail -n 5 "${STATE}/kiosk.log" >&2
      rm -f "${PID_FILE}" "${OWNER_FILE}"
      return 1
    fi
  done
}

# The browser itself, as this script starts it detached above: its process ID is kept for close_browser
if [ "${1-}" = "--browser" ]; then
  echo "$$" > "${PID_FILE}"
  exec "${CHROME}" --no-first-run --no-default-browser-check --hide-crash-restore-bubble --disable-infobars \
    --user-data-dir="${PROFILE}" --kiosk --app="$2"
fi

usage="usage: selkies-modal-kiosk NAME URL | NAME --close | --home URL"
name="${1:?${usage}}"
page="${2:?${usage}}"

[ -d "${STATE}" ] || mkdir -p "${STATE}"
exec 9> "${LOCK}"
flock 9

if [ "${name}" = "--home" ]; then
  echo "${page}" > "${HOME_FILE}"
  showing || open_page home "${page}" || exit 1
elif [ "${page}" = "--close" ]; then
  if [ "$(cat "${OWNER_FILE}" 2> /dev/null)" = "${name}" ]; then
    close_browser
    home="$(cat "${HOME_FILE}" 2> /dev/null)"
    [ -z "${home}" ] || open_page home "${home}" || exit 1
  fi
else
  open_page "${name}" "${page}" || exit 1
fi
