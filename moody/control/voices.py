# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A person's own voice: cloned from their recordings at Fish Audio through treg, then spoken with like a stock voice.

Three tools of the agent's run here (`Agent.tool_voice_clone`,
`Agent.tool_voice_delete`, and `generate_audio` kind `speech` with a voice of
the person's own, `Agent.tool_generate_audio`):

- **Cloning** (`clone`). The recordings (library tags, files of the project
  folder on the agent's workspace, or links a person pasted) are prepared on
  the workspace by `voice_prepare.py`, which fetches, judges, cleans, cuts,
  and transcribes them and prints what it found. What it found decides here:
  a recording that could not be read, one that is silent, one too noisy, or
  too little speech in all is refused with one sentence the agent can pass
  on, saying what to send instead. A recording of the script the person was
  given is checked against it, paragraph by paragraph where each recording
  is one, by the share of the script's words heard in order (`heard_share`);
  a reading with slips is told to the agent as a fact. A recording that is
  not the script is cloned only with the person's word that it is their own
  voice (`confirmed`), which the tool's description has the agent ask for,
  and so is one given as the script that does not read it
  (`unread_refusal`). The
  clips are sent to treg's `fishaudio.voices.create` through the connector
  relay (`Sessions.connector_admit`, `Sessions.connector_call`), so the voice
  made is recorded as this account's (`connector_resources`) the moment its
  answer comes back, private and trained fast. The clips become a "Voices"
  library entry, and the account's record of the voice gains its name and
  that entry (`20261223000000_voices.sql`).
- **Speaking** (`speak`). A voice of the account's own is named by its
  entry's tag in this project or by its name in any of the account's
  projects (`own_voice`). Each take is one call of treg's
  `fishaudio.tts.s2-1-pro` through the relay, whose rules refuse an id
  another account made; the answer is a WAV file, kept, shown, timed, and
  charged as a stock voice's line is (`Agent.keep`, `Agent.generated`, the
  relay's charge under the take's own reference).
- **Deleting** (`delete`). The voice is deleted at Fish (`Sessions.forget_made`)
  at any balance, then the account's record of it, then its library entry
  with the cleaned clips. The person's original recordings are other entries
  and stay; the answer names them. The page deletes a voice with no turn, so
  at a balance of nothing too: removing its entry from the library deletes
  the voice first, with the same rules (`Sessions.forget_held`).

