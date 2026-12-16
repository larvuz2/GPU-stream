# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Prepare a provider draft from a reviewed guide and the stills chosen for it.

The motion clip supplies composition and timing. Ordered stills supply the
look. A package contains arguments for the existing video tool when they fit
the endpoint, or describes the local work and preflight needed before a call.
It never signs assets, reserves credits, or submits a provider request.
"""

from __future__ import annotations

import math
from itertools import groupby
from typing import Any

from generation import HAPPY_WAN, VIDEO_ASPECT_RATIOS, VIDEO_MODELS, VIDEO_PRESETS, is_endpoint, names_for, reference_name
from guide_plan import FPS, validate
from media_edit import TAG

# The catalog preset holds the published motion-reference limits. Its duration
# matches the output limits in the provider schema. Keep live validation on the
# generation path, including file size and any later schema changes.
VIDEO_LIMIT = VIDEO_PRESETS["cinematic"].limits["video"]
MIN_FRAMES = int(VIDEO_LIMIT.shortest * FPS)
MAX_FRAMES = int(VIDEO_LIMIT.longest * FPS)
MAX_PROMPT = 25000
SILENT_NOTES = {"mute", "muted", "none", "silent", "silent throughout", "no audio", "no sound", "no audio track"}


def _look(plan: dict[str, Any], guide_tag: str, overrides: dict[str, str]) -> list[dict[str, str]]:
    """Resolve still roles in plan order and share a label where roles reuse one image."""
    if overrides.keys() - {ref["role"] for ref in plan["references"]}:
        raise ValueError("Supply look stills under the reference roles in the approved guide.")
    look = []
    places: dict[str, int] = {}
    for ref in plan["references"]:
        tag = overrides.get(ref["role"], ref["tag"])
        label = ""
        if tag:
            if tag == guide_tag:
                raise ValueError("Give the motion guide and the look stills separate project tags.")
            place = places.setdefault(tag, len(places) + 1)
            label = reference_name(names_for(HAPPY_WAN), "image", place)
        look.append({**ref, "tag": tag, "provider_label": label})
    return look


def _shot_ranges(plan: dict[str, Any]) -> list[dict[str, Any]]:
    """Record each shot's absolute frame range and timing in the reviewed cut."""
    start = 0
    spans = []
    for shot in plan["shots"]:
        end = start + shot["frames"]
        lenses = [lens for lens, _ in groupby(key["lens"] for key in shot["camera"])]
        spans.append({"id": shot["id"], "start_frame": start, "end_frame": end,
                      "lens_mm": lenses, "action": shot["action"], "reveal": shot["reveal"], "movement": shot["movement"]})
        start = end
    return spans


def _segments(spans: list[dict[str, Any]], guide_tag: str) -> list[dict[str, Any]]:
    """Budget one motion reference per take, splitting at approved cuts when possible."""
    start = 0
    total = spans[-1]["end_frame"]
    cuts = [shot["end_frame"] for shot in spans]
    chunks = []
    while start < total:
        cap = min(total, start + MAX_FRAMES)
        if cap != total:
            cuts_in_range = [cut for cut in cuts if start + MIN_FRAMES <= cut <= cap and cut <= total - MIN_FRAMES]
            cap = cuts_in_range[-1] if cuts_in_range else min(cap, total - MIN_FRAMES)
        frames = cap - start
        seconds = max(int(VIDEO_LIMIT.shortest), math.ceil(frames / FPS))
        chunks.append({
            "start_frame": start, "end_frame": cap, "draft_seconds": seconds,
            "keep_output_frames": frames, "guide_tag": guide_tag,
            "prepare_reference": start != 0 or cap != total or frames < MIN_FRAMES,
            "pad_reference_end_frames": max(0, MIN_FRAMES - frames),
            "shots": [{"id": shot["id"], "start_frame": max(start, shot["start_frame"]) - start,
                       "end_frame": min(cap, shot["end_frame"]) - start,
                       "source_offset_frames": max(0, start - shot["start_frame"])}
                      for shot in spans if shot["start_frame"] < cap and shot["end_frame"] > start],
        })
        start = cap
    return chunks


def _prompt(plan: dict[str, Any], guide_tag: str, look: list[dict[str, str]], spans: list[dict[str, Any]], audio: bool) -> str:
    """Describe the same cut the motion renderer encodes, using project tags for Moody's provider binding."""
    lines = [f"{plan['title']} | {plan['aspect_ratio']}", "", "[REFERENCES]",
             f"Use {guide_tag} for composition, camera paths, screen direction, scale, cuts, and timing. "
             "Use the stills for the appearance of the subjects, places, and light. "
             "Replace the rehearsal shapes, marker colors, and rigid poses with finished surfaces and natural performance."]
    lines.extend(f"{ref['tag'] or '[still needed]'} sets {ref['role']}. {ref['description']}" for ref in look)
    lines.extend(("", "[TIMED SHOTS]"))
    for shot in spans:
        start, end = shot["start_frame"], shot["end_frame"]
        lens = " to ".join(f"{value:g}" for value in shot["lens_mm"])
        lines.append(f"{shot['id']} | {start / FPS:.3f}–{end / FPS:.3f}s | frames [{start}, {end}) at {FPS} fps | {lens} mm\n"
                     f"Camera: {shot['movement']}\nAction: {shot['action']}\nReveal: {shot['reveal']}")
    audio_note = (plan["audio"] or "Use natural sound synchronized with the action.") if audio else "Deliver a silent take."
    lines.extend(("", "[LOOK]", plan["style"], "", "[CONTINUITY]", plan["continuity"], "", "[AUDIO]", audio_note, "",
                  "[EXCLUSIONS]", "Keep rehearsal shapes, labels, and reference panels out of the finished picture.", plan["exclusions"]))
    return "\n".join(lines).strip()


