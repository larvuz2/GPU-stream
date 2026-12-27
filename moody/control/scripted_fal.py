# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A stand-in for fal, for tests: its catalog, schemas, prices, queue, and files, answered from a catalog of its own.

A real `generation.Fal` is handed it as its transport (`ScriptedFal.transport`),
so what is tested is the client's own reading of fal's answers, through the
requests it makes of fal. The catalog (`ENDPOINTS`) holds GPT Image 2.5's
Flare text-to-image and edit, its Sunburst edit, the two endpoints of catalog
presets (`HAPPY_WAN`, cinematic's, with its words-only `HAPPY_WAN_WORDS`, and `STORYBOARD` with its edit, each with
the inputs its real schema has that a call here can set, their limits, and
their descriptions; Kling 4.5's four (`KLING`, `KLING_WORDS`, `KLING_FRAME`, and
`KLING_FINISH`, their real schemas and price, a video's answer naming the
draft it can be finished from, at either resolution as on fal, and billed by
the published second weighted by resolution, a finish by its draft's length);
Nano Banana 2 and its edit; the storyboard's priced as fal prices it, $1 a bare unit
of cost, its edit billed the 0.0846 units a real 2K grid was), the `quick` preset's two
(`DRAFT`, `DRAFT_EDIT`), Tripo's text-to-3D and
image-to-3D, the character service a Three.js game builds with (`IDOL`,
answering in the shape a real call of it answered, with its links and its
timings made up), and the service its props are built with (`PROP`, the same,
billed 0.75 of a generation as the real call was), a video and a music model, one fal retired, one that runs only in
real time, one that wants a path on a machine, a 3D model priced by the
generation and a picture model by the megapixel, neither with an estimate of
a call from fal; each with an OpenAPI
document shaped as fal serves them (`openapi`), a price, fal's estimate of a
call, and what a run of it answers. Any other endpoint the queue is sent (a
preset's) answers with images where it was asked for a number of them, and
with a song otherwise.

A run of fal's direct address (`https://fal.run/<endpoint>`) is answered at
once with a drawing in a data URI (`DRAWING`), unless `answers` or `refusing`
say otherwise.

Fal's search is its own, and a page past the first is asked by `cursor`, as on
fal. This one ranks an entry by how many of the query's
words are in its id, name, and description, and lists retired entries as
fal's does. Every request that arrives is kept (`requests`), and what each run
was sent (`runs`); a request to a host that is not fal's never arrives, since
the client refuses it first. `down` makes the catalog and the schemas fail as
an unreachable fal would, and `prices_down` the pricing API; `throttled` are
the waits the pricing API asks for, one 429 each, before it answers again.
`answers` replaces what a run of an endpoint answers, `billing` the units
fal says it billed a run of one in the result's answer (said of none
otherwise, but for an endpoint whose entry gives its `billed`, as the
character service's does: priced by the unit with no estimate from past
calls, and billed 1.25 units a build, as real builds were), and `refusing` makes the queue refuse one, echoing the request's
key as a careless server might. As on fal, the answer to a submit names its
request (`x-fal-request-id`) and bills nothing, and the request's addresses
name the endpoint's owner and app without its subpath. A file on fal's
storage holds its own name, or what `files` gives for its ending (real media,
whose length is read when it is kept).
"""

from __future__ import annotations

import base64
import itertools
import json
import re
import time
import uuid
from typing import Any

import httpx

API = "https://api.fal.ai/v1"
QUEUE = "https://queue.fal.run"
FILES = "https://v3.fal.media/files"
SCHEMAS = "https://fal.ai/api/openapi/queue/openapi.json"
EDIT = "openai/gpt-image-2.5/flare/edit"
TEXT_TO_IMAGE = "openai/gpt-image-2.5/flare/text-to-image"
SUNBURST = "openai/gpt-image-2.5/sunburst/edit"
TEXT_TO_3D = "tripo3d/h3.1/text-to-3d"
IMAGE_TO_3D = "tripo3d/h3.1/image-to-3d"
VIDEO = "kling/v4/text-to-video"
MUSIC = "elevenlabs/music/v2.5"
RETIRED = "fal-ai/old-image"
REALTIME = "decart/live/realtime"
TRAINER = "someone/trainer"
MESH = "someone/mesh-maker"
QUICK = "someone/quick-picture"
IDOL = "speridlabs/idol/max/turbo"
PROP = "meshy/t2/image-to-3d"
HAPPY_WAN = "alibaba/happy-wan/reference-to-video"
HAPPY_WAN_WORDS = "alibaba/happy-wan/text-to-video"
STORYBOARD = "google/nano-banana-3"
STORYBOARD_EDIT = "google/nano-banana-3/edit"
KLING = "kling/v4.5-preview/reference-to-video"
KLING_WORDS = "kling/v4.5-preview/text-to-video"
KLING_FRAME = "kling/v4.5-preview/image-to-video"
KLING_FINISH = "kling/v4.5-preview/draft-to-video"
H3_FRAME = "minimax/h3-max/image-to-video"
H3_WORDS = "minimax/h3-max/text-to-video"
UPSCALE = "topaz/upscale/video/precision"
NANO_BANANA_2 = "fal-ai/nano-banana-2"
NANO_BANANA_2_EDIT = "fal-ai/nano-banana-2/edit"
DRAFT = "meta/muse-image-2"
DRAFT_EDIT = "meta/muse-image-2/edit"
# The dates the catalog gives the entries that have one, newest entries first in the list of models
DATES = {KLING: "2026-12-21", KLING_WORDS: "2026-12-21", KLING_FRAME: "2026-12-21", NANO_BANANA_2: "2026-02-26"}
# A drawing as fal's direct address hands one back, in base64: a picture's opening bytes
DRAWING = base64.b64encode(b"\xff\xd8\xff\xe0 a sketch").decode()
SIZE_CLASSES = ["square_hd", "square", "portrait_4_3", "portrait_16_9", "landscape_4_3", "landscape_16_9"]
FILE = {
    "type": "object",
    "title": "File",
    "required": ["url"],
    "properties": {"url": {"type": "string"}, "content_type": {"type": "string"}, "file_name": {"type": "string"}},
}
IMAGE_FILE = {**FILE, "title": "ImageFile", "properties": {**FILE["properties"], "width": {"type": "integer"}, "height": {"type": "integer"}}}
IMAGE_SIZE = {"type": "object", "title": "ImageSize", "properties": {"width": {"type": "integer"}, "height": {"type": "integer"}}}
PROMPT = {"type": "string", "minLength": 1, "maxLength": 32000, "description": "The prompt for image generation."}
SYNC = {"type": "boolean", "default": False, "description": "If true, the media is returned as a data URI."}
IMAGES = {"type": "array", "items": {"$ref": "#/components/schemas/ImageFile"}, "description": "The generated images."}
NANO_BANANA_3_INPUTS = {
    "prompt": {"type": "string", "minLength": 3, "maxLength": 50000, "description": "The prompt for image editing."},
    "num_images": {"type": "integer", "minimum": 1, "maximum": 4, "default": 1, "description": "The number of images to generate."},
    "aspect_ratio": {
        "anyOf": [{"type": "string", "enum": ["auto", "21:9", "16:9", "3:2", "4:3", "5:4", "1:1", "4:5", "3:4", "2:3", "9:16", "4:1", "1:4", "8:1", "1:8"]},
                  {"type": "null"}],
        "default": "auto",
    },
    "output_format": {"type": "string", "enum": ["jpeg", "png", "webp"], "default": "png"},
    "sync_mode": SYNC,
    "resolution": {"type": "string", "enum": ["1K", "2K", "4K", "8K"], "default": "1K", "description": "The resolution of the image to generate."},
}
REFERENCE_URLS = {"type": "array", "items": {"type": "string"}}
MUSE_IMAGE_INPUTS = {
    "prompt": {"type": "string", "minLength": 1, "description": "The text prompt used to generate or edit the image."},
    "image_size": {"anyOf": [{"$ref": "#/components/schemas/ImageSize"}, {"type": "string", "enum": SIZE_CLASSES}, {"type": "null"}],
                   "description": "Exact output size in pixels, or a preset. Takes precedence over `aspect_ratio`."},
    "aspect_ratio": {"anyOf": [{"type": "string", "pattern": "^[1-9][0-9]{0,4}:[1-9][0-9]{0,4}$"}, {"type": "null"}],
                     "description": "Any custom output aspect ratio as \"width:height\", between 1:4 and 4:1. If omitted, the model chooses."},
    "num_images": {"type": "integer", "minimum": 1, "maximum": 10, "default": 1, "description": "The number of images to generate."},
    "output_format": {"type": "string", "enum": ["jpeg", "png", "webp"], "default": "webp"},
    "sync_mode": SYNC,
}
GPT_INPUTS = {
    "prompt": PROMPT,
    "num_images": {"type": "integer", "minimum": 1, "maximum": 10, "default": 1, "description": "Number of images to generate"},
    "quality": {"type": "string", "enum": ["auto", "low", "medium", "high"], "default": "high"},
    "sync_mode": SYNC,
}
KLING_LENGTH = {"anyOf": [{"type": "integer", "minimum": 3, "maximum": 45}, {"type": "null"}], "default": 10}
KLING_SIZE = {"type": "string", "enum": ["480p", "1080p"], "default": "1080p"}
KLING_SHAPE = {"type": "string", "enum": ["auto", "16:9", "9:16", "1:1", "4:3", "3:4", "21:9"]}
KLING_DRAFTED = {
    "video": {"$ref": "#/components/schemas/File"},
    "draft_id": {"anyOf": [{"type": "string"}, {"type": "null"}]},
    "draft_expires_at": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
}
CHECKER = {"type": "boolean", "default": True}
NANO_BANANA_2_INPUTS = {
    **NANO_BANANA_3_INPUTS,
    "resolution": {"type": "string", "enum": ["0.5K", "1K", "2K", "4K"], "default": "1K"},
}


def openapi(endpoint: str, inputs: dict[str, Any], required: list[str], outputs: dict[str, Any]) -> dict[str, Any]:
    """An OpenAPI document as fal's queue serves one for an endpoint: its `POST`, its result's `GET`, their schemas."""
    name = "".join(part.title() for part in re.split(r"[/.-]", endpoint))
    return {
        "openapi": "3.1.0",
        "info": {"title": f"Queue OpenAPI for {endpoint}", "x-fal-metadata": {"endpointId": endpoint}},
        "components": {
            "schemas": {
                f"{name}Input": {"type": "object", "properties": inputs, "required": required, "x-fal-order-properties": list(inputs)},
                f"{name}Output": {"type": "object", "properties": outputs},
                "File": FILE,
                "ImageFile": IMAGE_FILE,
                "ImageSize": IMAGE_SIZE,
            }
        },
        "paths": {
            f"/{endpoint}/requests/{{request_id}}/status": {"get": {"responses": {"200": {"description": "The request status."}}}},
            f"/{endpoint}": {
                "post": {
                    "requestBody": {"required": True, "content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{name}Input"}}}}
                }
            },
            f"/{endpoint}/requests/{{request_id}}": {
                "get": {"responses": {"200": {"content": {"application/json": {"schema": {"$ref": f"#/components/schemas/{name}Output"}}}}}}
            },
        },
    }


def image_size(*classes: str) -> dict[str, Any]:
    """An `image_size` field as fal's image endpoints have one: a width and a height, or a size class."""
    return {"anyOf": [{"$ref": "#/components/schemas/ImageSize"}, {"type": "string", "enum": list(classes)}], "default": classes[-1]}