The provider's id of a voice lives in the account's record alone. It is in no
answer, library entry, event, or page, so neither the person nor anyone they
share a page with ever sees it; the library entry's metadata says only that
it is a voice and its language. A provider that cannot be reached, or
refuses, is told in one sentence, and the agent narrates with a stock voice:
there is no second provider.
"""

from __future__ import annotations

import base64
import difflib
import json
import logging
import re
import shlex
import unicodedata
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

import httpx

from generation import SPEECH_VOICES
from service import LIBRARY_BUCKET, SIGNED_URL_SECONDS, Refused, normal_tag
from treg import form_fields

if TYPE_CHECKING:
    from agent import Agent, Turn

log = logging.getLogger(__name__)

CONNECTOR = "treg"
HOST = "treg.to"
PROVIDER = "fishaudio"
CREATE_TOOL = "fishaudio.voices.create"
SPEECH_TOOL = "fishaudio.tts.s2-1-pro"
# The header treg's Fish Audio speech tool requires, naming the model the voice speaks with
SPEECH_HEADERS = {"model": "s2.1-pro"}
SECTION = "Voices"
KIND = "voice"
# Fish Audio's price of speech, per UTF-8 byte of the words, which a take reserves before it is made
SPEECH_USD_PER_BYTE = 15 / 1_000_000
# The most one call may spend: making a voice is free at Fish, and a line of speech costs cents
CALL_MOST_USD = 0.25
# Speech a voice is learned from: at least this much in all, and each recording judged on its own
SPEECH_LEAST_SECONDS = 30.0
# A paragraph read is the script where at least this share of its words is heard, in order
MATCHED_SHARE = 0.8
# The characters of the scripts written without spaces between words, kana and Han, each a word of its own (`words_of`)
UNSPACED = "[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uf900-\ufaff]"
# A recording given as a paragraph's reading in which less than this share of its words is heard is not a reading of it
READ_SHARE = 0.5
# How much of what was heard an answer repeats where a paragraph did not match
HEARD_SHOWN = 160
SAMPLES_MOST = 12
NAME_MOST = 60
# The name a voice is given where the agent knows no first name of the person's (`skills/studio/references/own-voice.md`)
DEFAULT_NAME = "My voice"
# How long preparing the recordings may take on the workspace: fetching, cleaning, and transcribing a few minutes of sound
PREPARE_SECONDS = 900
PREPARE_SCRIPT = Path(__file__).with_name("voice_prepare.py")
MARK = "MOODY-VOICE "
# How long removing the folder a preparation worked in may take
CLEAR_SECONDS = 60
# The largest answer a voice's call is read to: the id of a voice made, or a line of speech
ANSWER_MOST_BYTES = 64 * 1024 * 1024

NOT_MADE = (
    "Your voice cannot be made right now because the voice service is not answering; narrate with a stock voice and "
    "say so to the person in one sentence."
)
NOT_SPOKEN = (
    "The person's own voice cannot speak right now because the voice service is not answering; narrate with a stock "
    "voice and say so to the person in one sentence."
)
NOT_DELETED = "The voice could not be deleted right now because the voice service is not answering; try again in a while."
NEEDS_CONSENT = (
    "A recording that is not Moody's script needs the person's yes that it is their own voice first: ask \"Is this your "
    "voice?\" and call again with confirmed true. Never a voice that is someone else's or a public figure's."
)


@dataclass
class Said:
    """What a voice tool gives back: the model's result, the page's line, and the media the person is shown."""

    content: str
    summary: str
    media: list[dict[str, Any]] = field(default_factory=list)


def slug_of(name: str) -> str:
    """A voice's name as the words of a tag: lowercase letters and digits joined by hyphens, `voice` where none are left."""
    plain = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode().lower()
    return "-".join(re.findall(r"[a-z0-9]+", plain))[:40].strip("-") or "voice"


def voice_of(name: str) -> str:
    """Whose voice a name says, as the person reads it: "your voice" for the default name, else "Robin's voice"."""
    if name.casefold() == DEFAULT_NAME.casefold():
        return "your voice"
    return f"{name}'s voice"


def words_of(text: str) -> list[str]:
    """A text's words for comparing what was read with what was heard: lowercase, accents and punctuation gone.

    Chinese and Japanese are written without spaces, so each of their
    characters counts as a word (`UNSPACED`): a clause read with a pause
    the text has no comma for, or written with one the reading leaves
    out, still matches all but that.
    """
    plain = unicodedata.normalize("NFKD", text.lower())
    plain = "".join(character for character in plain if not unicodedata.combining(character))
    return re.findall(rf"{UNSPACED}|(?:(?!{UNSPACED})\w)+", plain)


def heard_share(script: str, heard: str) -> float:
    """The share of a script's words heard in a transcript, in order (difflib's matching blocks), from 0 to 1."""
    wanted, got = words_of(script), words_of(heard)
    if not wanted:
        return 1.0
    blocks = difflib.SequenceMatcher(None, wanted, got, autojunk=False).get_matching_blocks()
    return round(sum(block.size for block in blocks) / len(wanted), 2)


