# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The holds before a paid or public action: the look, the take, the words, the asks, and the person's approval.

A tool the person approves first is one whose call other people see done in
the person's name (a pull request opened or merged, a post to a social, a
request to a service of theirs that is not a read): its definition says so
(`approval`), and the rule is `Agent.approved`'s. Spending is never asked
about: a generation, a fal run, a treg or connector call, and a machine
started run unasked, the person sees their credits go down and the results
come in, and a call that spends is refused at a balance of nothing
(`SPENDING_TOOLS`, `Agent.run_tool`). A tool that asks is not among the tools
the loop may run unasked unless the project's permissions say `always` for
it. For any other call of it the loop asks, and `Agent.approved` writes an `approval` event and waits for the person's answer
(`POST /v1/projects/{pid}/approvals/{aid}`), for `Config.approval_seconds` at
most, after which it records the approval as expired and tells the model to
end its turn and ask. The answer is recorded in the database once
(`moody_resolve_approval`), whoever is first.

Video is the one spending that waits on the person: unless their setting says
otherwise (`TAKE_SETTING`), a video is made only from a take they approved on
a card (`show_take`, `takes.py`). The tools that make video refuse without
one (`generate_video`, `media_edit`, and a video endpoint through `fal_run`),
on either loop, for any model and any subagent, since the rule is in the tools
and not in the prompt; `generate_video` given an approved take sends the
prompt assembled from what was approved, and each approval makes one video.

A question card shows the question and its options alone, and the model's
thinking is never shown, so `ask_user` refuses a question that points at
something ("this message") while the agent itself has put nothing on the
person's screen in the turn (`Turn.shown`, `REFERRING`), and a question
put in place of the answer to the person's own question: where their
message asks something, the agent answers in words before it may ask
(`Turn.questioned`, `ASKING`).
"""

from __future__ import annotations

import json
import re
import time
import uuid
from datetime import datetime
from typing import Mapping
from urllib.parse import urlsplit
from typing import TYPE_CHECKING

import free
from generation import IMAGE_MODELS, preset_named
import account_secrets
import genui
import looks
import merged
import media_route
import reading
import schedule
import sketching
import soundtrack
import styles
import takes as takes_module
from service import OUT_OF_CREDITS_CALL, PICTURED_FILES, PLAN_NEEDED_CALL, UNREAL_LICENSE_CALL, UNREAL_LICENSE_SHOWN, LicenseNeeded, PlanNeeded, Refused, normal_tag
import relay
import voices
from turn import BUILT_INS, CALLS_AT_ONCE, CREDITS_NEEDED, PLAN_STOPPED
import video_look
from agent_base import RUN_NO_VIDEO, TAKE_FIRST, Result, log
from agent_tools import SPECS, STEP, misasked

if TYPE_CHECKING:
    from typing import Any, Iterator, Sequence
    from agent_base import Turn

# The person's setting that makes videos without showing them as takes first (`takes.py`)
TAKE_SETTING = "video_without_asking"
# What the agent's call reads where the turn's time ended it, beside the person's stop
TIME_STOPPED = "Stopped: the turn reached its time limit."
APPROVAL_EXPIRED = "expired"
# What the model is told of a card the person let run out, and of each further call that would show one before they write
APPROVAL_LAPSED = (
    "The person did not answer in time, so this did not run. End your turn now: say in a line what you were about to do "
    "and why, and ask them to say when to go ahead. Do not call this again in this turn."
)
# What the model is told of a call the person declined
APPROVAL_DECLINED = "The person declined, so this did not run. Do not call it again; go on another way, or ask what they want."
SCHEDULED_UNASKED = (
    "This needs the person's approval and nobody is there to give it, so it did not run. Do not call it again; go on "
    "without it, and say in your last line that it was left for them."
)
# Those a free account's video goes through (`Agent.plan_gate`)
FREE_VIDEO_TOOLS = frozenset({"generate_video", "finish_draft"})


def reference_media(row: dict[str, Any], kinds: tuple[str, ...]) -> dict[str, Any] | None:
    """The media of a library entry that serves as its reference: its newest of the first of `kinds` it has, or nothing."""
    return next((item for kind in kinds for item in row["media"] if item["kind"] == kind), None)


def look_row(style_id: str, source: str, name: str = "", tag: str = "") -> dict[str, str]:
    """The look a take card shows in one row: an art style's id, else none, a name, where it came from, and a picture's tag."""
    style = styles.by_id(style_id)
    art = style is not None and styles.is_art(style)
    return {
        "id": style_id if art else "", "name": style["name"] if style is not None and art else name, "source": source,
        **({"tag": tag} if tag else {}),
    }


# The tools whose call is titled by the agent's own words of the step (`STEP`), where it gives them
TITLED = frozenset(name for name, spec in SPECS.items() if spec["input_schema"]["properties"].get("description") is STEP)
# The tools of a step on a machine or of code: the steps above, the engine they start with, and what is written with none
BUILDING = TITLED | {"engine_start", "artifact", "game_script", "shader_check", "shader_render", "github_save"}
# What a tool's `approval` says where the person approves each call of it, and what a project's permissions say
# where they no longer want to be asked
APPROVAL_ASK = "ask"
# How an option of a question would say that it is the recommended one, in lowercase, which the page says itself
RECOMMENDED_MARK = "(recommended"
ALWAYS = "always"
# Words by which a question points at something it does not itself say ("this message", "these two", "the draft
# above"), which `ask_user` refuses where the turn has shown the person nothing for it to point at
REFERRING = re.compile(r"\b(?:this|these|those|above|below|following|drafts?|as is|as written)\b", re.IGNORECASE)
# What the agent is told of a question card put in place of the answer to a question the person asked
UNANSWERED = (
    "The person asked you something, and a question card is not an answer. Write what they asked for as the text of "
    "your reply, first: the plain answer in a sentence or two and in their terms, or the texts themselves, in full, "
    "where they asked for texts. Your thinking is never shown. Ask after it only where a decision "
    "that changes substantial work is truly theirs; otherwise end the turn on the answer."
)
# What the agent is told of a question that points at nothing on the person's screen
UNSHOWN_REFERENT = (
    "The person sees only the question: your thinking is never shown, and nothing you wrote this turn is on their "
    "screen yet. Write what the question refers to (the message, plan, or choices themselves, in full) as the text "
    "of your reply, then ask again."
)
# The longest video the short roads make (a `cinematic` movie, past which the `movie` skill takes the work), whose
# delivery offers its changes in a line rather than a question (`Agent.tool_ask_user`)
SHORT_VIDEO_SECONDS = 180
# What the agent is told of the next steps asked after a short video was delivered, and the summary the refusal leaves
# in the log, by which a project is told it once
CHANGES_IN_A_LINE = (
    "This question was not shown: a short video's delivery ends on one line that offers the changes (another voice, "
    "another look, a line, a shot, another length or frame), never a question. Write that line and end your turn."
)
CHANGES_HELD = "Changes offered in a line"
# The same for the next steps asked after a file to take away (an archive, a document, an export) was kept or shown
FILE_IN_A_LINE = (
    "This question was not shown: a file the person asked for is the answer. The chat shows it with its download; end "
    "on one short line saying what the file is and what is in it, never a question. Write that line and end your turn."
)
FILE_HELD = "File handed over in a line"
# What the agent is told, once in a project, before it voices words or makes a story film the person has not been shown,
# or narrates a video whose look nobody settled (`Agent.words_first`), and the summary the refusal leaves in the log
WORDS_UNSHOWN = "the exact words this voices"
STORY_UNSHOWN = "the story as numbered lines, with every line of dialogue and the closing line"
LOOK_UNSETTLED = (
    "No look is settled for this video: name the look you take in a line (a generated video's take card shows it, with a "
    "Change control), or, for one drawn in code, show a `style_picker` of drawn styles."
)
WORDS_HELD = "Shown to the person first"
# The summary a take held for its open look leaves in the log (`Agent.tool_show_take`)
LOOK_HELD = "The take needs a look"
# What a picture held for an unshown story is told when it is made again with nothing shown in between
STORY_STILL_UNSHOWN = (
    "This did not run: nothing was shown since it was held, and what you reason or draft is never shown to the person. "
    "Show the story on a card now: `show_ui` with no `submit`, its components `text` lines, the story's parts as numbered "
    "lines. Then make this call again."
)
# How a message shows a story: a line that opens on its number ("1.", "2)", "**3.**"), at least `STORY_LINES` of them
NUMBERED_LINE = re.compile(r"^\s*(?:[*_]{1,2})?\d{1,2}[.)]", re.MULTILINE)
STORY_LINES = 3
# The newest events of the conversation (the agent's words and the person's messages) read for words already shown
SHOWN_EVENTS = 400
# The skill a story film is made with, and the one whose opening gives a video its look (`Agent.words_first`)
CINEMATIC_SKILL = "cinematic"
VIDEO_SKILL = "video"
# The inputs of a card that start empty on the page whatever the card says (`STARTS` in `moody/web/src/studio/ui/values.ts`),
# so one that holds anything was touched (`touched`)
STARTS_EMPTY = frozenset({"upload", genui.STYLE_PICKER})


def strings_of(value: Any) -> list[str]:
    """Every string a JSON value holds, at any depth and in order: what a card shows, among them its words."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [found for item in value.values() for found in strings_of(item)]
    if isinstance(value, list):
        return [found for item in value for found in strings_of(item)]
    return []


