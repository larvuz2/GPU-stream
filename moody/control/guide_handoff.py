# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Prepare a provider draft from a reviewed guide and the stills chosen for it.

A guide's motion reaches a video model in one of two ways (`MOTIONS`).
`clip`, the default, sends the rendered gray video as a motion reference to
Happy Wan, the `happy-wan` preset: the model traces its composition and
timing. `written` sends no gray video, which a model can simply hand back:
the camera and blocking go into the prompt as numbers (`guide_spec.py`) to
Muse Video 2, the `long` preset, up to 30 seconds with sound a call. A longer
guide is divided at its cuts into parts of one call each, each part's times
counted from its own first frame, and the takes are joined in the edit.

In both, ordered stills supply the look. A package contains arguments for the
existing video tool when they fit the endpoint, or describes the local work
and preflight needed before a call. It never signs assets, reserves credits,
or submits a provider request.
"""

from __future__ import annotations

import math
import re
from itertools import groupby
from typing import Any

from generation import (
    HAPPY_WAN,
    MUSE,
    MUSE_WORDS,
    VIDEO_ASPECT_RATIOS,
    VIDEO_MODELS,
    VIDEO_PRESETS,
    is_endpoint,
    names_for,
    reference_name,
)
from guide_plan import FPS, validate
from guide_spec import names_of, said, shots
from media_edit import TAG

# The catalog preset holds the published motion-reference limits. Its duration
# matches the output limits in the provider schema. Keep live validation on the
# generation path, including file size and any later schema changes.
VIDEO_LIMIT = VIDEO_PRESETS["happy-wan"].limits["video"]
MIN_FRAMES = int(VIDEO_LIMIT.shortest * FPS)
MAX_FRAMES = int(VIDEO_LIMIT.longest * FPS)
MAX_PROMPT = 25000
MOTIONS = ("clip", "written")
# The longest and shortest call of the long preset, in frames (Muse Video 2's schema, 4 to 30 seconds)
LONG_MIN_FRAMES, LONG_MAX_FRAMES = 4 * FPS, 30 * FPS
# The most pictures Muse Video 2 takes as references, and the longest prompt, by its schema
LONG_REFERENCES, LONG_PROMPT = 20, 31964
SILENT_NOTES = {"mute", "muted", "none", "silent", "silent throughout", "no audio", "no sound", "no audio track"}


def _look(plan: dict[str, Any], guide_tag: str, overrides: dict[str, str], endpoint: str = HAPPY_WAN) -> list[dict[str, str]]:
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
            label = reference_name(names_for(endpoint), "image", place)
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


def _parts(plan: dict[str, Any]) -> list[tuple[int, int]] | str:
    """The shots of each call of the long preset, as half-open ranges of shot indices, or why the cut cannot be divided.

    Shots are gathered up to 30 seconds a call and never split, since a camera
    move written in two calls would not join. A last part under 4 seconds
    takes shots from the one before where that leaves both within bounds.
    """
    lengths = [shot["frames"] for shot in plan["shots"]]
    for shot in plan["shots"]:
        if shot["frames"] > LONG_MAX_FRAMES:
            return f"Shot {shot['id']} runs over 30 seconds, which one take cannot make. Divide it in the plan at a cut."
    parts, start, held = [], 0, 0
    for index, frames in enumerate(lengths):
        if held + frames > LONG_MAX_FRAMES:
            parts.append((start, index))
            start, held = index, 0
        held += frames
    parts.append((start, len(lengths)))
    if len(parts) > 1:
        (before, cut), (_, end) = parts[-2], parts[-1]
        while sum(lengths[cut:end]) < LONG_MIN_FRAMES and cut - 1 > before:
            cut -= 1
        if LONG_MIN_FRAMES <= sum(lengths[cut:end]) <= LONG_MAX_FRAMES and sum(lengths[before:cut]) >= LONG_MIN_FRAMES:
            parts[-2:] = [(before, cut), (cut, end)]
    return parts


def _written_prompt(
    plan: dict[str, Any], called: dict[str, str], look: list[dict[str, str]], part: tuple[int, int], count: tuple[int, int],
    audio: bool,
) -> str:
    """One call's prompt: the look, the references, the camera and blocking in numbers, and the sound.

    The audio note goes whole into every part; where it times lines, its
    times count from the part's own start, so a plan of several parts says
    which lines belong to each in the person's words.
    """
    start, end = part
    section = {**plan, "shots": plan["shots"][start:end]}
    frames = sum(shot["frames"] for shot in section["shots"])
    number, parts = count
    lines = [f"{plan['title']} | {plan['aspect_ratio']} | {frames / FPS:.1f} seconds"
             + (f" | part {number} of {parts} of one film" if parts > 1 else "")]
    if plan["style"].strip():
        lines.extend(("", "[LOOK]", plan["style"].strip()))
    if plan["continuity"].strip():
        lines.extend(("", "[CONTINUITY]", plan["continuity"].strip()))
    if look:
        lines.extend(("", "[REFERENCES]"))
        lines.extend(f"{ref['tag'] or '[still needed]'} sets {ref['role']}. {ref['description']}" for ref in look)
    lines.extend(("", said(shots(section, called), actions=True)))
    heard = (plan["audio"].strip() or "Natural sound synchronized with the action. No music.") if audio else (
        "Silence: no speech and no music.")
    lines.extend(("", "[AUDIO]", heard, "", "[EXCLUSIONS]",
                  "No text, captions, logos, or watermarks. No extra cuts and no camera shake unless written. " + plan["exclusions"].strip()))
    return "\n".join(lines).strip()


def _called(plan: dict[str, Any], look: list[dict[str, str]]) -> dict[str, str]:
    """Each object's name in the written blocking, with the stills of the roles that are its own.

    A role belongs to an object where it is the object's id in words, or begins
    with it and a space (`potting table` and `potting table top` for the
    object `potting_table`).
    """
    called = {}
    for name, words in names_of(plan).items():
        tags = [ref["tag"] for ref in look if ref["tag"] and f"{_in_words(ref['role'])} ".startswith(f"{_in_words(name)} ")]
        called[name] = f"{words} ({', '.join(tags)})" if tags else words
    return called


def _in_words(name: str) -> str:
    """A role or an object's id as plain words, however they are joined."""
    return re.sub(r"[\s_-]+", " ", name).strip().lower()