def script_check(script: list[str], prepared: dict[str, Any]) -> list[dict[str, Any]] | str:
    """How the recordings compare with the script: one entry per paragraph, or one for the whole script.

    Each recording is held to its own paragraph where there are as many
    recordings as paragraphs; otherwise everything heard is held to the whole
    script. A string says why nothing was compared.
    """
    if not prepared.get("transcribed"):
        return f"not checked: {prepared.get('why_not') or 'nothing was heard'}"
    heard = [str(source.get("heard") or "") for source in prepared["sources"]]
    pairs = list(zip(script, heard)) if len(heard) == len(script) else [(" ".join(script), " ".join(heard))]
    checked = []
    for number, (paragraph, said) in enumerate(pairs, start=1):
        share = heard_share(paragraph, said)
        entry: dict[str, Any] = {"paragraph": number if len(pairs) > 1 else "all", "heard_share": share, "matches": share >= MATCHED_SHARE}
        if share < MATCHED_SHARE:
            entry["heard"] = said[:HEARD_SHOWN] or "(nothing)"
        checked.append(entry)
    return checked


def account_voices(agent: Agent, user_id: str) -> list[dict[str, Any]]:
    """The account's own voices with a name, oldest first: each its record in `connector_resources`."""
    rows = agent.sessions.store.rows("connector_resources", user_id=f"eq.{user_id}", connector=f"eq.{CONNECTOR}", kind=f"eq.{KIND}")
    return sorted((row for row in rows if row.get("name")), key=lambda row: str(row.get("created_at") or ""))


def state_lines(agent: Agent, user_id: str) -> list[str]:
    """What a turn's start says of the account's own voices, where it has any (`Agent.state`)."""
    try:
        names = [row["name"] for row in account_voices(agent, user_id)]
    except Exception:
        # A record that cannot be read (the migration not applied yet) says nothing of voices rather than failing the turn
        return []
    return [f"Your own voices (generate_audio voice, by name): {', '.join(names)}"] if names else []


def own_voice(agent: Agent, turn: Turn, voice: str) -> dict[str, Any] | None:
    """The account's record of the voice a name or a tag names, or `None` where it names none of the account's.

    A tag is an entry's of this project whose record is the account's; a name
    is any of the account's voices, whatever its case.
    """
    user_id = turn.project["user_id"]
    voices = account_voices(agent, user_id)
    if voice.strip().startswith("@"):
        tag = normal_tag(voice)
        entry = next((row for row in agent.sessions.project_assets(turn.project) if row["tag"] == tag), None)
        return next((row for row in voices if entry is not None and row.get("asset_id") == entry["id"]), None)
    wanted = " ".join(voice.split()).casefold()
    return next((row for row in voices if " ".join(str(row["name"]).split()).casefold() == wanted), None)


def is_stock(voice: str | None) -> bool:
    """Whether a speech call's voice is one of the stock voices, or none, which the kind's own model speaks."""
    return not voice or voice in SPEECH_VOICES


def relayed(
    agent: Agent, turn: Turn, path: str, method: str, headers: dict[str, str], body: bytes, reference: str, cloning: bool = False
) -> tuple[int, dict[str, str], bytes]:
    """One call of the agent's own to treg through the relay, by its rules, charged under `reference`.

    `cloning` is said only by `made_voice`, after `clone` has held the
    recordings to the person's own voice: the relay sends no other request
    that makes a voice from recordings (`relay.cloning`).

    Raises:
        Refused: as `Sessions.connector_admit` and `Sessions.connector_call` do.
    """
    sessions = agent.sessions
    admitted = sessions.connector_admit(
        turn.project["user_id"], turn.project_id, None, CONNECTOR, HOST, path, method, [], headers, body,
        asked_usd=CALL_MOST_USD, most_usd=CALL_MOST_USD, cloning=cloning,
    )
    admitted.reference = reference
    if admitted.answer is not None:
        return admitted.answer
    return sessions.connector_call(admitted, ANSWER_MOST_BYTES)


def unreachable(refused: Refused) -> bool:
    """Whether a refusal is the voice service out of reach (not connected, not answering), rather than a limit or a rule."""
    return refused.status in (404, 502, 503) and "has no voice" not in refused.message


