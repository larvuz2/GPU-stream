# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Growth through the API and `Sessions`: the plan, posts read on schedule, and what an unattended run may do.

Upload-Post answers as a stand-in over `httpx.MockTransport`; nothing here reaches a real service.
"""

from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest

import growth
import relay
import service
import uploadpost
from test_api import ALICE, auth, events, new_project, reply, say, studio

__all__ = ["studio"]

KEY = "up-key"
PLAN = {
    "objective": "More views on suspense shorts", "metric": "views", "networks": ["tiktok", "youtube"],
    "lanes": [{"name": "Suspense", "note": "a door that should not be open"}, {"name": "Drama", "note": ""}],
    "posts_per_week": 2, "credits_per_week": 100,
}


class Analytics:
    """Upload-Post's post analytics: a post's `post_metrics` by its request id, or a refusal."""

    def __init__(self) -> None:
        self.metrics: dict[str, dict] = {}
        self.refusing: dict[str, int] = {}
        self.asked: list[str] = []

    def answer(self, request: httpx.Request) -> httpx.Response:
        assert request.url.host == "api.upload-post.com"
        found = request.url.path.rsplit("/", 1)[-1]
        network = request.url.params["platform"]
        self.asked.append(found)
        if found in self.refusing:
            return httpx.Response(self.refusing[found], json={"success": False, "message": "No."})
        if found not in self.metrics:
            return httpx.Response(404, json={"success": False, "message": "Post not found"})
        return httpx.Response(200, json={"success": True, "platforms": {network: {
            "success": True, "platform_post_id": f"p-{found}", "post_url": f"https://www.tiktok.com/@mara/video/{found}",
            "post_metrics": self.metrics[found],
        }}})


@pytest.fixture
def channel(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio with Upload-Post's key, a project of Alice's with a TikTok connected, and Alice on the team."""
    fake = Analytics()
    studio.sessions.config = replace(studio.sessions.config, upload_post_key=KEY, team_emails=frozenset({ALICE.email}))
    studio.sessions.upload_post = uploadpost.UploadPost(KEY, httpx.MockTransport(fake.answer))
    studio.analytics = fake
    studio.project = new_project(studio.client)["id"]
    studio.row = studio.store.insert("social_accounts", {
        "project_id": studio.project, "user_id": ALICE.id, "network": "tiktok", "via": "upload-post", "name": "Mara",
    })
    return studio


def url(channel: SimpleNamespace, rest: str = "") -> str:
    return f"/v1/projects/{channel.project}/growth{rest}"


def plan(channel: SimpleNamespace, **changes: object) -> httpx.Response:
    return channel.client.put(url(channel, "/plan"), headers=auth("alice-token"), json={**PLAN, **changes})


def overview(channel: SimpleNamespace) -> dict:
    response = channel.client.get(url(channel), headers=auth("alice-token"))
    assert response.status_code == 200, response.text
    return response.json()


def posted(channel: SimpleNamespace, request_id: str, lane: str = "Suspense", turn: str | None = None, **label: object) -> dict:
    kept = channel.sessions.growth_posted(
        channel.project, channel.row, uploadpost.Published(url=None, request_id=request_id, pending=True),
        caption="#door", title="The door", asset_id="not-an-id", tag="@clip", seconds=15, label={"lane": lane, **label},
        turn_id=turn,
    )
    assert kept is not None
    return kept


def age(channel: SimpleNamespace, post_id: str, hours: float) -> None:
    """Make a kept post this old, and due to be read."""
    row = channel.store.tables["growth_posts"][post_id]
    now = datetime.now(timezone.utc)
    row["posted_at"] = (now - timedelta(hours=hours)).isoformat()
    row["next_read_at"] = (now - timedelta(seconds=1)).isoformat()


def running(channel: SimpleNamespace, **changes: object) -> tuple[str, str]:
    """A running run of an auto plan, with its turn live: `(run id, turn id)`."""
    assert plan(channel, mode="auto", **changes).status_code == 200
    run = channel.store.rpc("moody_growth_claim_run", p_project=channel.project, p_stale_seconds=120)
    turn = channel.store.rpc(
        "moody_growth_begin_run", p_run=run, p_user=ALICE.id, p_text=growth.RUN_MESSAGE, p_stale_seconds=120
    )
    assert run and turn
    return run, turn


