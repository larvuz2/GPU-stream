#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# The C compiler a film's Blood build links with, installed as moody-cc in the engine beside ../native.
# The compiler is given no search path through the environment, so the native libraries' headers and
# libraries are named here, ahead of the distribution's own FFmpeg. The headers are system headers, so
# the engine's `-Werror` does not reach into them; HarfBuzz's are included by their bare names.
native="$(cd "$(dirname "$0")/.." && pwd)/native"
exec clang-20 -Qunused-arguments -isystem "$native/include" -isystem "$native/include/harfbuzz" -L"$native/lib" -Wl,-rpath,"$native/lib" "$@"