# Cloning


def sources_of(agent: Agent, turn: Turn, samples: list[str]) -> tuple[list[dict[str, Any]], list[str], list[str]]:
    """Each sample as the workspace fetches it, the words that name it to the person, and the library tags among them.

    A tag is its entry's newest sound or video, fetched by a signed link; a
    link is downloaded on the workspace; anything else is a file of the
    project folder.

    Raises:
        Refused: 404 for a tag no entry has, 409 for an entry with no sound or video, 400 for a path outside the
            project folder or a link that is not https.
    """
    from agent import project_folder
    from agent_base import folder_path

    folder = project_folder(turn.project_id)
    sources: list[dict[str, Any]] = []
    labels: list[str] = []
    tags: list[str] = []
    for given in samples:
        sample = given.strip()
        if sample.startswith("@"):
            (row,) = agent.sessions.assets_by_tags(turn.project, [sample])
            item = next((item for item in row["media"] if item["kind"] in ("audio", "video")), None)
            if item is None:
                raise Refused(409, f"{row['tag']} holds no recording; name an entry with sound in it.")
            link = agent.store.sign(LIBRARY_BUCKET, [item["path"]], SIGNED_URL_SECONDS)[item["path"]]
            sources.append({"kind": "library", "url": link, "name": PurePosixPath(item["name"]).name or "recording"})
            labels.append(row["tag"])
            tags.append(row["tag"])
        elif sample.startswith(("https://", "http://")):
            if not sample.startswith("https://"):
                raise Refused(400, f"{sample} is not an https link; ask for the file or a link that starts with https.")
            sources.append({"kind": "link", "url": sample})
            labels.append("the linked recording")
        else:
            inside = folder_path(sample, folder)
            if not inside:
                raise Refused(400, "Name a recording inside the project's folder, not the folder itself.")
            sources.append({"kind": "file", "path": f"{folder}/{inside}"})
            labels.append(PurePosixPath(inside).name)
    return sources, labels, tags


def prepared_on_workspace(
    agent: Agent, turn: Turn, sources: list[dict[str, Any]], language: str | None
) -> tuple[str, str, dict[str, Any]]:
    """Run `voice_prepare.py` on the workspace over the sources; the workspace's Sandbox, the folder it worked in, and what it found.

    The folder holds copies of the person's recordings, their cleaned
    sound, and the clips, so the caller removes it once the clips are read
    (`cleared`); a run that failed is removed here.

    Raises:
        Refused: as `Agent.running_workspace` does; 502 where preparing failed or said nothing.
    """
    from agent import project_folder

    row = agent.running_workspace(turn)
    work = f"{project_folder(turn.project_id)}/.voice/{uuid.uuid4().hex[:10]}"
    job = base64.b64encode(json.dumps({"sources": sources, "folder": work, "language": language}).encode()).decode()
    command = "\n".join([
        "set -e",
        f"mkdir -p {shlex.quote(work)}",
        f"cat > {shlex.quote(work + '/prepare.py')} <<'MOODY_VOICE_PREPARE'",
        PREPARE_SCRIPT.read_text(),
        "MOODY_VOICE_PREPARE",
        f"echo {shlex.quote(job)} | base64 -d > {shlex.quote(work + '/job.json')}",
        f"python3 {shlex.quote(work + '/prepare.py')} {shlex.quote(work + '/job.json')}",
    ])
    status, output = agent.sessions.launcher.exec(row["sandbox_id"], command, PREPARE_SECONDS, None)
    line = next((line for line in reversed(output.splitlines()) if line.startswith(MARK)), None)
    if status != 0 or line is None:
        cleared(agent, row["sandbox_id"], work)
        raise Refused(
            502,
            f"The recordings could not be prepared on your workspace (status {status}); try again, or ask for shorter ones.",
        )
    return row["sandbox_id"], work, json.loads(line[len(MARK):])


