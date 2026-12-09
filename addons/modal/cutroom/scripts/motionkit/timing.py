# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""When each word of a voice is said: heard by the speech model, aligned to the written script, so every written word has a time.

The speech model (`cutroom words`, faster-whisper) hears words with their
seconds, but it mishears some ("harbour" for "harbor", "13" for
"thirteen") and drops or adds others ("um"). A scene's cues name the words
of the script, so the heard words are aligned to the script's words, both
normalized (`spec.norm`), as two sequences: runs that match exactly anchor
the alignment (difflib's matching blocks, which stay near linear on long
scripts, where a full dynamic-programming table would grow with the square
of the length); between two anchors, a run of script words and a run of
heard words of the same length are paired one to one (a mishearing), and
runs of different lengths share the heard run's time in proportion to their
syllables. A script word with nothing heard for it takes its share of the
gap between its neighbors. Heard words the script does not have are dropped.

The model stretches a word back over the silence before it (the first word
of a voice that opens on a pause starts at 0.0), so a heard word starting
inside a silence FFmpeg's `silencedetect` finds starts where the sound does
(`onto_speech`); a cue on it then lands when it is said, not before.

Where no words can be heard (no speech model on the machine, or it fails),
the voice's speech spans are found with FFmpeg's `silencedetect` and the
script's words spread over them by syllables: rougher, but every word still
lands near when it is said.

`fake_timing` makes up a timing for a text at a speaking pace, which is how a
style's demo runs without a voice and how a scene is drafted before its voice
is recorded (`cutroom motion time FOLDER --script S`, with `--seconds N` to
spread the script over a target length).

The result, `timing.json`, lists every script word as `{"w", "s", "e"}`
(the word as written, its start and end seconds) and `heard` where the model
heard something else; the scene turns seconds into frames (`spec.frame_of`).

The voice is read only as a plain media file (`sound.not_media`): a playlist
or a list of other files is refused before the model or FFmpeg opens it.
"""

from __future__ import annotations

import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path
from typing import Any, Callable, Sequence

from .sound import media, not_media
from .spec import SpecError, confined, norm, tokens

NUMBER = re.compile(r"\d")


def syllables(word: str) -> int:
    """About how many syllables a written word takes to say; digits are said as words, a number's symbols too."""
    w = norm(word)
    if not w:
        return 1
    if NUMBER.search(w):
        digits = len(re.sub(r"\D", "", w))
        extra = word.count("%") * 2 + word.count("$") * 2
        return max(1, int(digits * 1.6) + extra)
    groups = re.findall(r"[aeiouyà-ÿ]+", w)
    n = len(groups)
    if w.endswith("e") and n > 1 and not w.endswith(("le", "ee")):
        n -= 1
    return max(1, n)


def fake_timing(text: str, *, start: float = 0.3, pace: float = 4.6, comma: float = 0.2, stop: float = 0.42, seconds: float | None = None) -> dict[str, Any]:
    """A made-up timing for a text: `pace` syllables a second, pauses at commas and full stops; how demos run without a voice.

    `seconds` drafts to a target length instead: the text is timed at the
    pace and then every time after `start` is stretched or squeezed so its
    last word ends at `seconds`, keeping the rhythm of commas and stops; a
    scene timed so stays that long once its `tail` is added.
    """
    if seconds is not None:
        natural = fake_timing(text, start=start, pace=pace, comma=comma, stop=stop)
        words = natural["words"]
        last = float(words[-1]["e"]) if words else start
        k = max(0.0, seconds - start) / max(0.01, last - start)
        for w in words:
            w["s"] = round(start + (w["s"] - start) * k, 3)
            w["e"] = round(start + (w["e"] - start) * k, 3)
        natural["duration"] = round(float(seconds), 3)
        return natural
    t = start
    words = []
    for token in tokens(text):
        dur = max(0.14, syllables(token) / pace)
        words.append({"w": token, "s": round(t, 3), "e": round(t + dur * 0.92, 3)})
        t += dur
        if token[-1:] in ",;:—":
            t += comma
        elif token[-1:] in ".!?":
            t += stop
    return {"version": 1, "source": "made-up", "duration": round(t, 3), "words": words}