# Each endpoint: its catalog entry (name, category, description, status), its price and unit, fal's estimate of a
# call, the units a run of it is billed where fal says them (`billed`), and its schema's inputs, required inputs, and
# outputs
ENDPOINTS: dict[str, dict[str, Any]] = {
    TEXT_TO_IMAGE: {
        "entry": ("GPT Image 2.5 Flare Text to Image", "text-to-image", "OpenAI's default image model. Fast and sharp.", "active"),
        "price": (1.0, "units"), "estimate": 0.0116,
        "schema": ({**GPT_INPUTS, "image_size": image_size(*SIZE_CLASSES)}, ["prompt"], {"images": IMAGES}),
    },
    EDIT: {
        "entry": ("GPT Image 2.5 Flare Edit", "image-to-image", "Precise image editing that changes only what's asked.", "active"),
        "price": (1.0, "units"), "estimate": 0.1086,
        "schema": (
            {
                "prompt": PROMPT,
                "image_urls": {"type": "array", "items": {"type": "string"}, "maxItems": 16, "description": "The URLs of the images to use as a reference."},
                "image_size": image_size(*SIZE_CLASSES, "auto"),
                **{name: field for name, field in GPT_INPUTS.items() if name != "prompt"},
            },
            ["prompt", "image_urls"],
            {"images": IMAGES},
        ),
    },
    SUNBURST: {
        "entry": ("GPT Image 2.5 Sunburst Edit", "image-to-image", "Editing built for the tightest control.", "active"),
        "price": (1.0, "units"), "estimate": 0.2,
        "schema": ({"prompt": PROMPT, "image_urls": {"type": "array", "items": {"type": "string"}}}, ["prompt", "image_urls"], {"images": IMAGES}),
    },
    TEXT_TO_3D: {
        "entry": ("Tripo H3.1 Text to 3D", "text-to-3d", "A textured 3D model from words.", "active"),
        "price": (0.01, "credits"), "estimate": 0.3,
        "schema": (
            {"prompt": PROMPT, "texture": {"type": "boolean", "default": True}, "face_limit": {"type": "integer", "minimum": 1000}},
            ["prompt"],
            {
                "model_mesh": {"$ref": "#/components/schemas/File"},
                "rendered_image": {"$ref": "#/components/schemas/File"},
                "model_urls": {"type": "object", "properties": {"glb": {"$ref": "#/components/schemas/File"}}},
                "task_id": {"type": "string"},
            },
        ),
    },
    IMAGE_TO_3D: {
        "entry": ("Tripo H3.1 Image to 3D", "image-to-3d", "A textured 3D model from one picture.", "active"),
        "price": (0.01, "credits"), "estimate": 0.4,
        "schema": (
            {"image_url": {"type": "string", "description": "The picture to make a model of."}, "texture": {"type": "boolean"}},
            ["image_url"],
            {"model_mesh": {"$ref": "#/components/schemas/File"}},
        ),
    },
    IDOL: {
        "entry": ("Idol Max Turbo", "image-to-3d", "A game-ready character from one picture, rigged and animated.", "active"),
        "price": (0.10, "unit"), "estimate": 0.0, "billed": "1.25",
        "schema": (
            {
                "image_url": {"type": "string", "description": "URL of the image of a single object to convert into a game-ready 3D mesh."},
                "image_type": {"type": "string", "enum": ["synthetic", "real"], "default": "synthetic"},
                "rig": {"type": "boolean", "default": False},
                "animations": {"type": "array", "items": {"type": "string", "enum": ["walk", "run", "jump", "idle"]}, "default": []},
            },
            ["image_url"],
            {
                "rigged_character_glb": {"$ref": "#/components/schemas/File"},
                "game_glb": {"$ref": "#/components/schemas/File"},
                "model_glb": {"$ref": "#/components/schemas/File"},
                "preprocessed_image": {"$ref": "#/components/schemas/ImageFile"},
                "rig": {"type": "object"},
            },
        ),
    },
    PROP: {
        "entry": ("Meshy T2 Image to 3D", "image-to-3d", "Meshy's faster Smart Topology model: a clean textured model from one image.", "active"),
        "price": (0.8, "generations"), "estimate": 0.0, "billed": "0.75",
        "schema": (
            {
                "image_url": {"type": "string", "description": "Image URL or base64 data URI for 3D model creation."},
                "should_texture": {"type": "boolean", "default": True},
                "enable_pbr": {"type": "boolean", "default": False},
                "target_polycount": {"type": "integer", "default": 4000, "minimum": 100, "maximum": 15000},
                "pose_mode": {"type": "string", "enum": ["a-pose", "t-pose", ""], "default": ""},
                "enable_rigging": {"type": "boolean", "default": False},
            },
            ["image_url"],
            {
                "model_glb": {"$ref": "#/components/schemas/File"},
                "thumbnail": {"anyOf": [{"$ref": "#/components/schemas/File"}, {"type": "null"}]},
                "model_urls": {"type": "object"},
                "texture_urls": {"type": "array"},
                "rigged_character_glb": {"anyOf": [{"$ref": "#/components/schemas/File"}, {"type": "null"}]},
                "seed": {"anyOf": [{"type": "integer"}, {"type": "null"}]},
            },
        ),
    },
    HAPPY_WAN: {
        "entry": ("Happy Wan Reference to Video", "image-to-video", "Generate a video from reference images, videos, and audio.", "active"),
        "price": (0.10, "seconds"), "estimate": 0.5,
        "schema": (
            {
                "prompt": {"type": "string", "pattern": "\\S", "minLength": 1, "maxLength": 25000,
                           "description": "How to use the reference media. Address items in list order, for example 'the subject in Image 1 walks past Video 1'."},
                "reference_image_urls": {**REFERENCE_URLS, "maxItems": 50, "description": "Up to 50 reference image URLs. Image 1 is the first URL."},
                "reference_video_urls": {**REFERENCE_URLS, "maxItems": 10, "description": "Up to 10 reference video URLs totaling at most 45 seconds."},
                "reference_audio_urls": {**REFERENCE_URLS, "maxItems": 10, "description": "Up to 10 reference audio URLs (wav or mp3), each 2-45 seconds."},
                "resolution": {"type": "string", "enum": ["480p", "720p", "1080p"], "default": "1080p"},
                "aspect_ratio": {"type": "string", "enum": ["adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"], "default": "adaptive"},
                "duration": {"anyOf": [{"type": "integer", "minimum": 2, "maximum": 45}, {"type": "null"}], "default": 5},
                "audio": {"type": "boolean", "default": True, "description": "Include an audio track on the output video."},
                "enable_safety_checker": {"type": "boolean", "default": True},
            },
            ["prompt"],
            {"video": {"$ref": "#/components/schemas/File"}, "duration": {"type": "number"}},
        ),
    },
    HAPPY_WAN_WORDS: {
        "entry": ("Happy Wan Text to Video", "text-to-video", "Generate a video from a text prompt.", "active"),
        "price": (0.10, "seconds"), "estimate": 0.5,
        "schema": (
            {
                "prompt": {"type": "string", "pattern": "\\S", "minLength": 1, "maxLength": 25000, "description": "Text prompt for the generated video."},
                "resolution": {"type": "string", "enum": ["480p", "720p", "1080p"], "default": "1080p"},
                "aspect_ratio": {"type": "string", "enum": ["adaptive", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16"], "default": "adaptive"},
                "duration": {"anyOf": [{"type": "integer", "minimum": 2, "maximum": 45}, {"type": "null"}], "default": 5},
                "audio": {"type": "boolean", "default": True, "description": "Include an audio track on the output video."},
                "enable_safety_checker": {"type": "boolean", "default": True},
            },
            ["prompt"],
            {"video": {"$ref": "#/components/schemas/File"}, "duration": {"type": "number"}},
        ),
    },
    STORYBOARD: {
        "entry": ("Nano Banana 3", "text-to-image", "Google's image model.", "active"),
        "price": (1.0, "units"), "estimate": 0.16,
        "schema": (NANO_BANANA_3_INPUTS, ["prompt"], {"images": IMAGES, "description": {"type": "string"}}),
    },
    STORYBOARD_EDIT: {
        "entry": ("Nano Banana 3 Edit", "image-to-image", "Edits reference images with text instructions.", "active"),
        "price": (1.0, "units"), "estimate": 0.18, "billed": "0.0846",
        "schema": (
            {**NANO_BANANA_3_INPUTS, "image_urls": {**REFERENCE_URLS, "description": "The URLs of the images to use for image-to-image generation."},
             "mask_url": {"anyOf": [{"type": "string"}, {"type": "null"}]}, "video_url": {"anyOf": [{"type": "string"}, {"type": "null"}]}},
            ["prompt"],
            {"images": IMAGES, "description": {"type": "string"}},
        ),
    },
    DRAFT: {
        "entry": ("Muse Image 2", "text-to-image", "Photographs, illustrations, and posters from written prompts.", "active"),
        "price": (0.01, "images"), "estimate": 0.01,
        "schema": (MUSE_IMAGE_INPUTS, ["prompt"], {"images": IMAGES}),
    },
    DRAFT_EDIT: {
        "entry": ("Muse Image 2 Edit", "image-to-image", "Combines elements from up to ten reference images.", "active"),
        "price": (0.01, "images"), "estimate": 0.01,
        "schema": ({**MUSE_IMAGE_INPUTS, "image_urls": {**REFERENCE_URLS, "minItems": 1, "maxItems": 10}}, ["prompt", "image_urls"], {"images": IMAGES}),
    },
    VIDEO: {
        "entry": ("Kling 4 Text to Video", "text-to-video", "A clip with sound from words.", "active"),
        "price": (0.07, "seconds"), "estimate": 0.35,
        "schema": (
            {
                "prompt": PROMPT,
                "duration": {"type": "integer", "default": 5},
                "aspect_ratio": {"type": "string", "enum": ["16:9", "9:16", "1:1"], "default": "16:9"},
                "resolution": {"type": "string", "enum": ["720p", "1080p", "4k"], "default": "1080p"},
            },
            [],
            {"video": {"$ref": "#/components/schemas/File"}},
        ),
    },
    MUSIC: {
        "entry": ("ElevenLabs Music 2.5", "text-to-audio", "Songs and scores from a description.", "active"),
        "price": (0.8, "minutes"), "estimate": 0.8,
        "schema": (
            {"prompt": PROMPT, "music_length_ms": {"type": "integer", "minimum": 3000}, "force_instrumental": {"type": "boolean", "default": False}},
            [],
            {"audio": {"$ref": "#/components/schemas/File"}},
        ),
    },
    RETIRED: {
        "entry": ("Old Image", "text-to-image", "A model fal no longer runs.", "deprecated"),
        "schema": ({"prompt": PROMPT}, ["prompt"], {"images": IMAGES}),
    },
    REALTIME: {"entry": ("Live Restyle", "video-to-video", "Restyles a stream in real time over WebRTC.", "active"), "price": (0.02, "seconds")},
    MESH: {
        "entry": ("Mesh Maker", "image-to-3d", "A 3D mesh from one photo.", "active"),
        "price": (0.25, "generations"),
        "schema": ({"image_url": {"type": "string", "description": "The photo to make a mesh of."}}, ["image_url"],
                   {"model_mesh": {"$ref": "#/components/schemas/File"}}),
    },
    QUICK: {
        "entry": ("Quick Picture", "text-to-image", "Pictures in a blink.", "active"),
        "price": (0.003, "megapixels"),
        "schema": ({"prompt": PROMPT, "num_images": GPT_INPUTS["num_images"]}, ["prompt"], {"images": IMAGES}),
    },
    KLING: {
        "entry": ("Kling 4.5 Preview Reference to Video", "image-to-video", "Video from reference images.", "active"),
        "price": (0.246, "seconds"),
        "schema": (
            {
                "prompt": {"type": "string", "minLength": 1, "maxLength": 52000},
                "image_urls": {**REFERENCE_URLS, "minItems": 1, "maxItems": 9},
                "duration": KLING_LENGTH,
                "resolution": KLING_SIZE,
                "aspect_ratio": {**KLING_SHAPE, "default": "auto"},
                "enable_safety_checker": CHECKER,
            },
            ["prompt", "image_urls"],
            KLING_DRAFTED,
        ),
    },
    KLING_WORDS: {
        "entry": ("Kling 4.5 Preview Text to Video", "text-to-video", "Video from a text prompt.", "active"),
        "price": (0.246, "seconds"),
        "schema": (
            {
                "prompt": {"type": "string", "maxLength": 52000},
                "duration": KLING_LENGTH,
                "resolution": KLING_SIZE,
                "aspect_ratio": {**KLING_SHAPE, "default": "16:9"},
                "enable_safety_checker": CHECKER,
            },
            ["prompt"],
            KLING_DRAFTED,
        ),
    },
    KLING_FRAME: {
        "entry": ("Kling 4.5 Preview Image to Video", "image-to-video", "Video from a first and a last frame.", "active"),
        "price": (0.246, "seconds"),
        "schema": (
            {
                "prompt": {"anyOf": [{"type": "string", "maxLength": 52000}, {"type": "null"}]},
                "start_image_url": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                "end_image_url": {"anyOf": [{"type": "string"}, {"type": "null"}]},
                "duration": KLING_LENGTH,
                "resolution": KLING_SIZE,
                "enable_safety_checker": CHECKER,
            },
            [],
            KLING_DRAFTED,
        ),
    },
    KLING_FINISH: {
        "entry": ("Kling 4.5 Preview Draft to Video", "video-to-video", "Turns a 480p draft into 1080p.", "active"),
        "price": (0.246, "seconds"),
        "schema": ({"draft_id": {"type": "string"}}, ["draft_id"], {"video": {"$ref": "#/components/schemas/File"}}),
    },
    UPSCALE: {
        "entry": ("Video Upscale", "video-to-video", "Enlarges a video.", "active"),
        "price": (0.02, "seconds"),
        "schema": ({"video_url": {"type": "string"}, "upscale_factor": {"type": "number"}, "H264_output": {"type": "boolean"}},
                   ["video_url"], {"video": {"$ref": "#/components/schemas/File"}}),
    },
    NANO_BANANA_2: {
        "entry": ("Nano Banana 2", "text-to-image", "Google's fast image model.", "active"),
        "price": (0.08, "images"),
        "schema": (NANO_BANANA_2_INPUTS, ["prompt"], {"images": IMAGES, "description": {"type": "string"}}),
    },
    NANO_BANANA_2_EDIT: {
        "entry": ("Nano Banana 2 Edit", "image-to-image", "Edits reference images with text instructions.", "active"),
        "price": (0.08, "images"),
        "schema": ({**NANO_BANANA_2_INPUTS, "image_urls": REFERENCE_URLS}, ["prompt"], {"images": IMAGES, "description": {"type": "string"}}),
    },
    TRAINER: {
        "entry": ("A Trainer", "training", "Trains a style.", "active"),
        "price": (2.0, "units"),
        "schema": ({"dataset_path": {"type": "string"}, "steps": {"type": "integer"}}, ["dataset_path"], {"weights": {"$ref": "#/components/schemas/File"}}),
    },
}
# What both of H3 Max's endpoints take: the picture it opens on, or a shape where there is none
H3_INPUTS = {
    "prompt": {"type": "string", "minLength": 1, "maxLength": 50000},
    "duration": {"type": "number", "minimum": 0.92, "maximum": 15, "default": 5},
    "resolution": {"type": "string", "enum": ["480P", "768P", "1080P"], "default": "768P"},
    "generate_audio": {"type": "boolean", "default": True},
    "enable_safety_checker": {"type": "boolean", "default": True},
    "sync_mode": {"type": "boolean", "default": False},
}
ENDPOINTS |= {
    H3_FRAME: {
        "entry": ("H3 Max Image to Video", "image-to-video", "Video that opens on a picture.", "active"),
        "price": (0.05, "seconds"),
        "schema": (
            {**H3_INPUTS, "image_url": {"anyOf": [{"type": "string"}, {"type": "null"}]},
             "end_image_url": {"anyOf": [{"type": "string"}, {"type": "null"}]}},
            ["prompt"], {"video": {"$ref": "#/components/schemas/File"}, "expanded_prompt": {"type": "string"}},
        ),
    },
    H3_WORDS: {
        "entry": ("H3 Max Text to Video", "text-to-video", "Video from a prompt.", "active"),
        "price": (0.05, "seconds"),
        "schema": (
            {**H3_INPUTS, "aspect_ratio": {"type": "string", "enum": ["21:9", "16:9", "4:3", "1:1", "3:4", "9:16"], "default": "16:9"}},
            ["prompt"], {"video": {"$ref": "#/components/schemas/File"}, "expanded_prompt": {"type": "string"}},
        ),
    },
}
# Prices of the presets, which run here as on fal without being in this catalog
PRESET_PRICES = {
    "fal-ai/nano-banana-pro": (0.15, "images"), "fal-ai/nano-banana-pro/edit": (0.15, "images"), "minimax/music-3": (0.002, "seconds"),
    "google/gemini-3.8-flash-tts": (0.03, "1000 characters"),
}


class ScriptedFal:
    """fal as `ENDPOINTS` makes it, answering through httpx's `MockTransport`."""

    def __init__(self) -> None:
        self.requests: list[httpx.Request] = []
        self.runs: list[tuple[str, dict[str, Any]]] = []
        self.answers: dict[str, dict[str, Any]] = {}
        self.refusing: set[str] = set()
        self.down = False
        self.prices_down = False
        self.throttled: list[str] = []
        self.billing: dict[str, str] = {}
        self.results: dict[str, tuple[dict[str, Any], dict[str, str]]] = {}
        self.files: dict[str, bytes] = {}
        # The seconds of each Kling film that can be finished, by its draft's id
        self.drafts: dict[str, float] = {}
        self.ids = itertools.count(1)
        self.transport = httpx.MockTransport(self.handle)

    def handle(self, request: httpx.Request) -> httpx.Response:
        """Answer one request as fal would, by its host and path."""
        self.requests.append(request)
        url = request.url
        if url.host in ("api.fal.ai", "fal.ai") and self.down and "pricing" not in url.path:
            raise httpx.ConnectError("fal is out of reach", request=request)
        if url.host == "api.fal.ai" and url.path == "/v1/models":
            return self.catalog(request)
        if url.host == "api.fal.ai" and url.path == "/v1/models/pricing":
            if self.prices_down:
                raise httpx.ConnectError("fal's pricing is out of reach", request=request)
            if self.throttled:
                return httpx.Response(429, json={"error": "Too Many Requests", "message": "Rate limit exceeded"},
                                      headers={"retry-after": self.throttled.pop(0)})
            return self.pricing(request)
        if url.host == "api.fal.ai" and url.path == "/v1/models/pricing/estimate":
            wanted = json.loads(request.content)["endpoints"]
            total = sum(ENDPOINTS.get(name, {}).get("estimate", 0.0) * asked["call_quantity"] for name, asked in wanted.items())
            return httpx.Response(200, json={"estimate_type": "historical_api_price", "total_cost": total, "currency": "USD"})
        if url.host == "fal.ai" and url.path == "/api/openapi/queue/openapi.json":
            return self.schema(url.params["endpoint_id"])
        if url.host == "fal.run":
            return self.direct(request)
        if url.host == "queue.fal.run":
            return self.queue(request)
        if url.host == "v3.fal.media":
            name = url.path.rsplit("/", 1)[-1]
            types = {".png": "image/png", ".glb": "model/gltf-binary", ".mp4": "video/mp4", ".mp3": "audio/mpeg"}
            ending = name[name.rfind("."):]
            content = self.files.get(ending, f"file:{name}".encode())
            return httpx.Response(200, content=content, headers={"content-type": types.get(ending, "application/octet-stream")})
        return httpx.Response(404, json={"error": {"type": "not_found"}})

    @staticmethod
    def listed(endpoint: str) -> dict[str, Any]:
        """An endpoint as fal's catalog lists it."""
        name, category, description, status = ENDPOINTS[endpoint]["entry"]
        metadata = {"display_name": name, "category": category, "description": description, "status": status, "tags": []}
        if endpoint in DATES:
            metadata["date"] = f"{DATES[endpoint]}T00:00:00Z"
        return {"endpoint_id": endpoint, "metadata": metadata, "retires_at": None, "replacement": None}

    def catalog(self, request: httpx.Request) -> httpx.Response:
        """`GET /v1/models`: endpoints by id, else a search by words and a category."""
        params = request.url.params
        asked = params.get_list("endpoint_id")
        if asked:
            if any(endpoint not in ENDPOINTS for endpoint in asked):
                return httpx.Response(404, json={"error": {"type": "not_found", "message": "Endpoint(s) not found"}})
            return httpx.Response(200, json={"models": [self.listed(endpoint) for endpoint in asked], "next_cursor": None, "has_more": False})
        words = [word for word in re.split(r"[\s/_-]+", params.get("q", "").lower()) if word]
        ranked = []
        for endpoint, held in ENDPOINTS.items():
            name, category, description, _ = held["entry"]
            if params.get("category") and category != params["category"]:
                continue
            text = f"{endpoint} {name} {description}".lower()
            found = sum(1 for word in words if word in text)
            if found or not words:
                ranked.append((-found, endpoint))
        limit = int(params.get("limit", 20))
        start = int(params.get("cursor", 0))
        models = [self.listed(endpoint) for _, endpoint in sorted(ranked, key=lambda one: one[0])[start:start + limit]]
        more = len(ranked) > start + limit
        return httpx.Response(200, json={"models": models, "next_cursor": str(start + limit) if more else None, "has_more": more})

    def pricing(self, request: httpx.Request) -> httpx.Response:
        """`GET /v1/models/pricing`: every endpoint asked for priced, or a 404 where one is not."""
        if not request.headers.get("authorization", "").startswith("Key "):
            return httpx.Response(401, json={"error": {"type": "authorization_error"}})
        prices = {**{endpoint: held["price"] for endpoint, held in ENDPOINTS.items() if "price" in held}, **PRESET_PRICES}
        asked = request.url.params.get_list("endpoint_id")
        if any(endpoint not in prices for endpoint in asked):
            return httpx.Response(404, json={"error": {"type": "not_found", "message": "Endpoint(s) not found"}})
        listed = [{"endpoint_id": endpoint, "unit_price": prices[endpoint][0], "unit": prices[endpoint][1], "currency": "USD"} for endpoint in asked]
        return httpx.Response(200, json={"prices": listed, "next_cursor": None, "has_more": False})

    @staticmethod
    def schema(endpoint: str) -> httpx.Response:
        """An endpoint's OpenAPI document; one that runs in real time has no queue paths, as fal serves them."""
        if endpoint == REALTIME:
            return httpx.Response(200, json={"openapi": "3.1.0", "info": {}, "components": {"schemas": {}}, "paths": {}})
        if endpoint not in ENDPOINTS or "schema" not in ENDPOINTS[endpoint]:
            return httpx.Response(404, content=b"null")
        return httpx.Response(200, json=openapi(endpoint, *ENDPOINTS[endpoint]["schema"]))

    def direct(self, request: httpx.Request) -> httpx.Response:
        """A run asked of fal's direct address, answered in the same request: a drawing held in the answer (`sync_mode`)."""
        endpoint, body = request.url.path.lstrip("/"), json.loads(request.content)
        self.runs.append((endpoint, body))
        if endpoint in self.refusing:
            return httpx.Response(500, json={"detail": "the model failed"})
        if endpoint in self.answers:
            return httpx.Response(200, json=self.answers[endpoint])
        size = body["image_size"]
        image = {"url": f"data:image/jpeg;base64,{DRAWING}", "content_type": "image/jpeg", **size}
        return httpx.Response(200, json={"images": [image], "has_nsfw_concepts": [False], "seed": 3})

    def queue(self, request: httpx.Request) -> httpx.Response:
        """fal's queue: a run submitted and answered at once, its status, its result, and its cancel."""
        path = request.url.path.lstrip("/")
        if request.method == "POST":
            if path in self.refusing:
                return httpx.Response(422, json={"detail": f"Bad request from {request.headers.get('authorization')}"})
            body = json.loads(request.content)
            self.runs.append((path, body))
            ran = next(self.ids)
            request_id = str(uuid.UUID(int=ran))
            owner, app = path.split("/")[:2]
            base = f"{QUEUE}/{owner}/{app}/requests/{request_id}"
            billed = self.billing.get(path, ENDPOINTS.get(path, {}).get("billed") or self.weighed(path, body))
            said = {"x-fal-request-id": request_id, **({"x-fal-billable-units": billed} if billed is not None else {})}
            result = self.answers.get(path) or self.answer(path, body, ran)
            if "draft_id" in result and path != KLING_FINISH:
                self.drafts[result["draft_id"]] = float(body.get("duration") or 10)
            self.results[base] = (result, said)
            queued = {"request_id": request_id, "status_url": f"{base}/status", "response_url": base, "cancel_url": f"{base}/cancel"}
            return httpx.Response(200, json=queued, headers={"x-fal-request-id": request_id})
        base = f"{QUEUE}/{path}"
        if base.endswith("/status"):
            return httpx.Response(200, json={"status": "COMPLETED"})
        if base.endswith("/cancel"):
            return httpx.Response(200, json={"success": True})
        result, said = self.results[base]
        return httpx.Response(200, json=result, headers=said)

    def weighed(self, endpoint: str, body: dict[str, Any]) -> str | None:
        """The units a run of Kling or H3 Max is billed, its seconds weighted by the published price of its resolution; nothing for another."""
        if endpoint == KLING_FINISH:
            return str(self.drafts.get(body.get("draft_id", ""), 10.0))
        if endpoint in (H3_FRAME, H3_WORDS):
            return str(float(body["duration"]) * {"480P": 1.0, "768P": 1.6, "1080P": 3.2}[body["resolution"]])
        if endpoint not in (KLING, KLING_WORDS, KLING_FRAME):
            return None
        weight = 1.0 if body.get("resolution", "1080p") == "1080p" else 66 / 246
        return str(round(float(body.get("duration") or 10) * weight, 4))

    @staticmethod
    def answer(endpoint: str, body: dict[str, Any], ran: int) -> dict[str, Any]:
        """What a run of an endpoint answers: the files it makes, on fal's storage, and what else it says."""
        if endpoint in (TEXT_TO_3D, IMAGE_TO_3D, MESH):
            mesh = {"url": f"{FILES}/boat-{ran}.glb", "content_type": "model/gltf-binary", "file_name": "boat.glb"}
            return {"model_mesh": mesh, "rendered_image": {"url": f"{FILES}/boat-{ran}.png", "content_type": "image/png"},
                    "model_urls": {"glb": dict(mesh)}, "task_id": f"task-{ran}"}
        if endpoint == IDOL:
            return idol_answer(body, ran)
        if endpoint == PROP:
            return prop_answer(ran)
        if endpoint in (VIDEO, H3_FRAME, H3_WORDS):
            return {"video": {"url": f"{FILES}/clip-{ran}.mp4", "content_type": "video/mp4"}}
        if endpoint in (HAPPY_WAN, HAPPY_WAN_WORDS):
            return {"video": {"url": f"{FILES}/take-{ran}.mp4", "content_type": "video/mp4"}, "duration": float(body.get("duration") or 5)}
        if endpoint in (KLING, KLING_WORDS, KLING_FRAME):
            hour = 3600
            return {"video": {"url": f"{FILES}/kling-{ran}.mp4", "content_type": "video/mp4"},
                    "draft_id": f"draft-{ran}", "draft_expires_at": int((time.time() + hour) * 1000)}
        if endpoint == UPSCALE:
            return {"video": {"url": f"{FILES}/enlarged-{ran}.mp4", "content_type": "video/mp4"}}
        if endpoint == KLING_FINISH:
            return {"video": {"url": f"{FILES}/finished-{ran}.mp4", "content_type": "video/mp4"}}
        if "num_images" in body:
            return {"images": [{"url": f"{FILES}/picture-{ran}-{n}.png", "content_type": "image/png", "width": 1024, "height": 1024}
                               for n in range(body["num_images"])], "seed": ran}
        return {"audio": {"url": f"{FILES}/song-{ran}.mp3", "content_type": "audio/mpeg"}, "duration": 30.0}


def idol_answer(body: dict[str, Any], ran: int) -> dict[str, Any]:
    """What a run of the character service answers, in the shape a real call of it did.

    That is the rigged model and its clips where `rig` was asked, the model
    without a skeleton, the full mesh, the cutout it worked from, and its
    figures.
    """

    def glb(name: str, size: int) -> dict[str, Any]:
        return {"url": f"{FILES}/{name}-{ran}.glb", "content_type": "model/gltf-binary", "file_name": f"{name}.glb", "file_size": size}

    rig = body.get("rig") is True
    clips = list(body.get("animations") or []) if rig else []
    return {
        "rigged_character_glb": glb("rigged_character", 7574320) if rig else None,
        "animations": [{"action_id": clip, "animation_glb": glb(f"animation_{clip}", 7567788)} for clip in clips],
        "game_glb": glb("game", 7067268),
        "model_glb": glb("mesh", 41335892),
        "game_usdz": None,
        "rig": {"succeeded": True, "num_bones": 46, "animations": clips} if rig else None,
        "preprocessed_image": {"url": f"{FILES}/cutout-{ran}.png", "content_type": "image/png", "file_name": "cutout.png",
                               "file_size": 426695, "width": 1024, "height": 1024},
        "num_gaussians": 262144,
        "mesh_stats": {"num_vertices": 794638, "num_faces": 1589272, "watertight": True},
        "seed": ran,
        "timings": {"inference": 5.7, "mesh_extraction": 1.5, "export": 9.9, "game_asset": 5.6, "rig": 17.8},
    }


def prop_answer(ran: int) -> dict[str, Any]:
    """What a run of the prop service answers, in the shape a real call of it did, with its links made up.

    That is the textured model as a GLB, beside the same model in four other
    formats, its texture, and a picture of it; no rig, which was not asked
    for. The sizes are the real call's.
    """

    def made(name: str, content_type: str, size: int) -> dict[str, Any]:
        stem, _, ending = name.rpartition(".")
        return {"url": f"{FILES}/{stem}-{ran}.{ending}", "content_type": content_type, "file_name": name, "file_size": size}

    glb = made("model.glb", "model/gltf-binary", 1975848)
    return {
        "animation_glb": None,
        "animation_fbx": None,
        "model_glb": glb,
        "thumbnail": made("preview.png", "image/png", 146219),
        "model_urls": {
            "glb": dict(glb),
            "fbx": made("model.fbx", "application/vnd.autodesk.fbx", 2006604),
            "obj": made("model.obj", "model/obj", 350903),
            "usdz": made("model.usdz", "model/vnd.usdz+zip", 1990693),
            "blend": None,
            "stl": made("model.stl", "model/stl", 206684),
        },
        "texture_urls": [{"base_color": made("texture_0.png", "image/png", 4429450), "metallic": None, "normal": None, "roughness": None}],
        "seed": ran,
        "rigged_character_glb": None,
        "rigged_character_fbx": None,
        "basic_animations": None,
        "rig_task_id": None,
    }
