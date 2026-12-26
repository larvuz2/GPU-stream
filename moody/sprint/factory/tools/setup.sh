#!/usr/bin/env bash
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Everything the factory needs on a fresh Debian or Ubuntu machine, as root; safe to run again. Instruments: MuseScore
# General and FluidR3 (MIT, parts CC0 and public domain). Objects: Sonic Pi's samples (CC0). Places: recordings of the US
# National Park Service (public domain, nps.gov). The voice model comes from the sprint's own setup.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
python3 "$here/../../tools/setup.py"
apt-get update -qq
DEBIAN_FRONTEND=noninteractive apt-get install -y -qq fluidsynth fluid-soundfont-gm musescore-general-soundfont sonic-pi-samples ffmpeg
/opt/moody-tools/bin/pip install -q --disable-pip-version-check mido scipy soundfile pillow
mkdir -p /opt/moody-field
base=https://www.nps.gov/nps-audiovideo/legacy/mp3
while read -r name path; do
  [ -s "/opt/moody-field/$name.mp3" ] || curl -fsSL -m 60 -o "/opt/moody-field/$name.mp3" "$base/$path"
done <<'LIST'
rain nri/avElement/nri-RainDEPO.mp3
thunder nri/avElement/nri-Thunder.mp3
stream nri/avElement/nri-StreamMUWO.mp3
ocean nri/avElement/nri-OceanOlympicNP.mp3
crickets nri/avElement/nri-Cricket.mp3
bee nri/avElement/nri-BeeYOSE.mp3
dawn-chorus imr/avElement/yell-YELLDawnChorus.mp3
bird-chorus imr/avElement/yell-YELLSORAVIRAWISN20150617T42.mp3
fire imr/avElement/yell-YELLMapleFire20160814T04ms3.mp3
frogs imr/avElement/yell-20150427T13BorealfrogSACRWISN.mp3
raven imr/avElement/yell-RavenBlackSandBasin.mp3
mud-bubbles imr/avElement/yell-FountainPaintPot.mp3
loon imr/avElement/yell-YELLCOLO20160913T18ms.mp3
hooves imr/avElement/yell-YELLhorsebackriders20150616T06.mp3
robins imr/avElement/yell-YELLAMRO20160506SM3.mp3
LIST
echo ready
