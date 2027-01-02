# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Run Blender in a Selkies session on a Modal Sandbox and hand back its link.

Modal runs the container on a GPU and carries the one port of the WebSocket
transport to the browser; everything in the session is the base container's
own. `up` builds or reuses the image (Blender layered over the base image this
tree publishes), starts a Sandbox whose main process is `session.sh`, waits
until Selkies listens, and prints a link carrying two credentials:

- The path the session's server answers under, a random one made for this
  session (`SELKIES_SUBFOLDER`), for the right to reach the server at all:
  outside it nothing is served, so whoever finds the Sandbox's address without
  the link meets a server that answers nothing.
- The Selkies session token, in the fragment (`#token=`), which no request line
  carries. The session is in secure mode, so nothing streams without it.

The address is a tunnel Modal opens to the session's port, and both
credentials travel in the link itself, which is what lets a page show the
session in a frame. Modal's own gate for a Sandbox, a connect token its proxy
answers with a cookie, keeps the session out of every frame: the cookie is
`SameSite=Lax`, which a browser neither stores nor sends for a document framed
by another site, so the first document arrives and every request after it is
refused. A session started without the tunnel is still reached that way
(`session_link`), and the Unreal view, whose server has no credential of its
own, always is.

Neither credential is kept on this side: a later `url` reads both back out of
the Sandbox, which takes the Modal credentials that started it.

What a session costs is bounded three ways. It ends itself once it has gone
unused (`session.sh`), the Sandbox's lifetime ends it regardless, and `up` for
a session that is running returns that one rather than starting a second. Work
saved under `WORKSPACE` is on a Modal Volume and outlives every Sandbox.

