# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The safety nets a turn counts in its `usage`, on both loops (`turn` module's docblock).

The retries and fallbacks of the SDK's loop are the real program's to make, so
they are tested with it (`test_loop.py`).
"""

from __future__ import annotations

from typing import Any

import pytest

from models import CLAUDE_SDK, MOODY
from scripted_loop import Reply
from test_api import events, message, new_project, say, use, with_config
from test_controlled_turns import set_to
from test_own_loop import failing, moody, on  # noqa: F401
from test_turn_limits import script, thought, told
from turn import QUIET_NOTE

LOOPS = (MOODY, CLAUDE_SDK)


def nets(studio: Any, project: str) -> dict[str, int] | None:
    """What the newest turn's `usage` counted, or nothing where it says of no net."""
    return [e["data"] for e in events(studio.client, project)["events"] if e["kind"] == "usage"][-1].get("nets")


@pytest.mark.parametrize("loop", LOOPS)
def test_a_turn_no_net_stepped_in_on_says_nothing_of_nets(moody, loop):  # noqa: F811
    film = new_project(moody.client)["id"]
    script(moody, loop, Reply([use("library_list")]), Reply([say("Done.")]))
    message(moody.client, film, "What is in the library")
    assert nets(moody, film) is None


@pytest.mark.parametrize("loop", LOOPS)
def test_the_step_after_a_think_cut_carries_no_quiet_note_which_comes_a_step_later_and_both_are_counted(moody, loop):  # noqa: F811
    with_config(moody, agent_think_tokens=200)
    set_to(moody, dials={"quiet_steps": 1, "quiet_reminders": 1})
    film = new_project(moody.client)["id"]
    model = script(moody, loop, thought(20_000), Reply([use("library_list")]), Reply([use("library_list")]), Reply([say("Done.")]))
    message(moody.client, film, "Make a page")
    assert QUIET_NOTE not in told(model, loop, 2), "the agent was just told to act"
    assert QUIET_NOTE in str(model.requests[3].messages[-2:] if loop == MOODY else model.requests[3]["messages"][-2:])
    assert nets(moody, film) == {"think_cut": 1, "quiet_note": 1}


@pytest.mark.parametrize("loop", LOOPS)
def test_a_card_sent_back_and_a_refusal_set_right_are_counted(moody, loop):  # noqa: F811
    film = new_project(moody.client)["id"]
    card = use("ask_user", question="Post this?", options=["Yes", "No"])
    refusal = say("The Sound plugin isn't connected. Add the Sound plugin for that part.")
    script(moody, loop, Reply([card]), Reply([refusal, use("library_list")]), Reply([say("Done.")]))
    message(moody.client, film, "Carry on")
    assert nets(moody, film) == {"ask_unshown": 1, "hand_back": 1}


def test_a_request_made_again_and_a_reply_from_the_fallback_model_are_counted_on_moodys_loop(moody):  # noqa: F811
    with_config(moody, agent_fallback_model="claude-sonnet-5-6")
    on(moody, MOODY)
    film = new_project(moody.client)["id"]
    moody.provider.script(*[failing("overloaded", retry_after=0)] * 3, Reply([say("Done.")]))
    message(moody.client, film, "Hello")
    assert nets(moody, film) == {"retry": 2, "fallback": 1}