def allows(channel: SimpleNamespace, turn: str, kind: str = "post", **given: object) -> bool:
    if kind == "post":
        given = {"network": "tiktok", "lane": "Suspense", **given}
    return channel.sessions.growth_allows(channel.project, turn, kind, **given)[0]


def test_a_plan_is_kept_changed_in_part_and_forgotten_leaving_the_posts(channel):
    assert overview(channel)["plan"] is None
    assert plan(channel).status_code == 200
    changed = channel.client.put(url(channel, "/plan"), headers=auth("alice-token"), json={"posts_per_week": 5}).json()
    assert (changed["plan"]["posts_per_week"], changed["plan"]["objective"]) == (5, PLAN["objective"])
    assert changed["connected"] == ["tiktok"] and changed["auto_open"] is True
    posted(channel, "r1")
    assert channel.client.delete(url(channel, "/plan"), headers=auth("alice-token")).status_code == 204
    after = overview(channel)
    assert after["plan"] is None and len(after["posts"]) == 1


def test_a_plan_out_of_range_answers_400_with_what_is_wrong(channel):
    response = plan(channel, posts_per_week=0)
    assert response.status_code == 400 and response.json()["detail"].startswith("posts_per_week")


def test_another_persons_project_answers_404_on_every_route(channel):
    assert plan(channel).status_code == 200
    bob = auth("bob-token")
    for response in (
        channel.client.get(url(channel), headers=bob),
        channel.client.put(url(channel, "/plan"), headers=bob, json=PLAN),
        channel.client.delete(url(channel, "/plan"), headers=bob),
        channel.client.post(url(channel, "/pause"), headers=bob, json={"paused": True}),
        channel.client.post(url(channel, "/refresh"), headers=bob),
    ):
        assert response.status_code == 404, response.request
    assert overview(channel)["plan"]["paused"] is False


def test_auto_is_refused_to_an_account_off_the_team_and_to_the_agent(channel):
    with pytest.raises(Exception, match="Only the person") as refused:
        channel.sessions.growth_set_plan(ALICE, channel.project, {**PLAN, "mode": "auto"}, by_agent=True)
    assert refused.value.status == 403
    channel.sessions.config = replace(channel.sessions.config, team_emails=frozenset())
    assert overview(channel)["auto_open"] is False
    assert plan(channel, mode="auto").status_code == 403
    assert plan(channel).status_code == 200
    channel.sessions.config = replace(channel.sessions.config, growth_auto_for="everyone")
    assert plan(channel, mode="auto").status_code == 200


def test_the_agent_may_pause_a_plan_and_never_end_a_pause(channel):
    assert plan(channel).status_code == 200
    channel.sessions.growth_set_plan(ALICE, channel.project, {"paused": True}, by_agent=True)
    with pytest.raises(Exception) as refused:
        channel.sessions.growth_set_plan(ALICE, channel.project, {"paused": False}, by_agent=True)
    assert refused.value.status == 403
    assert channel.client.post(url(channel, "/pause"), headers=auth("alice-token"), json={"paused": False}).status_code == 200


def test_a_post_is_kept_with_its_label_and_a_discord_post_is_not(channel):
    assert plan(channel).status_code == 200
    kept = posted(channel, "r1", hook="Do not open it", theory="not an id")
    assert (kept["lane"], kept["hook"], kept["theory_id"], kept["status"], kept["asset_id"]) == (
        "Suspense", "Do not open it", None, "publishing", None)
    assert posted(channel, "r1")["id"] == kept["id"], "the same upload is one post"
    discord = {**channel.row, "network": "discord", "via": "discord"}
    assert channel.sessions.growth_posted(
        channel.project, discord, uploadpost.Published(url=None, request_id="d1", pending=False), caption="", title="", asset_id=None, tag=None,
        seconds=None, label={}, turn_id=None,
    ) is None
    channel.store.absent.add("growth_posts")
    assert channel.sessions.growth_posted(
        channel.project, channel.row, uploadpost.Published(url=None, request_id="r2", pending=False), caption="", title="", asset_id=None,
        tag=None, seconds=None, label={}, turn_id=None,
    ) is None, "a post that went out is never failed over keeping it"