def _with_pictures(plan: dict[str, Any], reference_tags: dict[str, str]) -> dict[str, Any]:
    """The plan with the pictures made since it was settled among its references.

    A written camera is settled in gray before anyone is cast, so its handoff
    brings pictures for roles the plan could not list. The shots stay as they
    were settled.

    Raises:
        ValueError: A role no reference may have, or more pictures than a plan takes.
    """
    listed = {ref["role"] for ref in plan["references"]}
    made = [{"role": role, "description": "As pictured.", "tag": tag} for role, tag in reference_tags.items() if role not in listed]
    return validate({**plan, "references": [*plan["references"], *made]})


def _written(
    plan: dict[str, Any], video_tag: str, reference_tags: dict[str, str], model: str | None, audio: bool | None,
) -> dict[str, Any]:
    """The handoff of a guide whose camera is written out: a draft call a part, and no gray video among the references."""
    look = _look(_with_pictures(plan, reference_tags), video_tag, reference_tags, MUSE)
    spans = _shot_ranges(plan)
    frames = spans[-1]["end_frame"]
    silent = plan["audio"].strip().lower().rstrip(".!?") in SILENT_NOTES
    audio = not silent if audio is None else audio
    refs = list(dict.fromkeys(ref["tag"] for ref in look if ref["tag"]))
    missing = [ref["role"] for ref in look if not ref["tag"]]
    blocked = ["Choose approved look stills for the missing roles before submitting a draft."] if missing else []
    pinned_elsewhere = model not in (None, "long", MUSE, MUSE_WORDS)
    endpoint = (VIDEO_MODELS[model][1] if model in VIDEO_MODELS else VIDEO_PRESETS[model].referenced if model in VIDEO_PRESETS else model) if pinned_elsewhere else MUSE
    preflight = {"tool": "fal_model", "arguments": {"endpoint": endpoint}} if is_endpoint(endpoint) else {
        "tool": "fal_models", "arguments": {"query": model},
    }
    drafts: list[dict[str, Any]] = []
    segments: list[dict[str, Any]] = []
    parts = _parts(plan)
    if pinned_elsewhere:
        blocked.append("Preflight the selected model's still inputs, length, and limits, and send it the written prompt. "
                       "Keep that model unless the person approves a change.")
        for ref in look:
            ref.pop("provider_label")
    if isinstance(parts, str):
        blocked.append(parts)
        parts = [(0, len(plan["shots"]))]
    if plan["aspect_ratio"] not in VIDEO_ASPECT_RATIOS:
        blocked.append("Muse Video 2 needs a supported frame. Agree on 9:16, 16:9, or another it makes, and plan the shots in it.")
    if len(refs) > LONG_REFERENCES:
        blocked.append(f"Muse Video 2 takes at most {LONG_REFERENCES} pictures. Use fewer stills.")
    called = _called(plan, look)
    prompts = []
    for number, (start, end) in enumerate(parts, 1):
        first, last = spans[start]["start_frame"], spans[end - 1]["end_frame"]
        length = last - first
        seconds = min(30, max(4, math.ceil(length / FPS)))
        prompt = _written_prompt(plan, called, look, (start, end), (number, len(parts)), audio)
        if seconds * FPS > length and length <= LONG_MAX_FRAMES:
            prompt += f"\nHold the last composition from {length / FPS:.1f} s to the end; the tail is trimmed in the edit."
        prompts.append(prompt)
        segments.append({"start_frame": first, "end_frame": last, "draft_seconds": seconds, "keep_output_frames": length,
                         "shots": [shot["id"] for shot in plan["shots"][start:end]]})
        if len(prompt) > LONG_PROMPT:
            blocked.append(f"A part's prompt exceeds {LONG_PROMPT:,} characters. Shorten the actions or divide the plan.")
        drafts.append({"tool": "generate_video", "arguments": {
            "model": "long", "prompt": prompt, **({"references": refs} if refs else {}), "duration_seconds": seconds,
            "aspect_ratio": plan["aspect_ratio"], "resolution": "720p",
        }})
    ready = not blocked
    return {
        "motion": "written", "model": model or "long",
        "guide": {"tag": video_tag, "role": "the person's review only; it is not sent to the video model"},
        "look": look, "missing_references": missing, "aspect_ratio": plan["aspect_ratio"],
        "fps": FPS, "frames": frames, "seconds": frames / FPS, "audio": audio, "shots": spans,
        "prompt": "\n\n".join(prompts), "preflight": preflight,
        "draft": drafts[0] if ready else None, "drafts": drafts if ready else [], "blocked": blocked,
        "segments": segments,
        "prepare_segments": ("Make each draft in order, one call a part, and trim its take to keep_output_frames. Join the "
                             "parts with `cutroom edit` at their cuts and check the people and light across each join."),
        "verify": ("Run `cutroom study` on each take: its cuts against the shot times, the direction of each camera move, "
                   "and who stands on which side. Look at frames at the planned times beside the draft's. Listen to every "
                   "line against its time." + ("" if audio else " The model always makes sound: mute the take in the edit.")),
        "patch": ("Regenerate only the part that fails, with its own draft, and keep the good parts. For a single shot inside "
                  "a part, cut its own draft from the plan's shot and replace it in the edit with shot_redo."),
    }