def cleared(agent: Agent, sandbox: str, work: str) -> None:
    """Remove the folder a preparation worked in, with its copies of the person's recordings; a failure is logged."""
    try:
        agent.sessions.launcher.exec(sandbox, f"rm -rf {shlex.quote(work)}", CLEAR_SECONDS, None)
    except Exception:
        log.warning("the recordings prepared in %s could not be removed from the workspace", work, exc_info=True)


def unread_refusal(checked: list[dict[str, Any]] | str | None, labels: list[str]) -> str | None:
    """The sentence that holds a clone for the person's word, where a recording given as the script does not read it.

    A reading with slips is still a reading: only a recording in which less
    than `READ_SHARE` of its paragraph is heard (another text, an old memo
    passed with the script) is held, since otherwise passing any script would
    stand for the person's word that a recording is their own voice. Nothing
    compared (no transcription on the workspace) holds nothing.
    """
    if not isinstance(checked, list):
        return None
    unread = next((entry for entry in checked if entry["heard_share"] < READ_SHARE), None)
    if unread is None:
        return None
    paragraph = unread["paragraph"]
    who = labels[paragraph - 1] if isinstance(paragraph, int) else "The recordings"
    return (
        f"{who} does not read the paragraphs given: about {unread['heard_share']:.0%} of the words were heard. If it is "
        "their own voice all the same, ask \"Is this your voice?\" and call again with confirmed true; otherwise ask "
        "them to read the paragraph aloud. Never a voice that is someone else's or a public figure's."
    )


def judged_refusal(prepared: dict[str, Any], labels: list[str]) -> str | None:
    """The one sentence that refuses the recordings, or `None` where they will do: unreadable, silent, noisy, or too short."""
    sources = prepared["sources"]
    for source in sources:
        if source.get("error"):
            return f"{labels[source['index']]} could not be used ({source['error']}); ask for the file again, or another recording."
    for source in sources:
        if source.get("silent"):
            return f"{labels[source['index']]} is silent: nothing was heard in it. Ask them to record it again, closer to the microphone."
    for source in sources:
        if source.get("noisy"):
            return (
                f"{labels[source['index']]} is too noisy to learn a voice from: the speech is barely above the background. "
                "Ask for a recording in a quieter room."
            )
    speech = sum(float(source.get("speech_seconds") or 0) for source in sources)
    if speech < SPEECH_LEAST_SECONDS or not prepared["clips"]:
        return (
            f"The recordings hold about {speech:.0f} seconds of speech; a voice needs at least {SPEECH_LEAST_SECONDS:.0f}. "
            "Ask for another paragraph read aloud."
        )
    return None


def clip_texts(prepared: dict[str, Any], script: list[str], checked: list[dict[str, Any]] | str) -> list[str] | None:
    """The transcript each clip is sent with, or `None` to send none.

    Each clip that is one recording whole has its paragraph of the script
    where that recording matched it, else what was heard of it; a clip cut or
    joined from recordings has no text of its own, and then no clip is sent
    one, since the service takes one per clip or none.
    """
    sources = prepared["sources"]
    texts: list[str] = []
    for clip in prepared["clips"]:
        if not clip["whole"]:
            return None
        index = clip["sources"][0]
        matched = (
            isinstance(checked, list) and len(checked) == len(script) == len(sources) and checked[index]["matches"]
        )
        text = script[index] if matched else str(sources[index].get("heard") or "")
        if not text:
            return None
        texts.append(text)
    return texts


