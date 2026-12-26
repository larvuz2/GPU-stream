#!/bin/sh
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
#
# Builds the Cut Room's session image, one step per layer, each run once as the
# image is built (sandbox.py, `cutroom_image`):
#
#     install.sh packages
#     install.sh python LOCK
#     install.sh fonts INTER_VERSION INTER_SHA256 ARCHIVO_COMMIT ARCHIVO_SHA256 ARCHIVO_LICENSE_SHA256
#     install.sh whisper NAME REVISION FILE=SHA256...
#     install.sh yunet REVISION SHA256 LICENSE_SHA256
#     install.sh codefilm VERSION SHA256 COMMIT LICENSE_SHA256
#     install.sh guide
#     install.sh verify
#
# Every version and checksum is the launcher's (the `CUTROOM_` constants of
# sandbox.py), so a pin moves in one place. What each step puts where:
#
# - `packages`, through `selkies-privileged-files run` as every package layer
#   on the base image is: Python's venv module, xprintidle for the idle timeout
#   (session.sh), xterm, in which the session shows its log (autostart), and
#   clang, the C++20 compiler `cutroom codefilm` builds a style's program with
#   (its sources and build scripts name clang++). FFmpeg is the base image's
#   own, which is pinned by the base's digest.
# - `python`: a virtual environment at /opt/cutroom/venv with exactly the
#   wheels LOCK names, each checked against its hash (`--require-hashes`) and
#   none built from source.
# - `fonts`: Inter's static OpenType faces from the release archive of
#   github.com/rsms/inter, into /usr/share/fonts/opentype/inter (where the
#   distribution's own package puts them, and where explainer.py measures
#   Inter Black from), and Archivo Black from github.com/google/fonts at one
#   commit, into /usr/share/fonts/truetype/archivo-black. Both are under the
#   SIL Open Font License 1.1, whose text goes beside each as it requires.
# - `whisper`: one CTranslate2 conversion of OpenAI's Whisper from
#   huggingface.co/Systran/faster-whisper-NAME at REVISION, into
#   /opt/cutroom/models/faster-whisper-NAME, where the scripts load it from, so
#   no session fetches a model. Each FILE (the weights and the files beside
#   them) is checked against its SHA256.
# - `yunet`: the face detector the webcam finder runs, from
#   huggingface.co/opencv/face_detection_yunet at REVISION, and its license,
#   each checked against its SHA-256.
# - `codefilm`: the C++ 3D Styles library (github.com/petergpt/cpp-3d-styles,
#   MIT), its skill archive from release VERSION, checked against SHA256, into
#   /opt/cutroom/code-film, where `cutroom codefilm` reads it: the lookup
#   script, the index, and each style's recipe, C++ source, and still. Its
#   SKILL.md, agents/, and references/ are left out (Moody's code-film skill
#   is the agent's text), and the repository's LICENSE at COMMIT, checked
#   against LICENSE_SHA256, goes beside it. It fails unless one style
#   extracts, builds, and draws a frame of the size asked.
# - `guide`: builds the fixed cinematic guide renderer from the image's C++
#   sources and checks its raw frame output. Session plans supply scene data.
# - `verify`: fails the build unless FFmpeg has every filter and encoder the
#   scripts call, fontconfig finds both families, the packages import, a
#   speech model loads from the image, and clang++ builds and runs C++20.
#
# What was installed is listed in /opt/cutroom/provenance.txt, one line per
# part with its source and checksum.
set -eu

HOME_DIR="/opt/cutroom"
MODELS="${HOME_DIR}/models"
PROVENANCE="${HOME_DIR}/provenance.txt"
INTER_FONTS="/usr/share/fonts/opentype/inter"
ARCHIVO_FONTS="/usr/share/fonts/truetype/archivo-black"
CODE_FILM="${HOME_DIR}/code-film"

# Downloads $1 to $2 and fails unless its SHA-256 is $3.
fetch() {
  curl -fsSL --retry 3 -o "$2" "$1"
  echo "$3  $2" | sha256sum -c - > /dev/null || {
    echo "cutroom: $1 does not have the checksum $3" >&2
    exit 1
  }
}

record() {
  mkdir -p "${HOME_DIR}"
  printf '%s\n' "$*" >> "${PROVENANCE}"
}