def package(
    plan: dict[str, Any], video_tag: str, reference_tags: dict[str, str] | None = None, *,
    model: str | None = None, audio: bool | None = None, motion: str = "clip",
) -> dict[str, Any]:
    """Package a timed prompt, exact edit ranges, and a possible draft call from an approved cut.

    `motion` is how the guide's movement reaches the model (`MOTIONS`, the
    module docblock).

    Raises:
        ValueError: A plan, tag, model, audio flag, or motion that is not one.
    """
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
    if motion not in MOTIONS:
        raise ValueError("motion is clip or written.")

    video_tag = video_tag.lower()
    overrides = {role: tag.lower() for role, tag in reference_tags.items()}
    if motion == "written":
        return _written(plan, video_tag, overrides, model, audio)
    look = _look(plan, video_tag, overrides)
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
    pinned_elsewhere = model not in (None, "cinematic", "happy-wan", HAPPY_WAN)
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
            "model": "happy-wan", "prompt": prompt, "references": [video_tag, *refs], "duration_seconds": chunks[0]["draft_seconds"],
            "aspect_ratio": plan["aspect_ratio"], "resolution": "480p", "audio": audio,
        }}

    guide = {"tag": video_tag, "role": "motion, composition, and timing"}
    if not pinned_elsewhere:
        guide["provider_label"] = reference_name(names_for(HAPPY_WAN), "video", 1)
    return {
        "model": model or "happy-wan", "guide": guide,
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