def test_without_the_migration_growth_is_off_and_the_rest_works(channel):
    channel.store.absent |= {"growth_plans", "growth_posts", "growth_readings", "growth_theories", "growth_runs"}
    response = channel.client.get(url(channel), headers=auth("alice-token"))
    assert response.status_code == 503, response.text
    channel.sessions.reconcile()
    assert allows(channel, "00000000-0000-0000-0000-000000000001") is False
    assert channel.client.get("/v1/me", headers=auth("alice-token")).status_code == 200


def test_posts_are_read_as_they_come_due_and_one_that_fails_leaves_the_others_read(channel):
    assert plan(channel).status_code == 200
    good, bad = posted(channel, "good"), posted(channel, "bad")
    assert channel.sessions.growth_reconcile() == {}, "nothing is due in the first hour"
    age(channel, bad["id"], 3)
    age(channel, good["id"], 2)
    channel.analytics.metrics["good"] = {"views": "500", "likes": 2}
    channel.analytics.refusing["bad"] = 500
    assert channel.sessions.growth_reconcile()["read"] == 1
    assert channel.sessions.growth_reconcile() == {}, "a claimed reading is leased"
    found = {post["id"]: post for post in overview(channel)["posts"]}
    assert found[good["id"]]["metrics"]["views"] == 500 and found[good["id"]]["metrics"]["shares"] is None
    assert found[good["id"]]["status"] == "live" and found[good["id"]]["url"].endswith("/good")
    assert found[bad["id"]]["status"] == "publishing" and found[bad["id"]]["read_at"] is None
    row = channel.store.tables["growth_posts"][good["id"]]
    assert growth.moment(row["next_read_at"]) - growth.moment(row["posted_at"]) == timedelta(hours=6)


def test_refresh_reads_what_was_not_read_lately_and_needs_a_connected_account(channel):
    assert plan(channel).status_code == 200
    posted(channel, "r1")
    channel.analytics.metrics["r1"] = {"views": 7}
    again = lambda: channel.client.post(url(channel, "/refresh"), headers=auth("alice-token"))
    assert again().json()["posts"][0]["metrics"]["views"] == 7
    assert again().status_code == 200 and channel.analytics.asked == ["r1"]
    del channel.store.tables["social_accounts"][channel.row["id"]]
    assert again().status_code == 409


def test_a_theory_holds_once_the_posts_that_carry_it_do_better(channel):
    assert plan(channel).status_code == 200
    theory = channel.sessions.growth_theory(ALICE, channel.project, {"claim": "Open on the door", "test": "Do it thrice"})
    assert theory["status"] == "testing"
    for number, views in enumerate((300, 310, 320, 100, 110, 120)):
        kept = posted(channel, f"r{number}", theory=theory["id"] if number < 3 else "")
        age(channel, kept["id"], 73)
        channel.analytics.metrics[f"r{number}"] = {"views": views}
    channel.sessions.growth_reconcile()
    found = overview(channel)
    assert (found["theories"][0]["status"], found["theories"][0]["with"], found["theories"][0]["without"]) == ("held", 3, 3)
    assert channel.store.tables["growth_theories"][theory["id"]]["closed_at"]
    suspense, drama = found["lanes"]
    assert suspense["judged"] == 6 and suspense["enough"] and not drama["enough"]
    assert suspense["share"] + drama["share"] == pytest.approx(1, abs=1e-3)
    dropped = channel.sessions.growth_drop_theory(ALICE, channel.project, theory["id"], "Not the door after all")
    assert dropped["status"] == "dropped" and overview(channel)["theories"][0]["status"] == "dropped"


def test_a_theory_rests_only_on_the_projects_own_posts(channel):
    with pytest.raises(Exception) as refused:
        channel.sessions.growth_theory(ALICE, channel.project, {
            "claim": "x", "test": "y", "post_ids": ["00000000-0000-0000-0000-000000000001"],
        })
    assert refused.value.status == 404


def test_only_a_running_runs_own_turn_may_go_on_unasked(channel):
    _, turn = running(channel)
    assert allows(channel, turn) and allows(channel, turn, "video", credits=10)
    assert not allows(channel, "00000000-0000-0000-0000-000000000001")
    assert not allows(channel, turn, network="x")
    assert not allows(channel, turn, lane="")
    assert not allows(channel, turn, lane="Other")
    channel.sessions.config = replace(channel.sessions.config, team_emails=frozenset())
    assert not allows(channel, turn), "auto closed to the owner stops the run"


