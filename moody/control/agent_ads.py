# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The ads tool.

The agent reads and manages the project's Meta Ads and Google Ads accounts
(`tool_ads`, `pipeboard.py`): the ones the person connected in this project,
which the project's state lists (`ads_state`), each reached through the
project's own Pipeboard user, which `Sessions` reads from the project and never
from the model's words. A call that names an account the person disconnected is
refused (`ads_accounts`). The tool is offered only where the deployment has
Pipeboard's partner key and its ads are for the person (`Sessions.ads_open`,
`withheld_tools`). It follows the platform's own tools:
`tools` lists them, `describe` reads one, and `call` runs one. A call the
platform marks read-only runs unasked; every other call changes what the person
pays for, so it asks every time, and no "always" stands for it (`approved`,
`tool`'s `always`): its card names the platform, the account, the tool, each
figure of money in the arguments in the account's currency, and the arguments
(`ads_detail`), with the reason the agent gives for the change, without which
it is refused. What becomes of each change is logged (`ads_outcome`). The
tool also keeps the project's ads plan, which the person approves
(`ads_planned`), and the figures a platform answered in the turn, each checked
against that answer (`ads_recorded`, `ads_plan.py`). It is the one tool a
subagent has only where its definition writes the tool's name (`tool`'s
`by_name`): the ads specialist's does. The spend is billed by Meta or Google
to the person's own account; no call is charged in credits yet (`ads_charge`).
"""

from __future__ import annotations

import json
import re
from datetime import date, datetime, timezone
from typing import TYPE_CHECKING

import ads_plan
from service import Refused
from agent_base import OUTPUT_LIMIT, Result, first_line, log
from agent_tools import ADS_ACTIONS, ADS_CONNECT, ADS_PLATFORMS

if TYPE_CHECKING:
    from typing import Any, Iterator
    from agent_base import Turn

# Who bills the spend of each platform's ads, which is never Moody
ADS_BILLERS = {"meta": "Meta", "google": "Google"}
# Who settles an ads plan with the person, as a subagent that would set one is told
ADS_PLAN_MAIN = "The project's agent settles the plan with the person. Put the plan you would propose in your report."
# An argument whose name holds one of these words, with a number for its value, is money the approval card names
ADS_MONEY = re.compile(r"budget|bid|spend|cost|amount|price|cpa|cpc|cpm", re.IGNORECASE)
# The room an answer leaves for the id a read is cited by (`"read": "r1", `)
ADS_READ_ROOM = 40
# How much of an ads call's arguments the approval card repeats in full
ADS_ARGUMENTS_SHOWN = 600
# How much of one argument, by its name and its value, the plain line of an ads change repeats
ADS_ARGUMENT_SAID = 80


def ad_account_key(value: Any) -> str:
    """An ad account's id as compared, so `act_12` is `12` and Google's `123-456-7890` is `1234567890`.

    Lowercase letters and digits alone are kept, and Meta's `act` prefix is dropped.
    """
    return re.sub(r"[^0-9a-z]", "", str(value).lower()).removeprefix("act")


def scalars_in(value: Any) -> Iterator[Any]:
    """Every string and number a JSON value holds, at any depth."""
    if isinstance(value, dict):
        for item in value.values():
            yield from scalars_in(item)
    elif isinstance(value, list):
        for item in value:
            yield from scalars_in(item)
    elif isinstance(value, (str, int, float)) and not isinstance(value, bool):
        yield value


def ads_money(arguments: Any, path: str = "") -> list[tuple[str, int | float | str]]:
    """The figures of money an ads call's arguments hold: each by its path, where the name says money (`ADS_MONEY`).

    A value counts where it is a number, or a string of one, under a key
    such as `daily_budget`, `bid_amount`, `spend_cap`, or `cpc_bid_micros`,
    at any depth; a list's items are named by their index under the list's
    key, so a budget in a list of ad sets is found too. Each figure is kept
    as the arguments give it, so the card repeats what will be sent.
    """
    found: list[tuple[str, int | float | str]] = []
    items = arguments.items() if isinstance(arguments, dict) else enumerate(arguments) if isinstance(arguments, list) else ()
    for key, value in items:
        where = f"{path}[{key}]" if isinstance(key, int) else f"{path}.{key}" if path else str(key)
        if isinstance(value, (dict, list)):
            found += ads_money(value, where)
            continue
        if not ADS_MONEY.search(where.rsplit(".", 1)[-1]) or isinstance(value, bool):
            continue
        if isinstance(value, (int, float)) or (isinstance(value, str) and re.fullmatch(r"-?\d+(?:\.\d+)?", value.strip())):
            found.append((where, value))
    return found


def money_value(where: str, value: int | float | str, currency: str) -> str:
    """One figure of money without its name: as given, and in the account's currency.

    Google counts money in micros (millionths) wherever a field's name ends
    in `micros`, so such a figure is also said in whole units; any other is
    said as given, since a platform may count a budget in its currency's
    smallest unit (Meta's cents) and the tool's own schema says which.
    """
    given = str(value).strip()
    money = currency or "the account's currency"
    if where.lower().endswith("micros"):
        return f"{given} ({float(value) / 1_000_000:,.2f} {money})"
    return f"{given} ({money}, in the unit the tool takes)"


def money_said(where: str, value: int | float | str, currency: str) -> str:
    """One figure of money as the approval card says it, after its name (`money_value`)."""
    return f"{where} {money_value(where, value, currency)}"


def change_said(tool: str, account: dict[str, Any] | None, arguments: dict[str, Any]) -> str:
    """What an ads change does, in one plain line for the log: the tool, the account by its name, and each argument as `name: value`.

    It is made of the tool and the arguments alone, so the model has no
    words of its own in it. A figure of money is said as the card says it
    (`money_value`), a nested value by how much it holds and the money in it,
    and a long text is cut; the arguments whole are in the card's own text
    (`Agent.ads_detail`). A line past `ads_plan.CHANGE_MOST` is cut, and says so.
    """
    def line(value: Any) -> str:
        words = " ".join(str(value).split())
        return words if len(words) <= ADS_ARGUMENT_SAID else words[: ADS_ARGUMENT_SAID - 1].rstrip() + "…"

    currency = str((account or {}).get("currency") or "")
    said = []
    for name, value in arguments.items():
        money = ads_money({name: value})
        if isinstance(value, (dict, list)):
            unit = "field" if isinstance(value, dict) else "item"
            words = f"{len(value)} {unit}{'' if len(value) == 1 else 's'}"
            if money:
                words += f" ({', '.join(money_said(where, figure, currency) for where, figure in money)})"
        elif money:
            words = money_value(name, value, currency)
        else:
            words = line(value) if isinstance(value, str) else json.dumps(value)
        said.append(f"{line(name)}: {words}")
    where = line(account["name"] or account["external_id"]) if account else "an account the arguments name"
    whole = f"{line(tool)} on {where}" + (f". {'; '.join(said)}" if said else "")
    return whole if len(whole) <= ads_plan.CHANGE_MOST else whole[: ads_plan.CHANGE_MOST - 1].rstrip() + "…"


class AdsTools:
    """The project's ad accounts and its ads plan."""

    # Ads

    def ads_state(self, turn: Turn) -> list[str]:
        """The project state's lines of the project's ads: its accounts, each by platform, name, id, and currency, and its plan.

        A person ads are not for, and a project with neither account nor
        plan, are told nothing: the agent learns where accounts are connected from the
        `ads` tool's description and its refusals, and a turn of a project
        that advertises nothing is not told about ads.
        """
        if not turn.ads_open:
            return []
        accounts = self.sessions.ad_accounts(turn.user, turn.project_id)
        kept = self.sessions.kept_ads_plan(turn.user, turn.project_id)
        plan = [ads_plan.plan_line(kept, self.sessions.ads_overview(turn.user, turn.project_id)["read_at"])] if kept else []
        if not accounts:
            return plan
        listed = "; ".join(
            f"{ADS_PLATFORMS.get(one['platform'], one['platform'])}: {one['name'] or one['external_id']} ({one['external_id']}"
            + (f", {one['currency']}" if one.get("currency") else "")
            + (", needs reconnecting" if one.get("needs_reconnect") else "")
            + ")"
            for one in accounts
        )
        return [f"Ad accounts, which ads reads freely and changes only with the person's approval each time: {listed}",
                *(plan or ["Ads plan: none yet"])]

    def ads_accounts(self, turn: Turn, platform: str, given: Any = None) -> list[dict[str, Any]]:
        """The project's ad accounts on a platform that answer now, refusing where there are none.

        `given` is a call's arguments, refused where a value of theirs is the
        id of an account the person disconnected: the platform's sign-in still
        reaches it (`Sessions.disconnect_ad`), so nothing else would stop the
        call, and its card would name another account.

        Raises:
            Refused: 400 for a platform that is none of `ADS_PLATFORMS`, and 409 where the project has no
                account on it, or only ones that need reconnecting, each saying the person connects one in
                `ADS_CONNECT`, or where `given` names one the person disconnected; and as
                `Sessions.ad_accounts` does.
        """
        if platform not in ADS_PLATFORMS:
            raise Refused(400, f"`platform` is one of {', '.join(ADS_PLATFORMS)}.")
        title = ADS_PLATFORMS[platform]
        accounts = [one for one in self.sessions.ad_accounts(turn.user, turn.project_id) if one["platform"] == platform]
        if not accounts:
            raise Refused(409, f"No {title} account is connected to this project. Only the person connects one, in {ADS_CONNECT}.")
        answering = [one for one in accounts if not one.get("needs_reconnect")]
        if not answering:
            raise Refused(409, f"This project's {title} account needs reconnecting. Only the person reconnects it, in {ADS_CONNECT}.")
        named = {ad_account_key(value) for value in scalars_in(given)}
        if any(ad_account_key(one) in named for one in self.sessions.ads_forgotten(turn.user, turn.project_id, platform)):
            raise Refused(409, f"The person disconnected that {title} account from this project. Only they connect it again, in {ADS_CONNECT}.")
        return answering

    def ads_reads(self, turn: Turn, arguments: dict[str, Any]) -> bool:
        """Whether an `ads` call runs unasked: all but setting the plan, and a call of a tool that is not read-only.

        Whether a tool reads is the platform's word, read afresh for the call
        (`Sessions.ads_read_only`). A call missing its platform or its tool
        is let through, since the tool refuses it before anything is sent.

        Raises:
            Refused: as `ads_accounts` and `Sessions.ads_read_only` do, where the call can be told nothing.
        """
        if arguments.get("action") == "plan" and turn.ads_open:
            return arguments.get("plan") is None
        if arguments.get("action") != "call" or not turn.ads_open:
            return True
        platform, tool = str(arguments.get("platform") or ""), str(arguments.get("tool") or "").strip()
        if platform not in ADS_PLATFORMS or not tool:
            return True
        self.ads_accounts(turn, platform, arguments.get("arguments"))
        return bool(self.sessions.ads_read_only(turn.user, turn.project_id, platform, tool))

    def ads_asked(self, turn: Turn, arguments: dict[str, Any], agent_id: str | None) -> str:
        """What the person is asked of an `ads` call that does not only read: the plan it sets, or the change it makes.

        Raises:
            Refused: 409 for a plan a subagent would set, 400 for one with a field that cannot stand or a change
                without its reason, and as `Sessions.kept_ads_plan` does.
        """
        try:
            if arguments.get("action") == "plan":
                if agent_id:
                    raise Refused(409, ADS_PLAN_MAIN)
                return ads_plan.plan_card(ads_plan.plan_of(self.ads_planned(turn, arguments["plan"])))
            ads_plan.reason_of(arguments.get("reason"))
        except ads_plan.AdsError as error:
            raise Refused(400, str(error)) from error
        return self.ads_detail(turn, arguments)

    def ads_planned(self, turn: Turn, given: Any) -> dict[str, Any]:
        """The plan a call would set: the fields it gives over those the project's plan has.

        Raises:
            Refused: 400 for fields that are not an object, and as `Sessions.kept_ads_plan` does.
        """
        if not isinstance(given, dict):
            raise Refused(400, "`plan` is an object of the fields to set.")
        return {**(self.sessions.kept_ads_plan(turn.user, turn.project_id) or {}), **given}

    def ads_account(self, turn: Turn, platform: str, given: Any) -> dict[str, Any] | None:
        """The project's ad account an `ads` call is of: the one whose id its arguments hold, or the platform's only one.

        Nothing where the arguments hold the ids of several, or of none while
        the platform has several.
        """
        try:
            accounts = [one for one in self.sessions.ad_accounts(turn.user, turn.project_id) if one["platform"] == platform]
        except Refused:
            return None
        named = {ad_account_key(value) for value in scalars_in(given)} - {""}
        matched = [one for one in accounts if ad_account_key(one["external_id"]) in named]
        return matched[0] if len(matched) == 1 else accounts[0] if len(accounts) == 1 and not matched else None

    def ads_outcome(self, turn: Turn, arguments: dict[str, Any], outcome: str, error: str = "", agent_id: str | None = None) -> None:
        """Log what became of a change tried on an ad platform (`Sessions.note_ads_decision`).

        The row has the change's reason, its plain line (`change_said`), its
        card, and the subagent that asked.

        A log that cannot be written is the operator's to read of and never
        the call's failure: the change is made, or is not, all the same, and
        an agent told it failed might make it twice.
        """
        platform, given = str(arguments.get("platform") or ""), arguments.get("arguments")
        try:
            account, tool = self.ads_account(turn, platform, given), str(arguments.get("tool") or "").strip()
            self.sessions.note_ads_decision(
                turn.project_id, platform=platform, account=(account or {}).get("external_id", ""),
                tool=tool, summary=ads_plan.reason_of(arguments.get("reason")),
                change=change_said(tool, account, given if isinstance(given, dict) else {}),
                detail=self.ads_detail(turn, arguments), outcome=outcome, error=error, agent=self.subagent_name(turn, agent_id),
            )
        except Exception:
            log.warning("an ads change of project %s could not be logged as %s", turn.project_id, outcome, exc_info=True)

    def ads_detail(self, turn: Turn, arguments: dict[str, Any]) -> str:
        """What an `ads` change's approval tells the person: the platform, the account, the tool, the reason, the money, and the arguments.

        The account is `ads_account`'s, whose currency names every figure of
        money the arguments hold (`ads_money`, `money_said`). The arguments are repeated as given, up
        to `ADS_ARGUMENTS_SHOWN` characters, and the card ends on who bills
        the spend, which is never Moody.
        """
        platform = str(arguments.get("platform") or "")
        title, biller = ADS_PLATFORMS.get(platform, "the ad platform"), ADS_BILLERS.get(platform, "the platform")
        given = arguments.get("arguments") if isinstance(arguments.get("arguments"), dict) else {}
        account = self.ads_account(turn, platform, given)
        currency = str((account or {}).get("currency") or "")
        if account is None:
            where = f"{title}, on an account the arguments name"
        else:
            where = f"{title}, on the account {account['name'] or account['external_id']} ({account['external_id']}" + (
                f", {currency})" if currency else ")"
            )
        lines = [f"Changes {where}, with {str(arguments.get('tool') or 'a tool')}.", f"Reason: {ads_plan.reason_of(arguments.get('reason'))}"]
        money = ads_money(given)
        if money:
            lines.append("Money in it: " + "; ".join(money_said(path, value, currency) for path, value in money) + ".")
        shown = json.dumps(given, ensure_ascii=False)
        lines.append(f"Arguments: {shown if len(shown) <= ADS_ARGUMENTS_SHOWN else shown[:ADS_ARGUMENTS_SHOWN] + '… (cut)'}")
        lines.append(f"Any spend is billed by {biller} to your own ad account; you are asked again for every change.")
        return " ".join(lines)

    def ads_charge(self, turn: Turn, platform: str, tool: str) -> None:
        """Where an `ads` call that ran would be charged to the person's credits; nothing is charged yet.

        What a call of the ads platforms costs Moody, and what it costs the
        person, is the owner's decision still to make, so no call is priced:
        a charge, once decided, goes here, through `Turn.charged` under an item
        of its own, as `tool_treg_call` charges what treg answers, and `ads`
        joins `SPENDING_TOOLS` so a balance of nothing refuses it first.
        """
        del turn, platform, tool

    def tool_ads(
        self,
        turn: Turn,
        action: str,
        platform: str | None = None,
        tool: str | None = None,
        arguments: dict[str, Any] | None = None,
        reason: str | None = None,
        plan: dict[str, Any] | None = None,
        reading: dict[str, Any] | None = None,
    ) -> Result:
        """Run one request of the project's ad platforms through Pipeboard, as this project's Pipeboard user alone.

        `accounts` lists the project's connected ad accounts; `tools`, `describe`,
        and `call` reach the platform's MCP server for the project's own
        provider user, which `Sessions` names from the project the turn is of,
        never from the model's words, so no call reaches another project's
        accounts. Whether a call asked first is `approved`'s (`ads_reads`).
        What a call answers is the platform's text, bounded like every relay's
        (`OUTPUT_LIMIT`): an answer past it is cut, saying so, and the agent
        asks for less (fewer fields, a shorter range, a page). A platform's
        error is the call's failure, in its words. A read's answer is kept
        for the turn under the id it carries (`read`), which `record` cites
        (`ads_recorded`); a change is refused without its reason and logged
        with what became of it (`ads_outcome`). `plan` and `record` reach no
        platform.

        Raises:
            Refused: 503 where ads are not for the turn's person; 400 for an action, platform, or tool
                the request does not give; and as `ads_accounts` and the `Sessions` calls do.
        """
        if not turn.ads_open:
            raise Refused(503, "Ads are not configured on this deployment.")
        if action not in ADS_ACTIONS:
            raise Refused(400, f"`action` is one of {', '.join(ADS_ACTIONS)}.")
        if action == "accounts":
            accounts = self.sessions.ad_accounts(turn.user, turn.project_id)
            listed = [
                {key: one.get(key) for key in ("id", "platform", "external_id", "name", "currency", "needs_reconnect")}
                for one in accounts
            ]
            said: dict[str, Any] = {"accounts": listed}
            if not listed:
                said["connect"] = f"None is connected. Only the person connects one, in {ADS_CONNECT}."
            return Result(json.dumps(said)[:OUTPUT_LIMIT], f"{len(listed)} ad account{'s' if len(listed) != 1 else ''}")
        agent_id = getattr(turn.actor, "agent_id", None)
        if action == "plan":
            if plan is None:
                known = self.sessions.ads_overview(turn.user, turn.project_id)
                # What each change's card said is long, and is the person's to read again
                known["decisions"] = [{key: value for key, value in one.items() if key != "detail"} for one in known["decisions"]]
                del known["campaigns"]
                return Result(json.dumps(known)[:OUTPUT_LIMIT], "Read the ads plan")
            if agent_id:
                raise Refused(409, ADS_PLAN_MAIN)
            kept = self.sessions.set_ads_plan(turn.user, turn.project_id, self.ads_planned(turn, plan), by_agent=True)
            return Result(json.dumps({"plan": kept}), "Set the ads plan")
        platform = str(platform or "")
        answering = self.ads_accounts(turn, platform, arguments)
        if action == "record":
            return self.ads_recorded(turn, platform, answering, reading)
        title = ADS_PLATFORMS[platform]
        if action == "tools":
            tools = self.sessions.ads_tools(turn.user, turn.project_id, platform)
            listed = [
                {"name": one["name"], "about": first_line(str(one.get("description") or "")), "read_only": bool(one.get("read_only"))}
                for one in tools
            ]
            return Result(json.dumps({"platform": platform, "tools": listed})[:OUTPUT_LIMIT], f"{len(listed)} {title} tools")
        name = (tool or "").strip()
        if not name:
            raise Refused(400, f"`{action}` needs `tool`, a tool's name as `tools` lists it.")
        if action == "describe":
            schema = self.sessions.ads_schema(turn.user, turn.project_id, platform, name)
            return Result(json.dumps({"platform": platform, "tool": name, "schema": schema})[:OUTPUT_LIMIT], f"{title}: {name}")
        reads = bool(self.sessions.ads_read_only(turn.user, turn.project_id, platform, name))
        change = {"platform": platform, "tool": name, "arguments": arguments, "reason": reason}
        if not reads:
            try:
                ads_plan.reason_of(reason)
            except ads_plan.AdsError as error:
                raise Refused(400, str(error)) from error
        try:
            answered = self.sessions.ads_call(turn.user, turn.project_id, platform, name, arguments or {})
        except Refused as refused:
            if not reads:
                self.ads_outcome(turn, change, "failed", refused.message, agent_id)
            raise
        failed = bool(answered.get("is_error"))
        text = str(answered.get("text") or "")
        if not failed:
            self.ads_charge(turn, platform, name)
        if not reads:
            self.ads_outcome(turn, change, "failed" if failed else "done", text if failed else "", agent_id)
        facts: dict[str, Any] = {"platform": platform, "tool": name, "is_error": failed, "answer": text}
        said_text = json.dumps(facts, ensure_ascii=False)
        if len(said_text) > OUTPUT_LIMIT - ADS_READ_ROOM:
            facts["answer"] = text[: OUTPUT_LIMIT // 2] + (
                "… (cut: the answer is longer; ask for fewer fields, a shorter date range, or one page at a time)"
            )
            said_text = json.dumps(facts, ensure_ascii=False)
        if reads and not failed:
            account = self.ads_account(turn, platform, arguments) or {}
            asked = json.dumps(arguments or {}, ensure_ascii=False)
            facts = {"read": turn.ads_answers.add(ads_plan.Answer(platform, account.get("external_id", ""), asked, facts["answer"])), **facts}
            said_text = json.dumps(facts, ensure_ascii=False)
        return Result(said_text[:OUTPUT_LIMIT], f"{title}: {name}" + (" failed" if failed else ""), ok=not failed)

    def ads_recorded(self, turn: Turn, platform: str, accounts: list[dict[str, Any]], reading: Any) -> Result:
        """Keep one account's figures over one span, each checked against what the platform answered this turn (`ads_plan.reading_of`).

        It answers the span before, of as many days, whose reading is what
        these figures are compared with.

        Raises:
            Refused: 400 for a reading of no account that answers, or one `ads_plan.reading_of` refuses, and as
                `Sessions.keep_ads_reading` does.
        """
        if not isinstance(reading, dict):
            raise Refused(400, "`record` needs `reading`, the figures of one account over one span of days.")
        named = ad_account_key(reading.get("account"))
        account = next((one for one in accounts if ad_account_key(one["external_id"]) == named), None)
        if account is None:
            raise Refused(400, "account: name one of the project's ad accounts on this platform, by its id as `accounts` lists it.")
        try:
            kept = ads_plan.reading_of(
                reading, platform, turn.ads_answers, account["external_id"], str(account.get("currency") or ""), datetime.now(timezone.utc).date()
            )
        except ads_plan.AdsError as error:
            raise Refused(400, f"Nothing was kept. {error}") from error
        self.sessions.keep_ads_reading(turn.user, turn.project_id, kept)
        since, until = ads_plan.previous_span(date.fromisoformat(kept["since"]), date.fromisoformat(kept["until"]))
        said = {"kept": len(kept["campaigns"]), "totals": ads_plan.metrics(kept["campaigns"]), "currency": kept["currency"],
                "compared_with": {"since": since.isoformat(), "until": until.isoformat()}}
        return Result(json.dumps(said), f"Kept {ADS_PLATFORMS[platform]} figures, {kept['since']} to {kept['until']}")
