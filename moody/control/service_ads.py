# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Ads: the part of `Sessions` that reaches a project's ad accounts through Pipeboard (`pipeboard.py`)."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import httpx
import ads_plan
import pipeboard
from pipeboard import NotConnected, PipeboardError
from service_base import Refused, Taken, is_id, now, with_query

if TYPE_CHECKING:
    from typing import Any
    from service_socials import User

# The most ad accounts one project connects
MAX_AD_ACCOUNTS = 20
# What a row of `ad_accounts` is to its project (`state`): an account it has connected, or the mark of one the person
# forgot. Whatever else the column may come to hold is not connected
AD_ACTIVE = "active"
AD_FORGOTTEN = "forgotten"
ADS_FOR_EVERYONE = "everyone"
# The most a call of an ad platform's tool may carry as its arguments, as JSON
AD_ARGUMENTS_MOST_BYTES = 64 * 1024


class Ads:
    """The ad accounts a project connects, its ads plan, and the calls made on them."""

    # Ads: a project's Meta Ads and Google Ads accounts, through its Pipeboard user (`pipeboard.py`), which its agent
    # reads and manages; kept apart from its socials, so nothing that posts ever sees one

    @staticmethod
    def ad_view(row: dict[str, Any]) -> dict[str, Any]:
        """An ad account as the page and the agent see it: what it is and whether it needs signing in again."""
        return {
            "id": row["id"],
            "platform": row["platform"],
            "external_id": row["external_id"],
            "name": row["name"],
            "currency": row["currency"],
            "via": row["via"],
            "needs_reconnect": bool(row.get("needs_reconnect")),
            "connected_at": row["created_at"],
        }

    def ad_records(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """Every row of a project's ad accounts, the forgotten too, oldest first; the account's id is matched too, so another's project has none."""
        return self.store.rows("ad_accounts", project_id=f"eq.{project_id}", user_id=f"eq.{user_id}", order="created_at.asc")

    @staticmethod
    def ad_active(row: dict[str, Any]) -> bool:
        """Whether a row is an account the project has connected, rather than the mark of one it does not use (`ad_accounts.state`)."""
        return row.get("state", AD_ACTIVE) == AD_ACTIVE

    def ad_rows(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """The rows of the ad accounts a project has connected, oldest first: those of `ad_records` that are active."""
        return [row for row in self.ad_records(user_id, project_id) if self.ad_active(row)]

    def ads(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The ad accounts connected in one of the user's projects, oldest first (`ad_view`).

        They are listed, and forgotten (`disconnect_ad`), with ads off or not
        for the account too (`ads_open`), so what it connected while they were
        never sits where its owner can neither see nor remove it.

        Raises:
            Refused: 404 as `owned_project` does.
        """
        project = self.owned_project(user, project_id)
        return [self.ad_view(row) for row in self.ad_rows(user.id, project["id"])]

    @staticmethod
    def require_ad_platform(platform: str | None) -> None:
        """Refuse a platform Moody does not connect; none named is not refused.

        Raises:
            Refused: 400 for one that is not Moody's.
        """
        if platform is not None and platform not in pipeboard.PLATFORMS:
            raise Refused(400, f"Moody does not connect {platform or 'that'} ads: it connects {' and '.join(pipeboard.TITLES.values())}.")

    def ads_open(self, profile: dict[str, Any]) -> bool:
        """Whether ads are for an account: the deployment has them (`Config.ad_ways`), for everyone or for the team it is on.

        It is asked as an account connects or syncs and every time its agent
        would reach a platform, so an account that leaves the team
        (`on_team`) loses both.
        """
        return bool(self.config.ad_ways) and (self.config.ads_for == ADS_FOR_EVERYONE or self.on_team(profile))

    def require_ads(self, user: User, platform: str | None = None) -> None:
        """Refuse where ads are not for the user (`ads_open`), or Moody does not connect the platform.

        A deployment without ads and one whose ads are not for this account
        refuse in the same words, which tell neither from the other.

        Raises:
            Refused: 400 as `require_ad_platform` does, 503 where ads are not for the user.
        """
        self.require_ad_platform(platform)
        if not self.ads_open(self.profile(user)):
            raise Refused(503, "Ads are not switched on here yet.")

    @staticmethod
    def pipeboard_refusal(error: PipeboardError | httpx.HTTPError) -> Refused:
        """What a refusal of Pipeboard's, or its silence, is to the person or the agent, in plain words.

        Its status is never the person's own: a 401 is the deployment's
        partner key and a 429 its rate, so each is said as what it is, and
        any other, a 403 among them, is said in Pipeboard's own words; none is
        a 500. The key itself is never in what is said.
        """
        if isinstance(error, httpx.HTTPError):
            return Refused(502, "Pipeboard did not answer. Try again in a moment.")
        if error.status == 401:
            return Refused(502, "Pipeboard refused this deployment's key. Ask its operator to check PIPEBOARD_PARTNER_KEY.")
        if error.status == 429:
            return Refused(429, "Pipeboard asks for fewer requests just now. Try again in a minute.")
        if error.status in (400, 404, 409, 422):
            return Refused(error.status if error.status != 422 else 400, f"Pipeboard refused: {error.message}")
        return Refused(502, f"Pipeboard refused: {error.message}")

    def ad_profile(self, project_id: str) -> str | None:
        """The id of a project's Pipeboard user, where one was made for it."""
        rows = self.store.rows("ad_profiles", project_id=f"eq.{project_id}")
        return rows[0]["provider_user_id"] if rows else None

    def ensure_ad_profile(self, user_id: str, project_id: str) -> str:
        """The id of a project's Pipeboard user, made and kept the first time (`Pipeboard.ensure_user`).

        Two first connects at once both ask Pipeboard, which answers the same
        external id with the same user; the row the database took first is
        the one kept.

        Raises:
            PipeboardError, httpx.HTTPError: as `Pipeboard.ensure_user` does.
        """
        kept = self.ad_profile(project_id)
        if kept is not None:
            return kept
        made = self.pipeboard.ensure_user(pipeboard.user_name(project_id))
        try:
            self.store.insert("ad_profiles", {"project_id": project_id, "user_id": user_id, "provider_user_id": made})
        except Taken:
            return self.ad_profile(project_id) or made
        return made

    def ads_connect(self, user: User, project_id: str, platform: str, return_to: str) -> str:
        """The address of the page on which the person signs in to a platform's ad account for a project.

        The project's Pipeboard user is made here the first time
        (`ensure_ad_profile`). The page that asked opens it in another tab and
        syncs the platform (`sync_ads`) once the person is back; Pipeboard is
        also told to return them to `return_to` with `ads=returned` and the
        platform, where the page syncs the same way should it do so
        (`pipeboard.RETURN_FIELD`). The link carries no state of Moody's,
        since nothing is kept until the platform is read.

        Raises:
            Refused: 400 for a platform Moody does not connect or a `return_to` that is not a page of the site, 503
                where ads are not for the user, 404 for a project that is not the user's, 409 where it has
                `MAX_AD_ACCOUNTS` and none of the platform, and as `pipeboard_refusal` says.
        """
        self.require_ads(user, platform)
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        project = self.owned_project(user, project_id)
        rows = self.ad_rows(user.id, project["id"])
        if len(rows) >= MAX_AD_ACCOUNTS and not any(row["platform"] == platform for row in rows):
            raise Refused(409, f"A project connects up to {MAX_AD_ACCOUNTS} ad accounts. Disconnect one first.")
        try:
            provider_user = self.ensure_ad_profile(user.id, project["id"])
            return self.pipeboard.connect_url(provider_user, platform, with_query(return_to, ads="returned", platform=platform))
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    def sync_ads(self, user: User, project_id: str, platform: str | None = None) -> list[dict[str, Any]]:
        """Match a project's ad accounts to what its Pipeboard user has connected, and list them.

        With a `platform`, the person has just connected it: it alone is
        asked, and an account of it the person had forgotten is connected
        again, dated now, since signing in is their word for it. Without one,
        the platforms the project has accounts of are asked, to learn what
        lapsed, and a forgotten account stays forgotten. No other platform is
        asked, since a listing may count against the few commands a week
        Pipeboard gives a user (`pipeboard.py`).

        An account newly listed becomes a row, one already a row takes its
        name and currency again and no longer needs reconnecting, and one no
        longer listed goes, but for the mark of one forgotten, which stays
        whatever is listed. A platform whose listing its server answers as an
        error (`NotConnected`) keeps its rows, marked as needing
        reconnecting, since that answer cannot tell a sign-in that lapsed from
        one never made. An account past `MAX_AD_ACCOUNTS` is left at
        Pipeboard and not listed. Where ads are not for the user
        (`ads_open`), or the project has no Pipeboard user yet, only lists.

        Raises:
            Refused: 400 for a platform Moody does not connect, 404 as `owned_project` does, and as
                `pipeboard_refusal` says.
        """
        self.require_ad_platform(platform)
        project = self.owned_project(user, project_id)
        connected = self.ad_rows(user.id, project["id"])
        provider_user = self.ad_profile(project["id"]) if self.ads_open(self.profile(user)) else None
        if provider_user is None:
            return [self.ad_view(row) for row in connected]
        having = {row["platform"] for row in connected}
        found: dict[str, list[pipeboard.AdAccount] | None] = {}
        for one in pipeboard.PLATFORMS:
            if one != platform and (platform is not None or one not in having):
                continue
            try:
                found[one] = self.pipeboard.accounts(provider_user, one)
            except NotConnected:
                found[one] = None
            except (PipeboardError, httpx.HTTPError) as error:
                raise self.pipeboard_refusal(error) from error
        rows = self.ad_records(user.id, project["id"])
        room = MAX_AD_ACCOUNTS - sum(1 for row in rows if self.ad_active(row))
        now = datetime.now(timezone.utc).isoformat()
        # An account forgotten since its row was read keeps its mark
        still = f"eq.{AD_ACTIVE}"
        for one, accounts in found.items():
            listed = None if accounts is None else {account.external_id for account in accounts}
            for row in rows:
                if row["platform"] != one or not self.ad_active(row):
                    continue
                if listed is None:
                    if not row.get("needs_reconnect"):
                        self.store.update("ad_accounts", {"needs_reconnect": True, "updated_at": now}, id=f"eq.{row['id']}", state=still)
                elif row["external_id"] not in listed:
                    self.store.delete("ad_accounts", id=f"eq.{row['id']}", state=still)
                    room += 1
        for one, accounts in found.items():
            kept = {row["external_id"]: row for row in rows if row["platform"] == one}
            for account in accounts or []:
                row = kept.get(account.external_id)
                changes = {"name": account.name, "currency": account.currency, "needs_reconnect": False}
                if row is not None and self.ad_active(row):
                    if any(row.get(key) != value for key, value in changes.items()):
                        self.store.update("ad_accounts", {**changes, "updated_at": now}, id=f"eq.{row['id']}", state=still)
                elif room <= 0:
                    continue
                elif row is None:
                    try:
                        self.store.insert(
                            "ad_accounts",
                            {"user_id": user.id, "project_id": project["id"], "platform": one,
                             "external_id": account.external_id, "via": pipeboard.VIA, **changes},
                        )
                        room -= 1
                    except Taken:
                        pass
                elif platform is not None:
                    self.store.update(
                        "ad_accounts", {**changes, "state": AD_ACTIVE, "created_at": now, "updated_at": now}, id=f"eq.{row['id']}"
                    )
                    room -= 1
        return [self.ad_view(row) for row in self.ad_rows(user.id, project["id"])]

    def disconnect_ad(self, user: User, project_id: str, ad_id: str) -> None:
        """Forget one of the ad accounts of one of the user's projects, until its platform is connected again.

        Pipeboard has no call that disconnects an account (`pipeboard.py`), so
        it goes on listing this one while the sign-in stays there. The row
        stays as the mark that keeps a sync from bringing it back: the
        platform's id of the account, `forgotten`, with its name and currency
        cleared. The project no longer lists it; the agent is refused a call
        that names it (`ads_forgotten`), and its platform once the project has
        no other account of it. The figures kept of it (`ads_snapshots`),
        which name its campaigns, go; the log of what was changed on it stays.

        Raises:
            Refused: 404 for a project that is not the user's, or an ad account it has none of.
        """
        project = self.owned_project(user, project_id)
        row = next((row for row in self.ad_rows(user.id, project["id"]) if row["id"] == ad_id), None)
        if row is None:
            raise Refused(404, "No such ad account.")
        self.store.update(
            "ad_accounts",
            {"state": AD_FORGOTTEN, "name": "", "currency": "", "needs_reconnect": False,
             "updated_at": datetime.now(timezone.utc).isoformat()},
            id=f"eq.{row['id']}",
        )
        self.store.delete(
            "ads_snapshots", project_id=f"eq.{project['id']}", platform=f"eq.{row['platform']}", account=f"eq.{row['external_id']}"
        )

    def ads_reach(self, user: User, project_id: str, platform: str) -> str:
        """The Pipeboard user through which the agent reaches a platform for one of the user's projects.

        Raises:
            Refused: 400 for a platform Moody does not connect, 503 where ads are not for the user, 404 for a project that
                is not the user's, 409 where the project has no account of the platform connected.
        """
        self.require_ads(user, platform)
        project = self.owned_project(user, project_id)
        provider_user = self.ad_profile(project["id"])
        if provider_user is None or not any(row["platform"] == platform for row in self.ad_rows(user.id, project["id"])):
            raise Refused(
                409, f"No {pipeboard.TITLES[platform]} account is connected in this project. The person connects one in "
                "the Socials panel's Ads group."
            )
        return provider_user

    def ad_accounts(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The ad accounts connected in one of the user's projects, for its agent (`ad_view`); empty where none is.

        Raises:
            Refused: 503 where ads are not for the user, 404 for a project that is not the user's.
        """
        self.require_ads(user)
        return self.ads(user, project_id)

    def ads_forgotten(self, user: User, project_id: str, platform: str) -> list[str]:
        """The platform's ids of the accounts the person forgot in one of the user's projects, which its agent leaves alone.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        return [
            row["external_id"] for row in self.ad_records(user.id, project["id"])
            if row["platform"] == platform and row.get("state") == AD_FORGOTTEN
        ]

    def ads_tools(self, user: User, project_id: str, platform: str) -> list[dict[str, Any]]:
        """The tools of a platform's MCP server for a project: each one's name, one line on it, and whether it is read-only.

        Raises:
            Refused: as `ads_reach` does, and as `pipeboard_refusal` says.
        """
        provider_user = self.ads_reach(user, project_id, platform)
        try:
            return self.pipeboard.tools(provider_user, platform)
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    @staticmethod
    def ad_tool_name(tool: str) -> str:
        """A tool's name as the agent gave it, where it is one a server could have.

        Raises:
            Refused: 400 for one that is not.
        """
        if not isinstance(tool, str) or not pipeboard.TOOL_NAME.fullmatch(tool):
            raise Refused(400, "Name a tool as the platform's tools list it.")
        return tool

    def ads_schema(self, user: User, project_id: str, platform: str, tool: str) -> dict[str, Any]:
        """One tool of a platform's MCP server for a project: its description, what it takes, and whether it is read-only.

        Raises:
            Refused: 400 for a name no tool could have, 404 for a tool the server does not list, as `ads_reach`
                does, and as `pipeboard_refusal` says.
        """
        self.ad_tool_name(tool)
        provider_user = self.ads_reach(user, project_id, platform)
        try:
            return self.pipeboard.schema(provider_user, platform, tool)
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    def ads_read_only(self, user: User, project_id: str, platform: str, tool: str) -> bool:
        """Whether a tool of a platform's MCP server reads and changes nothing (`pipeboard.read_only`).

        Raises:
            Refused: as `ads_schema` does.
        """
        return bool(self.ads_schema(user, project_id, platform, tool)["read_only"])

    def ads_call(self, user: User, project_id: str, platform: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        """Run a tool of a platform's MCP server for a project's own Pipeboard user; its text and whether it failed.

        The user is the project's, read here, never one the caller names.
        Whether the call needed the person's approval is the caller's to have
        asked (`ads_read_only`).

        Raises:
            Refused: 400 for a name no tool could have or arguments that are not an object or weigh more than
                `AD_ARGUMENTS_MOST_BYTES`, as `ads_reach` does, and as `pipeboard_refusal` says.
        """
        self.ad_tool_name(tool)
        if not isinstance(arguments, dict):
            raise Refused(400, "A tool's arguments are an object.")
        if len(json.dumps(arguments, default=str)) > AD_ARGUMENTS_MOST_BYTES:
            raise Refused(400, f"A tool's arguments carry at most {AD_ARGUMENTS_MOST_BYTES // 1024} KiB.")
        provider_user = self.ads_reach(user, project_id, platform)
        try:
            return self.pipeboard.call(provider_user, platform, tool, arguments)
        except (PipeboardError, httpx.HTTPError) as error:
            raise self.pipeboard_refusal(error) from error

    # The ads plan, the figures read, and the log of changes (`ads_plan.py`). Like the list of ad accounts, all are read
    # for an owner whom ads are no longer for, who can write none

    def kept_ads_plan(self, user: User, project_id: str) -> dict[str, Any] | None:
        """The ads plan of one of the user's projects (`ads_plan.plan_view`), or nothing.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        rows = self.store.rows("ads_plans", project_id=f"eq.{project['id']}")
        return ads_plan.plan_view(rows[0] if rows else None)

    def set_ads_plan(self, user: User, project_id: str, given: dict[str, Any], by_agent: bool = False) -> dict[str, Any]:
        """Keep the ads plan of one of the user's projects, in place of any it had, and return it.

        `by_agent` says who reads a refusal: the agent, whose tool set the
        plan, or else the person, whose form did (`ads_plan.AdsError`).

        Raises:
            Refused: 503 where ads are not for the user, 404 for a project that is not the user's, 400 for a field
                missing or out of its range, named in the sentence.
        """
        self.require_ads(user)
        project = self.owned_project(user, project_id)
        try:
            plan = ads_plan.plan_of(given)
        except ads_plan.AdsError as error:
            raise Refused(400, str(error) if by_agent else error.person) from error
        kept = self.store.upsert("ads_plans", {"project_id": project["id"], **plan, "updated_at": now()}, "project_id")
        return ads_plan.plan_view(kept)

    def ads_overview(self, user: User, project_id: str) -> dict[str, Any]:
        """The ads of one of the user's projects as its page shows them (`ads_plan.overview`), from the database alone.

        Only the readings of accounts the project has connected count.

        Raises:
            Refused: 404 for a project that is not the user's.
        """
        project = self.owned_project(user, project_id)
        plan = self.kept_ads_plan(user, project["id"])
        accounts = self.ad_rows(user.id, project["id"])
        connected = {(row["platform"], row["external_id"]) for row in accounts}
        today = datetime.now(timezone.utc).date()
        readings = [
            row for row in self.store.rows(
                "ads_snapshots", select="id,read_at,platform,account,currency,since,until", project_id=f"eq.{project['id']}",
                order="read_at.desc", limit=str(ads_plan.READINGS_READ),
            )
            if (row["platform"], row["account"]) in connected
        ] if connected else []
        current, before = ads_plan.chosen(plan, readings, today)
        ids = ",".join(row["id"] for row in [*current, *before])
        whole = {row["id"]: row for row in self.store.rows("ads_snapshots", id=f"in.({ids})")} if ids else {}
        decisions, more = self.ads_decisions(user, project["id"], limit=ads_plan.DECISIONS_SHOWN)
        return ads_plan.overview(
            plan, [whole[row["id"]] for row in current if row["id"] in whole], [whole[row["id"]] for row in before if row["id"] in whole],
            decisions, more, today, accounts,
        )

    def ads_decisions(
        self, user: User, project_id: str, before: str | None = None, limit: int = ads_plan.DECISIONS_MOST
    ) -> tuple[list[dict[str, Any]], bool]:
        """The changes tried on the ads of one of the user's projects, newest first, and whether there are more past them.

        `before` is the id of the last one shown, for the page after it. Of
        decisions made at one time the higher id is first, on every page, so
        none is shown twice or skipped.

        Raises:
            Refused: 404 for a project that is not the user's, 400 for a `before` that is no decision of it or a `limit`
                out of range.
        """
        project = self.owned_project(user, project_id)
        if not 1 <= limit <= ads_plan.DECISIONS_MOST:
            raise Refused(400, f"limit: ask for 1 to {ads_plan.DECISIONS_MOST} decisions.")
        asked = {"project_id": f"eq.{project['id']}", "order": "at.desc,id.desc"}
        rows: list[dict[str, Any]] = []
        earlier = {}
        if before is not None:
            last = self.store.rows("ads_decisions", project_id=asked["project_id"], id=f"eq.{before}") if is_id(before) else []
            if not last:
                raise Refused(400, "before: give the id of a decision of this project.")
            rows = self.store.rows(
                "ads_decisions", at=f"eq.{last[0]['at']}", id=f"lt.{last[0]['id']}", limit=str(limit + 1), **asked
            )
            earlier = {"at": f"lt.{last[0]['at']}"}
        if len(rows) <= limit:
            rows += self.store.rows("ads_decisions", limit=str(limit + 1 - len(rows)), **earlier, **asked)
        return [ads_plan.decision_view(row) for row in rows[:limit]], len(rows) > limit

    def note_ads_decision(
        self, project_id: str, *, platform: str, account: str, tool: str, summary: str, change: str, detail: str, outcome: str,
        error: str, agent: str,
    ) -> None:
        """Log one change the agent tried on a project's ads: what it was, why, and what became of it (`ads_decisions`).

        Every change is the person's to approve, so `decided_by` is always
        `person`.
        """
        self.store.insert("ads_decisions", {
            "project_id": project_id, "at": now(), "platform": platform, "account": account, "tool": tool, "summary": summary,
            "change": change.replace("\0", "")[: ads_plan.CHANGE_MOST], "detail": detail.replace("\0", "")[: ads_plan.DETAIL_MOST], "decided_by": "person", "outcome": outcome,
            "error": error.replace("\0", "")[: ads_plan.ERROR_MOST], "agent": agent,
        })

    def keep_ads_reading(self, user: User, project_id: str, reading: dict[str, Any]) -> None:
        """Keep a reading of one of the user's ad accounts, as `ads_plan.reading_of` made it.

        Raises:
            Refused: 503 where ads are not for the user, 404 for a project that is not the user's.
        """
        self.require_ads(user)
        project = self.owned_project(user, project_id)
        self.store.insert("ads_snapshots", {"project_id": project["id"], "read_at": now(), **reading})