def test_a_pause_stops_a_run_at_once(channel):
    _, turn = running(channel)
    assert channel.client.post(url(channel, "/pause"), headers=auth("alice-token"), json={"paused": True}).status_code == 200
    assert channel.sessions.growth_allows(channel.project, turn, "video")[1].startswith("The plan is paused")


def test_two_posts_at_once_cannot_both_take_the_weeks_last(channel):
    _, turn = running(channel, posts_per_week=1)
    with ThreadPoolExecutor(8) as pool:
        answers = list(pool.map(lambda _: allows(channel, turn), range(8)))
    assert sum(answers) == 1
    posted(channel, "r1", turn=turn)
    assert not allows(channel, turn), "the kept post counts in its slot's place"


def test_videos_stop_at_the_weeks_credits(channel):
    _, turn = running(channel, credits_per_week=100)
    assert allows(channel, turn, "video", credits=80)
    assert not allows(channel, turn, "video", credits=30)


def test_anything_that_fails_answers_no(channel, monkeypatch):
    _, turn = running(channel)
    monkeypatch.setattr(channel.store, "rpc", lambda *a, **k: (_ for _ in ()).throw(httpx.ConnectError("down")))
    assert not allows(channel, turn)


def test_a_days_run_starts_once_as_a_turn_marked_as_moodys_and_is_closed_with_what_it_said(channel):
    assert plan(channel, mode="auto").status_code == 200
    channel.model.script(reply(say("Read the numbers. Nothing to post yet.")))
    assert channel.sessions.growth_reconcile()["runs"] == 1
    assert "runs" not in channel.sessions.growth_reconcile()
    opening = next(e for e in events(channel.client, channel.project)["events"] if e["kind"] == "user_message")
    assert opening["data"]["from"] == "growth" and opening["data"]["text"] == growth.RUN_MESSAGE
    channel.sessions.growth_reconcile()
    (run,) = overview(channel)["runs"]
    assert run["status"] == "done" and run["summary"] == "Read the numbers. Nothing to post yet."
    assert opening["data"]["run_id"] == run["id"]
    assert not channel.sessions.person_said(channel.project, "a growth review that Moody started itself")


def test_no_run_starts_for_a_plan_that_asks_is_paused_or_has_spent_its_week(channel):
    assert plan(channel).status_code == 200
    assert "runs" not in channel.sessions.growth_reconcile()
    assert plan(channel, mode="auto", paused=True).status_code == 200
    assert "runs" not in channel.sessions.growth_reconcile()
    assert plan(channel, mode="auto", paused=False, credits_per_week=0).status_code == 200
    assert "runs" not in channel.sessions.growth_reconcile()


def upload(answer) -> uploadpost.UploadPost:
    """Upload-Post answering with `answer`, and waiting on no clock."""
    ticks = iter(range(0, 100_000, 60))
    return uploadpost.UploadPost(KEY, httpx.MockTransport(answer), sleep=lambda _: None, clock=lambda: next(ticks))


def publish(client: uploadpost.UploadPost) -> uploadpost.Published:
    return client.publish("u", "x", [], {"title": "Hi"}, uploadpost.TEXT)


@pytest.mark.parametrize("status", [
    httpx.Response(429, json={"message": "slow down"}), httpx.Response(503, text="<html>"), httpx.Response(200, text="[" * 100_000),
    httpx.Response(200, json={"status": "completed", "results": []}),
    httpx.Response(200, json={"status": "completed", "results": [{"platform": "x"}]}), httpx.ReadTimeout("slow"),
])
def test_a_post_upload_post_took_stays_pending_however_its_status_reads(status):
    def answer(request):
        if request.url.path.endswith("/status"):
            if isinstance(status, Exception):
                raise status
            return status
        return httpx.Response(200, json={"success": True, "request_id": "req-1"})

    assert publish(upload(answer)) == uploadpost.Published(None, True, "req-1")