def made_voice(agent: Agent, turn: Turn, name: str, clips: list[tuple[str, bytes]], texts: list[str] | None) -> str:
    """Make the voice at Fish through the relay from the clips, and return its id, which the relay recorded as this account's.

    Raises:
        Refused: 503 (`NOT_MADE`) where the service is out of reach or refuses, or makes no trained voice; 402 as
            the relay's limits refuse.
    """
    fields = {"type": "tts", "title": name, "train_mode": "fast", "visibility": "private",
              "description": "A person's own voice, made with Moody for their narration.", "texts": texts}
    built = httpx.Request(
        "POST", "https://moody.invalid/", data=form_fields(fields),
        files=[("voices", (clip_name, data, "audio/wav")) for clip_name, data in clips],
    )
    content = built.read()
    try:
        status, _, answer = relayed(
            agent, turn, f"call/{CREATE_TOOL}", "POST", {"Content-Type": built.headers["content-type"]}, content,
            turn.call_reference(), cloning=True,
        )
    except Refused as refused:
        if unreachable(refused):
            raise Refused(503, NOT_MADE) from refused
        raise
    try:
        made = json.loads(answer) if status < 300 else {}
    except ValueError:
        made = {}
    voice_id = made.get("_id") if isinstance(made, dict) else None
    if not isinstance(voice_id, str) or not voice_id:
        raise Refused(503, NOT_MADE)
    if made.get("state") != "trained":
        forget_at_service(agent, voice_id)
        raise Refused(503, NOT_MADE)
    return voice_id


def forget_at_service(agent: Agent, voice_id: str) -> bool:
    """Delete a voice at Fish with Moody's credential; whether it is gone there (`Sessions.forget_made`)."""
    return agent.sessions.forget_made(CONNECTOR, KIND, voice_id)


def entry_tag(agent: Agent, turn: Turn, name: str) -> str:
    """A tag no entry of the project has yet, from the voice's name: `@mara-voice`, else `@mara-voice-2` and on."""
    taken = {row["tag"] for row in agent.sessions.project_assets(turn.project) if row["tag"]}
    base = f"@{slug_of(name)}-voice"
    tag = normal_tag(base) or "@voice"
    number = 2
    while tag in taken:
        tag = normal_tag(f"{base}-{number}") or f"@voice-{number}"
        number += 1
    return tag