def inputs_of(value: Any) -> Iterator[dict[str, Any]]:
    """Every node of a card's tree that has an id, at any depth: its inputs, by which its answer is keyed."""
    if isinstance(value, dict):
        if isinstance(value.get("id"), str) and "type" in value:
            yield value
        for item in value.values():
            yield from inputs_of(item)
    elif isinstance(value, list):
        for item in value:
            yield from inputs_of(item)


def touched(card: dict[str, Any], answer: Any) -> bool:
    """Whether a card's answer shows the person changed the card before locking it in.

    It does where an input that starts empty on the page (`STARTS_EMPTY`)
    holds something, a recording among them, or where an input the card
    started on a value of its own holds another. An input that starts on
    the page's own default is not read, so a change to one alone is not
    seen: such an answer reads as the card locked in as it stood.
    """
    if not isinstance(answer, dict):
        return False
    nodes = {node["id"]: node for node in inputs_of(card.get("spec"))}
    for key, value in answer.items():
        node = nodes.get(key)
        if node is None:
            continue
        if (node["type"] in STARTS_EMPTY and value is not None) or ("value" in node and value != node["value"]):
            return True
    return False


def holds_picture(media: Any) -> bool:
    """Whether a list of files, a library entry's or an event's, has a picture among them."""
    return any(isinstance(item, Mapping) and item.get("kind") == "image" for item in media or [])


def moment_of(row: dict[str, Any]) -> datetime | None:
    """When a row of the database was made, by its `created_at`, or nothing where it has no time that reads as one."""
    try:
        return datetime.fromisoformat(row["created_at"])
    except (KeyError, TypeError, ValueError):
        return None