@pytest.mark.parametrize("sent", [
    httpx.ReadTimeout("slow"), httpx.Response(502, text="bad gateway"), httpx.Response(200, text="<html>"),
    httpx.Response(200, json={"success": True}),
])
def test_an_upload_that_may_have_gone_out_is_said_to(sent):
    def answer(request):
        if isinstance(sent, Exception):
            raise sent
        return sent

    with pytest.raises(uploadpost.MaybePosted):
        publish(upload(answer))


def test_an_upload_refused_or_never_sent_is_not_one_that_may_have_gone_out():
    with pytest.raises(uploadpost.UploadPostError) as refused:
        publish(upload(lambda request: httpx.Response(400, json={"message": "No."})))
    assert not isinstance(refused.value, uploadpost.MaybePosted)

    def unreachable(request):
        raise httpx.ConnectError("down")

    with pytest.raises(httpx.ConnectError):
        publish(upload(unreachable))


def test_a_post_that_may_be_out_reaches_the_agent_as_that_and_as_a_refusal(channel):
    channel.sessions.upload_post = upload(lambda request: httpx.Response(504))
    with pytest.raises(uploadpost.MaybePosted) as raised:
        channel.sessions.post_upload_post({**channel.row, "network": "x"}, "Hi", "", "public", [])
    assert raised.value.status == 502 and "may or may not have gone out" in raised.value.message


def test_a_post_still_publishing_is_settled_as_failed_by_its_status(channel):
    assert plan(channel).status_code == 200
    kept = posted(channel, "r1")
    age(channel, kept["id"], 2)

    def answer(request):
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "failed", "results": []})
        return httpx.Response(404, json={})

    channel.sessions.upload_post = upload(answer)
    channel.sessions.growth_reconcile()
    assert overview(channel)["posts"][0]["status"] == "failed"


def test_one_answer_that_cannot_be_read_leaves_the_others_read(channel):
    assert plan(channel).status_code == 200
    for request_id in ("bad", "good"):
        age(channel, posted(channel, request_id)["id"], 3 if request_id == "bad" else 2)

    def answer(request):
        if request.url.path.endswith("/bad"):
            return httpx.Response(200, text="[" * 100_000)
        return httpx.Response(200, json={"platforms": {"tiktok": {"post_metrics": {"views": 5}, "platform_post_id": "p\u0000"}}})

    channel.sessions.upload_post = upload(answer)
    assert channel.sessions.growth_reconcile()["read"] == 1
    assert channel.sessions.growth_reconcile() == {}


def test_a_post_allowed_and_never_kept_counts_until_the_week_ends_and_one_given_back_does_not(channel):
    run, turn = running(channel, posts_per_week=1)
    assert allows(channel, turn)
    channel.sessions.growth_unslot(channel.project, turn)
    assert allows(channel, turn)
    channel.sessions.growth_close(run, "done", "", datetime.now(timezone.utc).isoformat())
    assert len(channel.store.tables["growth_runs"][run]["slots"]) == 1
    channel.store.tables["growth_runs"][run]["at"] = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    channel.sessions.growth_reconcile()
    assert len(overview(channel)["runs"]) == 1 or not allows(channel, turn)
    again = channel.store.rpc("moody_growth_week", p_project=channel.project, p_since=channel.sessions.growth_week_start().isoformat())
    assert sum(one["posts"] for one in again) == 1


def charged(channel: SimpleNamespace, credits: float, turn: str, call: str, when: datetime | None = None) -> None:
    channel.store.insert("credit_ledger", {
        "user_id": ALICE.id, "delta": -credits, "allowance": 0, "reason": "videos", "reference": f"tool:{turn}:{call}",
        "project_id": channel.project, "created_at": (when or datetime.now(timezone.utc)).isoformat(),
    })


def test_the_credits_left_count_held_and_charged_and_a_week_only_what_was_charged_in_it(channel):
    assert channel.sessions.growth_left(channel.project) == 0
    run, turn = running(channel, credits_per_week=300)
    assert allows(channel, turn, "video", credits=50)
    assert channel.sessions.growth_left(channel.project) == 250
    week = channel.sessions.growth_week_start()
    channel.store.tables["growth_runs"][run]["at"] = (week - timedelta(hours=2)).isoformat()
    charged(channel, 80, turn, "a", week - timedelta(hours=1))
    charged(channel, 20, turn, "b")
    assert channel.sessions.growth_left(channel.project) == 280
    assert overview(channel)["week"]["credits"] == 20 and overview(channel)["runs"][0]["credits"] == 100