def align(script: Sequence[str], heard: Sequence[dict[str, Any]]) -> list[dict[str, Any]]:
    """Every script word with a time, from the heard words aligned to it; `heard` on a word the model heard differently."""
    sn = [norm(w) for w in script]
    hn = [norm(w.get("w", "")) for w in heard]
    out: list[dict[str, Any] | None] = [None] * len(script)
    matcher = SequenceMatcher(None, sn, hn, autojunk=False)
    for op, i1, i2, j1, j2 in matcher.get_opcodes():
        if op == "equal":
            for k in range(i2 - i1):
                h = heard[j1 + k]
                out[i1 + k] = {"w": script[i1 + k], "s": float(h["s"]), "e": float(h["e"])}
        elif op == "replace":
            if i2 - i1 == j2 - j1:
                for k in range(i2 - i1):
                    h = heard[j1 + k]
                    out[i1 + k] = {"w": script[i1 + k], "s": float(h["s"]), "e": float(h["e"]), "heard": h.get("w", "")}
            else:
                start, end = float(heard[j1]["s"]), float(heard[j2 - 1]["e"])
                spread_between(script, out, i1, i2, start, end, [h.get("w", "") for h in heard[j1:j2]])
    fill_gaps(script, out)
    return [w for w in out if w is not None]


def spread_between(script: Sequence[str], out: list, i1: int, i2: int, start: float, end: float, heard: Sequence[str] | None = None) -> None:
    """Give script words `i1` to `i2` the time from `start` to `end`, in proportion to their syllables."""
    weights = [syllables(script[k]) for k in range(i1, i2)]
    total = sum(weights) or 1
    t = start
    span = max(0.0, end - start)
    for n, k in enumerate(range(i1, i2)):
        dur = span * weights[n] / total
        item = {"w": script[k], "s": round(t, 3), "e": round(t + dur, 3)}
        if heard is not None:
            item["heard"] = " ".join(heard)
        out[k] = item
        t += dur


def fill_gaps(script: Sequence[str], out: list) -> None:
    """Times for the script words nothing was heard for: their share of the gap between the words around them."""
    n = len(out)
    i = 0
    while i < n:
        if out[i] is not None:
            i += 1
            continue
        j = i
        while j < n and out[j] is None:
            j += 1
        before = out[i - 1]["e"] if i > 0 and out[i - 1] is not None else None
        after = out[j]["s"] if j < n and out[j] is not None else None
        need = sum(0.08 * syllables(script[k]) for k in range(i, j))
        if before is None and after is None:
            before, after = 0.0, need * 2
        elif before is None:
            before = max(0.0, after - need)
        elif after is None or after - before < need * 0.5:
            after = before + need if after is None else max(after, before + 0.05 * (j - i))
        spread_between(script, out, i, j, before, after)
        for k in range(i, j):
            out[k]["missing"] = True
        i = j