A stream that has to leave by another way than Modal's HTTPS proxy, which
carries HTTP and WebSockets only, takes a raw TCP port Modal exposes
(`start_session`'s `tcp_ports`, reached at `tcp_address`). WebRTC is such a
stream: its media is UDP, so it goes through a TURN relay in the Sandbox
(`with_turn`), which the browser reaches over that TCP port.

An application's own interface is reached from inside the Sandbox, the one
place it listens: Blender runs the Python it finds in a spool directory
(`blender_python`), and FilmCraft answers JSON requests on a control channel
bound to the Sandbox's loopback, for the session's own token only
(`filmcraft_call`), as SoundCraft does on its own, which takes no token
(`soundcraft_call`). None is exposed beyond the Sandbox, so driving one takes
the Modal credentials that started it, as a link does. Every session lists
the project files of every app in its workspace the same way (`projects`), and
an Unreal session describes the projects cloned into its workspace the same way
(`unreal_projects`), and has a second page beside its desktop on a port of its
own, the Unreal view (`unreal_view_link`). One started for a project linked to
a GitHub repository, given it and a token for it in a Secret of the start's own
(`start_session`'s `secrets`), clones it by itself and says how far it is
(`clone_status`).

The two sessions with no application, the Cut Room and HyperFrames, are driven
with shell commands alone, and both carry v2 for the versions of the video
they make (`with_v2`): its command line with the commands that upload to its
maker's site refused, and its page of versions, served on the Sandbox's
loopback and shown on the session's screen. That screen shows media and
nothing else: the newest picture or video in the project folder
(`with_work_page`).

This is Python because Modal's Python SDK is the interface the image
definition, the Sandbox, and the connect token are reached through.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import shlex
import sys
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path, PurePosixPath
from secrets import token_hex, token_urlsafe
from typing import Any, Callable

import modal
from modal.stream_type import StreamType

HERE = Path(__file__).resolve().parent

APP_NAME = "selkies"
VOLUME_NAME = "selkies-workspace"

# The base container built from this tree's `addons/base`, by digest: a tag
# moves with every push, and Modal caches an image by the reference it is given.
BASE_IMAGE = (
    "ghcr.io/selkies-project/selkies/base"
    "@sha256:5e9d022ae2e3864ab436deac365b3e8351d64bb6d8991aaf80fd5be27dac42eb"
)
BLENDER_VERSION = "5.2.4"
BLENDER_SHA256 = "2fd14c50987426897ba60237ee996edf2b4151f4b1a72a460ca20be58c1d2d86"
# The parts of Moody's Blender tools that run inside Blender (`with_blender_tools`)
BLENDER_PARTS = (
    "moody_blender.py", "fast_ops.py", "script_kit.py", "convert_kit.py", "light_kit.py", "pose_math.py", "pose_kit.py", "between.py", "framing.py",
    "asset_kit.py", "material_kit.py", "body_pose.py", "auto_rig.py", "figure_parts.py", "drape.py", "props.py",
    "poses.json",
)
# Their commands, which run outside it, and what each is called
BLENDER_COMMANDS = {"blender_tool.py": "selkies-modal-blender-tool", "pose_tool.py": "selkies-modal-pose-tool"}
# FilmCraft's, PhotoCraft's, and SoundCraft's Debian packages from their GitHub releases, and the
# hash each release's SHA256SUMS.txt lists for it
FILMCRAFT_VERSION = "0.20.1"
FILMCRAFT_SHA256 = "5667c7505c91d2ad9de3c4acb15cb02fc9f138fae74dce9c7c5f08bc29edb3a8"
PHOTOCRAFT_VERSION = "0.23.1"
PHOTOCRAFT_SHA256 = "baabdcdbe46df2f72ccf6ecc2e98be00fbc33dbd4c1cd9426362a89a4b95f673"
SOUNDCRAFT_VERSION = "0.20.1"
SOUNDCRAFT_SHA256 = "a217c7f65bb55ef4d7417f1c204244d974f25d6b779477727c440800d8256081"
# CADCraft's Debian package, by the same rule
CADCRAFT_VERSION = "0.20.1"
CADCRAFT_SHA256 = "8e6ad1f487d6cd44dbcb73cd88ef1efb52252a2071094f2c23a468a641a06faa"
VECTORCRAFT_VERSION = "0.24.1"
VECTORCRAFT_SHA256 = "ae6733083d2819efe980d76d41d1908d40fe487bb9a5e7679292b53fd8dc49d7"
# LightCraft's, from its release's SHA256SUMS.txt as theirs are
LIGHTCRAFT_VERSION = "0.21.1"
LIGHTCRAFT_SHA256 = "c91ef47bec44995d99ce58e6c748af9fa6ab1ff1c11de9e290e0b8231176dad1"
CRAFT_RELEASES = {
    "filmcraft": (FILMCRAFT_VERSION, FILMCRAFT_SHA256),
    "photocraft": (PHOTOCRAFT_VERSION, PHOTOCRAFT_SHA256),
    "soundcraft": (SOUNDCRAFT_VERSION, SOUNDCRAFT_SHA256),
    "cadcraft": (CADCRAFT_VERSION, CADCRAFT_SHA256),
    "vectorcraft": (VECTORCRAFT_VERSION, VECTORCRAFT_SHA256),
    "lightcraft": (LIGHTCRAFT_VERSION, LIGHTCRAFT_SHA256),
}
# The Cut Room's parts beside the base image's FFmpeg (`cutroom_image`, `cutroom/install.sh`). Its Python
# packages are pinned, each wheel by its hash, in `cutroom/python.lock`.
# Inter's release archive of github.com/rsms/inter and its SHA-256; SIL Open Font License 1.1
CUTROOM_INTER_VERSION = "4.1"
CUTROOM_INTER_SHA256 = "9883fdd4a49d4fb66bd8177ba6625ef9a64aa45899767dde3d36aa425756b11e"
# Archivo Black as github.com/google/fonts has it at one commit (ofl/archivoblack), with the SHA-256 of
# ArchivoBlack-Regular.ttf and of the license beside it; SIL Open Font License 1.1. The motion styles' fonts are
# taken at the same commit (`CUTROOM_MOTION_FONTS`)
CUTROOM_ARCHIVO_BLACK_COMMIT = "6ebe737e44fd64ee736bbc6feed6136a6dbfd222"
CUTROOM_ARCHIVO_BLACK_SHA256 = "dd9a89a019b4849f66ab75455fe7bdf931311042cbb0f0f97acc061539703180"
CUTROOM_ARCHIVO_BLACK_LICENSE_SHA256 = "3173acd82f8c6159b5b1037b539fcbd4edff68e65c2ea8b9412b5a5ca97b08ff"
# The speech models the scripts load, huggingface.co/Systran/faster-whisper-<name>: the revision and the
# SHA-256 of each file faster-whisper reads from it, the weights (model.bin) and the files beside them; MIT
_WHISPER_TOKENIZER_SHA256 = "fb7b63191e9bb045082c79fd742a3106a12c99513ab30df4a0d47fa6cb6fd0ab"
_WHISPER_VOCABULARY_SHA256 = "34ce3fe1c5041027b3f8d42912270993f986dbc4bb34cf27f951e34a1e453913"
CUTROOM_WHISPER = {
    "small": (
        "536b0662742c02347bc0e980a01041f333bce120",
        {
            "model.bin": "3e305921506d8872816023e4c273e75d2419fb89b24da97b4fe7bce14170d671",
            "config.json": "b55496ac7940a7ae47d2c01eab40edfd8701feec1229d9cce3b40014383fb828",
            "tokenizer.json": _WHISPER_TOKENIZER_SHA256,
            "vocabulary.txt": _WHISPER_VOCABULARY_SHA256,
        },
    ),
    "medium": (
        "08e178d48790749d25932bbc082711ddcfdfbc4f",
        {
            "model.bin": "9b45e1009dcc4ab601eff815b61d80e60ce3fd8c74c1a14f4a282258286b51ae",
            "config.json": "3622a2ddc41ec0e0fd4e68c13c6830f03b90c38d89aaad184de02c8c642cf807",
            "tokenizer.json": _WHISPER_TOKENIZER_SHA256,
            "vocabulary.txt": _WHISPER_VOCABULARY_SHA256,
        },
    ),
}
# The face detector the webcam finder runs, huggingface.co/opencv/face_detection_yunet: the revision and the
# SHA-256 of face_detection_yunet_2023mar.onnx and of the license beside it; MIT
CUTROOM_YUNET_REVISION = "3cc26e7f1014a5ee5d74a42acee58bafc9d0a310"
CUTROOM_YUNET_SHA256 = "8f2383e4dd3cfbb4553ea8718107fc0423210dc964f9f4280604804ed2552fa4"
CUTROOM_YUNET_LICENSE_SHA256 = "c83b8120c50ccbd4c4f96edf53141bdd566ebb8f8e9227e415326aa1b1aba958"
# The library of styles `cutroom codefilm` draws from, github.com/petergpt/cpp-3d-styles: the release, the SHA-256 of
# its code-to-video-cpp.zip, the commit the release was cut from, and the SHA-256 of the license at that commit; MIT
CUTROOM_CODE_FILM_VERSION = "1.0.0"
CUTROOM_CODE_FILM_SHA256 = "ae1e2c0af87b3a97db4d59a1a19b29490152afc77a35b8d6502191e5c657a882"
CUTROOM_CODE_FILM_COMMIT = "839fc738a85513fc7bd14fb36076029e3d6ac89f"
CUTROOM_CODE_FILM_LICENSE_SHA256 = "a83f1e703e5aeb569f5007e82a9e0d1cbe546911ae983b3b42a5bf20ce06b351"
# What the motion styles draw with (`with_motion_assets`, `cutroom/motion-assets.sh`). Their fonts as
# github.com/google/fonts has them at `CUTROOM_ARCHIVO_BLACK_COMMIT`: each file by its path under ofl/, whose folder
# is its family's in the image too, with its SHA-256, and each family's license beside it; SIL Open Font License 1.1
CUTROOM_MOTION_FONTS = {
    "imfellenglish/IMFeENrm28P.ttf": "fe9705bbde51af802719246d4608d08d37bde956ab99d9a590da996a5221a24c",
    "imfellenglish/IMFeENit28P.ttf": "47cd75dce54b1f2e0831359d22d5e688f519d68ae45706b664fd310fd0e3ccf7",
    "imfellenglish/OFL.txt": "2a3ca501fc4d5efcad9798531e3e06962b1e20c60e464f6cbd6c17630112c773",
    "caveat/Caveat[wght].ttf": "0bdb6b660482d31531b3945849fba5916b3ef8695da7024a9e6b9ee3c4157988",
    "caveat/OFL.txt": "1f9d81d094273d82f3898a1ee8b598a717d050ecbf5ff7bede105b704880157b",
    "caveatbrush/CaveatBrush-Regular.ttf": "e565bd7bffd895ca64f8d1cb77c816b9b38d9c010246386a07c9648592f6f282",
    "caveatbrush/OFL.txt": "21b54eb0d7513524798a00dfbaf99a02c003a0012a728cc5f0e02d24c50482fb",
    "courierprime/CourierPrime-Regular.ttf": "72f793376f8e2841656bf21d77a5de010f2929bd6956a22ee848ad0c7eb978af",
    "courierprime/CourierPrime-Bold.ttf": "ff1f38786c849d1c41fa8e447960abdb2bd75fdfb0cfcdeb524fad65a5af3638",
    "courierprime/OFL.txt": "9a755af092b494944c99f471be6fddd19b006a448fefdc4717e4ee0aa09a97b0",
    "bebasneue/BebasNeue-Regular.ttf": "08e4623805102d819f58601e46e345648846075e363b2ceb23313c2d1c83ec73",
    "bebasneue/OFL.txt": "72082f6cb4d04be2ecf7cc7d9e1e7d73787f0af8a5a278a47cade70c16b78341",
    "nunito/Nunito[wght].ttf": "bb55a5ca5c2042335b3991af27c4d0705d0ef41cac6164ac737fd8f2a1e85207",
    "nunito/OFL.txt": "580df76c95a1ec5ab878ceb25bb3d85c6a076804e9c970c8c6972aea775fdf65",
    "fraunces/Fraunces[SOFT,WONK,opsz,wght].ttf": "177ff6c0f14e5550a3c624247cd1189611d4eb65d000b14944c63d967958abbb",
    "fraunces/OFL.txt": "bdf4c22802eaf804f998195871c6b8938aac2ac14b2d78a8bd66a6f1eced833b",
    "poppins/Poppins-Medium.ttf": "90373e7d838d32468438fc3e152dca0bdb12edcab99ea639f158790b1ba1fd05",
    "poppins/Poppins-Bold.ttf": "983676516167748b74de6f4771fb384c664fd913acb8b471122ecacf5da5ea6c",
    "poppins/OFL.txt": "6be04893d770899a015649c7aa3b582f871b272f8747a92b78b17c3e5c8b2573",
    "arvo/Arvo-Bold.ttf": "6239b2edee762db0ab99343137c9ba15ae81fc843da2e76a0a395781748cc21f",
    "arvo/OFL.txt": "359671bf16c00cae69cb66d041296b2adc7a4becd73a463cb8c5e101d97c7986",
    "barlowcondensed/BarlowCondensed-Bold.ttf": "e476562ec9c1e16cf16475895b511f08c804f438cc9a9f80a44ea50a0eeb5b65",
    "barlowcondensed/OFL.txt": "186d750eb496a4c17a76385f82be6aea2ac1cf2de074a811d63786cf374ea73f",
    "dmserifdisplay/DMSerifDisplay-Regular.ttf": "8cc3643535edf039aa5d95440a8542735e9197e4f4b8d9303e980fefbf5ab616",
    "dmserifdisplay/OFL.txt": "a3e5cdd67d4571dd0a24fcc968de0efde7ae97ef752daf0906e4767619dd7231",
    "pressstart2p/PressStart2P-Regular.ttf": "034c77f1f05ec89421e4a63f0e3a4ca1ecf852cc6d2bf611f126f275728e017d",
    "pressstart2p/OFL.txt": "705960c3281a5765ecc0b59bd4ed7ca59eed165748076bc2fc3e8fdbfeb944b0",
    "ibmplexmono/IBMPlexMono-SemiBold.ttf": "d3c38e55c78f5b0f28009fddba4834ec503278936a5986032424c9bd2d23aa46",
    "ibmplexmono/OFL.txt": "7e6b2818edbd8f6a01ae80641cc8f16a51080d08fb4e532be3a0b6f74adb07da",
}
# Lucide's line icons, the npm package lucide-static: the SHA-256 of its tarball, and how many icons it holds; ISC
CUTROOM_LUCIDE_VERSION = "1.76.0"
CUTROOM_LUCIDE_SHA256 = "9f8829afe37dc13c381c6e7eeeae21a1d639781cd51a4994b2944d7f24e6b1c2"
CUTROOM_LUCIDE_ICONS = 2404
# Natural Earth at its release tag of github.com/nvkelso/natural-earth-vector: the SHA-256 of the release's
# LICENSE.md and of each GeoJSON layer the map style is converted from, by its name under geojson/; public domain
CUTROOM_NATURAL_EARTH_VERSION = "5.1.2"
CUTROOM_NATURAL_EARTH_LICENSE_SHA256 = "2631b5b39b6d1acc56de75235109b5af2dbb4b0ac5a127b6f06185977247fd4b"
CUTROOM_NATURAL_EARTH = {
    "ne_50m_land": "e874b27a51d146452be360cafb3cc50c86001074a67d534113e6534682f9826b",
    "ne_10m_land": "1ac90796408bc6ad6911d69448485d3c4dbf2190370080368a09976e1c9f7416",
    "ne_50m_admin_0_countries": "3e458fc036ad0a66411f2c1e6cac49c5d7bfb81cb1123bc513b22511a2b7fdeb",
    "ne_10m_admin_0_countries": "239eec57ac17f100a11e2536cffc56752c318b50ae765b0918ff7aab4ce8f255",
    "ne_10m_admin_1_states_provinces": "22d0e3ad85eb3e27f17cabf8ba2d50e554fbc27a87796ff891d958185da62fb5",
    "ne_50m_lakes": "d350b75978b26fe839b797c2c529b2fb8f47fb3983c03f4964e36d5df9378a52",
    "ne_10m_lakes": "2d036f53dedec578001c5c30c2959ee7d4eebc1306900fa4367c49929ec8f2d9",
    "ne_50m_rivers_lake_centerlines": "f286e0ce978fde999ca2d7a78c764be08542e19b63cded52b05c12d5173ccc51",
    "ne_10m_rivers_lake_centerlines": "bb854a900ecbd3b408df46d5e16e3e0f974ba55993f9d8b5c26e855273c0905a",
    "ne_50m_geography_marine_polys": "6fe58083e0cc5c7fad9e396970e28a8580bbd8770cfa4d1d7b5a34423e912f97",
    "ne_10m_geography_regions_points": "25821b530966e62756faebf53699f12bf73550f8228aa4bbdf3e4132dd7cf806",
    "ne_10m_populated_places_simple": "fd3fa867a320cbd5c5b6bb5bc550afeec2939fb2cef688e508007282a55ac42f",
}
# The modules of scorekit that turn downloaded recordings into the instruments `cutroom score` plays, all the image's
# step for them runs (`with_score_instruments`); the recordings' own pins are in `cutroom/instruments.lock`
SCORE_CONVERTER = ("__init__.py", "convert.py", "dsp.py", "recordings.py", "soundfont.py")
# The HyperFrames session's parts that are pinned (`hyperframes_image`, `hyperframes/install.sh`): Node.js's
# Linux build with the hash nodejs.org's SHASUMS256.txt lists for it, and Chrome for Testing, which the live
# preview opens in, with the SHA-256 of its chrome-linux64.zip
HYPERFRAMES_NODE_VERSION = "22.23.5"
HYPERFRAMES_NODE_SHA256 = "cdeb8670a0c81f51b4dc4ac61919f9b1ad917b304bf8221eb939570663d240f8"
HYPERFRAMES_CHROME_VERSION = "158.0.8127.88"
HYPERFRAMES_CHROME_SHA256 = "59e3b43f8b3aaa292238fbdcfb36a93127debd53e212510dcdc2cc8812b4b57e"
# The HyperFrames CLI is the one part that is not pinned: an image is built with the newest release of the
# npm package `hyperframes` (`hyperframes_release`), and this is the release it is built with where the
# registry does not answer, the one these files were written and proven against
HYPERFRAMES_RELEASE = "0.9.97"
HYPERFRAMES_REGISTRY = "https://registry.npmjs.org"
# The release every HyperFrames session is held on, read from the environment of whoever defines the image (the
# control plane, or the shell `selkies-modal` runs in): a version such as 0.9.97, or `built` for the image's own.
# Unset, which is how a deployment starts, a session follows upstream (hyperframes/release.sh)
HYPERFRAMES_HELD = os.environ.get("MOODY_HYPERFRAMES_VERSION", "")
# v2, which the Cut Room and HyperFrames keep a video's versions with (`with_v2`, `v2/install.sh`): the commit of
# github.com/agentnativeinc/v2 it is built from, its tag v0.11.3 (MIT), and the Go that builds it, with the
# SHA-256 go.dev lists for go<version>.linux-amd64.tar.gz. Its page is built with HyperFrames' Node.js pin
V2_COMMIT = "66a323be7a4f3afea20e4d14f3dd99b68d5aea07"
V2_GO_VERSION = "1.26.11"
V2_GO_SHA256 = "9849f4e04ee35303714e34fbc3ac8ab44ea3e448a95aa182f91e3b9b79c710ec"
# The Unreal session's GitHub client: Desktop Plus, a fork of GitHub Desktop kept current with it
# that publishes Linux packages; its Debian package and the SHA-256 its GitHub release lists for it
DESKTOP_PLUS_VERSION = "3.6.12.0"
DESKTOP_PLUS_SHA256 = "91ac51e9f338ea4a6d8aa41ddbf547d7437eabc8bb8750955a9a10b8f8a23d87"
# emscripten's SDK, which Unreal's web platform packages a project with (`unreal/web_publish.py`): the one release
# the editor accepts, which must equal `MainVersion` in /opt/unreal/Engine/Platforms/Wasm/Config/Wasm_SDK.json (its
# Min and Max allow no other); the commit of github.com/emscripten-core/emsdk that release's tag names; and where a
# session has it, as `WASM_EMSDK_ROOT`, which the engine reads first
EMSDK_VERSION = "6.0.10"
EMSDK_COMMIT = "a2b92777574c2feda07994cd4f1079a3dfc151f8"
EMSDK_ROOT = "/opt/emsdk"
# The archives emsdk unpacks for that release on Linux x86-64, which it downloads unchecked: each by the name emsdk
# keeps it under, where it is published (emsdk's manifest and `emscripten-releases-tags.json` at `EMSDK_COMMIT`), and
# its SHA-256, taken from the file itself as the pin was written since the publisher lists none
EMSDK_STORE = "https://storage.googleapis.com/webassembly/emscripten-releases-builds"
EMSDK_RELEASE = "666337b525e673e769121856d175f6f52b8ead64"
EMSDK_ARCHIVES = (
    (
        "node-v24.19.0-linux-x64.tar.xz",
        f"{EMSDK_STORE}/deps/node-v24.19.0-linux-x64.tar.xz",
        "14b342e71204f811bde6153be8e04b62aef63c236fef92b55f9c83154b409647",
    ),
    (
        f"{EMSDK_RELEASE}-wasm-binaries.tar.xz",
        f"{EMSDK_STORE}/linux/{EMSDK_RELEASE}/wasm-binaries.tar.xz",
        "a51dd2829bdf725d268974728e032533b106ea01cb482a62288ec12627a7abbe",
    ),
)
# Where the image keeps the Brotli siblings compressed as it is built, which a publish takes by the SHA-1 their names
# give, as `SELKIES_MODAL_UNREAL_BROTLI`; and the editor's prebuilt web game, the one file compressed there
WEB_BROTLI_ROOT = "/opt/unreal-web/brotli"
WEB_GAME = "Engine/Binaries/Wasm/UnrealGame-Wasm-Shipping.wasm"
# Epic's development images, and where the editor is in them and in a session
UNREAL_ENGINE_IMAGE = "ghcr.io/epicgames/unreal-engine"
UNREAL_ENGINE_SOURCE = "/home/ue4/UnrealEngine"
UNREAL_ROOT = "/opt/unreal"
# The folder of the workspace Volume that keeps Epic's Linux downloads of the editor, which every Unreal
# session's image is unpacked from (`editor_layer`), and the name Epic gives them
UNREAL_EDITOR_FOLDER = "shared/unreal"
# Where the Volume keeps the store of pre-built game templates, a folder per engine (unreal/templates.py), and where
# the Unreal image has it
UNREAL_TEMPLATE_FOLDER = "shared/unreal/templates"
UNREAL_TEMPLATE_STORE = "/opt/unreal-templates"
# Where the image packages Moody's engine plugin, among the editor's own plugins (`headless_plugin_layer`)
UNREAL_PLUGIN_ROOT = f"{UNREAL_ROOT}/Engine/Plugins/Moody/UnrealHeadlessMCP"
UNREAL_EDITOR_ARCHIVE = re.compile(r"Linux_Unreal_Engine_[0-9A-Za-z._-]+\.zip")
# The words of a download's tag that make it a pre-release, which its version's release outranks (`editor_archive_rank`)
UNREAL_PRERELEASE_TAG = re.compile(r"preview|(?<![a-z])rc(?![a-z])|beta|alpha|early", re.IGNORECASE)

PORT = 8080
WORKSPACE = "/home/ubuntu/workspace"
TOKENS_FILE = "/tmp/selkies-modal/tokens.json"
ACTIVITY_FILE = "/tmp/selkies-modal/activity"
PID_FILE = "/tmp/selkies-modal/pid"
# What the session last measured of its own clock (session.sh), which reading does not count as use (`session_clock`)
CLOCK_FILE = "/tmp/selkies-modal/clock"
# How long past its lifetime Modal lets a Sandbox run: session.sh ends it at the lifetime, after its
# applications have kept their work, and Modal's own timeout, which kills it with nothing kept, is only
# the backstop for a session that could not end itself
LIFETIME_GRACE_SECONDS = 600
# The longest Modal lets a Sandbox live
MODAL_LONGEST_SECONDS = 24 * 3600
# How long listing a session's project files (`projects`) or describing its Unreal projects (`unreal_projects`) may
# take; the quick listing takes seconds
PROJECTS_SECONDS = 180
BLENDER_SPOOL = "/tmp/selkies-modal/blender"
SHARE = "/usr/local/share/selkies-modal"
# FilmCraft's and PhotoCraft's control channels, which each binds on the Sandbox's loopback only
FILMCRAFT_CONTROL_PORT = 9876
PHOTOCRAFT_CONTROL_PORT = 7878
# SoundCraft's control channel, loopback only as well; it takes no token (`soundcraft_call`)
SOUNDCRAFT_CONTROL_PORT = 7801
# The TCP port a session's TURN relay listens on (webrtc/turnserver.sh), exposed with `tcp_ports`
TURN_PORT = 3478
# The Unreal view, the Unreal session's second page beside the desktop (unreal/view/view.sh)
UNREAL_VIEW_PORT = 8090
# Where the Unreal view's signalling server serves the player page on loopback, behind the view's gateway
UNREAL_PLAYER_PORT = 8091
# The player's own settings on the view's link: it disconnects a viewer who has not touched the stream for
# ten minutes (Epic's frontend reads `TimeoutIfIdle` and `AFKTimeout` from the page's address), which ends
# the view gateway's marking of the session as in use (unreal/view/gateway.py)
UNREAL_VIEW_SETTINGS = "TimeoutIfIdle=true&AFKTimeout=600"
# The file the launcher writes the TURN relay's public HOST:PORT to, which the signalling server waits for
UNREAL_TURN_ADDRESS = "/tmp/selkies-modal/unreal/turn-address"
# The Unreal view's player: Node.js at the version Epic's release names (its NODE_VERSION), and Epic's Pixel
# Streaming infrastructure at the release nearest the editor's version (no UE5.9 branch is published yet), each
# with the SHA-256 of the archive (nodejs.org's SHASUMS256.txt for Node; measured for the release)
UNREAL_NODE_VERSION = "v22.14.0"
UNREAL_NODE_SHA256 = "9d942932535988091034dc94cc5f42b6dc8784d6366df3a36c4c9ccb3996f0c2"
PIXEL_STREAMING_RELEASE = "UE5.8-0.1.0"
PIXEL_STREAMING_SHA256 = "b92e9d7e5a0ea92e13c8504f83e935673858f7c3f12ea15d15c6b4817aedfab8"
# Where an Unreal session's clone of its repository says how far it is (unreal/clone.py)
UNREAL_CLONE_STATUS = "/tmp/selkies-modal/unreal-clone.json"

# CADCraft's, on loopback as well
CADCRAFT_CONTROL_PORT = 9878

# VectorCraft's control channel, on the Sandbox's loopback only as well, and the file that says the
# session has brought the project's documents back (vectorcraft/resume.sh)
VECTORCRAFT_CONTROL_PORT = 7979
VECTORCRAFT_READY_FILE = "/tmp/selkies-modal/vectorcraft-ready"

# LightCraft's, loopback only as theirs are, and the port its own documentation uses
LIGHTCRAFT_CONTROL_PORT = 7980

# Where every engine's image keeps the studio's Python (`with_studio_python`)
STUDIO_ROOT = "/opt/studio"

# Where the Cut Room is installed in its image, and the log of its commands, a file no screen shows
CUTROOM_ROOT = "/opt/cutroom"
# Where the agent's workspace (the Cut Room's image) holds the skills Moody takes from other repositories, the
# folder its overlays name to the agent (`WORKSPACE_SKILLS` in moody/control/definitions.py), and the npm packages
# their recipes require, which `NODE_PATH` names (`with_skills`)
SKILLS_ROOT = "/opt/moody-skills"
SKILLS_NODE = "/opt/moody-skills-node"
# Where the workspace holds the walkable-worlds kit, the folder a world starts as a copy of, which the skill's
# starter.md names to the agent (`with_world_kit`)
WORLD_KIT = "/opt/moody-worlds/kit"
# Where the workspace holds Moody's Blood kit, `blood/` as it stands, with its `moody-blood` commands, which the
# blood skill names to the agent (`with_blood`). The compiler's pin is `blood/blood.lock`
BLOOD_KIT = "/opt/moody-blood"
# Where the workspace holds Moody's part of Bloodshot, `bloodshot/` as it stands, with its `moody-bloodshot` command
# (`with_bloodshot`). The engine's pins are `bloodshot/bloodshot.lock`
BLOODSHOT_KIT = "/opt/moody-bloodshot"
# Where the workspace holds Moody's part of Retina, `retina/` as it stands, with its `moody-retina` command
# (`with_retina`). The engine's pins are `retina/retina.lock`
RETINA_KIT = "/opt/moody-retina"
# Where the workspace holds `sound/` as it stands, with its `moody-sound` command and the page kit built into it
# (`with_sound`), and the modules its instruments are made and measured with, the one part of it the index stands on.
# The libraries' pins are `sound/sound.lock`
SOUND_KIT = "/opt/moody-sound"
SOUND_CORE = ("__init__.py", "cli.py", "control.py", "mapping.py", "media.py", "commands/__init__.py")
SOUND_TESTS = ("test_libraries_played.py", "test_cinema_made.py")
CUTROOM_LOG = "/tmp/selkies-modal/cutroom.log"

# Where HyperFrames is installed in its image, and the log of its commands and its session's update, a file no
# screen shows
HYPERFRAMES_ROOT = "/opt/hyperframes"
HYPERFRAMES_LOG = "/tmp/selkies-modal/hyperframes.log"

# What the session is, whoever starts it. Modal terminates TLS and its connect
# token guards the address, so Selkies serves plain HTTP with no login of its
# own beside the session token. WebRTC has no UDP path through Modal's proxy,
# so the transport is not offered and no TURN server is started for it.
SESSION_ENV = {
    "SELKIES_ENABLE_HTTPS": "false",
    "SELKIES_ENABLE_BASIC_AUTH": "false",
    "SELKIES_MODE": "websockets",
    "SELKIES_ENABLE_DUAL_MODE": "false",
    "SELKIES_WM": "true",
    "SELKIES_APP_RESTART": "true",
    "SELKIES_TOKENS_FILE": TOKENS_FILE,
    "SELKIES_MODAL_ACTIVITY_FILE": ACTIVITY_FILE,
    "SELKIES_MODAL_PID_FILE": PID_FILE,
    "SELKIES_MODAL_CLOCK_FILE": CLOCK_FILE,
    "SELKIES_MODAL_WORKSPACE": WORKSPACE,
    # Where the page's uploads land and its downloads come from: the directory that outlives the
    # Sandbox, where the server's own default is the desktop of a home that does not
    "SELKIES_FILE_MANAGER_PATH": WORKSPACE,
}

# What each application's session adds to it.
APP_ENV = {
    "blender": {
        "SELKIES_MODAL_APP": "blender",
        "SELKIES_MODAL_BLENDER_SPOOL": BLENDER_SPOOL,
        # Blender's preferences, add-ons, and extensions, and its auto-saves and last scene, on
        # the Volume with the work they belong to
        "BLENDER_USER_RESOURCES": f"{WORKSPACE}/.blender",
        "SELKIES_MODAL_BLENDER_RECOVERY": f"{WORKSPACE}/.blender/autosave",
    },
    "nuke": {
        "SELKIES_MODAL_APP": "nuke",
        # Nuke's settings, and the sign-in Foundry's login license keeps, kept in the workspace
        # (session.sh)
        "SELKIES_MODAL_PERSIST": ".nuke .local/share/Foundry FoundryLicensing",
        "NUKE_PATH": f"{SHARE}/nuke",
        # The desktop, whose taskbar keeps Nuke, Firefox, and the setup's windows in reach
        "SELKIES_DESKTOP": "true",
    },
    "filmcraft": {
        "SELKIES_MODAL_APP": "filmcraft",
        # The control channel; its token is the session's own (start_session)
        "FILMCRAFT_CONTROL_PORT": str(FILMCRAFT_CONTROL_PORT),
        # The window draws through Mesa's Vulkan in software (lavapipe) on every machine: a
        # Sandbox has no render node, so NVIDIA's Vulkan cannot present into the display and
        # OpenGL is Mesa's software rasterizer too. Vulkan is still what reaches the GPU where
        # there is one, for the export renderer, beside NVDEC and NVENC; OpenGL is left out.
        "WGPU_BACKEND": "vulkan",
    },
    "photocraft": {
        "SELKIES_MODAL_APP": "photocraft",
        # The control channel; its token is the session's own (start_session)
        "PHOTOCRAFT_CONTROL_PORT": str(PHOTOCRAFT_CONTROL_PORT),
    },
    "soundcraft": {
        "SELKIES_MODAL_APP": "soundcraft",
        # The control channel, which SoundCraft itself reads the port of
        "SOUNDCRAFT_CONTROL_PORT": str(SOUNDCRAFT_CONTROL_PORT),
    },
    "unreal": {
        "SELKIES_MODAL_APP": "unreal",
        # The desktop, whose taskbar keeps the GitHub client, Firefox, and Blender in reach
        "SELKIES_DESKTOP": "true",
        # Modal mounts NVIDIA's graphics libraries only with this, and the editor renders through
        # them (Vulkan, off screen)
        "NVIDIA_DRIVER_CAPABILITIES": "all",
        # The GitHub client's settings and sign-in (the keyring it keeps its token in) and Git's own
        # settings, kept in the workspace (session.sh; unreal/github.sh names the client's folder). Firefox's
        # profile is not: Firefox refuses a profile on the workspace Volume ("cannot be loaded")
        "SELKIES_MODAL_PERSIST": ".desktop-plus .local/share/keyrings .config/git",
        "SELKIES_MODAL_UNREAL_VIEW_PORT": str(UNREAL_VIEW_PORT),
        "SELKIES_MODAL_UNREAL_PLAYER_PORT": str(UNREAL_PLAYER_PORT),
        "SELKIES_MODAL_UNREAL_CLONE_STATUS": UNREAL_CLONE_STATUS,
        # Blender beside the editor, as the blender app keeps it, so the editor's Send to Blender
        # reaches its spool
        "SELKIES_MODAL_BLENDER_SPOOL": BLENDER_SPOOL,
        "BLENDER_USER_RESOURCES": f"{WORKSPACE}/.blender",
        "SELKIES_MODAL_BLENDER_RECOVERY": f"{WORKSPACE}/.blender/autosave",
    },
    "cadcraft": {
        "SELKIES_MODAL_APP": "cadcraft",
        # The control channel; CADCraft makes its token itself as it starts (cadcraft/control.sh)
        "CADCRAFT_CONTROL_PORT": str(CADCRAFT_CONTROL_PORT),
        # Mesa's Vulkan in software (lavapipe), as FilmCraft draws: a Sandbox has no render node
        # with or without a GPU, and a drawing is 2D lines the CPU rasterizes at the display's rate
        "WGPU_BACKEND": "vulkan",
    },
    "vectorcraft": {
        "SELKIES_MODAL_APP": "vectorcraft",
        # The control channel; the token a release with a sign-in takes is the session's own (start_session)
        "VECTORCRAFT_CONTROL_PORT": str(VECTORCRAFT_CONTROL_PORT),
        "SELKIES_MODAL_VECTORCRAFT_READY": VECTORCRAFT_READY_FILE,
    },
    "lightcraft": {
        "SELKIES_MODAL_APP": "lightcraft",
        # The control channel, which takes no token: loopback is what guards it (lightcraft/autostart)
        "LIGHTCRAFT_CONTROL_PORT": str(LIGHTCRAFT_CONTROL_PORT),
        # As FilmCraft: the window draws through Mesa's Vulkan in software on every machine, and
        # Vulkan is what reaches a GPU where there is one, for the develop pipeline. Without one
        # LightCraft develops on the CPU, having found only a software adapter. OpenGL is left
        # out: its window was no quicker than the spread between runs on the machine without a
        # GPU, and on a GPU machine LightCraft's kernels fail to build on NVIDIA's OpenGL.
        "WGPU_BACKEND": "vulkan",
    },
    "cutroom": {
        "SELKIES_MODAL_APP": "cutroom",
        # Where every `cutroom` command writes what it ran and printed, for whoever looks into a session
        "CUTROOM_LOG": CUTROOM_LOG,
    },
    "hyperframes": {
        "SELKIES_MODAL_APP": "hyperframes",
        "HYPERFRAMES_LOG": HYPERFRAMES_LOG,
        # The CLI reports its use to its makers unless told not to; a person's session reports nothing
        "HYPERFRAMES_NO_TELEMETRY": "1",
        # Which release runs is the session's own to settle (hyperframes/release.sh), so the CLI neither offers
        # another nor installs skills into the home; the release's skills are at HYPERFRAMES_ROOT/skills
        "HYPERFRAMES_NO_UPDATE_CHECK": "1",
        "HYPERFRAMES_SKIP_SKILLS": "1",
        # Set only where a deployment holds its sessions on one release (HYPERFRAMES_HELD)
        **({"MOODY_HYPERFRAMES_VERSION": HYPERFRAMES_HELD} if HYPERFRAMES_HELD else {}),
    },
}
APPS = tuple(APP_ENV)


def say(message: str) -> None:
    """Print progress to stderr, which leaves stdout to what a command returns."""
    print(f"selkies-modal: {message}", file=sys.stderr, flush=True)


def blender_install() -> tuple[str, str]:
    """The Dockerfile steps that put Blender and the idle counter's reader on the base image.

    One layer, which the Blender session, the Unreal session, and the Cut
    Room's image (the agent's workspace) all start with, so each takes the one
    already built from Modal's cache. The base image has every library Blender
    links, with a window or without one.
    """
    series = BLENDER_VERSION.rsplit(".", 1)[0]
    archive = f"https://download.blender.org/release/Blender{series}/blender-{BLENDER_VERSION}-linux-x64.tar.xz"
    return (
        "RUN selkies-privileged-files run sh -c '"
        "apt-get update && apt-get install --no-install-recommends -y xprintidle && "
        "apt-get clean && rm -rf /var/lib/apt/lists/*'",
        f"RUN curl -fsSL -o /tmp/blender.tar.xz {archive} && "
        f"echo '{BLENDER_SHA256}  /tmp/blender.tar.xz' | sha256sum -c - && "
        "mkdir -p /opt/blender && tar -xJf /tmp/blender.tar.xz -C /opt/blender --strip-components=1 && "
        "rm -f /tmp/blender.tar.xz && ln -s /opt/blender/blender /usr/local/bin/blender",
    )


def session_image(app: str = "blender") -> modal.Image:
    """The base container with an application, the idle counter's reader, and this integration's scripts.

    Modal builds every layer as root whatever user an image names, while the base
    keeps its package database the session user's, so that `sudo apt-get` works
    inside a session. Package layers therefore go through
    `selkies-privileged-files run`, which runs them as that user under fakeroot
    the way an in-session install does.

    Blender is the release archive from blender.org, checked against the hash
    blender.org publishes for it. Nuke is not in the image at all: Foundry hands
    it out behind a login and a license its user accepts, so the session
    installs it into the workspace once that user has (`nuke/setup.sh`); the
    image carries what that takes, Firefox among it (`nuke/install-deps.sh`).
    FilmCraft, PhotoCraft, and SoundCraft are the Debian packages of their
    GitHub releases, each checked against the hash its release publishes
    (`craft/install.sh`), with what finds the session's project folder
    (`craft/project.sh`); FilmCraft and SoundCraft each add the client of their
    control channel (`filmcraft/control.sh`, `soundcraft/control.sh`), and
    SoundCraft the plug-ins it hosts (`with_plugins`). Unreal's
    is the desktop its editor runs beside, without the editor
    (`unreal_desktop`), or over the editor and the SDK that packages its
    projects for the browser where the workspace keeps Epic's download
    (`editor_layer`, `emscripten_layer`); `unreal_image` is the same desktop
    with the editor of Epic's development image.
    The Cut Room's has no application at all (`cutroom_image`), and neither
    has HyperFrames', the one image whose main part follows its upstream
    instead of a pin (`hyperframes_image`); both keep versions with v2
    (`with_v2`), and both show the project's newest picture or video on their
    screen (`with_work_page`).
    """
    if app == "unreal":
        archive = unreal_editor_archive()
        base = (
            headless_plugin_layer(templates_layer(emscripten_layer(editor_layer(archive))))
            if archive
            else modal.Image.from_registry(BASE_IMAGE)
        )
        return with_session(unreal_desktop(base), app)
    if app == "cutroom":
        return with_session(cutroom_image(), app)
    if app == "hyperframes":
        return with_session(hyperframes_image(), app)
    if app in CRAFT_RELEASES:
        version, sha256 = CRAFT_RELEASES[app]
        base = modal.Image.from_registry(BASE_IMAGE)
        image = (
            (with_plugins(base) if app == "soundcraft" else base)
            .add_local_file(HERE / "craft" / "install.sh", f"{SHARE}/craft/install.sh", copy=True)
            .dockerfile_commands(f"RUN selkies-privileged-files run sh {SHARE}/craft/install.sh {app} {version} {sha256}")
            .add_local_file(HERE / "craft" / "project.sh", "/usr/local/bin/selkies-modal-project", copy=True)
            .add_local_file(HERE / app / "autostart", "/etc/xdg/openbox/autostart", copy=True)
        )
        if app == "filmcraft":
            image = image.add_local_file(HERE / "filmcraft" / "control.sh", "/usr/local/bin/selkies-modal-filmcraft", copy=True)
        if app == "photocraft":
            image = image.add_local_file(HERE / "photocraft" / "control.sh", "/usr/local/bin/selkies-modal-photocraft", copy=True)
        if app == "lightcraft":
            image = image.add_local_file(
                HERE / "lightcraft" / "control.sh", "/usr/local/bin/selkies-modal-lightcraft", copy=True
            ).add_local_file(HERE / "lightcraft" / "histogram.py", "/usr/local/bin/selkies-modal-histogram", copy=True)
        if app == "cadcraft":
            image = image.add_local_file(HERE / "cadcraft" / "control.sh", "/usr/local/bin/selkies-modal-cadcraft", copy=True)
            image = image.add_local_file(HERE / "cadcraft" / "keep.sh", "/usr/local/bin/selkies-modal-cadcraft-keep", copy=True)
        if app == "vectorcraft":
            # The client of its control channel, and what brings a project's documents back at start
            image = image.add_local_file(
                HERE / "vectorcraft" / "control.sh", "/usr/local/bin/selkies-modal-vectorcraft", copy=True
            ).add_local_file(HERE / "vectorcraft" / "resume.sh", "/usr/local/bin/selkies-modal-vectorcraft-resume", copy=True)
        if app == "soundcraft":
            image = image.add_local_file(HERE / "soundcraft" / "control.sh", "/usr/local/bin/selkies-modal-soundcraft", copy=True)
    elif app == "nuke":
        image = (
            modal.Image.from_registry(BASE_IMAGE)
            # Not under /tmp: a file copied there leaves the directory root's alone
            .add_local_file(HERE / "nuke" / "install-deps.sh", f"{SHARE}/nuke/install-deps.sh", copy=True)
            .dockerfile_commands(f"RUN selkies-privileged-files run sh {SHARE}/nuke/install-deps.sh")
            .add_local_file(HERE / "nuke" / "firefox-policies.json", "/etc/firefox/policies/policies.json", copy=True)
            .add_local_file(HERE / "nuke" / "autostart", "/etc/xdg/openbox/autostart", copy=True)
            .add_local_file(HERE / "nuke" / "rc.xml", "/etc/xdg/openbox/rc.xml", copy=True)
            .add_local_file(HERE / "nuke" / "setup.sh", "/usr/local/bin/selkies-modal-nuke", copy=True)
            .add_local_file(HERE / "nuke" / "nuke.desktop", "/usr/local/share/applications/nuke.desktop", copy=True)
            .add_local_file(HERE / "nuke" / "nuke-run.sh", "/usr/local/bin/nuke-run", copy=True)
            .add_local_file(HERE / "nuke" / "menu.py", f"{SHARE}/nuke/menu.py", copy=True)
            .add_local_file(HERE / "nuke" / "init.py", f"{SHARE}/nuke/init.py", copy=True)
        )
    else:
        image = (
            modal.Image.from_registry(BASE_IMAGE)
            .dockerfile_commands(*blender_install())
            .add_local_file(HERE / "blender" / "autostart", "/etc/xdg/openbox/autostart", copy=True)
            .add_local_file(HERE / "blender" / "session.py", f"{SHARE}/blender-session.py", copy=True)
            .add_local_file(HERE / "blender" / "run-python.sh", "/usr/local/bin/selkies-modal-blender", copy=True)
        )
        image = with_blender_tools(image)
    return with_session(image, app)


def with_blender_tools(image: modal.Image) -> modal.Image:
    """`image`, which holds Blender, with Moody's Blender tools: the commands an agent runs and the parts that run in Blender.

    The same files on every image that has them (the Blender app's, the Unreal
    desktop's, and the Cut Room's), with the finish they share with Unreal's
    tools (`render_kit.py`).
    """
    image = image.add_local_file(HERE / "render_kit.py", f"{SHARE}/render_kit.py", copy=True)
    for name in BLENDER_PARTS:
        image = image.add_local_file(HERE / "blender" / name, f"{SHARE}/blender/{name}", copy=True)
    for name, command in BLENDER_COMMANDS.items():
        image = image.add_local_file(HERE / "blender" / name, f"/usr/local/bin/{command}", copy=True)
    return image


def with_session(image: modal.Image, app: str) -> modal.Image:
    """`image` with what every session runs on: the studio's Python, its main process, its command runners, the
    listing of every app's project files, and its environment.

    The listing (`project_index.py`) is installed as the command
    `selkies-modal-projects` and, from the same file, where a describer such
    as Unreal's imports it. These are the last layers of every session image, so a change to them
    rebuilds only themselves, never the application under them. The studio's
    Python comes first among them, since it changes least, and on the Cut
    Room's image the proof that its skills run on that Python follows it
    (`with_skills_proven`), then the walkable-worlds kit with its own proof
    (`with_world_kit`), then Blood and its kit with theirs (`with_blood`), then
    Bloodshot and its kit with theirs (`with_bloodshot`), then Retina and its
    kit with theirs (`with_retina`), then the sound kit with its instruments
    (`with_sound`).
    """
    image = with_studio_python(image)
    if app == "cutroom":
        image = with_sound(with_retina(with_bloodshot(with_blood(with_world_kit(with_skills_proven(image))))))
    return (
        image.add_local_file(HERE / "session.sh", "/usr/local/bin/selkies-modal-session", copy=True)
        .add_local_file(HERE / "run.sh", "/usr/local/bin/selkies-modal-run", copy=True)
        .add_local_file(HERE / "job.sh", "/usr/local/bin/selkies-modal-job", copy=True)
        # Every application's work kept as the session ends, and reopened as the next starts (keep.sh), in
        # the project folder, which every session image can name, Blender's and Nuke's among them
        .add_local_file(HERE / "keep.sh", "/usr/local/bin/selkies-modal-keep", copy=True)
        # treg's catalog and tools through Moody's connector relay, which a machine Moody started is pointed at
        # (TREG_URL, TREG_TOKEN); Moody's own client, taking the commands of treg's CLI (relay/treg.py)
        .add_local_file(HERE / "relay" / "treg.py", "/usr/local/bin/treg", copy=True)
        # The machine's own proxy, which every program's HTTPS goes through where Moody started the machine with its
        # relay: a connected service's requests go to the relay, every other host's are tunneled (relay/proxy.py)
        .add_local_file(HERE / "relay" / "proxy.py", "/usr/local/bin/selkies-modal-proxy", copy=True)
        # A link a person pasted, a Drive share link among them, downloaded as the file it points at (download.py)
        .add_local_file(HERE / "download.py", "/usr/local/bin/selkies-modal-download", copy=True)
        .add_local_file(HERE / "craft" / "project.sh", "/usr/local/bin/selkies-modal-project", copy=True)
        .add_local_file(HERE / "project_index.py", "/usr/local/bin/selkies-modal-projects", copy=True)
        .add_local_file(HERE / "project_index.py", f"{SHARE}/project_index.py", copy=True)
        .env({**SESSION_ENV, **APP_ENV[app]})
        .entrypoint([])
    )


def with_studio_python(image: modal.Image) -> modal.Image:
    """`image` with the studio's Python: one environment every engine carries, first on PATH.

    A script a project brings from another session (a transcription, a cut by
    code, a chart, a DXF, a deck) reaches for the same few dozen packages
    whatever engine it lands on, and the base image's Python has none of them
    and no pip. So every image carries a virtual environment at
    `STUDIO_ROOT/venv` with the wheels `studio/python.lock` names, each checked
    against its hash (`studio/install.sh` documents each step; `studio/python.in`
    ranks the packages and says what is left out), and its `bin` comes first
    on PATH, so `python3` and `pip` in a session are that environment. It is
    the session user's: a package added with `pip install` lasts as long as
    the session, and so is `STUDIO_ROOT/cache`, where a model a package fetches
    (faster-whisper's, from Hugging Face) and pip's downloads go, since the
    home a session runs with is not always one it can write. MoviePy runs the
    base image's FFmpeg, which has every filter the Cut Room proves, rather
    than the copy its wheel brings.

    An application's own Python is untouched: Blender runs its bundled one, and
    the Cut Room's scripts run in its own environment at the versions they were
    settled on (`cutroom_tools`). The build fails unless every package imports.
    """
    studio = HERE / "studio"
    install = f"sh {SHARE}/studio/install.sh"
    return (
        image.add_local_file(studio / "install.sh", f"{SHARE}/studio/install.sh", copy=True)
        .dockerfile_commands(f"RUN selkies-privileged-files run {install} packages")
        .add_local_file(studio / "python.lock", f"{SHARE}/studio/python.lock", copy=True)
        .dockerfile_commands(
            f"RUN {install} python {SHARE}/studio/python.lock",
            f'ENV PATH="{STUDIO_ROOT}/venv/bin:${{PATH}}" IMAGEIO_FFMPEG_EXE=ffmpeg PIP_DISABLE_PIP_VERSION_CHECK=1 '
            f"HF_HOME={STUDIO_ROOT}/cache/huggingface PIP_CACHE_DIR={STUDIO_ROOT}/cache/pip",
            f"RUN {install} verify",
        )
    )


# The image step that removes the terminal emulator a lower layer installed, and fails where one is still found
WITHOUT_TERMINAL = "RUN selkies-privileged-files run apt-get purge -y xterm && ! command -v xterm uxterm x-terminal-emulator"


def with_work_page(image: modal.Image) -> modal.Image:
    """`image`, of an engine with no application, with what its screen shows and no terminal to show in its place.

    The session's one browser window (`hyperframes/kiosk.sh`), and the work
    page it goes back to, served by the session to itself (`work/work.py`,
    `work/page.html`), which the engine's autostart starts.

    The tools' package steps install a terminal emulator
    (`cutroom/install.sh`, `hyperframes/install.sh`), and `WITHOUT_TERMINAL`
    takes it out here, over them: every layer of an image is rebuilt when one under it changes, and
    under this one are the Cut Room's instruments, 1,327 recordings
    downloaded again each time their layer is made.
    """
    work = HERE / "work"
    return (
        image.dockerfile_commands(WITHOUT_TERMINAL)
        .add_local_file(HERE / "hyperframes" / "kiosk.sh", "/usr/local/bin/selkies-modal-kiosk", copy=True)
        .add_local_file(work / "work.py", "/usr/local/bin/selkies-modal-work", copy=True)
        .add_local_file(work / "page.html", f"{SHARE}/work/page.html", copy=True)
    )


def cutroom_image() -> modal.Image:
    """The Cut Room's image: the base container with what editing video by code takes, and no application.

    A Cut Room session is a machine an agent drives with shell commands, so
    the image is its tools at fixed paths (`cutroom/install.sh` documents each
    step):

    - **FFmpeg** is the base image's own, pinned by the base's digest. The
      build fails unless it has every filter and encoder the scripts call:
      libass's `subtitles`, Rubber Band, `loudnorm`, and x264 among them.
    - **Python.** A virtual environment at `CUTROOM_ROOT/venv` with the wheels
      `cutroom/python.lock` names, each checked against its hash: faster-whisper,
      NumPy, OpenCV, Pedalboard, Pillow, yt-dlp, and what the scripts import
      beside them. The lock is compiled from `cutroom/python.in` for the base
      image's Python.
    - **Fonts.** Inter and Archivo Black, each from its upstream at a pinned
      version and checksum, with the SIL Open Font License beside it.
    - **Models.** The two Whisper conversions the scripts load and the face
      detector, at pinned revisions and checksums, so a session fetches none.
    - **The code-film library.** The 630 styles `cutroom codefilm` draws from
      (recipes, C++ sources, and stills), at a pinned release and checksum
      with its MIT license beside it, and the clang that builds them.
    - **The scripts,** `cutroom/scripts`, at `CUTROOM_ROOT/scripts`, each run
      as `cutroom NAME` from any directory (`cutroom/run.sh`).
    - **The cinematic guide renderer**, compiled at build time from the
      Cut Room's C++ sources. It consumes plans validated by the same
      module as the control plane.
    - **v2,** for the versions of a cut and the page that shows them
      (`with_v2`), with the browser that page opens in: Chrome for Testing
      at HyperFrames' pin, shown as HyperFrames shows its preview
      (`hyperframes/kiosk.sh`).
    - **The work page** the session's screen shows (`with_work_page`).
    - **The motion styles' assets** (`with_motion_assets`): the fonts, line
      icons, and map data `cutroom motion` draws with, pinned and checked as
      the tools are.
    - **The score's instruments** (`with_score_instruments`): the recordings
      `cutroom score` plays, pinned and checked likewise.
    - **The sound libraries** (`with_sound_libraries`): the synthesizers,
      samplers, and effects `moody-sound` plays, pinned and checked likewise.
    - **The skills taken from upstream** (`with_skills`), since the agent's
      own workspace runs this image: their files at `SKILLS_ROOT`, and the
      programs and Node packages their recipes call; and, above the
      studio's Python, the walkable-worlds kit at `WORLD_KIT`
      (`with_world_kit`).
    - **Blender** (`blender_install`, the Blender app's own download) under the
      tools, and Moody's Blender tools over it (`with_blender_tools`), since
      the agent makes, converts, and glimpses 3D work on its workspace, a
      machine with no GPU and no display.

    The session's screen is the work page, the newest picture or video in the
    project folder (`cutroom/autostart`), until the versions page is put over
    it. The layers
    are ordered by how often they change: the tools (`cutroom_tools`), v2,
    the motion assets, the score's instruments, the sound libraries, the
    skills, then the small files and the scripts, so a changed script
    rebuilds a layer of kilobytes.
    """
    cutroom = HERE / "cutroom"
    return (
        with_work_page(with_blender_tools(with_skills(with_sound_libraries(with_score_instruments(with_motion_assets(with_v2(cutroom_tools())))))))
        .add_local_file(HERE / "craft" / "project.sh", "/usr/local/bin/selkies-modal-project", copy=True)
        .add_local_file(cutroom / "autostart", "/etc/xdg/openbox/autostart", copy=True)
        .add_local_file(cutroom / "run.sh", "/usr/local/bin/cutroom", copy=True)
        .add_local_dir(cutroom / "scripts", f"{CUTROOM_ROOT}/scripts", copy=True, ignore=["**/__pycache__"])
        .add_local_file(control_module("guide_plan.py"), f"{CUTROOM_ROOT}/lib/guide_plan.py", copy=True)
        .add_local_file(control_module("palettes.py"), f"{CUTROOM_ROOT}/lib/palettes.py", copy=True)
        .dockerfile_commands(f"RUN sh {SHARE}/cutroom/install.sh guide")
    )


def control_module(name: str) -> Path:
    """A module of the control plane that the Cut Room's scripts share, from the checkout or the deployed control plane.

    `guide_plan.py` is the schema of a gray-shape guide, and `palettes.py` is
    how a picture's colors and light are measured.

    Raises:
        FileNotFoundError: Neither place has it.
    """
    for path in (HERE.parent.parent / "moody" / "control" / name, HERE.parent / name):
        if path.is_file():
            return path
    raise FileNotFoundError(f"could not find the control plane's {name}")


def cutroom_fonts() -> str:
    """The Dockerfile step that installs Inter and Archivo Black, pinned and checked (`cutroom/install.sh fonts`)."""
    return (
        f"RUN sh {SHARE}/cutroom/install.sh fonts {CUTROOM_INTER_VERSION} {CUTROOM_INTER_SHA256} "
        f"{CUTROOM_ARCHIVO_BLACK_COMMIT} {CUTROOM_ARCHIVO_BLACK_SHA256} {CUTROOM_ARCHIVO_BLACK_LICENSE_SHA256}"
    )


def cutroom_tools() -> modal.Image:
    """The base container with the Cut Room's packages, Python environment, fonts, models, and browser: the heavy layers.

    They change only when a pin moves, so they are an image of their own
    under the scripts, and `verify` proves the Cut Room's own: it fails the
    build unless FFmpeg has what the scripts call and every package and model
    loads. Over them is the one part that is another engine's, Chrome for
    Testing with the libraries it links, installed by HyperFrames' steps at
    HyperFrames' pin (`hyperframes/install.sh`) so that one browser serves
    both; it is what the versions page of v2 opens in, and v2's own check
    proves it (`with_v2`).
    """
    cutroom = HERE / "cutroom"
    install = f"sh {SHARE}/cutroom/install.sh"
    chrome = f"sh {SHARE}/hyperframes/install.sh"
    return (
        modal.Image.from_registry(BASE_IMAGE)
        # First, so the layer is the one the Blender app already built
        .dockerfile_commands(*blender_install())
        .add_local_file(cutroom / "install.sh", f"{SHARE}/cutroom/install.sh", copy=True)
        .dockerfile_commands(f"RUN selkies-privileged-files run {install} packages")
        .add_local_file(cutroom / "python.lock", f"{SHARE}/cutroom/python.lock", copy=True)
        .dockerfile_commands(
            f"RUN {install} python {SHARE}/cutroom/python.lock",
            cutroom_fonts(),
            *(
                f"RUN {install} whisper {name} {revision} " + " ".join(f"{file}={sha256}" for file, sha256 in files.items())
                for name, (revision, files) in CUTROOM_WHISPER.items()
            ),
            f"RUN {install} yunet {CUTROOM_YUNET_REVISION} {CUTROOM_YUNET_SHA256} {CUTROOM_YUNET_LICENSE_SHA256}",
            f"RUN {install} codefilm {CUTROOM_CODE_FILM_VERSION} {CUTROOM_CODE_FILM_SHA256} "
            f"{CUTROOM_CODE_FILM_COMMIT} {CUTROOM_CODE_FILM_LICENSE_SHA256}",
            f"RUN {install} verify",
        )
        .add_local_file(HERE / "hyperframes" / "install.sh", f"{SHARE}/hyperframes/install.sh", copy=True)
        .dockerfile_commands(
            f"RUN selkies-privileged-files run {chrome} packages",
            f"RUN {chrome} chrome {HYPERFRAMES_CHROME_VERSION} {HYPERFRAMES_CHROME_SHA256}",
        )
    )


def with_motion_assets(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's tools and v2, with what its motion styles draw with: fonts, line icons, and map data.

    `cutroom motion` draws every style in code (the motionkit package of the
    scripts), and these are the parts it draws with, each where motionkit
    reads it when `MOTIONKIT_FONTS` and `MOTIONKIT_DATA` are unset, and each
    pinned and checked as the tools are (`cutroom/motion-assets.sh` documents
    every step):

    - **Fonts,** `CUTROOM_MOTION_FONTS`: IM Fell English, Caveat, Caveat
      Brush, Courier Prime, Bebas Neue, Nunito, Fraunces, Poppins, Arvo,
      Barlow Condensed, DM Serif Display, Press Start 2P, and IBM Plex Mono
      (a face for each look a style may want, `FONT_FILES` in
      `motionkit/core.py`), from github.com/google/fonts at
      the commit Archivo Black is taken at, each family with its license, in
      `/usr/share/fonts/truetype/<family>`.
    - **Icons,** Lucide's line icons at `CUTROOM_LUCIDE_VERSION`, the SVGs
      and their license, in `CUTROOM_ROOT/motion/icons`.
    - **Map data,** Natural Earth's GeoJSON layers at
      `CUTROOM_NATURAL_EARTH_VERSION`, converted as the image is built by
      the map style's own converter, `motionkit/naturalearth.py`, into the
      compact files it reads, in `CUTROOM_ROOT/motion/naturalearth`. The
      GeoJSON is removed in the step that converts it, so the image never
      carries its 88 MB.

    They are layers of their own over v2 and under the small files, so a pin
    moved here rebuilds neither the tools nor v2. The converter is added
    beside the map step, ahead of the scripts it belongs to, so a change to
    it rebuilds that step and the check after it, and the fonts and icons
    stay cached under them. The check fails the build unless fontconfig finds
    every family in its folder, every icon is there, and every layer the
    converter makes loads through the reader the map style uses, with
    features in it.
    """
    cutroom = HERE / "cutroom"
    install = f"sh {SHARE}/cutroom/motion-assets.sh"
    converter = f"{SHARE}/cutroom/naturalearth.py"
    fonts = " ".join(shlex.quote(f"{path}={sha256}") for path, sha256 in CUTROOM_MOTION_FONTS.items())
    layers = " ".join(f"{layer}={sha256}" for layer, sha256 in CUTROOM_NATURAL_EARTH.items())
    return (
        image.add_local_file(cutroom / "motion-assets.sh", f"{SHARE}/cutroom/motion-assets.sh", copy=True)
        .dockerfile_commands(
            f"RUN {install} fonts {CUTROOM_ARCHIVO_BLACK_COMMIT} {fonts}",
            f"RUN {install} icons {CUTROOM_LUCIDE_VERSION} {CUTROOM_LUCIDE_SHA256}",
        )
        .add_local_file(cutroom / "scripts" / "motionkit" / "naturalearth.py", converter, copy=True)
        .dockerfile_commands(
            f"RUN {install} map {CUTROOM_NATURAL_EARTH_VERSION} {CUTROOM_NATURAL_EARTH_LICENSE_SHA256} {converter} {layers}",
            f"RUN {install} verify {CUTROOM_LUCIDE_ICONS} {converter}",
        )
    )


def with_score_instruments(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's tools, v2, and motion assets, with the recorded instruments `cutroom score` plays.

    SoundCraft has a drum synth, a subtractive synth, and a sampler of one
    sample, so a piano or a string section in a session has to come from
    somewhere: these are recordings of real ones, each given on terms that
    allow finished music to be sold and the recordings to be passed on (CC0,
    CC BY, or MIT; the catalog with each source's author and license is
    `scorekit/recordings.py`).

    `cutroom/instruments.lock` names every file with its source's commit and
    its SHA-256, and is a file of its own because there are 1,327 of them.
    `cutroom/score-assets.sh` downloads and checks them, and scorekit's
    converter makes them the instruments in `CUTROOM_ROOT/instruments`, about
    560 MB, in one step that removes the 1.8 GB it downloaded. The check
    after it opens every file of every instrument.

    The step has beside it only the modules of scorekit it runs, ahead of the
    scripts they belong to: a change to one of them, or to the lock, makes
    the instruments anew, and a change to how a score is read, played, or
    mixed does not.
    """
    cutroom = HERE / "cutroom"
    shared = f"{SHARE}/cutroom"
    install = f"RUN sh {shared}/score-assets.sh"
    for module in SCORE_CONVERTER:
        image = image.add_local_file(cutroom / "scripts" / "scorekit" / module, f"{shared}/score/scorekit/{module}", copy=True)
    return (
        image.add_local_file(cutroom / "instruments.lock", f"{shared}/instruments.lock", copy=True)
        .add_local_file(cutroom / "score-assets.sh", f"{shared}/score-assets.sh", copy=True)
        .dockerfile_commands(
            f"{install} instruments {shared}/instruments.lock {shared}/score",
            f"{install} verify {shared}/score",
        )
    )


def with_sound_libraries(image: modal.Image, extent: str = "") -> modal.Image:
    """`image` with the sound libraries that are downloaded whole: VST3 plug-ins with their patches, each at its pin.

    Surge XT, Cardinal, sfizz, OB-Xf, Dexed, and CHOW Tape Model from their
    releases, checked against `sound/sound.lock`, and Dragonfly Reverb and LSP
    Plugins from the distribution (`sound/install.sh` documents each step).
    All are programs of their own under their own licenses, which are kept in
    `/opt/sound/licenses`, and `/opt/sound/SOURCES.md` says where the source
    of each is. Of Cardinal, whose panels have pictures that may not be used
    for money, the workspace gets the synthesizer with those blanked or
    deleted (`sound/cardinal_art.py`). About 460 MB, in layers that change with the lock.

    Args:
        extent: `full` for SoundCraft, where a person also sees the
            synthesizers' skins, and where Cardinal is not, as it has a
            window there and nothing to show in it.
    """
    folder = HERE / "sound"
    install = f"sh {SHARE}/sound/install.sh"
    wanted = f"{SHARE}/sound/sound.lock {extent}".rstrip()
    return (
        image.add_local_file(folder / "install.sh", f"{SHARE}/sound/install.sh", copy=True)
        .dockerfile_commands(f"RUN selkies-privileged-files run {install} packages")
        .add_local_file(folder / "sound.lock", f"{SHARE}/sound/sound.lock", copy=True)
        .add_local_file(folder / "cardinal_art.py", f"{SHARE}/sound/cardinal_art.py", copy=True)
        .dockerfile_commands(f"RUN {install} surge {wanted}", f"RUN {install} plugins {wanted}")
    )


def with_sound_core(image: modal.Image) -> modal.Image:
    """`image` with what the recorded instruments are made with: our SFZ, and the modules that make, play, and measure them."""
    folder = HERE / "sound"
    core = f"{SHARE}/sound/core"
    for module in SOUND_CORE:
        image = image.add_local_file(folder / "moody_sound" / module, f"{core}/moody_sound/{module}", copy=True)
    return image.add_local_dir(
        folder / "moody_sound" / "libraries", f"{core}/moody_sound/libraries", copy=True, ignore=["**/__pycache__"]
    ).add_local_dir(folder / "instruments", f"{core}/instruments", copy=True)


def with_plugins(image: modal.Image) -> modal.Image:
    """`image`, the base container, with the instruments and effects SoundCraft hosts and a person sees in its lists.

    The workspace's libraries but for Cardinal (`with_sound_libraries`), the
    three that only a window makes useful, and the recordings, at the same paths as on
    the workspace, so that a track `moody-sound play --soundcraft` writes
    finds its samples:

    - **Shortcircuit XT, PaulXStretch, and Granade,** which publish no lasting
      build for Linux, built from the commits of `sound/build.lock` in one
      step that leaves no compiler behind (`sound/build.sh`), the lowest,
      since it takes a quarter of an hour.
    - **The recorded instruments** of `cutroom score` and ours, made in one
      step with a Python of its own that is removed again.

    They come under the application, since a release of it changes none.
    """
    cutroom = HERE / "cutroom"
    shared = f"{SHARE}/sound"
    install = f"sh {shared}/install.sh"
    made = "/var/tmp/moody-sound"
    build = f"sh {shared}/build.sh"
    for name in ("build.sh", "build.lock", "granade.patch"):
        image = image.add_local_file(HERE / "sound" / name, f"{shared}/{name}", copy=True)
    image = with_sound_libraries(
        image.dockerfile_commands(
            f"RUN selkies-privileged-files run {build} tools && {build} plugins {shared}/build.lock && selkies-privileged-files run {build} clean"
        ),
        "full",
    )
    for module in SCORE_CONVERTER:
        image = image.add_local_file(cutroom / "scripts" / "scorekit" / module, f"{shared}/score/scorekit/{module}", copy=True)
    for name in ("instruments.lock", "python.lock", "score-assets.sh"):
        image = image.add_local_file(cutroom / name, f"{shared}/score/{name}", copy=True)
    return with_sound_core(image).dockerfile_commands(
        f"RUN {install} python {shared}/score/python.lock "
        f"&& DESTDIR={made} sh {shared}/score/score-assets.sh instruments {shared}/score/instruments.lock {shared}/score "
        f"&& mkdir -p {CUTROOM_ROOT} && mv {made}{CUTROOM_ROOT}/instruments {CUTROOM_ROOT}/instruments "
        f"&& {install} samples {shared}/sound.lock {shared}/core && rm -rf {made}",
        f"RUN {install} verify",
    )


def upstream_skills() -> tuple[Path, Path]:
    """The skills Moody takes from other repositories, and the tool that checks them: their folder and the tool's file.

    Both are where the repository keeps them (`moody/skills-upstream`,
    `moody/control/upstream_skills.py`) when this runs from a checkout, as
    `selkies-modal` does, or where the control plane's image carries them
    beside this file's own copy (`carried` in moody/control/app.py), so the
    image a session runs is given the tree the agent's text is read from.

    Raises:
        FileNotFoundError: Neither place holds them.
    """
    for tree, checker in (
        (HERE.parent.parent / "moody" / "skills-upstream", HERE.parent.parent / "moody" / "control" / "upstream_skills.py"),
        (HERE.parent / "skills-upstream", HERE.parent / "upstream_skills.py"),
    ):
        if (tree / "lock.json").is_file() and checker.is_file():
            return tree, checker
    raise FileNotFoundError(f"no moody/skills-upstream with its lock and checker beside {HERE}")


def with_skills(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's, with the skills Moody takes from upstream and what their recipes call.

    The agent's workspace runs the Cut Room's image, and the overlays of
    those skills tell the agent their scripts are at
    `SKILLS_ROOT/<name>` there and that their programs are installed
    (`skills/install.sh` documents each step):

    - **Programs:** LibreOffice without its windows, Poppler, qpdf, Tesseract,
      ImageMagick, and the fonts that render Office's Calibri and Cambria to
      their widths; then Node.js at HyperFrames' pin.
    - **npm packages:** `skills/package-lock.json`, the packages the recipes
      `require` as preinstalled and those the walkable-worlds kit builds a
      page with, at `SKILLS_NODE`, which `NODE_PATH` names.
    - **The skills' files:** the folder of each source the lock names
      (`moody/skills-upstream/<source>`) copied into `SKILLS_ROOT`, so every
      taken skill is there by its name, read-only, and checked by
      `upstream_skills.py --check` against the lock, so the build fails
      unless the image holds the tree the control plane reads the skills'
      text from. A sync of upstream changes this layer and the ones above it
      alone.

    Their Python packages are the studio's (`with_studio_python`). The last
    step converts a document with the skills' own LibreOffice wrapper, draws
    it with Poppler, and requires every npm package from outside its folder.
    What a skill runs on the studio's Python is proven in the layer above
    that Python (`with_skills_proven`).
    """
    skills = HERE / "skills"
    install = f"sh {SHARE}/skills/install.sh"
    tree, checker = upstream_skills()
    image = (
        image.add_local_file(skills / "install.sh", f"{SHARE}/skills/install.sh", copy=True)
        .dockerfile_commands(
            f"RUN selkies-privileged-files run {install} packages",
            f"RUN sh {SHARE}/hyperframes/install.sh node {HYPERFRAMES_NODE_VERSION} {HYPERFRAMES_NODE_SHA256}",
        )
        .add_local_file(skills / "package.json", f"{SKILLS_NODE}/package.json", copy=True)
        .add_local_file(skills / "package-lock.json", f"{SKILLS_NODE}/package-lock.json", copy=True)
        .dockerfile_commands(
            f"RUN {install} node {SKILLS_NODE}",
            # pnpm 11 ends a command with an error where it skipped a package's install script, which it does
            # unless told to run one; off, it says so and goes on, still running none, as pnpm 10 did and the
            # web-artifacts-builder's scripts expect
            f"ENV NODE_PATH={SKILLS_NODE}/node_modules pnpm_config_strict_dep_builds=false",
        )
        .add_local_file(checker, f"{SHARE}/skills/upstream_skills.py", copy=True)
        .add_local_file(tree / "lock.json", f"{SHARE}/skills/lock.json", copy=True)
    )
    for source in sorted(json.loads((tree / "lock.json").read_text())["sources"]):
        image = image.add_local_dir(tree / source, SKILLS_ROOT, copy=True, ignore=["**/__pycache__"])
    return image.dockerfile_commands(
        f"RUN {install} files {SKILLS_ROOT} {SHARE}/skills/lock.json {SHARE}/skills/upstream_skills.py",
        f"RUN {install} verify {SKILLS_ROOT} {SKILLS_NODE}",
    )


def with_skills_proven(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's with the studio's Python on it, proven to run the skills that Python carries a part of.

    The shader video skill's renderer is Playwright, a package of the
    studio's Python, driving the image's Chrome for Testing, HyperFrames'
    pin, with WebGL2 on its software rasterizer. Neither pin is this skill's
    own, so the build fails where a move of either leaves the renderer unable
    to draw a clip's frames (`skills/install.sh`, its `render` step), rather
    than a project finding out.
    """
    return image.dockerfile_commands(f"RUN sh {SHARE}/skills/install.sh render {SKILLS_ROOT} {HYPERFRAMES_ROOT}/chrome/chrome")


def world_kit() -> tuple[Path, Path]:
    """The walkable-worlds kit's Markdown and the extractor that writes its files: the page's path and the script's.

    The page is where the repository keeps it
    (`moody/skills/walkable-worlds/references/kit.md`) when this runs from a
    checkout, or where the control plane's image carries Moody's skills beside
    this file's own copy (`carried` in moody/control/app.py), so the kit a
    session holds is the text the agent's reference shows. The extractor is
    this folder's `skills/world_kit.py` in both.

    Raises:
        FileNotFoundError: Neither place holds the page.
    """
    for skills in (HERE.parent.parent / "moody" / "skills", HERE.parent / "skills"):
        page = skills / "walkable-worlds" / "references" / "kit.md"
        if page.is_file():
            return page, HERE / "skills" / "world_kit.py"
    raise FileNotFoundError(f"no walkable-worlds kit.md beside {HERE}")


def with_world_kit(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's with the studio's Python on it, with the walkable-worlds kit at `WORLD_KIT`, proven.

    The kit's ten files are text the agent would otherwise retype for every
    world from its reference, so the image holds them and a world starts as
    a copy of the folder. Its one source stays the reference's Markdown
    (`kit.md`): the image is given that page and the extractor the control
    plane's tests read it with (`skills/world_kit.py`), and writes the files
    from it as it is built, read-only (`skills/install.sh kit`). The kit's
    packages, three and esbuild, are among the skills' npm packages on
    `NODE_PATH` (`with_skills`).

    The proof (`skills/install.sh walk`) runs the starter's commands as the
    session's user: it copies the kit, runs the route test, builds the page,
    and plays it with the kit's browser check, on the studio's Playwright
    and the image's Chrome for Testing, so the build fails where a move of
    either pin, or of the packages, breaks a world. These layers sit above
    the shader renderer's proof and under the small files, so a change to the
    kit rebuilds its page's kilobytes and the minute its proof takes.
    """
    page, extractor = world_kit()
    install = f"sh {SHARE}/skills/install.sh"
    return (
        image.add_local_file(extractor, f"{SHARE}/skills/world_kit.py", copy=True)
        .add_local_file(page, f"{SHARE}/skills/world-kit.md", copy=True)
        .dockerfile_commands(
            f"RUN {install} kit {SHARE}/skills/world-kit.md {SHARE}/skills/world_kit.py {WORLD_KIT}",
            f"RUN {install} walk {WORLD_KIT} {HYPERFRAMES_ROOT}/chrome/chrome",
        )
    )


def with_blood(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's with the studio's Python on it, with Blood and Moody's Blood kit at `BLOOD_KIT`, proven.

    A Blood scene (moody/skills/blood) is compiled to WebAssembly on the
    agent's workspace, so the image holds the compiler and everything a build
    reads, and a build needs no network (`blood/install.sh` documents each
    step):

    - **Clang and wasm-ld,** from the distribution.
    - **Blood,** the release `blood/blood.lock` pins by version and SHA-256,
      with the standard library it was compiled with beside it.
    - **The kit,** `blood/` as it stands, read-only, with `moody-blood` on
      PATH.

    The proof builds a template's scene as the session's user. These layers
    sit under Bloodshot's alone, so a change to the kit rebuilds the kit's
    own files, that build, and Bloodshot's layers, and neither downloads Blood
    again nor rebuilds anything under it.
    """
    folder = HERE / "blood"
    install = f"sh {SHARE}/blood/install.sh"
    return (
        image.add_local_file(folder / "install.sh", f"{SHARE}/blood/install.sh", copy=True)
        .dockerfile_commands(f"RUN selkies-privileged-files run {install} packages")
        .add_local_file(folder / "blood.lock", f"{SHARE}/blood/blood.lock", copy=True)
        .dockerfile_commands(f"RUN {install} toolchain {SHARE}/blood/blood.lock")
        .add_local_dir(folder, BLOOD_KIT, copy=True, ignore=["**/__pycache__", "tests"])
        .dockerfile_commands(f"RUN {install} kit {BLOOD_KIT}", f"RUN {install} prove {BLOOD_KIT}")
    )


def with_bloodshot(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's with Blood on it, with Bloodshot and Moody's part of it at `BLOODSHOT_KIT`, proven.

    A Bloodshot film is a Blood program that renders a video with sound on the
    agent's workspace, so the image holds everything a film's build and render
    read, and neither needs a network (`bloodshot/install.sh` documents each
    step):

    - **Clang 20, LLD, glslc,** the headers a film links, the software Vulkan
      driver, and fonts, from the distribution, with nothing already on the
      image upgraded: a header package that would need that is unpacked into
      the engine's libraries instead.
    - **The engine and its libraries,** what `bloodshot/bloodshot.lock` pins:
      upstream's commit with the Blood 0.0.23 compiler its own installer
      brings, which stays inside it, and wgpu-native and FFmpeg 8 under
      `/opt/bloodshot/native`, which no other program loads.
    - **The kit,** `bloodshot/` as it stands, read-only, with `moody-bloodshot`
      on PATH.

    `/etc` is handed back to the session's user first, as the base keeps it: a
    file Modal copies under it leaves it root's, and `ldconfig`, which the
    packages' libraries trigger, then cannot write its cache under fakeroot.

    The proof makes a film from a template as the session's user, checks it,
    and renders its draft. These layers are the topmost of the image's proofs,
    so a change to the kit downloads nothing again.
    """
    folder = HERE / "bloodshot"
    install = f"sh {SHARE}/bloodshot/install.sh"
    return (
        image.add_local_file(folder / "install.sh", f"{SHARE}/bloodshot/install.sh", copy=True)
        .dockerfile_commands("RUN chown 1000:1000 /etc", f"RUN selkies-privileged-files run {install} packages")
        .add_local_file(folder / "cc.sh", f"{SHARE}/bloodshot/cc.sh", copy=True)
        .add_local_file(folder / "bloodshot.lock", f"{SHARE}/bloodshot/bloodshot.lock", copy=True)
        .dockerfile_commands(f"RUN {install} engine {SHARE}/bloodshot/bloodshot.lock")
        .add_local_dir(folder, BLOODSHOT_KIT, copy=True, ignore=["**/__pycache__", "test_bloodshot.py"])
        .dockerfile_commands(f"RUN {install} kit {BLOODSHOT_KIT}", f"RUN {install} prove {BLOODSHOT_KIT}")
    )


def with_retina(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's with Bloodshot on it, with Retina and Moody's part of it at `RETINA_KIT`, proven.

    Retina is a path tracer written in Blood, which renders 3D films on the
    processor through Mesa's software Vulkan (`retina/install.sh` documents
    each step):

    - **Clang 20 and the software Vulkan driver,** from the distribution. The
      compiler is the Blood 0.0.23 that Bloodshot's engine brought, so this
      step comes after `with_bloodshot`.
    - **The engine,** what `retina/retina.lock` pins: upstream's commit with
      `retina/cpu.patch`, its shaders compiled here by Vulkan SDK tools that
      are then dropped, Open Image Denoise's CPU libraries, and the licenses,
      under `/opt/retina`.
    - **The kit,** `retina/` as it stands, read-only, with `moody-retina` on
      PATH. The step fails unless lavapipe offers ray queries.

    The proof makes a film from each template as the session's user, checks
    it, and renders one.
    """
    folder = HERE / "retina"
    install = f"sh {SHARE}/retina/install.sh"
    return (
        image.add_local_file(folder / "install.sh", f"{SHARE}/retina/install.sh", copy=True)
        .dockerfile_commands(f"RUN selkies-privileged-files run {install} packages")
        .add_local_file(folder / "cpu.patch", f"{SHARE}/retina/cpu.patch", copy=True)
        .add_local_file(folder / "retina.lock", f"{SHARE}/retina/retina.lock", copy=True)
        .dockerfile_commands(f"RUN {install} engine {SHARE}/retina/retina.lock")
        .add_local_dir(folder, RETINA_KIT, copy=True, ignore=["**/__pycache__", "test_retina.py"])
        .dockerfile_commands(f"RUN {install} kit {RETINA_KIT}", f"RUN {install} prove {RETINA_KIT}")
    )


def soundmap_sources() -> tuple[Path, Path, Path]:
    """The page kit's folder, the one module of the site it imports, and the script that builds it.

    All are the site's (`moody/web`) when this runs from a checkout, or where
    the control plane's image carries them beside this file's own copy, in
    the same places under `soundmap-web` (`carried` in moody/control/app.py).

    Raises:
        FileNotFoundError: Neither place holds them.
    """
    for web in (HERE.parent.parent / "moody" / "web", HERE.parent / "soundmap-web"):
        found = (web / "src" / "soundmap", web / "src" / "lib" / "narrow.ts", web / "scripts" / "soundmap.ts")
        if all(path.exists() for path in found):
            return found
    raise FileNotFoundError(f"no moody/web/src/soundmap with its script beside {HERE}")


def sound_experiments() -> Path:
    """The pages the `sound-and-image` skill starts from, of the checkout or of the skills the control plane's image carries.

    Raises:
        FileNotFoundError: Neither place holds them.
    """
    for skills in (HERE.parent.parent / "moody" / "skills", HERE.parent / "skills"):
        pages = skills / "sound-and-image" / "experiments"
        if (pages / "starter.html").is_file():
            return pages
    raise FileNotFoundError(f"no sound-and-image skill with its experiments beside {HERE}")


def with_sound(image: modal.Image) -> modal.Image:
    """`image`, the Cut Room's with the sound libraries on it, with `sound/` at `SOUND_KIT` and its instruments, proven.

    `moody-sound` measures a track into a control track, bakes that for
    whatever draws, and plays and processes sound without a screen
    (`sound/install.sh` documents each step):

    - **The sampled instruments:** FreePats' picks, and ours in SFZ over
      recordings in the public domain, made here from the pinned files.
    - **The index:** every patch there is, each played once and measured, so
      that the agent finds a sound by what it is like. This and the step
      before it stand on `SOUND_CORE` and the libraries' modules alone, so a
      change to another command measures nothing again.
    - **The page kit** (`moody/web/src/soundmap`), built by the site's own
      script with the site's version of its bundler, which is not kept.
    - **The kit,** read-only, with `moody-sound` on PATH.
    - **The skill's experiments** (`sound_experiments`), for the agent to copy
      a page from, which it reads in the control plane alone otherwise.

    The proof plays a note through every kind of instrument and effect, and
    then runs the tests that need the libraries (`SOUND_TESTS`), a minute.
    """
    folder = HERE / "sound"
    shared = f"{SHARE}/sound"
    install = f"sh {shared}/install.sh"
    image = with_sound_core(image).dockerfile_commands(
        f"RUN {install} samples {shared}/sound.lock {shared}/core", f"RUN {install} index {shared}/core"
    )
    kit, narrow, script = soundmap_sources()
    for name in ("package.json", "package-lock.json"):
        image = image.add_local_file(folder / "bundler" / name, f"{shared}/web/{name}", copy=True)
    image = (
        image.add_local_dir(folder, SOUND_KIT, copy=True, ignore=["**/__pycache__", "test_*.py", "twin.py", "bundler", "*.sh", "*.lock"])
        .add_local_file(narrow, f"{shared}/web/src/lib/narrow.ts", copy=True)
        .add_local_file(script, f"{shared}/web/scripts/soundmap.ts", copy=True)
        .add_local_dir(kit, f"{shared}/web/src/soundmap", copy=True, ignore=["fixtures", "**/*.test.ts"])
        .dockerfile_commands(
            f"RUN {install} web {shared}/web {SOUND_KIT}", f"RUN {install} kit {SOUND_KIT}", f"RUN {install} verify {SOUND_KIT}"
        )
        .add_local_dir(sound_experiments(), f"{SOUND_KIT}/experiments", copy=True, ignore=["*", "!*.html"])
    )
    for name in ("test.lock", *SOUND_TESTS):
        image = image.add_local_file(folder / name, f"{shared}/tests/{name}", copy=True)
    return image.dockerfile_commands(f"RUN {install} test {SOUND_KIT} {shared}/tests {shared}/tests/test.lock")


def with_v2(image: modal.Image) -> modal.Image:
    """`image`, one that has Chrome for Testing, with v2: the versions of the video a session makes, and their page.

    v2 (Agent Native's, MIT) saves a project folder as numbered versions,
    the text through Git and the media in a store of its own inside the
    folder, and serves a page on which a person watches a version, compares
    two, and leaves comments at a moment of the video, which the agent then
    reads. A session gets three things (`v2/install.sh` documents the build):

    - **The program,** built from its source at `V2_COMMIT` with Go and
      Node.js at their pins, in one step that keeps neither of them, the
      source, nor a cache: `/opt/v2/bin/v2`, with the source's license and
      the commit beside it. Nothing is taken from the maker's site, and the
      build carries no version, which is what keeps the program from asking
      that site for newer releases.
    - **`v2`,** the command a session runs (`v2/run.sh`): the program with
      the commands that reach the maker's site refused, `push` and `publish`
      among them, since a project's files stay in its workspace.
    - **`v2-versions`** (`v2/versions.sh`), which serves a project's versions
      page on the Sandbox's loopback and shows it on the session's screen in
      the engine's one browser window (`hyperframes/kiosk.sh`, which each
      engine's image installs beside its own small files).

    The layers sit over an engine's tools and under its small files: the
    build, which changes when a pin moves; the command; the check, which
    fails the build unless the command answers as that build, refuses a
    command of the site, saves a version and serves its page as the session's
    user, and finds the browser whole; and last the script that shows the
    page, so a change to it rebuilds kilobytes.
    """
    v2 = HERE / "v2"
    install = f"sh {SHARE}/v2/install.sh"
    return (
        image.add_local_file(v2 / "install.sh", f"{SHARE}/v2/install.sh", copy=True)
        .dockerfile_commands(
            f"RUN {install} build {V2_COMMIT} {V2_GO_VERSION} {V2_GO_SHA256} {HYPERFRAMES_NODE_VERSION} {HYPERFRAMES_NODE_SHA256}"
        )
        .add_local_file(v2 / "run.sh", "/usr/local/bin/v2", copy=True)
        .dockerfile_commands(f"RUN {install} verify")
        .add_local_file(v2 / "versions.sh", "/usr/local/bin/v2-versions", copy=True)
    )


def hyperframes_release() -> str:
    """The release of the HyperFrames CLI an image defined now is built with.

    The newest release of the npm package, asked of the registry, since this
    engine follows its upstream (`hyperframes/release.sh` says why and what
    bounds the risk). A deployment that holds its sessions on one release
    (`MOODY_HYPERFRAMES_VERSION`, a version) builds with that one. Where the
    registry does not answer within five seconds, or answers with something
    that is not a version, the image is built with `HYPERFRAMES_RELEASE`, so
    defining an image never fails for want of the network.

    The version is part of the image's definition, so Modal builds the layer
    again when a new release is out and reuses it until then.
    """
    if re.fullmatch(r"\d+\.\d+\.\d+", HYPERFRAMES_HELD):
        return HYPERFRAMES_HELD
    try:
        with urllib.request.urlopen(f"{HYPERFRAMES_REGISTRY}/hyperframes/latest", timeout=5) as answer:
            newest = str(json.load(answer).get("version", ""))
    except (OSError, ValueError):
        return HYPERFRAMES_RELEASE
    return newest if re.fullmatch(r"\d+\.\d+\.\d+", newest) else HYPERFRAMES_RELEASE


def hyperframes_image() -> modal.Image:
    """The HyperFrames image: the base container with what writing a video as HTML and rendering it takes.

    HyperFrames (HeyGen's, Apache 2.0) renders a composition of HTML, CSS,
    and seekable animation by stepping a headless browser through its frames
    and encoding them with FFmpeg. A session is driven with shell commands, as
    the Cut Room is, and its screen is one browser window
    (`hyperframes/kiosk.sh`): the work page (`with_work_page`), with the live
    preview or the versions page of v2 (`with_v2`) over it while one is shown.

    - **Pinned**, as every engine's parts are (`hyperframes/install.sh`):
      Node.js, which the CLI runs on; Chrome for Testing, which the work page,
      the preview, and the versions page open in on the session's screen
      (`work/work.py`, `hyperframes/preview.sh`, `v2/versions.sh`); the libraries a Chrome
      links; the Cut Room's fonts (`cutroom_fonts`); and v2. FFmpeg is the
      base image's.
    - **Following upstream**, the one place this engine differs: the
      HyperFrames CLI, its skills, and the headless browser each release
      renders with. The image is built with the newest release
      (`hyperframes_release`), or with `HYPERFRAMES_RELEASE` where the newest
      does not install and render in the build, and a session moves to the
      newest again as it starts, within a bound of time, falling back on the
      image's release (`hyperframes/release.sh` has the mechanism, the
      reasons, and the risk). Whoever defines the image asks the registry
      when it defines it, so a control plane that keeps an app's image for
      the life of its container builds with a new release when it next
      starts; the session's own update covers the time between.
      `hyperframes-release status` says which release a session runs. The
      folder is the session user's, so a session can install a release.

    The release's skills are at `HYPERFRAMES_ROOT/skills`, the craft an agent
    reads on the machine before it writes a composition; they are upstream's
    and are not copied into this repository. The last step of these tools
    fails the build unless the CLI answers with the version it was built
    with, its skills are there, and both browsers find their libraries; v2's
    layers and its own check follow (`with_v2`), then the small files.
    """
    hyperframes = HERE / "hyperframes"
    install = f"sh {SHARE}/hyperframes/install.sh"
    as_user = "setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/home/ubuntu"
    # The newest release, then the proven one: the first that installs and renders is the image's (release.sh)
    releases = " ".join(dict.fromkeys((hyperframes_release(), HYPERFRAMES_RELEASE)))
    tools = (
        modal.Image.from_registry(BASE_IMAGE)
        .add_local_file(hyperframes / "install.sh", f"{SHARE}/hyperframes/install.sh", copy=True)
        .dockerfile_commands(
            f"RUN selkies-privileged-files run {install} packages",
            f"RUN {install} node {HYPERFRAMES_NODE_VERSION} {HYPERFRAMES_NODE_SHA256}",
            f"RUN {install} chrome {HYPERFRAMES_CHROME_VERSION} {HYPERFRAMES_CHROME_SHA256}",
        )
        .add_local_file(HERE / "cutroom" / "install.sh", f"{SHARE}/cutroom/install.sh", copy=True)
        .dockerfile_commands(cutroom_fonts())
        .add_local_file(hyperframes / "release.sh", "/usr/local/bin/hyperframes-release", copy=True)
        .add_local_file(hyperframes / "run.sh", "/usr/local/bin/hyperframes", copy=True)
        .dockerfile_commands(
            f"RUN chown 1000:1000 {HYPERFRAMES_ROOT} && {as_user} hyperframes-release build {releases}",
            f"RUN {install} verify",
        )
    )
    return (
        with_work_page(with_v2(tools))
        .add_local_file(HERE / "craft" / "project.sh", "/usr/local/bin/selkies-modal-project", copy=True)
        .add_local_file(hyperframes / "autostart", "/etc/xdg/openbox/autostart", copy=True)
        .add_local_file(hyperframes / "preview.sh", "/usr/local/bin/hyperframes-preview", copy=True)
    )


def unreal_desktop(image: modal.Image) -> modal.Image:
    """The desktop an Unreal session works on, layered over `image`: the base, or the base with the editor.

    A studio's developer works the way they do on their own machine: they sign
    in to GitHub in a GitHub client, clone their team's repository, and open its
    `.uproject`. So the session is the Selkies desktop (`SELKIES_DESKTOP`), and
    it starts on that client:

    - **GitHub.** Desktop Plus, a fork of GitHub Desktop kept current with it
      (`unreal/install.sh` says why it rather than the older Linux fork), with
      Git LFS, which Unreal repositories keep their assets in. Its sign-in
      opens in Firefox, comes back to it through the URL scheme Firefox hands
      it, and is kept in GNOME's keyring in the workspace (`unreal/github.sh`),
      so it is done once. Its clone dialog offers the session's projects folder.
    - **The line of instructions.** At start, while that folder holds no
      Unreal project yet, one line over the client says to sign in and clone
      the game there (`unreal/autostart`).
    - **The team's repository, cloned at start.** A session given a GitHub
      repository and a token for it (`start_session`'s `secrets`) clones it
      into the project folder in the background, Git LFS's files included, or
      brings an earlier clone up to date where nothing local is in the way,
      and opens it in the client when it is there (`unreal/clone.py`,
      `clone_status`). The token reaches the session's Git through a credential
      helper (`unreal/git-credential.sh`) and the client's through a header in
      its environment (`unreal/github.sh`), and no file of the workspace keeps
      it. The client's bundled code is changed to open that clone without
      asking and without its welcome, and to ask to initialize Git LFS only
      where the clone does not have it already (`unreal/desktop-plus.py`).
    - **Finding the project.** `selkies-modal-unreal-projects` describes every
      `.uproject` in the workspace (`unreal_projects`), from the descriptions
      the workspace's index of projects stores while they still hold.
    - **The Unreal view.** A second page on its own port (`unreal_view_link`),
      which an s6 service serves: a page saying Unreal is not open yet, until
      an editor streams there (`unreal/view/view.sh`).
    - **Opening a project.** `selkies-modal-unreal-open` starts the editor off
      screen with its own stream, where the image has it (`unreal_image`), and
      otherwise says it is not installed (`unreal/open.sh`).
    - **Blender**, as the blender app has it, with the Send to Unreal add-on
      enabled (`unreal/blender.sh`).

    The layers are ordered by how often they change: Blender and the packages,
    then the small files. `image` is the base for the desktop alone, and the
    base with the editor for `unreal_image`, so the editor, the largest layer by
    far, sits under everything else and nothing above it fetches it again.
    """
    unreal = HERE / "unreal"
    desktop = (
        image.dockerfile_commands(*blender_install())
        .add_local_file(unreal / "install.sh", f"{SHARE}/unreal/install.sh", copy=True)
        .dockerfile_commands(
            f"RUN selkies-privileged-files run sh {SHARE}/unreal/install.sh {DESKTOP_PLUS_VERSION} {DESKTOP_PLUS_SHA256}",
            # Git LFS's filters for every repository, whichever Git clones it
            "RUN git lfs install --system --skip-repo",
        )
        .add_local_file(unreal / "desktop-plus.py", f"{SHARE}/unreal/desktop-plus.py", copy=True)
        .dockerfile_commands(f"RUN python3 -I {SHARE}/unreal/desktop-plus.py /usr/lib/desktop-plus/resources/app/renderer.js")
        .add_local_file(unreal / "player" / "install.sh", f"{SHARE}/unreal/player/install.sh", copy=True)
        .dockerfile_commands(
            f"RUN sh {SHARE}/unreal/player/install.sh node {UNREAL_NODE_VERSION} {UNREAL_NODE_SHA256}",
            f"RUN sh {SHARE}/unreal/player/install.sh infrastructure {PIXEL_STREAMING_RELEASE} {PIXEL_STREAMING_SHA256}",
        )
        .add_local_file(unreal / "firefox-policies.json", "/etc/firefox/policies/policies.json", copy=True)
        .add_local_file(unreal / "mimeapps.list", "/etc/xdg/mimeapps.list", copy=True)
        .add_local_file(unreal / "desktop-config", "/etc/xdg/selkies-desktop/config", copy=True)
        .add_local_file(unreal / "rc.xml", "/etc/xdg/openbox/rc.xml", copy=True)
        .add_local_file(unreal / "desktop-plus.desktop", "/usr/local/share/applications/desktop-plus.desktop", copy=True)
        .add_local_file(unreal / "blender.desktop", "/usr/local/share/applications/blender.desktop", copy=True)
        .add_local_file(unreal / "autostart", "/etc/xdg/openbox/autostart", copy=True)
        .add_local_file(unreal / "github.sh", "/usr/local/bin/selkies-modal-unreal-github", copy=True)
        .add_local_file(unreal / "blender.sh", "/usr/local/bin/selkies-modal-unreal-blender", copy=True)
        .add_local_file(unreal / "projects.py", "/usr/local/bin/selkies-modal-unreal-projects", copy=True)
        .add_local_file(unreal / "clone.py", "/usr/local/bin/selkies-modal-unreal-clone", copy=True)
        .add_local_file(unreal / "git-credential.sh", "/usr/local/bin/selkies-modal-unreal-git-credential", copy=True)
        .add_local_file(unreal / "open.sh", "/usr/local/bin/selkies-modal-unreal-open", copy=True)
        .add_local_file(unreal / "view" / "view.sh", "/usr/local/bin/selkies-modal-unreal-view", copy=True)
        .add_local_file(unreal / "view" / "gateway.py", f"{SHARE}/unreal/view/gateway.py", copy=True)
        .add_local_file(unreal / "view" / "index.html", f"{SHARE}/unreal/view/index.html", copy=True)
        .add_local_file(unreal / "view" / "run", "/etc/service/unreal-view/run", copy=True)
        .add_local_file(unreal / "view" / "finish", "/etc/service/unreal-view/finish", copy=True)
        # The view's stream: the signalling server and the TURN relay, each a service of the session
        .add_local_file(unreal / "player" / "player.sh", "/usr/local/bin/selkies-modal-unreal-player", copy=True)
        .add_local_file(unreal / "player" / "run", "/etc/service/unreal-player/run", copy=True)
        .add_local_file(unreal / "view" / "finish", "/etc/service/unreal-player/finish", copy=True)
        .add_local_file(unreal / "player" / "relay-run", "/etc/service/unreal-relay/run", copy=True)
        .add_local_file(unreal / "view" / "finish", "/etc/service/unreal-relay/finish", copy=True)
        .add_local_file(HERE / "webrtc" / "turnserver.conf", f"{SHARE}/webrtc/turnserver.conf", copy=True)
        .add_local_file(HERE / "webrtc" / "turnserver.sh", "/usr/local/bin/selkies-modal-turnserver", copy=True)
        .add_local_file(HERE / "webrtc" / "turn-credentials.py", "/usr/local/bin/selkies-modal-turn-credentials", copy=True)
        # The bridge: Blender's add-on, and the editor's side, which the editor finds on UE_PYTHONPATH
        .add_local_file(unreal / "send_to_unreal.py", f"{SHARE}/unreal/send_to_unreal.py", copy=True)
        .add_local_file(unreal / "unreal_import.py", f"{SHARE}/unreal/unreal_import.py", copy=True)
        .add_local_file(unreal / "send_to_blender.py", f"{SHARE}/unreal/send_to_blender.py", copy=True)
        .add_local_file(unreal / "init_unreal.py", f"{SHARE}/unreal/init_unreal.py", copy=True)
        .add_local_file(unreal / "DefaultRemoteControl.ini", f"{SHARE}/unreal/DefaultRemoteControl.ini", copy=True)
        # Rendering a Level Sequence in the open editor: a glimpse, or the final render (unreal/render.py)
        .add_local_file(unreal / "sequence_render.py", f"{SHARE}/unreal/sequence_render.py", copy=True)
        .add_local_file(unreal / "sequence_capture.py", f"{SHARE}/unreal/sequence_capture.py", copy=True)
        .add_local_file(unreal / "editor.py", f"{SHARE}/unreal/editor.py", copy=True)
        # How far the editor is, and the bounded wait the MCP client and the Unreal tools take for it (unreal/readiness.py)
        .add_local_file(unreal / "readiness.py", f"{SHARE}/unreal/readiness.py", copy=True)
        .add_local_file(unreal / "render.py", "/usr/local/bin/selkies-modal-unreal-render", copy=True)
        .add_local_file(unreal / "render.py", f"{SHARE}/unreal/render.py", copy=True)
        # Moody's Unreal tools: the editor's side, and the command the agent runs (unreal/unreal_tool.py)
        .add_local_file(unreal / "moody_unreal.py", f"{SHARE}/unreal/moody_unreal.py", copy=True)
        .add_local_file(unreal / "unreal_tool.py", "/usr/local/bin/selkies-modal-unreal-tool", copy=True)
        .add_local_file(unreal / "fetch.py", f"{SHARE}/unreal/fetch.py", copy=True)
        .add_local_file(unreal / "web_publish.py", f"{SHARE}/unreal/web_publish.py", copy=True)
        # The game templates a new project starts from, and the build of their store (unreal/templates.py)
        .add_local_file(unreal / "templates.json", f"{SHARE}/unreal/templates.json", copy=True)
        .add_local_file(unreal / "templates.py", f"{SHARE}/unreal/templates.py", copy=True)
        .add_local_file(unreal / "templates_store.py", "/usr/local/bin/selkies-modal-unreal-templates", copy=True)
        # Beside it, for the Git environment it shares with the clone at start
        .add_local_file(unreal / "clone.py", f"{SHARE}/unreal/clone.py", copy=True)
        # Epic's Unreal MCP in the open editor, for the agent's commands (unreal/mcp.py), and beside the
        # editor's Python, which reaches the daemon through it
        .add_local_file(unreal / "mcp.py", "/usr/local/bin/selkies-modal-unreal-mcp", copy=True)
        .add_local_file(unreal / "mcp.py", f"{SHARE}/unreal/mcp.py", copy=True)
        # Pictures of an asset or a level drawn on the CPU, for a machine with no editor picture (unreal/preview.py)
        .add_local_file(unreal / "preview.py", "/usr/local/bin/selkies-modal-unreal-preview", copy=True)
        .add_local_file(unreal / "preview_blender.py", f"{SHARE}/unreal/preview_blender.py", copy=True)
        .add_local_file(unreal / "preview_overview.py", f"{SHARE}/unreal/preview_overview.py", copy=True)
        # Python run in the open editor, as the agent assembles a sequence before it renders one (unreal/python.py)
        .add_local_file(unreal / "python.py", "/usr/local/bin/selkies-modal-unreal-python", copy=True)
        .add_local_file(HERE / "craft" / "project.sh", "/usr/local/bin/selkies-modal-project", copy=True)
        .add_local_file(HERE / "blender" / "session.py", f"{SHARE}/blender-session.py", copy=True)
        .add_local_file(HERE / "blender" / "run-python.sh", "/usr/local/bin/selkies-modal-blender", copy=True)
        .run_commands(
            # s6 runs as the session's user and writes its state into the services' folder and beside
            # each service, so both stay that user's, as the base image has them; adding the view's
            # files hands the folder to root
            "chown 1000:1000 /etc/service && chown -R 1000:1000 /etc/service/unreal-view /etc/service/unreal-player "
            "/etc/service/unreal-relay",
            # Blender finds the add-on in a scripts folder of its own; a link, so the add-on still
            # finds the editor's half beside it
            f"mkdir -p {SHARE}/unreal/blender/addons && "
            f"ln -sfn ../../send_to_unreal.py {SHARE}/unreal/blender/addons/send_to_unreal.py",
        )
    )
    # Moody's Blender tools, as the blender app has them, with what they and Unreal's tools finish with
    return with_blender_tools(desktop)


def unreal_editor_archive() -> str | None:
    """The newest of Epic's Linux downloads of the editor kept in `UNREAL_EDITOR_FOLDER`, by its name, or `None`.

    Newest is by the version in the name first, then a release above every
    pre-release of that version, then the numbers of the pre-release's tag
    (`editor_archive_rank`): `5.9.0_preview-2` comes after `5.9.0_preview-1`,
    `5.9.0` after both, and `5.9.1` or `5.10.0_preview-1` after all three.
    """
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    try:
        entries = volume.listdir(f"/{UNREAL_EDITOR_FOLDER}")
    except modal.exception.NotFoundError:
        return None
    names = [PurePosixPath(entry.path).name for entry in entries]
    archives = [name for name in names if UNREAL_EDITOR_ARCHIVE.fullmatch(name)]
    return max(archives, key=editor_archive_rank, default=None)


def editor_archive_rank(name: str) -> tuple[tuple[int, ...], bool, tuple[int, ...]]:
    """Where a download named `Linux_Unreal_Engine_<version>[<tag>].zip` ranks: its version, whether it is a release, its tag's numbers.

    The version is the dotted numbers after `Linux_Unreal_Engine_`; whatever
    follows them is the tag. A tag naming a pre-release (`preview-2`, `RC1`,
    beta, alpha, early access) ranks below the version's release, which has no
    tag, so a preview's number never lifts it above the release it precedes.
    """
    stem = name.removeprefix("Linux_Unreal_Engine_").removesuffix(".zip")
    version = re.match(r"\d+(?:\.\d+)*", stem)
    numbers = version.group(0) if version else ""
    tag = stem[len(numbers) :]
    release = not UNREAL_PRERELEASE_TAG.search(tag)
    return (tuple(int(part) for part in numbers.split(".") if part), release, tuple(int(part) for part in re.findall(r"\d+", tag)))


def editor_layer(archive: str, folder: str = UNREAL_EDITOR_FOLDER) -> modal.Image:
    """The base image with the Unreal Editor unpacked into `UNREAL_ROOT` from one of Epic's Linux downloads.

    The download is the precompiled editor Epic's Linux page gives an account
    that signs in (`unreal-editor` keeps one in `folder` of the workspace
    Volume). It is unpacked once, as the image's lowest layer above the base,
    without its debug symbols (`unreal/unpack.sh`), so every session of every
    user starts from Modal's image cache with the editor installed, each as a
    machine of its own, and nothing above the layer (the desktop, the scripts)
    unpacks it again. A newer download is a new layer, since its name is in the
    step.
    """
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    return (
        modal.Image.from_registry(BASE_IMAGE)
        .add_local_file(HERE / "unreal" / "unpack.sh", f"{SHARE}/unreal/unpack.sh", copy=True)
        .run_commands(
            f"sh {SHARE}/unreal/unpack.sh /mnt/unreal/{archive} {UNREAL_ROOT}",
            volumes={"/mnt/unreal": volume.with_mount_options(sub_path=f"/{folder}", read_only=True)},
        )
    )


def template_store_stamp(folder: str = UNREAL_TEMPLATE_FOLDER) -> str | None:
    """What identifies the store of pre-built templates on the Volume: a digest of each engine's `store.json`, or None.

    `store.json` is written last by each build (`unreal/templates_store.py`),
    so a rebuilt store has a new stamp and the image's layer of it is made
    again, and an unchanged one keeps the cached layer.
    """
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    try:
        engines = sorted(PurePosixPath(entry.path).name for entry in volume.listdir(f"/{folder}"))
    except modal.exception.NotFoundError:
        return None
    digest = hashlib.sha256()
    found = False
    for engine in engines:
        try:
            digest.update(engine.encode() + b"\0" + b"".join(volume.read_file(f"/{folder}/{engine}/store.json")))
            found = True
        except (modal.exception.NotFoundError, FileNotFoundError):
            continue
    return digest.hexdigest()[:16] if found else None


def templates_layer(image: modal.Image, folder: str = UNREAL_TEMPLATE_FOLDER) -> modal.Image:
    """`image` with the store of pre-built game templates copied from the Volume into `UNREAL_TEMPLATE_STORE`, where there is one.

    The store holds each template opened once, with the derived data cache
    the editor compiled for them, under a folder per engine version and
    changelist (`unreal/templates.py`), built by `unreal-templates`. It is a
    layer of the image rather than a folder of the Volume each machine
    mounts, as the editor is: `selkies-modal-unreal-tool new` copies a project
    out of it and the editor reads its cache file by file, from the image's
    disk on every machine, with nothing mounted beyond the person's own
    workspace. It is owned by root and not writable, so the editor reads its
    cache and writes none to it. The layer sits above the editor's and the
    web SDK's, below the desktop's, which change more often, and is made again
    when the store's stamp changes (`template_store_stamp`); without a store
    it is no layer at all, and `new` assembles from Epic's templates.
    """
    stamp = template_store_stamp(folder)
    if stamp is None:
        return image
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    return image.run_commands(
        f"mkdir -p {UNREAL_TEMPLATE_STORE} && cp -a /mnt/templates/. {UNREAL_TEMPLATE_STORE}/ && "
        f"rm -rf {UNREAL_TEMPLATE_STORE}/*/.building && chown -R root:root {UNREAL_TEMPLATE_STORE} && "
        f"chmod -R a-w,a+rX {UNREAL_TEMPLATE_STORE} && echo templates {stamp}",
        volumes={"/mnt/templates": volume.with_mount_options(sub_path=f"/{folder}", read_only=True)},
    )


def headless_plugin_layer(image: modal.Image) -> modal.Image:
    """`image` with Moody's engine plugin, UnrealHeadlessMCP, built for its editor into `UNREAL_PLUGIN_ROOT`.

    The plugin (`unreal/plugin/UnrealHeadlessMCP`) is what a machine with no
    GPU opens a project with: the commandlet `unreal/open.sh` runs as a daemon
    under `-nullrhi`, and the scene tools it serves over Unreal MCP beside
    Epic's. The streamed editor loads it too. It is built here with the
    editor's own `RunUAT.sh BuildPlugin`, as the session's user (the editor's
    folder is that user's) with a home of its own, and packaged under the
    engine's plugins, where every project finds it and enables it from the
    command line (`-EnablePlugins`), so no project's files name it and a
    publish or cook never meets it. Its build intermediates go with the
    layer. It sits above the template store and below the desktop: it changes
    with the plugin's sources or the editor, and the desktop's layers above it,
    which change more often, never build it again.
    """
    source = f"{SHARE}/unreal/plugin/UnrealHeadlessMCP"
    # BuildPlugin writes beside the plugin's sources and packages only outside the engine's folder, so it builds a
    # copy of the user's own and the package is moved into the engine after
    return image.add_local_dir(HERE / "unreal" / "plugin" / "UnrealHeadlessMCP", source, copy=True).run_commands(
        f"mkdir -p /tmp/ubt && cp -a {source} /tmp/ubt/source && chown -R 1000:1000 /tmp/ubt && "
        "setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/tmp/ubt "
        f"{UNREAL_ROOT}/Engine/Build/BatchFiles/RunUAT.sh BuildPlugin -Plugin=/tmp/ubt/source/UnrealHeadlessMCP.uplugin "
        "-Package=/tmp/ubt/package -TargetPlatforms=Linux -Rocket && "
        f"rm -rf /tmp/ubt/package/Intermediate && mkdir -p {UNREAL_PLUGIN_ROOT}/.. && rm -rf {UNREAL_PLUGIN_ROOT} && "
        f"mv /tmp/ubt/package {UNREAL_PLUGIN_ROOT} && chown -R 1000:1000 {UNREAL_PLUGIN_ROOT}/.. && rm -rf /tmp/ubt"
    )


def emscripten_layer(image: modal.Image) -> modal.Image:
    """`image` with what packages a project for the browser: emscripten's SDK at `EMSDK_VERSION`, and Brotli's encoder.

    Unreal's web platform links and packages every project with emscripten, a
    content-only one included, and takes that release alone
    (`unreal/emscripten.sh` checks out emsdk at its tag, checked against
    `EMSDK_COMMIT`, and installs it in `EMSDK_ROOT` from `EMSDK_ARCHIVES`,
    each checked against its SHA-256; `WASM_EMSDK_ROOT` names the folder to
    the engine). Brotli's command writes the `.br` siblings of a
    published site that the engine's own packaging would compress again on
    every publish (`unreal/web_publish.py`). It is the layer right above the
    editor's, since it changes when the editor does and seldom otherwise: the
    editor's layer stays cached under it, and the desktop's layers over it,
    which change often, never download it again.

    The editor's prebuilt web game (`WEB_GAME`, 145 MB) is the same bytes in
    every Blueprint-only project, and its sibling took 447 s to compress beside
    an open editor, so it is compressed here once per editor, in
    `WEB_BROTLI_ROOT` under its SHA-1, at the quality and window
    `web_publish.py` writes its own siblings with (`BROTLI_QUALITY`,
    `BROTLI_WINDOW`: the engine's for a shipping build), read from it here.
    """
    import importlib.util

    web_publish = sys.modules.get("web_publish")
    if web_publish is None:
        spec = importlib.util.spec_from_file_location("web_publish", HERE / "unreal" / "web_publish.py")
        assert spec is not None and spec.loader is not None
        web_publish = sys.modules["web_publish"] = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(web_publish)
    game = f"{UNREAL_ROOT}/{WEB_GAME}"
    return image.add_local_file(HERE / "unreal" / "emscripten.sh", f"{SHARE}/unreal/emscripten.sh", copy=True).dockerfile_commands(
        "RUN selkies-privileged-files run sh -c 'apt-get update && apt-get install --no-install-recommends -y brotli && "
        "apt-get clean && rm -rf /var/lib/apt/lists/*'",
        f"RUN sh {SHARE}/unreal/emscripten.sh {EMSDK_VERSION} {EMSDK_COMMIT} {EMSDK_ROOT} "
        + " ".join(part for archive in EMSDK_ARCHIVES for part in archive),
        f"ENV WASM_EMSDK_ROOT={EMSDK_ROOT}",
        f'RUN mkdir -p {WEB_BROTLI_ROOT} && brotli --quality={web_publish.BROTLI_QUALITY} --lgwin={web_publish.BROTLI_WINDOW} '
        f'--output={WEB_BROTLI_ROOT}/"$(sha1sum {game} | cut -c1-40)".br {game}',
        f"ENV SELKIES_MODAL_UNREAL_BROTLI={WEB_BROTLI_ROOT}",
    )


def engine_layer(reference: str, source: str, registry_secret: modal.Secret) -> modal.Image:
    """The base image with one directory of a container image copied to `UNREAL_ROOT`, pulled with `registry_secret`.

    `unreal/fetch-engine.sh` streams `source` out of `reference` with crane,
    logged in with the Secret's `REGISTRY_USERNAME` and `REGISTRY_PASSWORD`,
    which no layer keeps. The layer is the user's own: Modal keys it by the
    Secret it was built with, so a user's named Secret keeps it cached for them.
    """
    return (
        modal.Image.from_registry(BASE_IMAGE)
        .add_local_file(HERE / "unreal" / "fetch-engine.sh", f"{SHARE}/unreal/fetch-engine.sh", copy=True)
        .dockerfile_commands(
            f"RUN sh {SHARE}/unreal/fetch-engine.sh {reference} {source} {UNREAL_ROOT}", secrets=[registry_secret]
        )
    )


def unreal_image(registry_secret: modal.Secret, version: str) -> modal.Image:
    """The Unreal session image of one user: the Unreal desktop with the editor of `version` in `UNREAL_ROOT`.

    The editor is Epic's development image of that version
    (`ghcr.io/epicgames/unreal-engine:dev-slim-<version>`), pulled with the
    user's own registry credential, `registry_secret`, a GitHub login and token
    of an account linked to Epic: Epic's license keeps each user on their own
    copy (`moody/UNREAL.md`). It is the image's first layer above the base,
    about 40 GB, so the desktop and the scripts over it change without fetching
    it again.

    Raises:
        ValueError: `version` is not a version number such as 5.8.4.
    """
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", version):
        raise ValueError(f"{version!r} is not an Unreal Engine version such as 5.8.4")
    engine = engine_layer(f"{UNREAL_ENGINE_IMAGE}:dev-slim-{version}", UNREAL_ENGINE_SOURCE, registry_secret)
    return with_session(unreal_desktop(engine), "unreal")


def with_turn(image: modal.Image) -> modal.Image:
    """`image` with the TURN relay that carries a WebRTC stream out of the Sandbox over TCP.

    The relay is coturn, which the base image carries for Selkies' own WebRTC
    mode; this adds its configuration and two commands. `selkies-modal-turnserver`
    starts it on `TURN_PORT`, relaying to the Sandbox's own addresses only, and
    `selkies-modal-turn-credentials HOST:PORT` prints the ICE server a browser
    uses, with credentials minted from the session's secret, where `HOST:PORT`
    is what `tcp_address` returns for that port. The session exposes the port
    when it is started with `tcp_ports=(TURN_PORT,)`. Nothing starts the relay
    on its own: the application whose stream needs it does (`webrtc/turnserver.sh`).

    The files are layered on the image rather than put in every session's, so
    an image without the relay, such as Nuke's with its copy of Nuke over it,
    keeps the layers Modal has cached.
    """
    return (
        image.add_local_file(HERE / "webrtc" / "turnserver.conf", f"{SHARE}/webrtc/turnserver.conf", copy=True)
        .add_local_file(HERE / "webrtc" / "turnserver.sh", "/usr/local/bin/selkies-modal-turnserver", copy=True)
        .add_local_file(HERE / "webrtc" / "turn-credentials.py", "/usr/local/bin/selkies-modal-turn-credentials", copy=True)
    )


def nuke_image(workspace: str | None) -> modal.Image:
    """The Nuke session image, with the Nuke the workspace installed copied into it where there is one.

    Nuke run from the workspace reads its files from the Volume, which a new
    machine fetches as Nuke asks for them: measured on a T4, Nuke took over seven
    minutes to open. Copied into the image, it is read from Modal's image cache
    instead. The copy is the workspace's own install, whose license its user
    accepted (`nuke/setup.sh`), into the account's own private image; it is
    rebuilt when the workspace has a newer Nuke, which names the step, and the
    session takes this copy where it has one (`/opt/nuke`). Over it, so the
    copy's layer is the same with or without them, the desktop shell's defaults
    (`nuke/desktop-config`).
    """
    return nuke_copy(workspace).add_local_file(HERE / "nuke" / "desktop-config", "/etc/xdg/selkies-desktop/config", copy=True)


def nuke_copy(workspace: str | None) -> modal.Image:
    """The Nuke session image with the workspace's installed Nuke copied to `/opt/nuke`, where there is one."""
    image = session_image("nuke")
    if not workspace:
        return image
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    try:
        entries = volume.listdir(f"/{workspace}/.apps/nuke")
    except modal.exception.NotFoundError:
        return image
    versions = sorted(
        (PurePosixPath(entry.path).name for entry in entries if PurePosixPath(entry.path).name.startswith("Nuke")),
        key=lambda name: [int(part) for part in re.findall(r"\d+", name)],
    )
    if not versions:
        return image
    return image.run_commands(
        f"mkdir -p /opt/nuke && cp -a /mnt/nuke/{versions[-1]} /opt/nuke/",
        volumes={"/mnt/nuke": volume.with_mount_options(sub_path=f"/{workspace}/.apps/nuke", read_only=True)},
    )


def find_session(name: str) -> modal.Sandbox | None:
    """The running session of that name, if there is one."""
    try:
        return modal.Sandbox.from_name(APP_NAME, name)
    except modal.exception.NotFoundError:
        return None


def session_link(sandbox: modal.Sandbox) -> str:
    """A link that opens the session: its tunnel's address, the path its server answers under, and its own token.

    Both credentials are read from the session, and reading them counts as
    use of it: a link is asked for by someone about to open it. A session
    that has no tunnel to its port or no path of its own is reached through
    Modal's connect token instead, which opens in a tab of its own and in no
    frame (the module's docstring).
    """
    process = sandbox.exec(
        "sh", "-c", 'touch "$SELKIES_MODAL_ACTIVITY_FILE" && printf "%s\\n" "${SELKIES_SUBFOLDER:-}" && cat "$SELKIES_TOKENS_FILE"'
    )
    answer = process.stdout.read()
    if process.wait() != 0:
        raise SystemExit(f"selkies-modal: the session's token could not be read: {process.stderr.read().strip()}")
    path, _, table = answer.partition("\n")
    token = next(iter(json.loads(table)))
    tunnel = sandbox.tunnels().get(PORT) if path.strip() else None
    if tunnel is not None:
        return f"{tunnel.url}/{path.strip()}/#token={token}"
    credentials = sandbox.create_connect_token(port=PORT)
    return f"{credentials.url}/?_modal_connect_token={credentials.token}#token={token}"


def session_clock(sandbox: modal.Sandbox) -> dict[str, int | None] | None:
    """How long the session has gone unused, when it stops for that, and how long it has left to live.

    session.sh writes what it measures at every check (`CLOCK_FILE`); this
    reads it with a plain command, not through `selkies-modal-run`, so asking
    does not count as use, and ages it by the time since it was written, by
    the Sandbox's own clock. Returns `idle_seconds`, `idle_timeout` (0: the
    session never stops for being unused), and `lifetime_left` (`None` where
    the session has no lifetime of its own), or `None` where the session has
    not written them yet or cannot be read.
    """
    try:
        process = sandbox.exec("sh", "-c", f"cat {CLOCK_FILE} && date +%s", timeout=20)
        answer = process.stdout.read()
        if process.wait() != 0:
            return None
        written, _, now = answer.strip().rpartition("\n")
        clock = json.loads(written)
        age = max(0, int(now) - int(clock["at"]))
        left = clock.get("lifetime_left")
        return {
            "idle_seconds": int(clock["idle_seconds"]) + age,
            "idle_timeout": int(clock["idle_timeout"]),
            "lifetime_left": None if left is None else max(0, int(left) - age),
        }
    except Exception:
        return None


def start_session(
    app: modal.App,
    name: str,
    *,
    gpu: str | None,
    cpu: float | tuple[float, float],
    memory: int,
    idle_seconds: int,
    lifetime_seconds: int,
    env: dict[str, str] | None = None,
    region: str | None = None,
    workspace: str | None = None,
    tags: dict[str, str] | None = None,
    image: modal.Image | None = None,
    application: str = "blender",
    extra_secrets: tuple[str, ...] = (),
    secrets: list[modal.Secret] | None = None,
    tcp_ports: tuple[int, ...] = (),
) -> modal.Sandbox:
    """Start a session's Sandbox and return it at once, before Selkies listens.

    The session's tokens are made here and reach the Sandbox as a Modal Secret;
    nothing else holds them. Beside Selkies' two are the tokens of FilmCraft's
    and PhotoCraft's control channels, which each takes as 64 hex characters
    and every request on FilmCraft's carries (`filmcraft_call`), and the secret
    the TURN relay mints its credentials with (`with_turn`). They are made for
    every session, since a caller holding a built image does not say which
    application it is, and a session of another application leaves them unread.

    `tcp_ports` are ports of the Sandbox Modal exposes as raw TCP, each at a
    public address of its own (`tcp_address`), beside the HTTPS port the link
    reaches through Modal's proxy. Modal admits any address to them, with no
    connect token, so what listens on one authenticates by itself, as the TURN
    relay does.

    An Unreal session (`application`) also has its view's port through the
    tunnel and `TURN_PORT` as raw TCP, which its view's stream needs
    (`unreal_view_link`).

    The session ends itself after `lifetime_seconds` (session.sh, with status
    75), once its applications have kept their work; Modal's own timeout is
    `LIFETIME_GRACE_SECONDS` later, since it ends a Sandbox outright and keeps
    nothing.

    `workspace` mounts one directory of the Volume in place of all of it, which
    is what keeps one user's files out of another's session where a service
    starts sessions for many. `cpu` takes a
    request, or a request and a limit, as Modal bills whichever of the request
    and the use is higher. `image` is the session image where the caller holds
    one already built, which a service does so that no request waits on a build;
    otherwise it is `application`'s. `extra_secrets` names Modal Secrets whose
    variables the session gets too, such as the Google Drive access rclone
    reads (`RCLONE_CONFIG_...`), and `secrets` are Secret objects to the same
    end, made for this start, such as the repository an Unreal session clones
    and the token it clones it with (`MOODY_GIT_REPO`, `MOODY_GIT_BRANCH`,
    `MOODY_GIT_TOKEN`, `MOODY_GIT_NAME`, `MOODY_GIT_EMAIL`; `unreal/clone.py`).

    Raises:
        modal.exception.AlreadyExistsError: A session of that name is running.
    """
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    if workspace is not None:
        volume = volume.with_mount_options(sub_path=workspace)
    https_ports = [PORT]
    if application == "unreal":
        # The Unreal view through the tunnel, as the desktop is, and the relay its stream leaves by
        https_ports.append(UNREAL_VIEW_PORT)
        tcp_ports = tuple(dict.fromkeys((*tcp_ports, TURN_PORT)))
    credentials = modal.Secret.from_dict(
        {
            "SELKIES_MASTER_TOKEN": token_urlsafe(32),
            "SELKIES_MODAL_SESSION_TOKEN": token_urlsafe(32),
            # The path the server answers under, which the link carries and nothing else knows (`session_link`)
            "SELKIES_SUBFOLDER": token_urlsafe(24),
            "FILMCRAFT_CONTROL_TOKEN": token_hex(32),
            "PHOTOCRAFT_CONTROL_TOKEN": token_hex(32),
            "VECTORCRAFT_CONTROL_TOKEN": token_hex(32),
            "SELKIES_MODAL_TURN_SECRET": token_urlsafe(32),
        }
    )
    return modal.Sandbox.create(
        "/usr/local/bin/selkies-modal-session",
        app=app,
        name=name,
        image=image or session_image(application),
        gpu=gpu,
        cpu=cpu,
        memory=memory,
        region=region,
        timeout=min(lifetime_seconds + LIFETIME_GRACE_SECONDS, MODAL_LONGEST_SECONDS),
        env={
            **(env or {}),
            "SELKIES_MODAL_IDLE_TIMEOUT": str(idle_seconds),
            "SELKIES_MODAL_LIFETIME_SECONDS": str(lifetime_seconds),
        },
        secrets=[credentials, *(secrets or ()), *(modal.Secret.from_name(name) for name in extra_secrets)],
        volumes={WORKSPACE: volume},
        tags=tags or {},
        readiness_probe=modal.Probe.with_tcp(PORT),
        encrypted_ports=https_ports,
        unencrypted_ports=list(tcp_ports),
    )


def tcp_address(sandbox: modal.Sandbox, port: int) -> tuple[str, int]:
    """The public host and port that reach one of a running session's `tcp_ports`.

    Modal picks both when the Sandbox starts, so they are asked for, not
    known ahead, and they last as long as the Sandbox. What arrives there is
    the bytes a client sent, with no TLS of Modal's around them.

    Raises:
        KeyError: The session was started with other `tcp_ports`, but not that one.
    """
    return sandbox.tunnels()[port].tcp_socket


def stop_session(sandbox: modal.Sandbox, wait_seconds: int = 120) -> None:
    """End a session the way its idle timeout does, then end its Sandbox whatever became of that.

    Terminating a Sandbox kills it where it stands, with its applications' work
    unsaved. The session's own way out has every application keep its work
    first (`session.sh`, `keep.sh`), so the session is signaled to take it and
    given `wait_seconds` to finish; the Unreal Editor saving a large project is
    what takes longest, and a session that is done sooner ends sooner.
    """
    sandbox.exec("sh", "-c", 'kill -TERM "$(cat "$SELKIES_MODAL_PID_FILE")"').wait()
    deadline = time.monotonic() + wait_seconds
    while sandbox.poll() is None and time.monotonic() < deadline:
        time.sleep(1)
    sandbox.terminate(wait=True)


def blender_python(sandbox: modal.Sandbox, code: str, wait_seconds: int = 120) -> tuple[int, str]:
    """Run Python inside the session's Blender and return its status and what it printed.

    The status is `run-python.sh`'s: 0 when the code ran to its end, 1 with its
    traceback after what it printed when it raised, 124 when Blender did not
    answer within `wait_seconds`.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-blender", str(wait_seconds))
    try:
        process.stdin.write(code)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    output = process.stdout.read()
    status = process.wait()
    return status, output + process.stderr.read()


def filmcraft_requests(sandbox: modal.Sandbox, requests: str, wait_seconds: int) -> modal.container_process.ContainerProcess:
    """Hand JSON requests, one per line, to the session's FilmCraft and return the process printing its replies.

    The requests go from inside the Sandbox, the only place the control
    channel listens and its token is: `filmcraft/control.sh` adds the token to
    each and prints each reply on a line of its own, and runs as a command of
    the session, so it counts as use while it waits.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-filmcraft", str(wait_seconds), bufsize=1)
    try:
        process.stdin.write(requests)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    return process


def filmcraft_call(sandbox: modal.Sandbox, method: str, params: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    """Send one request on the session's FilmCraft control channel and return its result.

    `method` and `params` are those of FilmCraft's control protocol:
    `engine.execute` with `{"command", "params"}` runs any of its commands, and
    the `ui.*` methods read and drive its window. `timeout` is how many seconds
    to wait for FilmCraft to be ready, which it is a few seconds after its
    window opens, and then for the reply. FilmCraft gives up on a reply itself
    after 60 s, so a long export is started without `wait` and followed with
    the `jobs.list` command.

    The result is the reply's `result`, an object for most methods; a result
    that is not one, such as the list `jobs.list` returns, comes back as
    `{"result": ...}`.

    Raises:
        RuntimeError: FilmCraft refused the request, with its message, or did not answer within `timeout`.
    """
    request = json.dumps({"id": 1, "method": method, "params": params or {}})
    process = filmcraft_requests(sandbox, request + "\n", timeout)
    output = process.stdout.read()
    status = process.wait()
    if not output.strip():
        raise RuntimeError(f"FilmCraft did not answer: {process.stderr.read().strip() or f'status {status}'}")
    reply = json.loads(output.splitlines()[-1])
    if not reply.get("ok"):
        raise RuntimeError(reply.get("error") or output.strip())
    result = reply.get("result")
    return result if isinstance(result, dict) else {"result": result}


def soundcraft_requests(sandbox: modal.Sandbox, requests: str, wait_seconds: int) -> modal.container_process.ContainerProcess:
    """Hand JSON requests, one per line, to the session's SoundCraft and return the process printing its replies.

    The requests go from inside the Sandbox, the only place the control
    channel listens: `soundcraft/control.sh` sends each and prints each reply
    on a line of its own, and runs as a command of the session, so it counts
    as use while it waits.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-soundcraft", str(wait_seconds), bufsize=1)
    try:
        process.stdin.write(requests)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    return process


def soundcraft_call(sandbox: modal.Sandbox, method: str, params: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    """Send one request on the session's SoundCraft control channel and return its result.

    `method` and `params` are those of SoundCraft's control protocol:
    `engine.execute` with `{"command", "params"}` runs any of its commands,
    `session.inspect` reads the session, and the `ui.*` methods read and drive
    its window. `timeout` is how many seconds to wait for SoundCraft to
    listen, which it does as its window opens, and then for the reply.
    SoundCraft gives up on a reply itself after 90 s, and a bounce renders
    within the request that asks for it, so a long one is bounced in ranges
    that each fit.

    SoundCraft's channel takes no token, unlike FilmCraft's: it answers
    whatever reaches the Sandbox's loopback, which only a process of the
    session does.

    The result is the reply's `result`, an object for most methods; a result
    that is not one, such as the list `engine.plugins` returns, comes back as
    `{"result": ...}`.

    Raises:
        RuntimeError: SoundCraft refused the request, with its message, or did not answer within `timeout`.
    """
    request = json.dumps({"id": 1, "method": method, "params": params or {}})
    process = soundcraft_requests(sandbox, request + "\n", timeout)
    output = process.stdout.read()
    status = process.wait()
    if not output.strip():
        raise RuntimeError(f"SoundCraft did not answer: {process.stderr.read().strip() or f'status {status}'}")
    reply = json.loads(output.splitlines()[-1])
    if not reply.get("ok"):
        raise RuntimeError(reply.get("error") or output.strip())
    result = reply.get("result")
    return result if isinstance(result, dict) else {"result": result}


def projects(sandbox: modal.Sandbox, app: str | None = None) -> list[dict[str, Any]]:
    """Every app's project files in a session's workspace, or `app`'s alone, as `selkies-modal-projects` lists them.

    One entry per file, sorted by path: its `app` (the catalog's id), `path`,
    `name`, `folder`, `modified` (whole seconds), and `size_bytes`
    (`project_index.py` says which files are an app's). An app that has none
    is answered here, without asking its machine. Asking counts as use of the
    session and is bounded (`PROJECTS_SECONDS`).

    Raises:
        RuntimeError: The session has no such command (a machine from an image before it), it failed, or it did not
            end within its bound, with what it said.
    """
    # Here rather than at the top: the machine's listing locks with fcntl, which a launcher on Windows has not
    from project_index import KINDS

    if app is not None and app not in KINDS:
        return []
    flags = ["--app", app] if app else []
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-projects", *flags, timeout=PROJECTS_SECONDS)
    output = process.stdout.read()
    if process.wait() != 0:
        raise RuntimeError(f"the session's project files could not be read: {process.stderr.read().strip() or 'it did not finish in time'}")
    return json.loads(output)


def unreal_projects(sandbox: modal.Sandbox, quick: bool = False) -> list[dict[str, Any]]:
    """The Unreal projects in an Unreal session's workspace, as `selkies-modal-unreal-projects` describes them.

    One entry per `.uproject`, with its path and name, the engine it was saved
    with (`engine_association` as the file has it; `engine_version` where that
    is a version such as 5.4), its C++ modules, its enabled plugins and whether
    each has its source in the project's `Plugins` folder, its repository with
    whether Git LFS is used and its files fetched, and its size
    (`unreal/projects.py` documents every field). `quick` leaves out the size
    and the LFS state, which walk every file of a project on the Volume, for a
    caller that needs only what the descriptors say. A description is stored
    in the workspace's index of projects under a fingerprint of the project
    and its repository, and served from there while that holds, so it is
    computed once per change. Asking counts as use of the session, as any
    command run in it does, and is bounded (`PROJECTS_SECONDS`), so a slow
    Volume never holds the caller for good.

    Raises:
        RuntimeError: The session has no such command (another application's), it failed, or it did not end within
            its bound, with what it said.
    """
    flags = ["--quick"] if quick else []
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-unreal-projects", *flags, timeout=PROJECTS_SECONDS)
    output = process.stdout.read()
    if process.wait() != 0:
        raise RuntimeError(f"the session's Unreal projects could not be read: {process.stderr.read().strip() or 'it did not finish in time'}")
    return json.loads(output)


def clone_status(sandbox: modal.Sandbox) -> dict[str, Any]:
    """How far an Unreal session's clone of its GitHub repository is, as `selkies-modal-unreal-clone --status` says.

    `state` is `cloning`, `done` (the clone is in `path`, a folder of the
    workspace, whether or not it could be updated), or `failed`; `detail` is
    one line saying what happened or is happening, with Git LFS's progress
    while its files arrive, and why where the clone is not there or was left
    as it was. `path` is null until the clone has started. Asking does not
    count as use of the session, so a page polling it does not keep an
    abandoned session running; the clone itself counts while it runs
    (`unreal/clone.py`).

    Raises:
        RuntimeError: The session was given no repository, or has no such command (another application's).
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-unreal-clone", "--status")
    output = process.stdout.read()
    if process.wait() != 0:
        raise RuntimeError(f"the session's clone status could not be read: {process.stderr.read().strip()}")
    return json.loads(output)


def unreal_view_link(sandbox: modal.Sandbox) -> str:
    """A link that opens an Unreal session's Unreal view, the page beside its desktop.

    The view is its own port (`UNREAL_VIEW_PORT`), reached as the desktop is:
    through Modal's tunnel to it and the session's secret path, which its
    gateway answers under alone (`unreal/view/gateway.py`), so the view works
    in a page's frame, where Modal's connect-token cookie is never sent. A
    session started before its view had a tunnel is reached through a connect
    token instead, which opens in a tab of its own.

    Minting it also writes the TURN relay's public address into the session
    (`UNREAL_TURN_ADDRESS`), which only the launcher can ask Modal for and the
    view's signalling server waits for before it starts (`unreal/player/player.sh`):
    the page that asks for the link is the one about to need the stream. The
    command runs as root, so it hands the folder and the file to the session's
    user, whose services write beside them.
    Asking for it counts as use of the session, as asking for the desktop's
    link does, and so does watching the stream it opens, until the player
    disconnects a viewer who left it alone (`UNREAL_VIEW_SETTINGS`).
    """
    try:
        host, port = tcp_address(sandbox, TURN_PORT)
        relay = f"{host}:{port}"
    except KeyError:
        relay = ""
    process = sandbox.exec(
        "sh",
        "-c",
        'touch "$SELKIES_MODAL_ACTIVITY_FILE" && if [ -n "$1" ]; then mkdir -p "$(dirname "$2")" && '
        'printf "%s" "$1" > "$2.new" && mv "$2.new" "$2" && chown 1000:1000 "$(dirname "$2")" "$2"; fi && '
        'printf "%s" "${SELKIES_SUBFOLDER:-}"',
        "sh",
        relay,
        UNREAL_TURN_ADDRESS,
    )
    path = process.stdout.read().strip()
    process.wait()
    tunnel = sandbox.tunnels().get(UNREAL_VIEW_PORT) if path else None
    if tunnel is not None:
        return f"{tunnel.url}/{path}/?{UNREAL_VIEW_SETTINGS}"
    credentials = sandbox.create_connect_token(port=UNREAL_VIEW_PORT)
    return f"{credentials.url}/?_modal_connect_token={credentials.token}&{UNREAL_VIEW_SETTINGS}"


def cadcraft_requests(sandbox: modal.Sandbox, requests: str, wait_seconds: int) -> modal.container_process.ContainerProcess:
    """Hand JSON requests, one per line, to the session's CADCraft and return the process printing its replies.

    The requests go from inside the Sandbox, the only place the control
    channel listens and its token is: `cadcraft/control.sh` adds the token
    CADCraft wrote as it started to each and prints each reply on a line of its
    own, and runs as a command of the session, so it counts as use while it
    waits.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-cadcraft", str(wait_seconds), bufsize=1)
    try:
        process.stdin.write(requests)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    return process


def cadcraft_call(sandbox: modal.Sandbox, method: str, params: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    """Send one request on the session's CADCraft control channel and return its result.

    `method` and `params` are those of CADCraft's control protocol:
    `engine.execute` with `{"command", "params"}` runs any of its commands,
    `cmdline.input` with `{"text"}` types at its command line as a person does,
    `drawing.inspect` reads the drawing back, and the `ui.*` methods read and
    drive its window. `timeout` is how many seconds to wait for CADCraft to be
    ready, which it is as its window opens, and then for the reply. CADCraft
    gives up on a reply itself after 60 s, saying whether the request had
    started, which the error raised here repeats (`timeout (may-have-run)`):
    the drawing is inspected before such a request is sent again.

    The result is the reply's `result`, an object for most methods; a result
    that is not one, such as the list `engine.commands` returns, comes back as
    `{"result": ...}`.

    Raises:
        RuntimeError: CADCraft refused the request, with its message, or did not answer within `timeout`.
    """
    request = json.dumps({"id": 1, "method": method, "params": params or {}})
    process = cadcraft_requests(sandbox, request + "\n", timeout)
    output = process.stdout.read()
    status = process.wait()
    if not output.strip():
        raise RuntimeError(f"CADCraft did not answer: {process.stderr.read().strip() or f'status {status}'}")
    reply = json.loads(output.splitlines()[-1])
    if not reply.get("ok"):
        state = f" ({reply['state']})" if reply.get("state") else ""
        raise RuntimeError(f"{reply.get('error') or output.strip()}{state}")
    result = reply.get("result")
    return result if isinstance(result, dict) else {"result": result}


def vectorcraft_requests(sandbox: modal.Sandbox, requests: str, wait_seconds: int) -> modal.container_process.ContainerProcess:
    """Hand JSON requests, one per line, to the session's VectorCraft and return the process printing its replies.

    The requests go from inside the Sandbox, the only place the control
    channel listens and the session's token is: `vectorcraft/control.sh` signs
    in on a connection of its own for each, where the release takes a sign-in,
    and prints each reply on a line of its own. It runs as a command of the
    session, so it counts as use while it waits.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-vectorcraft", str(wait_seconds), bufsize=1)
    try:
        process.stdin.write(requests)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    return process


def vectorcraft_call(sandbox: modal.Sandbox, method: str, params: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    """Send one request on the session's VectorCraft control channel and return its result.

    `method` and `params` are those of VectorCraft's control protocol:
    `engine.execute` with `{"command", "params"}` runs any of its commands,
    `document.inspect` reads the document, `app.open` opens a file, and the
    `ui.*` methods read and drive its window. `timeout` is how many seconds to
    wait for VectorCraft to listen, which it does a few seconds after its
    window opens, and then for the reply. VectorCraft gives up on a reply
    itself after 60 s. The paths a request names are read against the
    session's project folder, the only folder the channel may read and write
    (`vectorcraft/autostart`).

    The result is the reply's `result`, an object for most methods; a result
    that is not one, such as the null a command that returns nothing answers
    with, comes back as `{"result": ...}`.

    Raises:
        RuntimeError: VectorCraft refused the request, with its message, or did not answer within `timeout`.
    """
    request = json.dumps({"id": 1, "method": method, "params": params or {}})
    process = vectorcraft_requests(sandbox, request + "\n", timeout)
    output = process.stdout.read()
    status = process.wait()
    if not output.strip():
        raise RuntimeError(f"VectorCraft did not answer: {process.stderr.read().strip() or f'status {status}'}")
    reply = json.loads(output.splitlines()[-1])
    if not reply.get("ok"):
        raise RuntimeError(reply.get("error") or output.strip())
    result = reply.get("result")
    return result if isinstance(result, dict) else {"result": result}


def lightcraft_requests(sandbox: modal.Sandbox, requests: str, wait_seconds: int) -> modal.container_process.ContainerProcess:
    """Hand JSON requests, one per line, to the session's LightCraft and return the process printing its replies.

    As `filmcraft_requests`, through `lightcraft/control.sh`: from inside the
    Sandbox, the only place the control channel listens, as a command of the
    session, so it counts as use while it waits.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-lightcraft", str(wait_seconds), bufsize=1)
    try:
        process.stdin.write(requests)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    return process


def lightcraft_call(sandbox: modal.Sandbox, method: str, params: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    """Send one request on the session's LightCraft control channel and return its result.

    `method` and `params` are those of LightCraft's control protocol:
    `engine.execute` with `{"command", "params"}` runs any of its commands, and
    the `ui.*` methods read and drive its window. `timeout` is how many seconds
    to wait for LightCraft to listen and then for the reply. LightCraft gives up
    on a reply itself after 60 s, so a long export is started with
    `background: true` and followed with `ui.inspect`'s `export`.

    The result is the reply's `result`, an object for most methods; a result
    that is not one, such as the list `develop.controls` returns or the `null`
    of a command with nothing to say, comes back as `{"result": ...}`.

    Raises:
        RuntimeError: LightCraft refused the request, with its message, or did not answer within `timeout`.
    """
    request = json.dumps({"id": 1, "method": method, "params": params or {}})
    process = lightcraft_requests(sandbox, request + "\n", timeout)
    output = process.stdout.read()
    status = process.wait()
    if not output.strip():
        raise RuntimeError(f"LightCraft did not answer: {process.stderr.read().strip() or f'status {status}'}")
    reply = json.loads(output.splitlines()[-1])
    if not reply.get("ok"):
        raise RuntimeError(reply.get("error") or output.strip())
    result = reply.get("result")
    return result if isinstance(result, dict) else {"result": result}


def photocraft_requests(sandbox: modal.Sandbox, requests: str, wait_seconds: int) -> modal.container_process.ContainerProcess:
    """Hand JSON requests, one per line, to the session's PhotoCraft and return the process printing its replies.

    The requests go from inside the Sandbox, the only place the control
    channel listens and its token is: `photocraft/control.sh` authenticates a
    connection for each by PhotoCraft's challenge, which proves the token to
    both sides without sending it, and prints each reply on a line of its own.
    It runs as a command of the session, so it counts as use while it waits.
    """
    process = sandbox.exec("/usr/local/bin/selkies-modal-run", "selkies-modal-photocraft", str(wait_seconds), bufsize=1)
    try:
        process.stdin.write(requests)
        process.stdin.write_eof()
        process.stdin.drain()
    except modal.exception.Error:
        # The command ended before it read anything; its status and output say why
        pass
    return process


def photocraft_call(sandbox: modal.Sandbox, method: str, params: dict[str, Any] | None = None, timeout: int = 60) -> dict[str, Any]:
    """Send one request on the session's PhotoCraft control channel and return its result.

    `method` and `params` are those of PhotoCraft's control protocol:
    `engine.execute` with `{"command", "params"}` runs any of its commands,
    `app.open` and `app.save` read and write files of the project folder, the
    one folder the channel may touch, and the `ui.*` methods read and drive its
    window. `timeout` is how many seconds to wait for PhotoCraft to listen,
    which it does a few seconds after its window opens, and then for the reply.
    PhotoCraft gives up on a reply itself after 60 s without undoing what it
    started, so a long filter or save is started with `"wait": false` and
    followed with `jobs.list`.

    The result is the reply's `result`, an object for most methods; a result
    that is not one, such as the list `engine.commands` returns, comes back as
    `{"result": ...}`.

    Raises:
        RuntimeError: PhotoCraft refused the request, with its message, or did not answer within `timeout`.
    """
    request = json.dumps({"id": 1, "method": method, "params": params or {}})
    process = photocraft_requests(sandbox, request + "\n", timeout)
    output = process.stdout.read()
    status = process.wait()
    if not output.strip():
        raise RuntimeError(f"PhotoCraft did not answer: {process.stderr.read().strip() or f'status {status}'}")
    reply = json.loads(output.splitlines()[-1])
    if not reply.get("ok"):
        raise RuntimeError(reply.get("error") or output.strip())
    result = reply.get("result")
    return result if isinstance(result, dict) else {"result": result}


def screenshot(sandbox: modal.Sandbox) -> bytes:
    """The session's screen as a JPEG no wider than 1280 pixels, small enough to hand to a model.

    Selkies takes the picture (`/api/screenshot`, a PNG at the display's size),
    asked from inside the Sandbox with the master token that never leaves it.

    Raises:
        RuntimeError: Selkies or the conversion refused, with what it said.
    """
    process = sandbox.exec(
        "sh",
        "-c",
        'curl -fsS -m 20 -H "Authorization: Bearer $SELKIES_MASTER_TOKEN" '
        '"http://127.0.0.1:${SELKIES_PORT:-8080}${SELKIES_SUBFOLDER:+/$SELKIES_SUBFOLDER}/api/screenshot" | '
        # The comma is escaped for ffmpeg, which otherwise reads it as the end of the filter
        "ffmpeg -loglevel error -i pipe:0 -vf 'scale=min(1280\\,iw):-2' -q:v 4 -f mjpeg pipe:1 | base64 -w0",
    )
    picture = process.stdout.read()
    if process.wait() != 0 or not picture:
        raise RuntimeError(f"no screenshot: {process.stderr.read().strip()}")
    return base64.b64decode(picture)


def read_file(sandbox: modal.Sandbox, path: str, limit: int) -> bytes:
    """A file of the session, whole, for one small enough to hold: a preview on its way to the person.

    Raises:
        RuntimeError: The file could not be read, with what the session said.
        ValueError: The file is larger than `limit` bytes; nothing of it is returned.
    """
    # One byte past the limit is asked for, so a file over it is known without reading the rest
    process = sandbox.exec("head", "-c", str(limit + 1), "--", path, text=False)
    data = process.stdout.read()
    if process.wait() != 0:
        raise RuntimeError(f"could not read {path}: {process.stderr.read().decode(errors='replace').strip()}")
    if len(data) > limit:
        raise ValueError(f"{path} is larger than {limit} bytes")
    return data


# The bytes of a transfer in hand at once: what one write to a session's command carries (its buffer takes 16 MiB),
# large enough that the round trip each write waits on does not set the pace
SEND_PIECE = 8 * 1024 * 1024
# Says what is at $1:`folder`, a file's size in bytes, or status 44 for neither
MEASURE = 'if [ -d "$1" ]; then echo folder; elif [ -f "$1" ]; then stat -c %s "$1"; else exit 44; fi'
# Writes standard input at $1 under a name of its own, moved into place only once all $2 bytes arrived
RECEIVE_FILE = (
    'set -e; mkdir -p "$(dirname "$1")"; part="$1.part-$$"; trap \'rm -f "$part"\' EXIT; cat > "$part"; '
    'got="$(stat -c %s "$part")"; [ "$got" = "$2" ] || { echo "received $got of $2 bytes" >&2; exit 1; }; '
    'mv -f "$part" "$1"'
)
# Unpacks the tar stream on standard input into the folder $1
RECEIVE_FOLDER = 'set -e; mkdir -p "$1"; tar -C "$1" -xf -'
# Write the file, or the folder as a tar stream, at $1 to standard output, as a process whose ID is kept in $2
SEND_FILE = 'echo $$ > "$2"; exec cat -- "$1"'
SEND_FOLDER = 'echo $$ > "$2"; exec tar -C "$1" -cf - .'


def send_file(
    source: modal.Sandbox,
    path: str,
    target: modal.Sandbox,
    to_path: str,
    keep_going: Callable[[], bool] | None = None,
) -> int:
    """Copy a file or a folder of one running session to a path of another, and return the bytes carried.

    Two sessions that mount the same Volume do not see what the other writes
    while both run: each sees the Volume as it was when its Sandbox started,
    and Modal refuses to reload a Volume under an application that has files
    open on it (`Sandbox.reload_volumes`), which a session's application
    always has. So the bytes go through this side instead: a command of
    `source` writes the file to its standard output, and each piece is handed,
    as it arrives, to a command of `target` that writes it at `to_path`.
    Nothing is held here but the piece in hand, so a file of any size passes
    in the memory of one piece, and nothing touches a disk on the way.

    The receiving command writes under a name of its own beside `to_path` and
    moves the file into place only once every byte arrived, so an application
    watching the folder never opens half a file and a transfer cut short
    leaves nothing behind. A folder goes as a tar stream, unpacked over
    `to_path`. Both commands run as commands of their sessions
    (`selkies-modal-run`): the file is the session user's, and a long transfer
    counts as use of both sessions. What `target` receives is in its own mount
    of the Volume, so it is committed to the Volume from there as anything
    else that session writes is, beside the copy `source` wrote.

    `keep_going` is asked between pieces; once it says no, the transfer stops
    and nothing is left at `to_path`.

    Raises:
        FileNotFoundError: `source` has no file or folder at `path`.
        InterruptedError: `keep_going` said to stop.
        RuntimeError: Either session's command failed, with what it said.
    """
    run = "/usr/local/bin/selkies-modal-run"
    measure = source.exec(run, "sh", "-c", MEASURE, "sh", path)
    found = measure.stdout.read().strip()
    if measure.wait() != 0:
        raise FileNotFoundError(path)
    pid_file = f"/tmp/selkies-modal/send-{token_hex(8)}.pid"
    if found == "folder":
        reader = source.exec(run, "sh", "-c", SEND_FOLDER, "sh", path, pid_file, text=False)
        writer = target.exec(run, "sh", "-c", RECEIVE_FOLDER, "sh", to_path, text=False)
    else:
        reader = source.exec(run, "sh", "-c", SEND_FILE, "sh", path, pid_file, text=False)
        writer = target.exec(run, "sh", "-c", RECEIVE_FILE, "sh", to_path, found, text=False)
    carried = 0
    piece = bytearray()
    stopped = broken = False

    def hand_over() -> None:
        """Send the piece in hand and wait until the writer took it, so no more than a piece is ever held."""
        nonlocal carried
        writer.stdin.write(bytes(piece))
        writer.stdin.drain()
        carried += len(piece)
        piece.clear()

    try:
        for read in reader.stdout:
            piece += read
            if len(piece) < SEND_PIECE:
                continue
            if keep_going is not None and not keep_going():
                stopped = True
                break
            hand_over()
        if not stopped and piece:
            hand_over()
        writer.stdin.write_eof()
        writer.stdin.drain()
    except modal.exception.Error:
        # The writer ended before it took everything; its own words say why, below
        broken = True
    received = writer.wait()
    if stopped or broken:
        # The reader is blocked writing to a stream nobody reads now, and would count as use of its session forever
        source.exec("sh", "-c", 'kill "$(cat "$1")"; rm -f "$1"', "sh", pid_file).wait()
    else:
        source.exec("rm", "-f", pid_file).wait()
    if stopped:
        # A file short of its size was never moved into place; a folder's unpacked part is removed
        if found == "folder":
            target.exec(run, "rm", "-rf", "--", to_path).wait()
        raise InterruptedError(f"stopped after {carried} bytes")
    if received != 0 or broken:
        said = writer.stderr.read().decode(errors="replace").strip()
        raise RuntimeError(f"could not write {to_path}: {said or f'the transfer broke after {carried} bytes'}")
    if reader.wait() != 0:
        raise RuntimeError(f"could not read {path}: {reader.stderr.read().decode(errors='replace').strip()}")
    return carried


def drive_sign_in(sandbox: modal.Sandbox, wait_seconds: int) -> str:
    """Have the person at a session sign in to Google in its Firefox, and return the token rclone was granted.

    rclone's own sign-in (`rclone authorize drive`) waits on the Sandbox's
    loopback for Google to send the person back, so the sign-in happens in the
    session's Firefox, the one browser that reaches that address: nothing is
    pasted, and no key file exists, which is what an organization that forbids
    service account keys leaves. The token carries a refresh token, with which
    rclone stays signed in until the person revokes its access in their Google
    account.

    The sign-in gets a Firefox window of its own, on a profile of its own, which
    is closed once the sign-in is over: a command `selkies-modal-run` runs has
    no way into a Firefox the session already has open, so asking that one for
    a tab starts a second Firefox that waits on its profile instead. It starts
    in a process session of its own (`setsid`), since the session counts a
    command `selkies-modal-run` runs as use for as long as it runs.

    Raises:
        SystemExit: rclone did not start a sign-in, or nobody finished it within `wait_seconds`.
    """
    process = sandbox.exec(
        "/usr/local/bin/selkies-modal-run",
        "timeout",
        str(wait_seconds),
        "rclone",
        "authorize",
        "drive",
        "--auth-no-open-browser",
        bufsize=1,
    )
    said = []
    for line in process.stderr:
        said.append(line)
        sign_in = re.search(r"http://127\.0\.0\.1:\d+/auth\?state=[\w-]+", line)
        if sign_in:
            break
    else:
        process.wait()
        raise SystemExit(f"selkies-modal: rclone started no sign-in: {''.join(said).strip()}")
    browser = "/tmp/selkies-modal-sign-in"
    sandbox.exec(
        "/usr/local/bin/selkies-modal-run",
        "sh",
        "-c",
        'rm -rf "$1" && mkdir -p "$1" && '
        'setsid -f sh -c \'echo $$ > "$1.pid"; exec firefox --no-remote --profile "$1" --new-window "$2"\' sh "$1" "$2" '
        "> /dev/null 2>&1",
        "sh",
        browser,
        sign_in.group(0),
    ).wait()
    say(f"Google's sign-in is open in a Firefox window on the session; waiting up to {wait_seconds // 60} min for it")
    output = process.stdout.read()
    status = process.wait()
    sandbox.exec("sh", "-c", 'kill "$(cat "$1.pid")"; rm -rf "$1" "$1.pid"', "sh", browser).wait()
    token = re.search(r"--->\n(.+)\n<---End paste", output)
    if status != 0 or not token:
        reason = "nobody signed in in time" if status == 124 else f"rclone ended with status {status}"
        raise SystemExit(f"selkies-modal: Google Drive is not connected: {reason}")
    return token.group(1)


def up(args: argparse.Namespace) -> int:
    """Start the session, or return the one already running under that name, and print its link."""
    sandbox = find_session(args.name)
    if sandbox is not None:
        say(f"{args.name} is already running as {sandbox.object_id}")
        print(session_link(sandbox))
        return 0

    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    started = time.monotonic()
    workspace = f"/{args.workspace}" if args.workspace else None
    image = (nuke_image(args.workspace) if args.app == "nuke" else session_image(args.app)).build(app)
    say(f"image {image.object_id} ready after {time.monotonic() - started:.0f} s")

    started = time.monotonic()
    sandbox = start_session(
        app,
        args.name,
        gpu=None if args.gpu == "none" else args.gpu,
        cpu=(args.cpu, args.cpu_limit) if args.cpu_limit else args.cpu,
        memory=args.memory,
        idle_seconds=round(args.idle_minutes * 60),
        lifetime_seconds=round(args.lifetime_hours * 3600),
        env=dict(item.split("=", 1) for item in args.env),
        workspace=workspace,
        extra_secrets=tuple(args.secret),
        tags={"session": args.name, "gpu": args.gpu, "app": args.app},
        image=image,
        application=args.app,
        tcp_ports=tuple(args.tcp_port),
    )
    where = "without a GPU" if args.gpu == "none" else f"on {args.gpu}"
    say(f"{args.name} is {sandbox.object_id} {where}; waiting for Selkies")
    sandbox.wait_until_ready(timeout=args.ready_timeout)
    say(
        f"Selkies listens after {time.monotonic() - started:.0f} s; the session ends after "
        f"{args.idle_minutes:g} min unused, or {args.lifetime_hours:g} h in all"
    )
    for port in args.tcp_port:
        host, public = tcp_address(sandbox, port)
        say(f"TCP port {port} is reached at {host}:{public}")
    if args.app == "unreal":
        say(f"the Unreal view is {unreal_view_link(sandbox)}")
    print(session_link(sandbox))
    return 0


def url(args: argparse.Namespace) -> int:
    """Print a new link to a running session, or to an Unreal session's Unreal view."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    print(unreal_view_link(sandbox) if args.view == "unreal" else session_link(sandbox))
    return 0


def ls(_args: argparse.Namespace) -> int:
    """List the running sessions."""
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    for sandbox in modal.Sandbox.list(app_id=app.app_id):
        tags = sandbox.get_tags()
        print(f"{tags.get('session', '?')}\t{tags.get('gpu', '?')}\t{sandbox.object_id}")
    return 0


def run(args: argparse.Namespace) -> int:
    """Run a command in the session's environment and return its status."""
    command = args.arguments[1:] if args.arguments[:1] == ["--"] else args.arguments
    if not command:
        raise SystemExit("selkies-modal: exec takes a command after --")
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = sandbox.exec(
        "/usr/local/bin/selkies-modal-run", *command, stdout=StreamType.STDOUT, stderr=StreamType.STDOUT
    )
    return process.wait()


def blender(args: argparse.Namespace) -> int:
    """Run the Python on standard input inside the session's Blender and print what it printed."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    status, output = blender_python(sandbox, sys.stdin.read(), args.wait)
    sys.stdout.write(output)
    return status


def filmcraft(args: argparse.Namespace) -> int:
    """Send the JSON requests on standard input, one per line, to the session's FilmCraft and print each reply."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = filmcraft_requests(sandbox, sys.stdin.read(), args.wait)
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    status = process.wait()
    sys.stderr.write(process.stderr.read())
    return status


def soundcraft(args: argparse.Namespace) -> int:
    """Send the JSON requests on standard input, one per line, to the session's SoundCraft and print each reply."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = soundcraft_requests(sandbox, sys.stdin.read(), args.wait)
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    status = process.wait()
    sys.stderr.write(process.stderr.read())
    return status


def cadcraft(args: argparse.Namespace) -> int:
    """Send the JSON requests on standard input, one per line, to the session's CADCraft and print each reply."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = cadcraft_requests(sandbox, sys.stdin.read(), args.wait)
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    status = process.wait()
    sys.stderr.write(process.stderr.read())
    return status


def vectorcraft(args: argparse.Namespace) -> int:
    """Send the JSON requests on standard input, one per line, to the session's VectorCraft and print each reply."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = vectorcraft_requests(sandbox, sys.stdin.read(), args.wait)
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    status = process.wait()
    sys.stderr.write(process.stderr.read())
    return status


def lightcraft(args: argparse.Namespace) -> int:
    """Send the JSON requests on standard input, one per line, to the session's LightCraft and print each reply."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = lightcraft_requests(sandbox, sys.stdin.read(), args.wait)
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    status = process.wait()
    sys.stderr.write(process.stderr.read())
    return status


def photocraft(args: argparse.Namespace) -> int:
    """Send the JSON requests on standard input, one per line, to the session's PhotoCraft and print each reply."""
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    process = photocraft_requests(sandbox, sys.stdin.read(), args.wait)
    for line in process.stdout:
        sys.stdout.write(line)
        sys.stdout.flush()
    status = process.wait()
    sys.stderr.write(process.stderr.read())
    return status


def send(args: argparse.Namespace) -> int:
    """Copy a file or a folder of one running session to another (`send_file`), and say what it carried and how fast."""
    source, target = find_session(args.name), find_session(args.to)
    for name, found in ((args.name, source), (args.to, target)):
        if found is None:
            raise SystemExit(f"selkies-modal: no session named {name} is running")
    started = time.monotonic()
    try:
        carried = send_file(source, args.path, target, args.to_path or args.path)
    except FileNotFoundError:
        raise SystemExit(f"selkies-modal: {args.name} has no {args.path}") from None
    except RuntimeError as error:
        raise SystemExit(f"selkies-modal: {error}") from None
    seconds = time.monotonic() - started
    megabytes = carried / (1024 * 1024)
    say(f"{megabytes:.1f} MB in {seconds:.1f} s, {megabytes / max(seconds, 0.001):.1f} MB/s")
    return 0


def down(args: argparse.Namespace) -> int:
    """Stop a session, which ends its billing; its workspace stays."""
    sandbox = find_session(args.name)
    if sandbox is None:
        say(f"no session named {args.name} is running")
        return 0
    stop_session(sandbox)
    say(f"{args.name} ({sandbox.object_id}) stopped")
    return 0


def unreal_editor(args: argparse.Namespace) -> int:
    """Keep one of Epic's Linux downloads of the editor for every Unreal session, and build their image with it.

    The download is made once, in an Unreal session, by an account signed in
    to Epic: its Firefox saves into that session's workspace (`Downloads`), so
    the file is at `users/<user id>/Downloads/<name>.zip` on the Volume. It is
    copied within the Volume into `UNREAL_EDITOR_FOLDER`, where `session_image`
    finds the newest, and the image is built here rather than at the first
    session's start. The control plane picks the new image up at its next
    container, so deploy after this.
    """
    name = PurePosixPath(args.source).name
    if not UNREAL_EDITOR_ARCHIVE.fullmatch(name):
        raise SystemExit(f"selkies-modal: {name} is not a download of Epic's Linux editor (Linux_Unreal_Engine_<version>.zip)")
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    say(f"copying {args.source} to {UNREAL_EDITOR_FOLDER}/ on the Volume")
    volume.copy_files([args.source.strip("/")], f"{UNREAL_EDITOR_FOLDER}/{name}")
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    started = time.monotonic()
    image = session_image("unreal").build(app)
    say(f"unreal: image {image.object_id} with {unreal_editor_archive()} ready after {time.monotonic() - started:.0f} s")
    return 0


def unreal_templates(args: argparse.Namespace) -> int:
    """Build the store of pre-built game templates for the Unreal image's editor, then the image with it.

    A machine of the Unreal image, with a GPU and the store's folder of the
    Volume (`UNREAL_TEMPLATE_FOLDER`) mounted and nothing else of it, runs
    `selkies-modal-unreal-templates build` there (`unreal/templates_store.py`):
    each template assembled, opened, played, and left to compile, then kept
    with its cache under the editor's version and changelist. The image is
    built after, with the store as a layer (`templates_layer`). Run it after
    `unreal-editor` installs a new engine, since a store is read only by the
    engine it was built with, then deploy the control plane.
    """
    if unreal_editor_archive() is None:
        raise SystemExit("selkies-modal: no download of the editor is kept yet (unreal-editor), so there is nothing to build templates with")
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    image = session_image("unreal").build(app)
    volume = modal.Volume.from_name(VOLUME_NAME, create_if_missing=True)
    store = "/mnt/templates"
    only = " ".join(f"--only {shlex.quote(name)}" for name in args.only)
    say(f"building the templates on a {args.gpu} machine into {UNREAL_TEMPLATE_FOLDER}/ on the Volume")
    started = time.monotonic()
    sandbox = modal.Sandbox.create(
        "sh",
        "-c",
        f"chown 1000:1000 {store} && exec setpriv --reuid=1000 --regid=1000 --init-groups env HOME=/home/ubuntu "
        f"selkies-modal-unreal-templates build --store {store} {only}",
        app=app,
        image=image,
        gpu=args.gpu,
        cpu=(8.0, 24.0),
        memory=32768,
        timeout=4 * 3600,
        volumes={store: volume.with_mount_options(sub_path=f"/{UNREAL_TEMPLATE_FOLDER}")},
        tags={"session": "unreal-templates", "app": "unreal"},
    )
    for line in sandbox.stderr:
        print(line, end="", file=sys.stderr)
    outcome = sandbox.stdout.read()
    sandbox.wait()
    print(outcome, end="")
    if sandbox.returncode != 0:
        raise SystemExit(f"selkies-modal: the templates did not all build (status {sandbox.returncode}); the image was not built")
    say(f"the templates built in {time.monotonic() - started:.0f} s; building the Unreal image with them")
    started = time.monotonic()
    image = session_image("unreal").build(app)
    say(f"unreal: image {image.object_id} with the store {template_store_stamp()} ready after {time.monotonic() - started:.0f} s")
    return 0


def build(args: argparse.Namespace) -> int:
    """Build the applications' session images without starting a session, so the next `up` starts from Modal's cache.

    Modal builds an image the first time a Sandbox asks for it and keeps it,
    so after a change to an image (a pin moved, the studio's Python, an
    engine's script) the first session of each application would otherwise
    wait for every layer above the change to build, a minute or more. With no
    `--app`, every application's image is built at once, in parallel: run it
    after each deploy that changes this folder. A definition already built
    returns at once. The images that are a person's own, Nuke with their
    install and Unreal Engine with their editor, are built at their first
    start, over these.
    """
    app = modal.App.lookup(APP_NAME, create_if_missing=True)
    apps = args.app or list(APPS)

    def built(name: str) -> tuple[str, str, float]:
        started = time.monotonic()
        image = session_image(name).build(app)
        return name, image.object_id, time.monotonic() - started

    failed = 0
    with ThreadPoolExecutor(max_workers=len(apps)) as pool:
        for future in as_completed([pool.submit(built, name) for name in apps]):
            try:
                name, image_id, seconds = future.result()
            except modal.exception.Error as error:
                failed += 1
                print(f"selkies-modal: an image did not build: {error}", file=sys.stderr)
                continue
            say(f"{name}: image {image_id} ready after {seconds:.0f} s")
    return 1 if failed else 0


def drive_login(args: argparse.Namespace) -> int:
    """Connect Google Drive through a person's sign-in in a session, and keep the access as a Modal Secret.

    The Secret holds the remote `gdrive` as rclone reads it from the
    environment (`RCLONE_CONFIG_GDRIVE_...`), rooted at the folder `--folder`
    names or at the account's own drive, so a session started with `--secret`
    copies to and from it with no setup. A folder reaches what was shared with
    the account however it was shared, in a shared drive, in someone's own
    drive, or by its link, where a shared drive takes membership of it. The
    access is tried from the session before it is kept, and what the folder
    holds is printed: a sign-in that reaches nothing replaces no Secret that
    worked.
    """
    sandbox = find_session(args.name)
    if sandbox is None:
        raise SystemExit(f"selkies-modal: no session named {args.name} is running")
    values = {
        "RCLONE_CONFIG_GDRIVE_TYPE": "drive",
        "RCLONE_CONFIG_GDRIVE_SCOPE": "drive",
        "RCLONE_CONFIG_GDRIVE_ROOT_FOLDER_ID": args.folder,
        "RCLONE_CONFIG_GDRIVE_TOKEN": drive_sign_in(sandbox, round(args.wait_minutes * 60)),
    }
    check = sandbox.exec(
        "/usr/local/bin/selkies-modal-run",
        "rclone",
        "lsf",
        "--max-depth",
        "1",
        "gdrive:",
        secrets=[modal.Secret.from_dict(values)],
    )
    listing = check.stdout.read()
    if check.wait() != 0:
        raise SystemExit(f"selkies-modal: signed in, but Google Drive refused: {check.stderr.read().strip()}")
    modal.Secret.objects.create(args.secret, values, allow_existing=True)
    modal.Secret.from_name(args.secret).update(values)
    say(f"Google Drive is connected as the Secret {args.secret}; a session started with --secret {args.secret} has it as gdrive:")
    sys.stdout.write(listing)
    return 0


def workspace_directory(value: str) -> str:
    """A `--workspace` argument: a directory of the Volume, as words joined by slashes."""
    parts = value.strip("/").split("/")
    if not all(part and part not in (".", "..") and part.replace("-", "").replace("_", "").isalnum() for part in parts):
        raise argparse.ArgumentTypeError(f"{value!r} is not a directory name like team/nuke")
    return "/".join(parts)


def environment_assignment(value: str) -> str:
    """An `--env` argument, which has to be `NAME=value`."""
    if "=" not in value or value.startswith("="):
        raise argparse.ArgumentTypeError(f"{value!r} is not NAME=value")
    return value


def parser() -> argparse.ArgumentParser:
    """The command line: one subcommand per verb, each naming its session with `--name`."""
    top = argparse.ArgumentParser(prog="selkies-modal", description=__doc__.splitlines()[0])
    commands = top.add_subparsers(dest="verb", required=True)

    def command(name: str, handler, summary: str) -> argparse.ArgumentParser:
        sub = commands.add_parser(name, help=summary, description=summary)
        sub.set_defaults(handler=handler)
        return sub

    def named(sub: argparse.ArgumentParser) -> argparse.ArgumentParser:
        sub.add_argument("--name", default="blender", help="the session's name (default: %(default)s)")
        return sub

    start = named(command("up", up, "Start a session, or return the one running, and print its link."))
    start.add_argument("--app", choices=APPS, default="blender", help="the application the session runs (default: %(default)s)")
    start.add_argument(
        "--workspace",
        type=workspace_directory,
        # Not "": argparse runs a string default through `type`, which refuses it
        default=None,
        help="the directory of the workspace Volume the session keeps its files in (default: all of it)",
    )
    start.add_argument(
        "--gpu",
        default="T4",
        help="a GPU type Modal offers, such as T4, L4, or A10, or none to render and encode in software (default: %(default)s)",
    )
    start.add_argument("--cpu", type=float, default=2.0, help="CPU cores reserved; more are used as needed (default: %(default)s)")
    start.add_argument(
        "--cpu-limit",
        type=float,
        default=None,
        help="the most CPU cores the session may use, as Moody's machines burst for a build (default: Modal's own)",
    )
    start.add_argument("--memory", type=int, default=4096, help="MiB of memory reserved (default: %(default)s)")
    start.add_argument(
        "--idle-minutes", type=float, default=10.0, help="end the session after this long unused; 0 never (default: %(default)s)"
    )
    start.add_argument(
        "--lifetime-hours", type=float, default=8.0, help="end the session after this long whatever it is doing, 24 at most (default: %(default)s)"
    )
    start.add_argument("--ready-timeout", type=int, default=600, help="seconds to wait for Selkies to listen (default: %(default)s)")
    start.add_argument(
        "--secret",
        action="append",
        default=[],
        metavar="NAME",
        help="a Modal Secret whose variables the session gets, such as the Drive access rclone reads; repeatable",
    )
    start.add_argument(
        "--tcp-port",
        action="append",
        default=[],
        type=int,
        metavar="PORT",
        help="a port of the session Modal exposes as raw TCP, open to any address, at a public address up prints; repeatable",
    )
    start.add_argument(
        "--env",
        action="append",
        default=[],
        type=environment_assignment,
        metavar="NAME=value",
        help="a variable for the session, such as SELKIES_DESKTOP=true or SELKIES_ENCODER=av1enc; repeatable",
    )
    link = named(command("url", url, "Print a new link to a running session."))
    link.add_argument(
        "--view",
        choices=("desktop", "unreal"),
        default="desktop",
        help="the page the link opens: the desktop, or an Unreal session's Unreal view (default: %(default)s)",
    )
    command("ls", ls, "List the running sessions.")
    execute = named(command("exec", run, "Run a command in a session's environment."))
    execute.add_argument("arguments", nargs=argparse.REMAINDER, metavar="-- command", help="the command and its arguments")
    script = named(command("blender", blender, "Run the Python on standard input inside a session's Blender."))
    script.add_argument("--wait", type=int, default=120, help="seconds to wait for Blender to answer (default: %(default)s)")
    control = named(
        command("filmcraft", filmcraft, "Send the JSON requests on standard input, one per line, to a session's FilmCraft.")
    )
    control.add_argument(
        "--wait", type=int, default=60, help="seconds to wait for FilmCraft to be ready and for each reply (default: %(default)s)"
    )
    sound = named(
        command("soundcraft", soundcraft, "Send the JSON requests on standard input, one per line, to a session's SoundCraft.")
    )
    sound.add_argument(
        "--wait", type=int, default=60, help="seconds to wait for SoundCraft to listen and for each reply (default: %(default)s)"
    )
    drafting = named(
        command("cadcraft", cadcraft, "Send the JSON requests on standard input, one per line, to a session's CADCraft.")
    )
    drafting.add_argument(
        "--wait", type=int, default=60, help="seconds to wait for CADCraft to be ready and for each reply (default: %(default)s)"
    )
    vector = named(
        command("vectorcraft", vectorcraft, "Send the JSON requests on standard input to a session's VectorCraft control channel.")
    )
    vector.add_argument("--wait", type=int, default=60, help="seconds to wait for VectorCraft to answer (default: %(default)s)")
    develop = named(
        command("lightcraft", lightcraft, "Send the JSON requests on standard input, one per line, to a session's LightCraft.")
    )
    develop.add_argument(
        "--wait", type=int, default=60, help="seconds to wait for LightCraft to listen and for each reply (default: %(default)s)"
    )
    control = named(
        command("photocraft", photocraft, "Send the JSON requests on standard input, one per line, to a session's PhotoCraft.")
    )
    control.add_argument(
        "--wait", type=int, default=60, help="seconds to wait for PhotoCraft to be ready and for each reply (default: %(default)s)"
    )
    carry = named(command("send", send, "Copy a file or a folder of a running session to another running session."))
    carry.add_argument("--to", required=True, metavar="NAME", help="the session that receives it")
    carry.add_argument("path", help="the file or folder, as a path in the sending session")
    carry.add_argument("to_path", nargs="?", help="where it goes in the receiving session (default: the same path)")
    named(command("down", down, "Stop a session."))
    drive = named(
        command("drive-login", drive_login, "Connect Google Drive by a sign-in in a session's Firefox, kept as a Modal Secret.")
    )
    drive.add_argument(
        "--folder", default="", metavar="ID", help="the Drive folder gdrive: opens on, from its address (default: the account's own drive)"
    )
    drive.add_argument("--secret", default="gdrive", help="the Modal Secret to keep the access in (default: %(default)s)")
    drive.add_argument(
        "--wait-minutes", type=float, default=10.0, help="how long the sign-in stays open (default: %(default)s)"
    )
    editor = command("unreal-editor", unreal_editor, "Keep a download of Epic's Linux editor for every Unreal session, and build.")
    editor.add_argument("source", help="the download on the workspace Volume, such as users/<id>/Downloads/Linux_Unreal_Engine_5.9.0.zip")
    stock = command("unreal-templates", unreal_templates, "Build the pre-built game templates for the Unreal editor, and the image with them.")
    stock.add_argument("--gpu", default="T4", help="the GPU the templates are opened on (default: %(default)s)")
    stock.add_argument("--only", action="append", default=[], metavar="ID", help="only this template of templates.json; repeatable")
    image = command("build", build, "Build the applications' images without starting a session.")
    image.add_argument("--app", action="append", choices=APPS, help="only this application's image (repeatable; all unless given)")
    return top


def main() -> int:
    """Parse the command line and run its subcommand.

    What Modal refuses (no token, a GPU on an account without a payment method,
    a quota) is the user's to act on, so it is printed as Modal words it rather
    than as a traceback.
    """
    args = parser().parse_args()
    try:
        return args.handler(args)
    except modal.exception.Error as error:
        raise SystemExit(f"selkies-modal: {error}") from None


if __name__ == "__main__":
    sys.exit(main())