def package(
    plan: dict[str, Any], video_tag: str, reference_tags: dict[str, str] | None = None, *,
    model: str | None = None, audio: bool | None = None,
) -> dict[str, Any]:
    """Package a timed prompt, exact edit ranges, and a possible draft call from an approved cut."""
    plan = validate(plan)
    if not isinstance(video_tag, str) or not TAG.fullmatch(video_tag):
        raise ValueError("Use a project library @tag for the approved motion clip.")
    if reference_tags is None:
        reference_tags = {}
    if not isinstance(reference_tags, dict) or not all(isinstance(tag, str) and TAG.fullmatch(tag) for tag in reference_tags.values()):
        raise ValueError("Supply each approved look still as a project library @tag under its role.")
    if model is not None and (not isinstance(model, str) or not model.strip()):
        raise ValueError("Specify the chosen provider model or omit the pin.")
    if audio is not None and type(audio) is not bool:
        raise ValueError("Use true or false for audio.")

    video_tag = video_tag.lower()
    look = _look(plan, video_tag, {role: tag.lower() for role, tag in reference_tags.items()})
    spans = _shot_ranges(plan)
    chunks = _segments(spans, video_tag)
    frames = spans[-1]["end_frame"]
    silent = plan["audio"].strip().lower().rstrip(".!?") in SILENT_NOTES
    audio = not silent if audio is None else audio
    prompt = _prompt(plan, video_tag, look, spans, audio)
    missing = [ref["role"] for ref in look if not ref["tag"]]
    refs = list(dict.fromkeys(ref["tag"] for ref in look if ref["tag"]))
    blocked = []
    if missing:
        blocked.append("Choose approved look stills for the missing roles before submitting a draft.")
    pinned_elsewhere = model not in (None, "cinematic", HAPPY_WAN)
    endpoint = (VIDEO_MODELS[model][1] if model in VIDEO_MODELS else model) if pinned_elsewhere else HAPPY_WAN
    preflight = {"tool": "fal_model", "arguments": {"endpoint": endpoint}} if is_endpoint(endpoint) else {
        "tool": "fal_models", "arguments": {"query": model},
    }
    if pinned_elsewhere:
        blocked.append("Preflight the selected model's still and motion inputs and limits. Keep that model unless the person approves a change.")
        for ref in look:
            ref.pop("provider_label")
    else:
        seconds = chunks[0]["draft_seconds"]
        needs_slices = any(chunk["prepare_reference"] for chunk in chunks)
        if not needs_slices and seconds * FPS > frames:
            prompt += (f"\nHold the final composition after frame {frames - 1} through the end of the {seconds}s take. "
                       "The extra tail will be trimmed from the edit.")
        if plan["aspect_ratio"] not in VIDEO_ASPECT_RATIOS:
            blocked.append("Happy Wan needs a supported draft frame. Agree on a local crop or pad, or preflight an approved model for this frame.")
        if len(prompt) > MAX_PROMPT:
            blocked.append(f"The full prompt exceeds Happy Wan's {MAX_PROMPT:,}-character limit. Condense or divide it before generation.")
        if needs_slices:
            blocked.append("Prepare local motion slices for the listed ranges before requesting provider drafts.")
    draft = None
    if not blocked:
        draft = {"tool": "generate_video", "arguments": {
            "model": "cinematic", "prompt": prompt, "references": [video_tag, *refs], "duration_seconds": chunks[0]["draft_seconds"],
            "aspect_ratio": plan["aspect_ratio"], "resolution": "480p", "audio": audio,
        }}

    guide = {"tag": video_tag, "role": "motion, composition, and timing"}
    if not pinned_elsewhere:
        guide["provider_label"] = reference_name(names_for(HAPPY_WAN), "video", 1)
    return {
        "model": model or "cinematic", "guide": guide,
        "look": look, "missing_references": missing, "aspect_ratio": plan["aspect_ratio"],
        "fps": FPS, "frames": frames, "seconds": frames / FPS, "audio": audio, "shots": spans,
        "prompt": prompt, "preflight": preflight, "draft": draft, "blocked": blocked,
        "segments": chunks if not pinned_elsewhere else [],
        "prepare_segments": ("Extract the listed half-open frame ranges from the approved guide at 24 fps. For a short "
                             "reference, hold its last frame for pad_reference_end_frames. Save each slice under its own video "
                             "tag and check its actual length. Rebase the listed events to the slice's frame zero and follow only "
                             "the action visible in that slice. Trim each draft to keep_output_frames. Check direction and "
                             "matching motion across any join within a shot."),
        "verify": ("Inspect the encoded draft with Cut Room. Compare the first, middle, and last frames of each shot and "
                   "both sides of each cut to the guide. Check identities and styling against the stills, establish that "
                   "each reveal lands on time, and verify aspect, runtime, frame count, and audio before approving the cut."),
        "patch": ("Identify the failing shot and its frame range in the edit. Use shot_redo for a single timeline shot "
                  "or generate only that range from the guide and its look stills. Reuse the approved first and last "
                  "frames as explicit anchors when a reveal depends on them. Match neighboring frames, trim the take to "
                  "the original slot, and replace it with Cut Room. Keep the approved dialogue and sound in the edit "
                  "when only the picture needs repair. Recheck both seams and the final duration before finishing."),
    }