case "${1-}" in
  packages)
    apt-get update
    apt-get install --no-install-recommends -y python3-venv xprintidle xterm clang
    apt-get clean
    rm -rf /var/lib/apt/lists/*
    ;;
  python)
    lock="$2"
    python3 -m venv "${HOME_DIR}/venv"
    "${HOME_DIR}/venv/bin/pip" install --disable-pip-version-check --no-cache-dir --no-compile \
      --require-hashes --only-binary :all: -r "${lock}"
    record "python packages: PyPI wheels, each by the hash in $(basename "${lock}") (sha256 $(sha256sum "${lock}" | cut -d ' ' -f 1))"
    ;;
  fonts)
    inter_version="$2"
    inter_sha256="$3"
    archivo_commit="$4"
    archivo_sha256="$5"
    archivo_license_sha256="$6"
    download="$(mktemp -d)"
    inter_url="https://github.com/rsms/inter/releases/download/v${inter_version}/Inter-${inter_version}.zip"
    fetch "${inter_url}" "${download}/inter.zip" "${inter_sha256}"
    mkdir -p "${INTER_FONTS}" "${ARCHIVO_FONTS}"
    python3 - "${download}/inter.zip" "${INTER_FONTS}" << 'PY'
import sys
import zipfile
from pathlib import Path

archive, target = zipfile.ZipFile(sys.argv[1]), Path(sys.argv[2])
for name in archive.namelist():
    if name == "LICENSE.txt" or (name.startswith("extras/otf/Inter-") and name.endswith(".otf")):
        (target / Path(name).name).write_bytes(archive.read(name))
PY
    archivo_url="https://raw.githubusercontent.com/google/fonts/${archivo_commit}/ofl/archivoblack"
    fetch "${archivo_url}/ArchivoBlack-Regular.ttf" "${ARCHIVO_FONTS}/ArchivoBlack-Regular.ttf" "${archivo_sha256}"
    fetch "${archivo_url}/OFL.txt" "${ARCHIVO_FONTS}/OFL.txt" "${archivo_license_sha256}"
    chmod 644 "${INTER_FONTS}"/* "${ARCHIVO_FONTS}"/*
    fc-cache -f
    rm -rf "${download}"
    record "font Inter ${inter_version} (SIL OFL 1.1): ${inter_url} sha256 ${inter_sha256}, extras/otf/Inter-*.otf in ${INTER_FONTS}"
    record "font Archivo Black (SIL OFL 1.1): ${archivo_url}/ArchivoBlack-Regular.ttf sha256 ${archivo_sha256}, in ${ARCHIVO_FONTS}"
    ;;
  whisper)
    name="$2"
    revision="$3"
    shift 3
    target="${MODELS}/faster-whisper-${name}"
    url="https://huggingface.co/Systran/faster-whisper-${name}/resolve/${revision}"
    mkdir -p "${target}"
    for pin in "$@"; do
      fetch "${url}/${pin%%=*}" "${target}/${pin%%=*}" "${pin#*=}"
    done
    record "speech model faster-whisper-${name} (MIT): ${url}, each file by sha256 ($*), in ${target}"
    ;;
  yunet)
    revision="$2"
    sha256="$3"
    license_sha256="$4"
    url="https://huggingface.co/opencv/face_detection_yunet/resolve/${revision}"
    mkdir -p "${MODELS}"
    fetch "${url}/face_detection_yunet_2023mar.onnx" "${MODELS}/face_detection_yunet_2023mar.onnx" "${sha256}"
    fetch "${url}/LICENSE" "${MODELS}/face_detection_yunet.LICENSE" "${license_sha256}"
    record "face detector YuNet (MIT): ${url}/face_detection_yunet_2023mar.onnx sha256 ${sha256}, in ${MODELS}"
    ;;
  codefilm)
    version="$2"
    sha256="$3"
    commit="$4"
    license_sha256="$5"
    download="$(mktemp -d)"
    url="https://github.com/petergpt/cpp-3d-styles/releases/download/v${version}/code-to-video-cpp.zip"
    fetch "${url}" "${download}/library.zip" "${sha256}"
    rm -rf "${CODE_FILM}"
    mkdir -p "${CODE_FILM}"
    python3 - "${download}/library.zip" "${CODE_FILM}" << 'PY'
import sys
import zipfile
from pathlib import Path, PurePosixPath

archive, target = zipfile.ZipFile(sys.argv[1]), Path(sys.argv[2])
for entry in archive.infolist():
    parts = PurePosixPath(entry.filename).parts
    if parts[0] != "code-to-video-cpp" or ".." in parts or entry.is_dir():
        continue
    if parts[1] in ("SKILL.md", "agents", "references"):
        continue
    path = target.joinpath(*parts[1:])
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(archive.read(entry))
PY
    fetch "https://raw.githubusercontent.com/petergpt/cpp-3d-styles/${commit}/LICENSE" "${CODE_FILM}/LICENSE" "${license_sha256}"
    chmod -R a+rX,go-w "${CODE_FILM}"
    proof="${download}/proof"
    python3 "${CODE_FILM}/scripts/styles.py" extract 286 "${proof}" > /dev/null
    (cd "${proof}/src/43" && bash build.sh > /dev/null && ./render b 256 144 72 1 > "${download}/frame.rgb")
    [ "$(wc -c < "${download}/frame.rgb")" -eq $((256 * 144 * 3)) ] || {
      echo "cutroom: a style of the C++ 3D Styles library did not draw a 256x144 frame" >&2
      exit 1
    }
    rm -rf "${download}"
    record "C++ 3D Styles ${version} (MIT, LICENSE at ${commit}): ${url} sha256 ${sha256}, in ${CODE_FILM}"
    ;;
  guide)
    engine="${HOME_DIR}/bin/guide-render"
    sources="${HOME_DIR}/scripts/guide_engine"
    install -d "${HOME_DIR}/bin"
    clang++ -std=c++17 -O3 -pthread "${sources}"/*.cpp -o "${engine}"
    proof="$(mktemp)"
    trap 'rm -f "${proof}"' EXIT
    printf '%s\n' 'GUIDE1 1 1' '0 0 1.6 3 0 1 0 35 0' \
      'box 100 150 200 1 1 1 1' '0 0 0 0 0 0 0 idle 1' |
      "${engine}" 64 64 1 - > "${proof}"
    [ "$(wc -c < "${proof}")" -eq $((64 * 64 * 3)) ] || {
      echo "cutroom: the guide renderer did not draw a 64x64 frame" >&2
      exit 1
    }
    record "cinematic guide renderer: ${engine} (sha256 $(sha256sum "${engine}" | cut -d ' ' -f 1))"
    ;;
  verify)
    filters="$(ffmpeg -hide_banner -filters 2> /dev/null)"
    for filter in subtitles rubberband loudnorm ebur128 sidechaincompress acompressor alimiter deesser afftdn \
      aecho atempo adelay amix silenceremove dynaudnorm boxblur overlay select showinfo tile drawtext blackdetect \
      xfade acrossfade tpad reverse areverse eq colortemperature perspective curves colorchannelmixer gblur blend \
      vignette noise maskedmerge lutyuv anoisesrc scale setsar metadata freezedetect scdet silencedetect \
      crop setparams; do
      echo "${filters}" | grep -q " ${filter} " || {
        echo "cutroom: this FFmpeg has no ${filter} filter" >&2
        exit 1
      }
    done
    encoders="$(ffmpeg -hide_banner -encoders 2> /dev/null)"
    for encoder in libx264 aac png ffv1; do
      echo "${encoders}" | grep -q " ${encoder} " || {
        echo "cutroom: this FFmpeg has no ${encoder} encoder" >&2
        exit 1
      }
    done
    for family in "Inter:style=Black" "Inter:style=SemiBold" "Inter:style=ExtraBold" "Archivo Black"; do
      fc-match "${family}" file | grep -q -e "${INTER_FONTS}" -e "${ARCHIVO_FONTS}" || {
        echo "cutroom: fontconfig does not find ${family}" >&2
        exit 1
      }
    done
    "${HOME_DIR}/venv/bin/python" - << 'PY'
from importlib import import_module
from importlib.metadata import version

import cv2
from faster_whisper import WhisperModel

for module in ("deep_translator", "edge_tts", "numpy", "pedalboard", "PIL", "requests", "yt_dlp"):
    import_module(module)
for name in ("small", "medium"):
    WhisperModel(f"/opt/cutroom/models/faster-whisper-{name}", device="cpu", compute_type="int8")
cv2.FaceDetectorYN.create("/opt/cutroom/models/face_detection_yunet_2023mar.onnx", "", (320, 320), 0.7, 0.3, 5000)
packages = ("faster-whisper", "numpy", "opencv-python-headless", "pillow", "pedalboard", "yt-dlp", "requests",
            "deep-translator", "edge-tts")
print("cutroom:", ", ".join(f"{name} {version(name)}" for name in packages))
PY
    compiled="$(mktemp -d)"
    printf '%s\n' '#include <bit>' '#include <cstdio>' '#include <numbers>' \
      'int main(){std::printf("%d\n",std::popcount(255u)+int(std::numbers::pi));}' > "${compiled}/check.cpp"
    clang++ -std=c++20 -O3 -ffast-math "${compiled}/check.cpp" -o "${compiled}/check"
    [ "$("${compiled}/check")" = 11 ] || {
      echo "cutroom: clang++ does not build and run C++20" >&2
      exit 1
    }
    rm -rf "${compiled}"
    record "ffmpeg: $(ffmpeg -hide_banner -version | head -n 1), the base image's"
    record "compiler: $(clang++ --version | head -n 1), the distribution's"
    ;;
  *)
    sed -n '/^#     install.sh/s/^#     //p' "$0" >&2
    exit 2
    ;;
esac