def clone(
    agent: Agent,
    turn: Turn,
    name: str,
    samples: list[str],
    script: list[str] | None = None,
    confirmed: bool = False,
    language: str | None = None,
) -> Said:
    """Clone the person's own voice from their recordings, keep it as a "Voices" entry, and record it as the account's.

    As the module docblock says: refused before any work where the call
    has no script and no word of the person's, a name the account's voices
    already have, or no samples; then prepared on the workspace, judged,
    checked against the script (a recording that does not read it at all
    waits for the person's word, `unread_refusal`), made at Fish through the
    relay, and kept.

    Raises:
        Refused: 400 for a call without consent, samples, or a name, a name taken, or recordings refused for what
            they are; 503 (`NOT_MADE`) where the voice service is out of reach; and as `sources_of`,
            `prepared_on_workspace`, `made_voice`, and the relay do.
    """
    name = " ".join(name.split())[:NAME_MOST]
    script = [" ".join(paragraph.split()) for paragraph in script or [] if paragraph.strip()]
    if not name:
        raise Refused(400, "Give the voice a name, a word or two the person calls it.")
    if not samples or len(samples) > SAMPLES_MOST:
        raise Refused(400, f"Give between 1 and {SAMPLES_MOST} recordings in samples.")
    if not script and not confirmed:
        raise Refused(400, NEEDS_CONSENT)
    user_id = turn.project["user_id"]
    if any(str(row["name"]).casefold() == name.casefold() for row in account_voices(agent, user_id)):
        raise Refused(400, f"This account already has a voice named {name}: use it, or delete it with voice.delete first.")
    if agent.sessions.relay_connectors().get(CONNECTOR) is None:
        raise Refused(503, NOT_MADE)
    sources, labels, tags = sources_of(agent, turn, samples)
    sandbox, work, prepared = prepared_on_workspace(agent, turn, sources, language)
    slug = slug_of(name)
    try:
        refused = judged_refusal(prepared, labels)
        if refused:
            raise Refused(400, refused)
        checked: list[dict[str, Any]] | str | None = script_check(script, prepared) if script else None
        unread = None if confirmed else unread_refusal(checked, labels)
        if unread:
            raise Refused(400, unread)
        limit = agent.sessions.config.library_file_limit_bytes
        clips = [
            (f"{slug}-{number}.wav", agent.sessions.launcher.read_file(sandbox, clip["path"], limit))
            for number, clip in enumerate(prepared["clips"], start=1)
        ]
    finally:
        cleared(agent, sandbox, work)
    texts = clip_texts(prepared, script, checked if checked is not None else "")
    voice_id = made_voice(agent, turn, name, clips, texts)
    tag = entry_tag(agent, turn, name)
    whose = voice_of(name)
    language = prepared.get("language") or language
    metadata = {KIND: {"provider": PROVIDER, "language": language, "recordings": tags}}
    row, _ = agent.sessions.upsert_asset(
        turn.project, SECTION, name, tag,
        f"{whose[:1].upper()}{whose[1:]}, for narration: generate_audio kind speech with voice {tag}.", metadata,
    )
    by_name = dict(clips)
    row, _, _ = agent.keep(turn, list(by_name), row, f"{slug}-voice", None, lambda clip_name, _limit: (by_name[clip_name], "audio/wav"))
    agent.store.update(
        "connector_resources", {"name": name, "asset_id": row["id"]},
        connector=f"eq.{CONNECTOR}", resource_id=f"eq.{voice_id}", user_id=f"eq.{user_id}",
    )
    seconds = round(sum(float(clip["seconds"]) for clip in prepared["clips"]), 1)
    answer: dict[str, Any] = {
        "voice": tag,
        "name": name,
        "ready": True,
        "speech_seconds": round(sum(float(source.get("speech_seconds") or 0) for source in prepared["sources"]), 1),
        "clips": len(clips),
        "language": language,
        "use": f"generate_audio kind speech with voice \"{tag}\" here, or \"{name}\" in any of their projects.",
    }
    if checked is not None:
        answer["script_check"] = checked
    return Said(json.dumps(answer), f"Learned {whose} from {seconds:g} seconds of speech")


# Speaking