def test_no_run_starts_with_less_than_a_videos_worth_left(channel):
    assert plan(channel, mode="auto", credits_per_week=99).status_code == 200
    assert "runs" not in channel.sessions.growth_reconcile()


def relayed(channel: SimpleNamespace, project: str | None, session: str | None = None) -> object:
    return channel.sessions.connector_admit(
        ALICE.id, project, session, "treg", "treg.to", "call/some.video.generate", "POST", [], {}, b"{}", asked_usd=5, most_usd=5,
    )


def test_a_runs_outside_call_spends_past_neither_a_pause_nor_the_cap_and_a_machine_makes_none(channel):
    channel.sessions.config = replace(channel.sessions.config, treg_token="t")
    channel.sessions.relayer = relay.Relay({"treg": "t"})
    target = channel.sessions.relay_connectors()["treg"]
    machine = channel.sessions.start_engine(ALICE, channel.project, "filmcraft", "cpu", "auto", by_person=True)["id"]
    assert relayed(channel, channel.project, machine).outgoing, "a machine calls as ever while no run is under way"
    _, turn = running(channel, credits_per_week=100)
    with pytest.raises(service.Refused, match="calls no paid service"):
        relayed(channel, channel.project, machine)
    admitted = relayed(channel, channel.project)
    sent = float(admitted.outgoing.headers[target.cap_header.lower()] if target.cap_header.lower() in admitted.outgoing.headers
                 else admitted.outgoing.headers[target.cap_header])
    item = service.spending_item("treg", "call/some.video.generate")
    assert sent * channel.sessions.price(item, 1.0) <= 100.01, "a call is sent no more than the week has left"
    charged(channel, 100, turn, "a")
    with pytest.raises(Exception, match="may not spend"):
        relayed(channel, channel.project)
    assert channel.client.post(url(channel, "/pause"), headers=auth("alice-token"), json={"paused": True}).status_code == 200
    with pytest.raises(Exception, match="paused"):
        relayed(channel, channel.project)


def test_a_run_stops_the_machines_it_started_and_counts_their_time(channel):
    person = channel.sessions.start_engine(ALICE, channel.project, "filmcraft", "cpu", "auto", by_person=True)
    run, turn = running(channel)
    workspace = channel.sessions.workspace(ALICE, channel.project)
    assert channel.store.tables["growth_runs"][run]["machines"] == [workspace["id"]]
    channel.sessions.growth_close(run, "done", "", datetime.now(timezone.utc).isoformat())
    assert channel.store.sessions[workspace["id"]]["status"] == "ended"
    assert channel.store.sessions[person["id"]]["status"] == "running"
    channel.store.insert("credit_ledger", {
        "user_id": ALICE.id, "delta": -4, "allowance": 0, "reason": "compute", "session_id": workspace["id"],
        "project_id": channel.project,
    })
    assert overview(channel)["runs"][0]["credits"] >= 4


@pytest.mark.parametrize("stop", ["pause", "forget", "ask"])
def test_a_pause_a_forgotten_plan_or_ask_stops_the_runs_turn(channel, stop):
    _, turn = running(channel)
    if stop == "pause":
        channel.client.post(url(channel, "/pause"), headers=auth("alice-token"), json={"paused": True})
    elif stop == "forget":
        channel.client.delete(url(channel, "/plan"), headers=auth("alice-token"))
    else:
        channel.client.put(url(channel, "/plan"), headers=auth("alice-token"), json={"mode": "ask"})
    assert channel.store.tables["projects"][channel.project]["stop_requested"] is True
    assert not allows(channel, turn)


def test_a_change_that_names_neither_mode_nor_pause_leaves_a_pause_made_meanwhile(channel, monkeypatch):
    assert plan(channel).status_code == 200
    real = growth.plan_of

    def paused_meanwhile(fields):
        found = real(fields)
        channel.store.update("growth_plans", {"paused": True}, project_id=f"eq.{channel.project}")
        return found

    monkeypatch.setattr(growth, "plan_of", paused_meanwhile)
    channel.sessions.growth_set_plan(ALICE, channel.project, {"notes": "Shorter"})
    assert overview(channel)["plan"]["paused"] is True
