# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The mail to the operator before the workspace Volume fills up (`storage_watch.py`): when, to whom, and what it says.

A folder stands in for the mounted Volume, its capacity is scripted, and
Resend answers behind a real `mail.Resend` (`scripted_resend.py`).
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

import mail
import storage_watch as watch
from scripted_resend import KEY, ScriptedResend

OPERATOR = "operator@example.com"
GAME = "00000000-0000-0000-0000-0000000000aa"
# An hour whose check does not count the size
NOON = datetime(2027, 1, 4, 12, 17, tzinfo=timezone.utc)


class Rows:
    """The projects' table, as far as a mail reads it."""

    def __init__(self) -> None:
        self.down = False

    def rows(self, table: str, **filters: str) -> list[dict[str, Any]]:
        if self.down:
            raise ConnectionError("scripted")
        assert (table, filters) == ("projects", {"select": "id,name", "id": f"in.({GAME})"})
        return [{"id": GAME, "name": "Capy <b>quest</b>"}]


@pytest.fixture
def watched(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """A Volume with a named project on it, whose fullness a test sets, and the service that mails about it."""
    project = tmp_path / "users" / "u1" / "projects" / GAME / "Content"
    project.mkdir(parents=True)
    for number in range(3):
        (project / f"{number}.uasset").write_bytes(b"x" * 100)
    (tmp_path / "shared").mkdir()
    (tmp_path / "shared" / "engine.zip").write_bytes(b"x" * 1000)
    (tmp_path / "shared" / "away").symlink_to("/")
    resend = ScriptedResend()
    made = SimpleNamespace(
        full=0.5,
        state={},
        said=[],
        resend=resend,
        store=Rows(),
        config=SimpleNamespace(mail=True, mail_from="Moody <hello@example.com>", alert_email=OPERATOR, site_url="https://moody.example"),
    )
    service = SimpleNamespace(config=made.config, store=made.store, resend=mail.Resend(KEY, transport=resend.transport))
    monkeypatch.setattr(watch, "capacity", lambda root: (round(500_000 * made.full), 500_000))
    made.check = lambda now=NOON, test=False: watch.check(service, str(tmp_path), made.state, now, test, made.said.append)
    return made


def subjects(watched: SimpleNamespace) -> list[str]:
    """The subjects of every mail sent so far."""
    return [one["subject"] for one in watched.resend.sent]


def test_nothing_is_sent_while_there_is_room(watched):
    watched.full = 0.699
    assert watched.check()["sent"] == []
    assert watched.resend.requests == [] and watched.state == {} and watched.said == []


def test_a_notice_goes_to_the_operator_alone_and_again_only_after_a_week(watched):
    watched.full = 0.70
    for hour in range(7 * 24):
        watched.check(NOON + timedelta(hours=hour))
    (sent,) = watched.resend.sent
    assert sent["to"] == [OPERATOR]
    assert sent["subject"] == "Moody's storage is 70% full"
    watched.check(NOON + timedelta(days=7))
    assert len(watched.resend.sent) == 2


def test_past_the_second_line_it_is_urgent_at_once_and_every_day(watched):
    watched.full = 0.72
    watched.check()
    watched.full = 0.85
    for hour in range(1, 49):
        watched.check(NOON + timedelta(hours=hour))
    assert subjects(watched) == ["Moody's storage is 72% full", *["URGENT: Moody's storage is 85% full"] * 2]


def test_a_share_that_wavers_around_the_line_is_told_once(watched):
    for hour, full in enumerate((0.71, 0.69, 0.71, 0.69, 0.71)):
        watched.full = full
        watched.check(NOON + timedelta(hours=hour))
    assert len(watched.resend.sent) == 1
    watched.full = 0.5
    watched.check(NOON + timedelta(hours=6))
    assert watched.state == {}
    watched.full = 0.71
    watched.check(NOON + timedelta(hours=7))
    assert len(watched.resend.sent) == 2


def test_a_mail_that_failed_goes_out_at_the_next_check(watched):
    watched.full = 0.9
    watched.resend.fail_next(0)
    with pytest.raises(mail.MailError):
        watched.check()
    assert watched.state == {}
    watched.check(NOON + timedelta(hours=1))
    assert subjects(watched) == ["URGENT: Moody's storage is 90% full"]


def test_a_mail_says_how_full_what_to_do_and_what_holds_the_most(watched):
    watched.full = 0.874
    watched.check()
    (sent,) = watched.resend.sent
    for part in (sent["text"], sent["html"]):
        assert "437,000 of the 500,000 files and folders" in part
        assert "no project can save a new file" in part
        assert "shared/engine.zip" in part
    assert "Capy <b>quest</b>: 5 files and folders, 0.0 GB" in sent["text"]
    assert "Capy &lt;b&gt;quest&lt;/b&gt;" in sent["html"] and "<b>quest" not in sent["html"]
    assert sent["text"].index("Capy") < sent["text"].index("shared/engine.zip")


def test_a_database_that_does_not_answer_leaves_the_paths_and_the_mail(watched):
    watched.full, watched.store.down = 0.9, True
    watched.check()
    assert f"users/u1/projects/{GAME}: 5 files and folders" in watched.resend.sent[0]["text"]


def test_the_size_is_counted_once_a_day_and_told_before_modals_free_allowance_is_passed(watched, monkeypatch):
    monkeypatch.setattr(watch, "FREE_BYTES", 1400)
    watched.full = 0.002
    nine = NOON.replace(hour=watch.SURVEY_HOUR)
    assert watched.check(nine - timedelta(hours=1))["size"] is None
    found = watched.check(nine)
    assert found["size"] == 1300 and found["sent"] == ["size urgent"]
    (sent,) = watched.resend.sent
    assert sent["subject"] == "URGENT: Moody's storage is at 92% of Modal's free allowance"
    assert "Nothing stops working past that" in sent["text"]
    assert sent["text"].index("shared/engine.zip") < sent["text"].index("Capy")
    for hour in range(1, 25):
        watched.check(nine + timedelta(hours=hour))
    assert len(watched.resend.sent) == 2


def test_a_test_mail_says_it_is_one_and_changes_nothing_that_is_kept(watched):
    watched.state[watch.FILES] = kept = {"level": "notice", "at": NOON.isoformat()}
    assert watched.check(test=True)["sent"] == ["files test"]
    assert subjects(watched) == ["Test: Moody's storage is 50% full"]
    assert "This is a test. The figures are real, and nothing is wrong." in watched.resend.sent[0]["text"]
    assert watched.state == {watch.FILES: kept}


@pytest.mark.parametrize("missing", ["mail", "alert_email"])
def test_without_an_address_or_mail_the_log_says_so_and_nothing_is_sent(watched, missing):
    setattr(watched.config, missing, "")
    watched.full = 0.9
    watched.check()
    assert watched.resend.requests == []
    assert watched.said == ["watch_storage: ERROR: the storage is 90% full, and no mail says so: set MOODY_ALERT_EMAIL"]
    watched.full = 0.5
    watched.check()
    assert len(watched.said) == 1


def test_no_line_of_a_check_carries_the_address(watched):
    watched.full = 0.9
    assert OPERATOR not in str(watched.check()) + "".join(watched.said)


def test_the_capacity_is_the_file_systems_own_figure(tmp_path):
    used, most = watch.capacity(str(tmp_path))
    assert 0 <= used <= most


@pytest.mark.parametrize(
    ("path", "held_by"),
    [
        ("users", "users"),
        ("users/u1", "users/u1"),
        ("users/u1/.unreal/DerivedDataCache/a", "users/u1/.unreal"),
        ("users/u1/projects/p1/Content/a", "users/u1/projects/p1"),
        ("shared/unreal/a/b", "shared/unreal"),
    ],
)
def test_an_entry_is_counted_under_who_holds_it(path, held_by):
    assert watch.holder(tuple(path.split("/"))) == held_by