def speak(
    agent: Agent, turn: Turn, prompt: str, voice: str, style: str | None, count: int, save_to: dict[str, Any] | None
) -> Said:
    """Say the words in the person's own voice, `count` takes at once, each kept and shown as a stock voice's line is.

    Each take is its own call through the relay, charged under a reference of
    its own (the call's, numbered), and what they cost together is the
    call's (`Turn.noted`). A take that did not come back is told beside the
    ones that did.

    Raises:
        Refused: 404 for a voice that is none of the account's; 503 (`NOT_SPOKEN`) where no take came back for the
            service being out of reach; and as `Turn.reserve`, `Agent.save_target`, and the relay do.
    """
    found = own_voice(agent, turn, voice)
    if found is None:
        names = ", ".join(row["name"] for row in account_voices(agent, turn.project["user_id"])) or "none yet"
        raise Refused(
            404,
            f"{voice} is no voice of this account. A stock voice ({', '.join(SPEECH_VOICES)}), or one of the person's own: "
            f"{names}.",
        )
    if agent.sessions.relay_connectors().get(CONNECTOR) is None:
        raise Refused(503, NOT_SPOKEN)
    turn.reserve("sound", SPEECH_USD_PER_BYTE * len(prompt.encode()) * count)
    target = agent.save_target(turn, save_to)
    body = json.dumps({"text": prompt, "reference_id": found["resource_id"], "format": "wav", "sample_rate": 44100}).encode()
    headers = {"Content-Type": "application/json", **SPEECH_HEADERS}
    base = turn.call_reference()

    def take(number: int) -> tuple[int, dict[str, str], bytes]:
        return relayed(agent, turn, f"call/{SPEECH_TOOL}", "POST", headers, body, f"{base}:take{number}")

    with ThreadPoolExecutor(max_workers=count) as pool:
        running = [pool.submit(take, number) for number in range(1, count + 1)]
    lines: list[tuple[str, bytes, str]] = []
    failed: list[Refused] = []
    cost_usd = 0.0
    for number, running_take in enumerate(running, start=1):
        error = running_take.exception()
        if isinstance(error, Refused):
            failed.append(error)
            continue
        if error is not None:
            raise error
        status, answered, data = running_take.result()
        kind = {key.lower(): value for key, value in answered.items()}.get("content-type", "").split(";")[0].strip()
        if status >= 300 or not kind.startswith("audio/"):
            failed.append(Refused(503, NOT_SPOKEN))
            continue
        cost = {key.lower(): value for key, value in answered.items()}.get("x-treg-cost-micro", "")
        cost_usd += int(cost) / 1_000_000 if cost.isdigit() else 0.0
        lines.append((f"take{number}.wav", data, kind))
    if not lines:
        if all(refused.status == 402 for refused in failed):
            raise failed[0]
        raise Refused(503, NOT_SPOKEN) from failed[0] if failed else None
    credits = agent.in_credits("sound", cost_usd) if cost_usd > 0 else None
    if credits is not None:
        turn.noted(cost_usd, credits)
    by_name = {line_name: (data, kind) for line_name, data, kind in lines}
    stem = ((target or {}).get("tag") or f"{slug_of(found['name'])}-line").lstrip("@")
    target, media, _ = agent.keep(turn, list(by_name), target, stem, None, lambda line_name, _limit: by_name[line_name])
    told = ["style is not applied to the person's own voice: they read in their own manner."] if style else []
    result = agent.generated("spoken line", "the person's own voice", media, target, None, credits, None, told)
    content = result.content if isinstance(result.content, str) else json.dumps(result.content)
    if failed:
        content += f"\n{len(failed)} of {count} takes did not come back, and nothing was kept of them: {failed[0].message}"
    summary = result.summary + (f"; {len(failed)} failed" if failed else "")
    return Said(content, summary, media)


# Deleting


def delete(agent: Agent, turn: Turn, voice: str) -> Said:
    """Delete one of the account's voices: at Fish, the record of it, and its library entry with the cleaned clips.

    Deleting at Fish comes first and at any balance (`Sessions.forget_made`),
    so a voice is never left there with no record of whose it is.

    Raises:
        Refused: 404 for a voice that is none of the account's; 503 (`NOT_DELETED`) where the service is out of
            reach or refuses.
    """
    found = own_voice(agent, turn, voice)
    if found is None:
        names = ", ".join(row["name"] for row in account_voices(agent, turn.project["user_id"])) or "none"
        raise Refused(404, f"{voice} is no voice of this account; theirs: {names}.")
    if not forget_at_service(agent, found["resource_id"]):
        raise Refused(503, NOT_DELETED)
    # The record goes before the entry, whose deletion would otherwise ask Fish again for the voice the record names
    agent.store.delete(
        "connector_resources", connector=f"eq.{CONNECTOR}", resource_id=f"eq.{found['resource_id']}",
        user_id=f"eq.{turn.project['user_id']}",
    )
    kept: list[str] = []
    entries = agent.store.rows("assets", id=f"eq.{found['asset_id']}") if found.get("asset_id") else []
    for entry in entries:
        recordings = ((entry.get("metadata") or {}).get(KIND) or {}).get("recordings") or []
        still = {row["tag"] for row in agent.store.rows("assets", project_id=f"eq.{entry['project_id']}") if row["tag"]}
        kept = [tag for tag in recordings if tag in still]
        agent.sessions.delete_asset(turn.user, entry["project_id"], entry["id"])
    answer = {"deleted": found["name"], "recordings_kept": kept}
    return Said(json.dumps(answer), f"Deleted the voice {found['name']}")
