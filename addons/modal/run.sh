#!/bin/bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

# Runs a command in the session's environment, as the launcher's `exec` does:
# the display, the sound server, and the GL selection the entrypoint settled,
# read from the file every service of the session reads them from. The command
# counts as use of the session while it runs, so a render started this way is
# not cut short by the idle timeout (session.sh). Modal runs it as root, and it
# runs the command as the session's user, as session.sh runs the session.
#
# It counts for `SELKIES_MODAL_RUN_COUNTS_SECONDS` at most (two hours unless
# set), and only while this script lives: a command that hangs, whose caller
# has given up on it, or that Modal killed at its timeout (which takes this
# script and leaves the counting loop behind) would otherwise keep the machine
# billed until its lifetime ends. Longer work is a job (`selkies-modal-job`),
# which can be seen and stopped.

if [ "$(id -u)" -eq 0 ]; then
  exec setpriv --reuid=1000 --regid=1000 --init-groups -- "$0" "$@"
fi

env_file="${XDG_RUNTIME_DIR:-/tmp/runtime-ubuntu}/container-env"
if [ ! -f "${env_file}" ]; then
  echo "selkies-modal: the session has not written its environment yet" >&2
  exit 1
fi
# shellcheck disable=SC1090  # written by container-entrypoint.sh at startup
. "${env_file}"

runner=$$
counted_until=$((SECONDS + ${SELKIES_MODAL_RUN_COUNTS_SECONDS:-7200}))
(while kill -0 "${runner}" 2> /dev/null && [ "${SECONDS}" -lt "${counted_until}" ] && touch "${SELKIES_MODAL_ACTIVITY_FILE}"; do
  sleep "${SELKIES_MODAL_ACTIVITY_SECONDS:-10}"
done) &
keeper=$!
"$@"
status=$?
kill "${keeper}" 2> /dev/null
exit "${status}"