def speech_spans(voice: str | Path, noise_db: float = -35.0, min_silence: float = 0.25) -> tuple[list[tuple[float, float]], float]:
    """The stretches of a recording with speech in them, and its length, from FFmpeg's silence detector."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", *media(voice), "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}", "-f", "null", "-"]
    log = subprocess.run(cmd, capture_output=True, text=True, errors="replace").stderr
    found = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", log)
    length = int(found.group(1)) * 3600 + int(found.group(2)) * 60 + float(found.group(3)) if found else 0.0
    starts = [float(x) for x in re.findall(r"silence_start:\s*(-?\d+(?:\.\d+)?)", log)]
    ends = [float(x) for x in re.findall(r"silence_end:\s*(\d+(?:\.\d+)?)", log)]
    spans = []
    t = 0.0
    for k, s in enumerate(starts):
        if s - t > 0.05:
            spans.append((max(0.0, t), s))
        t = ends[k] if k < len(ends) else length
    if length - t > 0.05:
        spans.append((t, length))
    return spans, length


def onto_speech(words: Sequence[dict[str, Any]], spans: Sequence[tuple[float, float]]) -> None:
    """Move each word that starts inside a silence to where the next speech span starts, if it ends after that."""
    for w in words:
        s, e = float(w["s"]), float(w["e"])
        if any(a <= s < b for a, b in spans):
            continue
        later = [a for a, _ in spans if s < a < e]
        if later:
            w["s"] = round(later[0], 3)


def spread(script: Sequence[str], spans: Sequence[tuple[float, float]]) -> list[dict[str, Any]]:
    """Script words laid over speech spans by syllables, as if the speech were said at an even pace."""
    if not script:
        return []
    if not spans:
        raise ValueError("no speech was found in the voice")
    total = sum(e - s for s, e in spans)
    weights = [syllables(w) for w in script]
    whole = sum(weights)
    out = []
    acc = 0.0

    def real(t: float) -> float:
        left = t
        for s, e in spans:
            if left <= e - s:
                return s + left
            left -= e - s
        return spans[-1][1]

    for w, k in zip(script, weights):
        a = acc / whole * total
        acc += k
        b = acc / whole * total
        out.append({"w": w, "s": round(real(a), 3), "e": round(real(b) - 0.02, 3)})
    return out


def heard_words(voice: str | Path, language: str | None = None, model: str = "medium") -> list[dict[str, Any]]:
    """What the speech model hears in a voice: `[{"w", "s", "e"}]`, by `cutroom words`'s own function."""
    from words import heard

    found, _, _ = heard(str(voice), model_name=model, language=language)
    return found


def make_timing(
    voice: str | Path | None,
    script: str | None = None,
    *,
    language: str | None = None,
    words_file: str | Path | None = None,
    model: str = "medium",
    log: Callable[[str], Any] = print,
    seconds: float | None = None,
) -> dict[str, Any]:
    """The timing of a voice: heard and aligned to the script, else spread over its speech, else (no voice) made up from the script.

    `seconds` applies only to made-up timing (`fake_timing`): the script is
    spread so its last word ends then, a draft to a target length before the
    voice exists.
    """
    script_tokens = tokens(script) if script else []
    voice = confined(voice) if voice is not None else None
    refused = not_media(voice) if voice is not None else None
    if refused:
        raise SpecError([f"voice: {voice.name} {refused}"])
    heard: list[dict[str, Any]] = []
    length = None
    if words_file:
        heard = json.loads(confined(words_file).read_text(encoding="utf-8"))
        source = "words file"
    elif voice is not None:
        try:
            heard = heard_words(voice, language, model)
            source = "speech model"
        except Exception as e:  # the model is optional on a machine; the fallback is said aloud
            log(f"speech model not used ({type(e).__name__}: {e}); spreading the script over the voice's speech instead")
            source = "silence"
    else:
        source = "made-up"
    if heard and script_tokens:
        words = align(script_tokens, heard)
        source += ", aligned to the script"
    elif heard:
        words = [{"w": w["w"], "s": float(w["s"]), "e": float(w["e"])} for w in heard if norm(w.get("w", ""))]
    elif script_tokens and voice is not None:
        spans, length = speech_spans(voice)
        words = spread(script_tokens, spans)
        source = "silence"
    elif script_tokens:
        return fake_timing(script or "", seconds=seconds)
    else:
        raise ValueError("no words: give a script, or a voice the speech model can hear")
    if heard and voice is not None:
        spans, length = speech_spans(voice)
        onto_speech(words, spans)
    duration = length or (float(words[-1]["e"]) if words else 0.0)
    return {"version": 1, "source": source, "duration": round(duration, 3), "words": words}


def misheard(timing: dict[str, Any]) -> list[str]:
    """The words the model heard differently or not at all, as lines to read: where the alignment guessed."""
    out = []
    for w in timing.get("words", []):
        if w.get("missing"):
            out.append(f"{w['s']:7.2f}  {w['w']}  (not heard; placed between its neighbors)")
        elif "heard" in w and norm(w["heard"]) != norm(w["w"]):
            out.append(f"{w['s']:7.2f}  {w['w']}  (heard {w['heard']!r})")
    return out