class Gates:
    """What stands between a call and a paid or public action, and what asks the person first."""

    def plan_gate(self, turn: Turn, name: str) -> None:
        """Refuse a video tool to an account that is not paid for, but for what its free video opens (`free.py`).

        `generate_video` goes on while a free clip is to be made, which
        `video_made` holds it to, and `finish_draft` once one is made, which
        `tool_finish_draft` holds to that clip.

        Raises:
            PlanNeeded: The account is not paid for and the call is none of those.
        """
        if name in FREE_VIDEO_TOOLS and free.held(self.sessions, turn.user.id) is not None:
            if name == "generate_video" and free.clips_left(self.sessions, turn.user.id):
                return
            if name == "finish_draft" and any(row.get("made_at") for row in free.claims(self.sessions, turn.user.id) or []):
                return
        self.sessions.paid_needed(turn.user)

    def limited(self, turn: Turn, refused: Refused) -> str:
        """What the agent is told of a refused call, and the page shown the limit it met, once a turn.

        A plan's refusal is `PLAN_NEEDED_CALL` with `PLAN_STOPPED`, Epic's
        license not agreed to is `UNREAL_LICENSE_CALL` with
        `UNREAL_LICENSE_SHOWN`, and any other 402 is a balance of nothing,
        `OUT_OF_CREDITS_CALL` with `CREDITS_NEEDED`; the turn goes on, so the
        agent can say the step waits on the person and carry on without it.
        Any other refusal is told as it is.
        """
        if isinstance(refused, LicenseNeeded):
            shown, told = UNREAL_LICENSE_SHOWN, UNREAL_LICENSE_CALL
        elif refused.status != 402:
            return refused.message
        elif isinstance(refused, PlanNeeded):
            shown, told = PLAN_STOPPED, PLAN_NEEDED_CALL
        else:
            shown, told = CREDITS_NEEDED, OUT_OF_CREDITS_CALL
        with turn.limits_lock:
            first = shown["limit"] not in turn.limits_shown
            turn.limits_shown.add(shown["limit"])
        if first:
            turn.event("error", dict(shown))
        return told

    def approved(self, turn: Turn, name: str, arguments: dict[str, Any], agent_id: str | None) -> tuple[bool, str]:
        """Whether a call the loop may not make unasked may run, and what the model is told where it may not.

        An approval guards what other people see done in the person's name,
        never their credits: a pull request opened or merged reaches the
        repository's whole team, a post to a social is seen by everyone there,
        and an `http_request` that is not a read acts at a service of the
        person's own with their keys. Those tools' definitions say `approval:
        ask`, and every other tool, everything that spends among them, runs
        unasked: the person sees their credits go down and the results come
        in, and a call that spends is refused at a balance of nothing where it
        runs (`run_tool`). A call of a tool that asks is asked about here,
        unless the project's permissions have come to say `always` for it
        since the turn began, or it is an `http_request` that only reads: an
        `approval` event is written and the person's answer waited for, which
        `Sessions.answer_approval` records. A wait that outlasts
        `Config.approval_seconds` is recorded as expired, unless the answer
        arrived in that same moment, in which case the answer stands. Any
        other tool that reaches this is none the agent has.

        An `ads` call runs unasked only where it reads (`ads_reads`), and
        asks every other time: its definition offers no "always" (`tool`'s
        `always`), so its approval says `always: false` for the page to offer
        none, a standing `always` in the project's permissions is not read for
        it, and an "always" answered all the same runs this one call alone. A
        call whose reading cannot be told (no account connected, the platform
        not answering) runs nothing and is told why. A change without a
        `reason`, and a plan with a field that cannot stand, are refused
        before the person is asked anything. A change the person declined, or
        did not answer, is logged as that (`ads_outcome`).

        The operator may have any other tool that changes something ask as
        well (`controls.Controls.asks`); none that asks here can be made not to.

        A `schedule` call is settled by `schedule_approved`. In a turn a
        scheduled task began, a post to a social the task may post to needs no
        answer (the post itself is claimed once, `scheduled_claim`), and
        anything else that would wait for the person is refused at once unless
        they have written in the turn (`wait_for_approval`).
        """
        if wrong := misasked(name, arguments):
            return False, wrong
        name, arguments = merged.operation(name, arguments)
        definition = SPECS.get(name)
        if definition is None:
            return False, f"There is no tool {name}."
        if definition["approval"] != APPROVAL_ASK and not turn.controls.asks(name):
            return True, ""
        if self.held(turn, name, agent_id):
            return False, self.held_words(name)
        if name == "schedule":
            return self.schedule_approved(turn, arguments, agent_id)
        if name == "social_post" and turn.scheduled is not None and arguments.get("social") in turn.scheduled["may_post"]:
            return True, ""
        if name == "http_request" and str(arguments.get("method") or "GET").upper() in relay.READS:
            return True, ""
        if name == "social_post":
            try:
                self.social_ready(turn, **arguments)
            except Refused as refused:
                return False, refused.message
            except TypeError:
                return False, "social_post takes social, text, files, title, and privacy."
        if name == "ads":
            try:
                if self.ads_reads(turn, arguments):
                    return True, ""
                detail = self.ads_asked(turn, arguments, agent_id)
            except Refused as refused:
                return False, refused.message
            allowed, told = self.wait_for_approval(turn, name, arguments, agent_id, detail, False)
            if not allowed and arguments.get("action") == "call":
                self.ads_outcome(turn, arguments, "declined" if told == APPROVAL_DECLINED else "expired", agent_id=agent_id)
            return allowed, told
        lasting = definition["always"]
        project = self.store.rows("projects", id=f"eq.{turn.project_id}")
        if lasting and project and project[0]["permissions"].get(name) == ALWAYS:
            return True, ""
        return self.wait_for_approval(turn, name, arguments, agent_id, self.approval_detail(name, arguments), lasting)

    def wait_for_approval(
        self, turn: Turn, name: str, arguments: dict[str, Any], agent_id: str | None, detail: str, lasting: bool,
        task: dict[str, Any] | None = None,
    ) -> tuple[bool, str]:
        """Record an approval request and wait for the person's answer or expiry.

        `task` is the scheduled task a `schedule` call asks about, as its card
        shows it (`schedule.asked`).

        In a scheduled turn nobody has written in, nothing is asked: the call is
        refused at once, and the run keeps what it left for the person
        (`schedule.note_need`). Once a card of a tool has run out and the person
        has written nothing since it was shown, further calls of that tool that
        would ask are refused at once with the same words, rather than holding
        the turn as long again for each.
        """
        if turn.scheduled is not None and not turn.queued(turn.opening_id):
            try:
                schedule.note_need(self.sessions, turn.scheduled["run_id"], f"It needed your approval: {self.title(turn, name, arguments)}.")
            except Exception:
                log.warning("what run %s left for the person could not be noted", turn.scheduled["run_id"], exc_info=True)
            return False, SCHEDULED_UNASKED
        written = len(turn.queued(turn.opening_id))
        if turn.lapsed.get(name, -1) >= written:
            return False, APPROVAL_LAPSED
        if name == "schedule" and arguments.get("action") == "create" and not arguments.get("repeats"):
            turn.create_carded = written
        approval_id = uuid.uuid4().hex
        asked = {"approval_id": approval_id, "tool": name, "title": self.title(turn, name, arguments), "detail": detail}
        if not lasting:
            asked["always"] = False
        if task is not None:
            asked["task"] = task
        with turn.acting(agent_id):
            turn.event("approval", asked)
        deadline = time.monotonic() + self.sessions.config.approval_seconds
        decision = None
        while decision is None and time.monotonic() < deadline:
            if not turn.alive():
                return False, TIME_STOPPED if turn.timed_out else "Stopped by the person."
            answers = self.store.rows("project_events", project_id=f"eq.{turn.project_id}", kind="eq.approval_result")
            decision = next((row["data"]["decision"] for row in answers if row["data"].get("approval_id") == approval_id), None)
            if decision is None:
                time.sleep(self.approval_poll_seconds)
        if decision is None:
            decision = self.store.rpc("moody_resolve_approval", p_project=turn.project_id, p_approval=approval_id, p_decision=APPROVAL_EXPIRED)
        if decision in ("once", ALWAYS):
            return True, ""
        if decision == APPROVAL_EXPIRED:
            turn.lapsed[name] = written
            return False, APPROVAL_LAPSED
        return False, APPROVAL_DECLINED

    @staticmethod
    def approval_detail(name: str, arguments: dict[str, Any]) -> str:
        """What an approval tells the person beyond the call's title: where the call reaches, and who sees it done in their name."""
        if name == "http_request":
            used = sorted(set(account_secrets.placeholders_in(arguments)))
            host = urlsplit(str(arguments.get("url") or "")).hostname or "an address"
            return f"To {host}" + (f", with your secret{'s' if len(used) != 1 else ''} {', '.join(used)}." if used else ".")
        if name == "github_pr":
            return "From the agent's branch into the default branch; people watching the repository are notified."
        if name == "github_merge":
            return "Into the default branch, which the whole team works from. A merge is undone with a revert."
        if name == "social_post":
            count = len(arguments.get("files") or [])
            carried = f" with {count} file{'s' if count != 1 else ''}" if count else ""
            privacy = arguments.get("privacy")
            if privacy in ("unlisted", "private"):
                return f"{'An' if privacy == 'unlisted' else 'A'} {privacy} post{carried}, in your name."
            return f"A post{carried} everyone there sees, in your name."
        return "This studio asks you before this step."

    # The person

    def tool_ask_user(
        self, turn: Turn, question: str, options: list[str], recommended: str | None = None, public: bool = False
    ) -> Result:
        """Put a question to the person, with the option the agent would choose where it has a view, and end the turn.

        The person's answer is the next turn's message. The page marks the
        recommendation itself, so it is named apart from the options and has
        to be one of them, and an option that carries the mark in its own
        text is sent back to be written without it. A question the agent has
        no preference on carries none.

        A question with a recommendation carries `decide_seconds`
        (the operator's dial `decide_seconds`): the page sends the recommendation as the answer
        once that long has passed with the person not touching it, so a
        production does not stall on a choice the agent could make. A
        `public` question, about something others will see done in the
        person's name (publishing, posting, sending, sharing), keeps its
        recommendation but carries no `decide_seconds`, and waits for them.

        The card shows the question and its options alone, and the model's
        thinking is never shown, so a question that points at something
        ("should I post this message?") is sent back while the agent itself
        has put nothing on the person's screen this turn (`Turn.shown`): no
        words and no result's card. A model that drafts the thing in its
        thinking and then asks about it would otherwise leave the person with
        a question about a text they never saw. Which questions point is read
        from their words (`REFERRING`), so a plain question needs nothing
        before it, and a refused one costs one more request, in which the
        agent writes the thing out.

        A question card is never the reply to a question the person asked:
        where their message asks something (`ASKING`, `Turn.questioned`), the
        card is sent back (`UNANSWERED`) until the agent has answered in words
        of its own this turn (`Turn.wrote`). A request worded as a question
        ("can you make it warmer?") costs it only a line written first.

        A short video's delivery offers its changes in a line, and a file
        the person asked for is the answer, said in a line: neither asks
        anything, since the next steps as a question are for long work, where
        the project goes on. So a question with no recommendation, the shape
        of the next steps that close a delivery, is sent back in a turn that
        delivered a video of at most `SHORT_VIDEO_SECONDS`
        (`CHANGES_IN_A_LINE`) or a file to take away (`FILE_IN_A_LINE`)
        (`Turn.delivery`, `delivered`), once in a project for each
        (`told_before`). It cannot tell those next steps from another open
        question asked after such a delivery, which is why it holds one back
        only once.

        Raises:
            Refused: 409 for a second question in one turn, one put before the person's own question
                was answered in words, one whose referent is not on the person's screen, or the next steps
                after a short video's delivery, 400 for a recommendation that is none of the options or an
                option that says it is recommended.
        """
        if turn.asked:
            raise Refused(409, "Ask one question at a time; ask this one after the person answers.")
        if turn.questioned and not turn.wrote and turn.controls.holds("answer_first"):
            raise Refused(409, UNANSWERED)
        if REFERRING.search(question) and not turn.shown and turn.controls.holds("show_before_asking"):
            raise Refused(409, UNSHOWN_REFERENT)
        chosen = None if recommended is None else next((option for option in options if option.strip() == recommended.strip()), None)
        if recommended is not None and chosen is None:
            raise Refused(
                400,
                f"recommended has to be one of the options, written exactly as it is there: {' / '.join(options)}. "
                "Ask again with the one you would choose.",
            )
        if any(RECOMMENDED_MARK in option.lower() for option in options):
            raise Refused(
                400,
                "An option's text is only the option: take the words that say it is recommended out of it, and name "
                "that option in recommended. Ask again.",
            )
        ends_in_a_line = recommended is None and turn.delivery is not None and turn.controls.holds("short_endings")
        if ends_in_a_line and not self.told_before(turn, turn.delivery[1]):
            raise Refused(409, *turn.delivery)
        turn.asked = True
        asked: dict[str, Any] = {"question": question, "options": options}
        if chosen is not None:
            asked["recommended"] = chosen
            if not public and (seconds := turn.dial("decide_seconds")):
                asked["decide_seconds"] = seconds
        turn.event("ask", asked)
        return Result(
            "The question is with the person now, and this turn is over. Their answer is the next message you get.",
            "Asked",
            ends_turn=True,
        )

    def told_before(self, turn: Turn, summary: str) -> bool:
        """Whether a call of the project was refused with this summary already: what makes a backstop hold back once."""
        return bool(
            self.store.rows(
                "project_events", project_id=f"eq.{turn.project_id}", kind="eq.tool_end", limit="1",
                **{"data->>summary": f"eq.{summary}"},
            )
        )

    def delivered(self, turn: Turn, kind: str, seconds: Any) -> None:
        """Note a finished piece the turn put on the person's screen, by the library's kind of its file (`service.media_kind`).

        A video of at most `SHORT_VIDEO_SECONDS` is a short one's delivery,
        and a `file` (anything the conversation does not play or show, such
        as an archive or a document) is one to take away, which the page
        shows with its download.
        """
        if kind == "video" and isinstance(seconds, (int, float)) and seconds <= SHORT_VIDEO_SECONDS:
            turn.delivery = (CHANGES_IN_A_LINE, CHANGES_HELD)
        elif kind == "file":
            turn.delivery = (FILE_IN_A_LINE, FILE_HELD)

    # The sound of a video

    def note_sound(self, turn: Turn, kind: str, sound: Any) -> None:
        """Note whether the newest finished video the turn made, showed, or kept can be heard (`Turn.mute`).

        `sound` is what the file's facts say of it (`reading.sound_said`); a
        video nothing could measure changes nothing, as does a file that is
        no video. One the person asked to have silent is as it should be
        (`soundtrack.wishes`), which is read here, on the call's own thread,
        since the end of a turn may not wait on the database.
        """
        if kind == "video" and sound and turn.controls.holds("sound_always"):
            turn.mute = sound in reading.MUTE and not soundtrack.wishes(self.persons_words(turn))

    def silence_refused(self, turn: Turn, because: str | None) -> str | None:
        """Why a video may not be made with no sound of its own, for the agent, or nothing where the reason it gives holds.

        A tag holds where the library has the entry, a recording is among its
        files, and it is no voice to speak in; words, where the person sent
        them as a wish for silence that still stands (`soundtrack.unasked`).
        """
        if not turn.controls.holds("sound_always"):
            return None
        given = (because or "").strip()
        if not given:
            return soundtrack.refusal()
        problem = None
        if not soundtrack.names_recording(given):
            problem = soundtrack.unasked(given, self.persons_words(turn))
        else:
            row = next((row for row in self.sessions.project_assets(turn.project) if row["tag"] == normal_tag(given)), None)
            if row is None:
                problem = f"No library entry is tagged {given}."
            elif row["section"] == voices.SECTION:
                problem = f"{given} is a voice to speak in, not a recording a video is cut to."
            elif reference_media(row, ("audio",)) is None:
                problem = f"{given} holds no recording."
        return None if problem is None else soundtrack.refusal(problem)

    # Words shown before they are made

    def words_first(self, turn: Turn, name: str, arguments: dict[str, Any]) -> None:
        """Hold back a generation, once in a project, whose words or story the person was not shown.

        Every word a video speaks is shown in the conversation before it is
        voiced, and a story film's story before its first picture is paid
        for (the `studio` skill's "A video"), which the skills' words alone
        do not hold the agent to. So, before a call of `GENERATING` runs:

        - A spoken line in a stock voice (`generate_audio` kind `speech`
          not kept in the `Voices` section, where a cast's voice clip goes
          on a line the film never speaks) is held where its words are not
          in the conversation: they are there where at least
          `voices.MATCHED_SHARE` of them are found, in order, in one of the
          agent's own messages or cards or the person's messages
          (`conversation`), so a line the person typed themselves is there
          already, and so is each part of a script voiced in several calls.
          A line in the person's own voice is never held.
        - Any generation of a project on the `cinematic` road (`cinematic`)
          is held until the conversation shows a numbered story:
          `STORY_LINES` lines that open on a number (`NUMBERED_LINE`), in a
          message or card of the agent's or a story the person wrote. A
          picture never is on the `quick` model, nor, while the operator
          keeps quick pictures on (`draft_pictures`), while the production's
          ideas are being found (`Turn.developing`) or at resolution `1K`:
          such a picture is part of showing the story, on the card after it
          in the same message.

        A spoken line held back of a project whose discipline opens with
        the `video` skill, whose look nothing has settled
        (`look_unsettled`), is also told to name its look; an unsettled
        look alone holds nothing, since the line may be for sound alone.

        One refusal (`WORDS_HELD`) says everything to show. The calls made
        with the first one held are held with it, until the agent shows a
        message or a card (`Turn.said`) or a step's worth (`CALLS_AT_ONCE`)
        is held, and a call held once runs when it is made again as it was
        (`Turn.held`), so a held turn never loops; after that nothing is
        held in the project again, which its log says (`told_before`). A
        call held for an unshown story is the exception by one step: made
        again with nothing shown in between, it is held once more
        (`STORY_STILL_UNSHOWN`, `Turn.story_owed`), since a model that
        reasons the story out takes it for written, and it runs the third
        time. That second refusal asks for the story on a card, which is a
        call the model makes rather than words it may only have reasoned. The
        conversation is read once for each message or card the agent shows
        (`Turn.heard`), and a story once found is not looked for again
        that turn.

        A free account's glimpse (`clip_waits`) is held for no story: it is
        what the person decides the story with.

        What it cannot catch: words the person attached in a file, which
        are held once all the same; a numbered list of something other
        than the story, which passes for one; the closing line, which no
        check tells from the rest; and dialogue spoken in a movie's takes,
        which is in a video's prompt rather than in speech.

        Raises:
            Refused: 409, with what to show first.
        """
        if turn.words_done:
            return
        if turn.held_at is not None and (turn.said != turn.held_at or turn.held_calls >= CALLS_AT_ONCE):
            turn.words_done = True
            return
        call = json.dumps([name, arguments], sort_keys=True, default=str)
        if call in turn.held:
            with turn.holding:
                owed = call in turn.story_owed
                turn.story_owed.discard(call)
            if owed:
                raise Refused(409, STORY_STILL_UNSHOWN, WORDS_HELD)
            turn.words_done = True
            return
        speech = (
            turn.controls.holds("words_first")
            and name == "generate_audio"
            and arguments.get("kind") == "speech"
            and (arguments.get("save_to") or {}).get("section") != voices.SECTION
            and voices.is_stock(arguments.get("voice"))
        )
        road = self.cinematic(turn)
        drafts = turn.controls.holds("draft_pictures") and (turn.developing or arguments.get("resolution") == "1K")
        story = turn.controls.holds("story_first") and road and not turn.story_shown and not (
            name == "generate_image"
            and (drafts or preset_named(str(arguments.get("model") or "")) in ("quick", *IMAGE_MODELS["quick"]))
        ) and not (name == "generate_video" and self.clip_waits(turn))
        if not speech and not story:
            return
        if turn.held_at is None and self.told_before(turn, WORDS_HELD):
            turn.words_done = True
            return
        said = self.conversation(turn)
        unshown = []
        if speech:
            words = str(arguments.get("prompt") or "")
            if not any(voices.heard_share(words, text) >= voices.MATCHED_SHARE for text in said):
                unshown.append(WORDS_UNSHOWN)
        if story:
            if any(len(NUMBERED_LINE.findall(text)) >= STORY_LINES for text in said):
                turn.story_shown = True
            else:
                unshown.append(STORY_UNSHOWN)
        if not unshown:
            return
        why = [f"Show the person first, in your message, {' and '.join(unshown)}."]
        opens_with = self.sessions.catalog.disciplines.get(turn.project["discipline"], {}).get("opening_skill")
        looks_first = turn.controls.holds("look_first")
        if speech and not road and looks_first and opens_with == VIDEO_SKILL and self.look_unsettled(turn):
            why.append(LOOK_UNSETTLED)
        with turn.holding:
            if turn.held_at is None:
                turn.held_at = turn.said
            turn.held_calls += 1
            turn.held.add(call)
            if STORY_UNSHOWN in unshown:
                turn.story_owed.add(call)
        raise Refused(409, f"This did not run. {' '.join(why)} Then make this call again: showing does not mean waiting.", WORDS_HELD)

    def conversation(self, turn: Turn) -> list[str]:
        """The words of the newest `SHOWN_EVENTS` messages and cards of the project's conversation, the agent's own and the person's.

        A card's words are every string it carries (`strings_of`), its
        title and the texts of its components among them, and a message's
        are its text and what it locked a card in with, such as a line the
        person typed into one of its fields. What was read is
        kept for the turn until the agent shows another message or card
        (`Turn.heard`), which is all that changes it while the turn runs.
        """
        said = turn.said
        if turn.heard is not None and turn.heard[0] == said:
            return turn.heard[1]
        rows = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="in.(text,user_message,ui)", order="id.desc",
            limit=str(SHOWN_EVENTS), **{"data->>agent_id": "is.null", "data->>reply_to": "is.null"},
        )
        texts = [
            "\n".join(strings_of(row["data"] if row["kind"] == "ui" else [row["data"].get("text"), row["data"].get("ui")]))
            for row in rows
        ]
        turn.heard = (said, texts)
        return texts

    def cinematic(self, turn: Turn) -> bool:
        """Whether the project takes the `cinematic` road: its video style's skill is that one, or the agent opened it.

        The skill is opened by a call of the loop's own Skill tool, which
        both loops start under the title `turn.BUILT_INS` gives it, so the
        log's `tool_start` with that title says it was. Once found it is
        kept for the turn (`Turn.cinematic`).
        """
        if not turn.cinematic:
            style = styles.by_id(turn.project.get("video_style") or "")
            opened = BUILT_INS["skill"].title({"skill": CINEMATIC_SKILL})
            turn.cinematic = (style is not None and style["skill"] == CINEMATIC_SKILL) or bool(
                self.store.rows(
                    "project_events", project_id=f"eq.{turn.project_id}", kind="eq.tool_start", limit="1",
                    **{"data->>title": f"eq.{opened}", "data->>agent_id": "is.null"},
                )
            )
        return turn.cinematic

    def developing(self, turn: Turn) -> bool:
        """Whether the project is a production whose ideas are still being found, which its agent thinks about at `opening_effort`.

        `media_route` says so: its newest answer for a production
        (`media_route.PRODUCTIONS`) has the route `development`, until the plan
        is `developed` or `direct`, which gets another. A plan for a picture or
        a clip made on the way is not the production's, nor is a subagent's.
        Two things end it without a new plan: a take shown on its card, whose
        production is past its ideas, and a step on a machine or of code
        (`BUILDING`), which finding ideas takes none of, so what a project
        turns to beside its film is never thought about less.

        The log is read as a turn's work begins, one row where no production is
        in development, and again only as `media_route` answers (`run_tool`);
        the turn keeps what it said (`Turn.developing`).
        """
        plans = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="eq.tool_end", order="id.desc", limit="1",
            **{"data->media_route->>intent": f"in.({','.join(sorted(media_route.PRODUCTIONS))})", "data->>agent_id": "is.null"},
        )
        if not plans or plans[0]["data"]["media_route"].get("route") != "development":
            return False
        since = {"project_id": f"eq.{turn.project_id}", "id": f"gt.{plans[0]['id']}", "limit": "1"}
        return not (
            self.store.rows("project_events", kind="eq.ui", **since, **{"data->>kind": f"eq.{takes_module.CARD_KIND}"})
            or self.store.rows("project_events", kind="eq.tool_start", **since, **{"data->>tool": f"in.({','.join(sorted(BUILDING))})"})
        )

    def clip_waits(self, turn: Turn) -> bool:
        """Whether the account runs on free credits and its one clip (`free.py`) is still to be made."""
        return free.held(self.sessions, turn.user.id) is not None and bool(free.clips_left(self.sessions, turn.user.id))

    def picture_answered(self, turn: Turn) -> bool:
        """Whether a picture of the idea was on the page when the person last wrote, which a free account's glimpse waits for.

        The picture is a sketch, one the agent made, or one the person gave.
        What they wrote with it in view is their answer to being asked whether
        they want to see it move, which the agent reads; this holds back a
        glimpse nobody can have said yes to: one asked for in the turn that
        first draws the idea, or in a turn nobody wrote to begin.
        """
        if turn.scheduled is not None:
            return False
        log = {"project_id": f"eq.{turn.project_id}", "order": "id.desc"}
        written = self.store.rows("project_events", kind="eq.user_message", limit="40", **log)
        if not written:
            return False
        given = {asset for event in written for asset in event["data"].get("attachments") or []}
        wrote = moment_of(written[0]) or turn.began
        if any(
            holds_picture(row["media"]) and (row["id"] in given or (moment_of(row) or wrote) < wrote)
            for row in self.sessions.project_assets(turn.project)
        ):
            return True
        shown = self.store.rows(
            "project_events", kind=f"in.({','.join((sketching.EVENT, *PICTURED_FILES))})", id=f"lt.{written[0]['id']}", limit="100", **log
        )
        return any(
            event["data"].get("state") == "ready" if event["kind"] == sketching.EVENT
            else holds_picture(event["data"].get(PICTURED_FILES[event["kind"]]))
            for event in shown
        )

    def look_unsettled(self, turn: Turn, references: Sequence[tuple[str, str]] = ()) -> bool:
        """Whether a video of the project has no look yet: none chosen, none asked for, and none its references give.

        It holds in every discipline, the one not known yet included, since a
        project made from its first message has none while that message is
        answered, which is when a video is most often asked for. What settles a
        look is `video_look`'s to say; this reads it in the order that costs
        least: the project's video style, already in hand; the cards and
        messages of its log, in one read; and only then the library, for the
        film's style picture and for `references`, the entries this video is
        made with, each its role and its tag. A look found settled for the
        project stays so for the turn (`Turn.look_settled`), and an open one is
        read again, as a card the turn shows settles it. One that references
        alone give is this video's and not the project's. A free account's one
        clip (`clip_waits`) takes the look of the picture it moves, so nothing
        to choose stands between a new person and the first glimpse of their idea.
        """
        if turn.look_settled or styles.by_id(turn.project.get("video_style") or "") is not None:
            return False
        events = self.store.every(
            "project_events", project_id=f"eq.{turn.project_id}", kind="in.(ui,user_message)", order="id.asc"
        )
        if video_look.settled_in(events):
            turn.look_settled = True
            return False
        if self.clip_waits(turn):
            return False
        library = {row["tag"]: row for row in self.sessions.project_assets(turn.project)}
        if looks.fixed(library.values()):
            turn.look_settled = True
            return False
        tag, film = self.look_reference(turn, events, library, references)
        turn.look_settled = film
        return not film and not tag

    def look_reference(
        self, turn: Turn, events: Sequence[Mapping[str, Any]], library: Mapping[str, Mapping[str, Any]],
        references: Sequence[tuple[str, str]],
    ) -> tuple[str, bool]:
        """The tag of the reference a video's look comes from (`video_look.gives_look`), or empty, and whether it is the film's.

        The film's style picture settles the project's look; any other of
        `references`, each its role and tag, settles this video's alone.
        """
        brought = {asset for event in events for asset in event["data"].get("attachments") or []}
        arrived = turn.arrived or turn.began

        def gives(role: str, tag: str) -> bool:
            row = library.get(tag)
            return row is not None and video_look.gives_look(role, row, brought, (moment_of(row) or arrived) < arrived)

        if gives("style", media_route.STYLE_TAG):
            return media_route.STYLE_TAG, True
        return next((tag for role, tag in references if gives(role, tag)), ""), False

    def take_look(
        self, turn: Turn, references: Sequence[tuple[str, str]], words: str, style: str,
    ) -> dict[str, str] | None:
        """The look a take card shows (`look_row`), in the order a person would expect it to be theirs, or nothing to show.

        Their `words`, then the project's art style, then a line of their own
        picked on an earlier take card, then a reference they gave, then
        `style`, the agent's recommendation, and last what an earlier take card
        of the project showed, which a revision goes on in.

        Raises:
            Refused: 409 for a `style` other than the project's where no words asked for another.
        """
        if words:
            return look_row(style, "words", words)
        saved = look_row(str(turn.project.get("video_style") or ""), "saved")
        if saved["id"]:
            if style and style != saved["id"]:
                raise Refused(409, f"The project's look is {saved['name']} ({saved['id']}): write the take in it and give "
                              "style as that, or, where their words ask for another, give look those words.", LOOK_HELD)
            return saved
        events = self.store.every(
            "project_events", project_id=f"eq.{turn.project_id}", kind="in.(ui,user_message)", order="id.asc"
        )
        earlier = None
        for event in events:
            data = event["data"]
            if event["kind"] == "ui" and data.get("kind") == takes_module.CARD_KIND and data.get("look"):
                earlier = data["look"]
            elif isinstance(locked := data.get("ui"), dict) and isinstance(value := locked.get("value"), dict):
                picked = value.get("look")
                if isinstance(picked, dict) and picked.get("own"):
                    earlier = {"id": "", "name": str(picked["own"]), "source": "own"}
        if earlier is not None and earlier["source"] == "own":
            return look_row("", "own", earlier["name"])
        library = {row["tag"]: row for row in self.sessions.project_assets(turn.project)} if references else {}
        tag, _ = self.look_reference(turn, events, library, references) if library else ("", False)
        if tag:
            return look_row(style, "reference", f"Like {library[tag].get('name') or tag}", tag)
        if style:
            return look_row(style, "recommended")
        if earlier is not None:
            return look_row(earlier["id"], earlier["source"], earlier["name"], earlier.get("tag", ""))
        return None

    def persons_words(self, turn: Turn, now: bool = False) -> list[str]:
        """What the person wrote in each of their messages, with what each locked a card in with, oldest first.

        The messages are the project's, or with `now` this turn's alone. A
        take card's answer carries every take whole, most of it in the
        agent's words, so only its note is the person's. The instructions that
        open a scheduled turn are not words they typed.
        """
        within = {"turn_id": f"eq.{turn.turn_id}"} if now else {"project_id": f"eq.{turn.project_id}"}
        messages = self.store.every("project_events", **within, kind="eq.user_message", order="id.asc")
        said = []
        for event in messages:
            if event["data"].get("scheduled"):
                continue
            value = (event["data"].get("ui") or {}).get("value")
            answer = value.get("note") if isinstance(value, dict) and "takes" in value else value
            said.append("\n".join(strings_of([event["data"].get("text"), answer])))
        return said

    def made_on_default(self, turn: Turn) -> bool:
        """Whether the message that began the turn is one the page could have sent by itself, at a countdown's end.

        The page answers a question with its recommendation, or locks a card
        in as it stands, once its `decide_seconds` pass untouched, and sends
        exactly what the person's own click sends (`decide.ts`), so the
        answer is told apart by what it could be: the turn's message is the
        recommendation of the question it answers, or the lock-in of the
        card it answers, where that question or card carried a countdown.
        A click on the recommendation counts as one too, which costs the
        question asked again with no recommendation. A card the person
        changed before locking it in (`touched`), a recording put in one of
        its slots among them, is their own answer.
        """
        opening = self.store.rows("project_events", turn_id=f"eq.{turn.turn_id}", kind="eq.user_message", order="id.asc", limit="1")
        if not opening:
            return False
        before = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", kind="in.(ask,ui)", id=f"lt.{opening[0]['id']}",
            order="id.desc", limit="1", **{"data->>agent_id": "is.null"},
        )
        if not before or "decide_seconds" not in before[0]["data"]:
            return False
        said, asked = opening[0]["data"], before[0]["data"]
        if before[0]["kind"] == "ask":
            return str(said.get("text") or "").strip() == str(asked.get("recommended") or "").strip()
        locked = said.get("ui") or {}
        return locked.get("ui_id") == asked.get("ui_id") and not touched(asked, locked.get("value"))

    def asks_before_video(self, turn: Turn) -> bool:
        """Whether a video waits for a take the person approved: always, unless they (`TAKE_SETTING`) or the operator turned it off.

        A scheduled run whose task may make video waits for none: the person
        approved that as they set it up. One whose task may not makes none
        while nobody is there, whatever their setting: the card they agreed to
        said nothing of generated video.
        """
        if turn.scheduled is not None:
            if turn.scheduled.get("may_make_video"):
                return False
            if not turn.queued(turn.opening_id):
                return True
        return self.takes_first and turn.controls.holds("take_first") and not turn.settings.get(TAKE_SETTING)

    @staticmethod
    def take_first(turn: Turn) -> str:
        """What a video that waits (`asks_before_video`) is refused with: to show a take, or in a run nobody watches to make it with code."""
        return TAKE_FIRST if turn.scheduled is None or turn.queued(turn.opening_id) else RUN_NO_VIDEO

    def approved_take(self, turn: Turn, take_id: str) -> dict[str, Any]:
        """The take a video is made from: as the person last approved it, with its prompt, its `save_to`, and the approval's id.

        The project's log is read in order (`Sessions.take_history`): every
        card that showed the take and every answer that edited it. The take
        stands as the last of those left it, and it may be made where that is
        content an approval covers (`takes.content_hash`), so a take the agent
        showed again unchanged needs no second approval and one it changed
        does. Each approval makes one video: one whose id a finished
        generation's `tool_end` records is spent.

        Raises:
            Refused: 404 for a take no card showed, 409 for one not approved as it stands or whose approvals
                are spent.
        """
        history = self.sessions.take_history(turn.project, take_id)
        if history is None:
            raise Refused(404, f"No card showed a take {take_id!r}. Show it with show_take first.")
        if history.hash not in history.approvals:
            raise Refused(409, f"The take {take_id} is not approved as it stands: show it with show_take and wait for the person to press Generate.")
        used = {
            str(row["data"].get("approval"))
            for row in self.store.rows("project_events", project_id=f"eq.{turn.project_id}", kind="eq.tool_end", **{"data->>take": f"eq.{take_id}"})
            if row["data"].get("ok")
        }
        approval = next((event for event in history.approvals[history.hash] if event not in used), None)
        if approval is None:
            raise Refused(409, f"The take {take_id} was made already for each time the person approved it. To make it again, they press Generate again.")
        return {"take": history.take, "prompt": history.prompt, "save_to": history.save_to, "approval": approval}
