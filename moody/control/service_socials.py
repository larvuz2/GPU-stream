# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Socials: the part of `Sessions` that connects, posts to, and disconnects them (`socials.py`, `uploadpost.py`)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING

import httpx
import schedule
import socials
from github_client import read_state, seal, sign_state, unseal
from socials import DiscordError, Webhook
import uploadpost
from uploadpost import UploadPostError
from service_base import Refused, Taken, is_id, log, with_query

if TYPE_CHECKING:
    from typing import Any
    from socials import Upload

# The most socials one project connects
MAX_SOCIALS = 20


@dataclass(frozen=True)
class User:
    """Who a request is for, as its credential named them, and the address it came from where a request carries one.

    `address` is the client's address as the API reads it
    (`guest.client_address`); it decides which network a new account's free
    credits count under (`Sessions.profile`), and is empty for a call that
    is not a person's request, such as a job's. `email_confirmed` is whether
    the auth server holds `email` confirmed for a signed-in person
    (`Store.user_of_token`), the only proof the account holds its inbox; it
    is false for every other reading (an API key's, a job's), which never
    learns it. `by_key` is whether the credential was an API key, which runs no
    agent on free credits (`Sessions.key_refused`).
    """

    id: str
    email: str
    address: str = ""
    email_confirmed: bool = False
    by_key: bool = False


class Socials:
    """The socials a project connects and what is posted to them."""

    # Socials: the places a project's agent posts to, each connected in that project alone (`socials.py`)

    @staticmethod
    def social_view(row: dict[str, Any]) -> dict[str, Any]:
        """A social as the page sees it: what it is called and where it opens, never its credential.

        A Discord social opens its channel; one of Upload-Post's opens the
        account's public profile, which follows from its handle as Upload-Post
        gave it (`uploadpost.profile_url`), and is shown without its `@`.
        """
        through = row["via"] == uploadpost.VIA
        return {
            "id": row["id"],
            "network": row["network"],
            "name": row["name"],
            "via": row["via"],
            # The server its channel is in, where Discord's page named it
            "server": row.get("guild_name") or None,
            "handle": (row.get("handle") or "").removeprefix("@") or None,
            "url": uploadpost.profile_url(row["network"], row.get("handle") or "")
            if through
            else socials.channel_url(row["guild_id"], row["channel_id"]),
            "needs_reconnect": bool(row.get("needs_reconnect")),
            "connected_at": row["created_at"],
            "last_posted_at": row.get("last_posted_at"),
        }

    def social_rows(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """The rows of a project's socials, oldest first; the account's id is matched too, so another's project has none."""
        return self.store.rows(
            "social_accounts", project_id=f"eq.{project_id}", user_id=f"eq.{user_id}", order="created_at.asc"
        )

    def socials(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The socials connected in one of the user's projects, oldest first (`social_view`).

        Raises:
            Refused: 404 as `owned_project` does.
        """
        project = self.owned_project(user, project_id)
        return [self.social_view(row) for row in self.social_rows(user.id, project["id"])]

    def social_row(self, user_id: str, project_id: str, social_id: str) -> dict[str, Any]:
        """The row of one of a project's socials.

        Raises:
            Refused: 404 where the project has none of that id, which is also what a social of another of the
                account's projects, or of another account, is to it.
        """
        rows = (
            self.store.rows("social_accounts", id=f"eq.{social_id}", project_id=f"eq.{project_id}", user_id=f"eq.{user_id}")
            if is_id(social_id) and is_id(project_id)
            else []
        )
        if not rows:
            raise Refused(404, "No such social.")
        return rows[0]

    def project_social(self, user: User, project_id: str, social_id: str) -> dict[str, Any]:
        """The row of one of the socials of one of the user's projects.

        Raises:
            Refused: 404 as `owned_project` does for the project, and as `social_row` does for the social.
        """
        project = self.owned_project(user, project_id)
        return self.social_row(user.id, project["id"], social_id)

    def social_room(self, user_id: str, project_id: str) -> list[dict[str, Any]]:
        """A project's socials, where it may connect one more.

        Raises:
            Refused: 409 where it has `MAX_SOCIALS` already.
        """
        rows = self.social_rows(user_id, project_id)
        if len(rows) >= MAX_SOCIALS:
            raise Refused(409, f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first.")
        return rows

    def require_social_way(self, way: str) -> None:
        """Refuse where this deployment cannot connect Discord this way (`Config.social_ways`).

        Raises:
            Refused: 503 where socials are off, or Discord's page is asked for without a Discord application.
        """
        ways = self.config.social_ways.get(socials.DISCORD, [])
        if not ways:
            raise Refused(503, "Socials are not switched on yet.")
        if way not in ways:
            raise Refused(503, "Connecting through Discord's page is not switched on here. Paste a webhook's address instead.")

    @staticmethod
    def social_name(given: str | None) -> str:
        """A name a person gave a social, its spaces collapsed; empty where they gave none.

        Raises:
            Refused: 400 for one longer than `socials.NAME_MOST` characters.
        """
        name = " ".join((given or "").split())
        if len(name) > socials.NAME_MOST:
            raise Refused(400, f"Name it in at most {socials.NAME_MOST} characters.")
        return name

    def keep_social(self, user_id: str, project_id: str, webhook: Webhook, via: str, name: str) -> dict[str, Any]:
        """Keep a webhook as one of a project's socials, its address sealed, and return its row.

        It is called what the person named it, else after the server its
        channel is in where Discord's page said, else after the webhook. The
        same webhook may be a social of another project too, each its own.

        Raises:
            Refused: 409 where the project has this webhook connected already, or `MAX_SOCIALS` socials.
        """
        rows = self.social_rows(user_id, project_id)
        same = next((row for row in rows if row["network"] == socials.DISCORD and row["external_id"] == webhook.id), None)
        if same is not None:
            raise Refused(409, f"This channel's webhook is connected already, as {same['name']}.")
        self.social_room(user_id, project_id)
        try:
            return self.store.insert(
                "social_accounts",
                {
                    "user_id": user_id,
                    "project_id": project_id,
                    "network": socials.DISCORD,
                    "name": name or " ".join((webhook.server or webhook.name).split())[: socials.NAME_MOST] or "Discord",
                    "via": via,
                    "external_id": webhook.id,
                    "channel_id": webhook.channel_id,
                    "guild_id": webhook.guild_id,
                    "guild_name": webhook.server,
                    "credential_encrypted": seal(self.config.secret_key, webhook.url, socials.CREDENTIAL),
                },
            )
        except Taken:
            raise Refused(409, "This channel's webhook is connected already.") from None

    def connect_discord_webhook(self, user: User, project_id: str, url: str, name: str | None = None) -> dict[str, Any]:
        """Connect to one of the user's projects the Discord channel of a webhook the person pasted, once Discord knows it.

        The address is taken only where it is a Discord webhook's, and is
        rebuilt on Discord's own API (`socials.webhook_address`), so nothing
        the person wrote is requested as it was written. The project is
        checked before Discord is asked anything.

        Raises:
            Refused: 400 for an address that is not a Discord webhook's or a name too long, 404 for a project
                that is not the user's or where Discord does not know the webhook, 409 as `keep_social` does, 502
                where Discord did not answer, 503 as `require_social_way` does.
        """
        self.require_social_way(socials.PASTED)
        found = socials.webhook_address(url)
        if found is None:
            raise Refused(
                400,
                "That is not a Discord webhook's address. In Discord, open the channel's settings, then Integrations, "
                "Webhooks, and Copy Webhook URL.",
            )
        chosen = self.social_name(name)
        self.me(user)
        project = self.owned_project(user, project_id)
        self.social_room(user.id, project["id"])
        try:
            webhook = self.discord.webhook(*found)
        except DiscordError as error:
            if error.status in (401, 404):
                raise Refused(404, "Discord does not know this webhook: it may have been deleted. Copy its address again.") from error
            raise Refused(502, f"Discord refused: {error.message}") from error
        except httpx.HTTPError as error:
            raise Refused(502, "Discord did not answer. Try again in a moment.") from error
        return self.social_view(self.keep_social(user.id, project["id"], webhook, socials.PASTED, chosen))

    def discord_connect(self, user: User, project_id: str, return_to: str, api_url: str) -> str:
        """The address of Discord's authorization page, where the person picks a channel for a project to post to.

        The project travels in the signed state, since Discord's callback is
        one address for every project (`discord_callback`).

        Raises:
            Refused: 503 as `require_social_way` does, 400 for a `return_to` that is not a page of the site, 404
                for a project that is not the user's, 409 where it has `MAX_SOCIALS` socials already.
        """
        self.require_social_way(socials.AUTHORIZED)
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        project = self.owned_project(user, project_id)
        self.social_room(user.id, project["id"])
        state = sign_state(self.config.secret_key, user.id, return_to, flow=socials.FLOW, project_id=project["id"])
        return socials.authorize_url(self.config.discord_client_id, self.callback_url(api_url, "socials/discord"), state)

    def discord_callback(self, code: str, state: str, error: str, api_url: str) -> str:
        """Keep the webhook Discord made in the channel the person picked, and return the page to send them on to.

        The state, signed by `discord_connect`, is what says whom the webhook
        is for and in which of their projects; the project is read again here,
        so one deleted meanwhile, or not the person's, gets nothing. A webhook
        Discord made that cannot be kept (the project is gone, reached its
        limit meanwhile, or the database refused the row) is deleted on
        Discord again, so the channel is not left with one nothing posts
        through.

        Raises:
            Refused: 400 for a state this deployment did not sign for Discord, one that expired, one naming no
                project, or one naming a page off the site; then nothing is exchanged and no page is visited.
        """
        ways = self.config.social_ways.get(socials.DISCORD, [])
        payload = read_state(self.config.secret_key, state, flow=socials.FLOW) if socials.AUTHORIZED in ways else None
        if payload is None or not self.site_page(payload["r"]) or not isinstance(payload.get("p"), str):
            raise Refused(400, "This Discord link is not valid. Start again from Moody.")
        if error or not code:
            return with_query(payload["r"], social="failed")
        try:
            webhook = self.discord.exchange(
                self.config.discord_client_id,
                self.config.discord_client_secret,
                code,
                self.callback_url(api_url, "socials/discord"),
            )
        except (DiscordError, httpx.HTTPError):
            return with_query(payload["r"], social="failed")
        try:
            project = self.owned_project(User(payload["u"], ""), payload["p"])
            row = self.keep_social(payload["u"], project["id"], webhook, socials.AUTHORIZED, "")
        except (Refused, httpx.HTTPError):
            self.forget_webhook(webhook)
            return with_query(payload["r"], social="failed")
        return with_query(payload["r"], social="connected", social_id=row["id"])

    def forget_webhook(self, webhook: Webhook) -> None:
        """Delete on Discord a webhook Moody made there, where Discord lets it; one left behind is logged."""
        try:
            self.discord.delete(webhook)
        except (DiscordError, httpx.HTTPError) as error:
            log.warning("Discord did not delete webhook %s in channel %s: %s", webhook.id, webhook.channel_id, error)

    def social_webhook(self, row: dict[str, Any]) -> Webhook:
        """The webhook a social posts through, its address unsealed.

        Raises:
            Refused: 409 where the address cannot be unsealed (the deployment's secret changed), which the person
                connects again.
        """
        url = unseal(self.config.secret_key, row["credential_encrypted"], socials.CREDENTIAL)
        found = socials.webhook_address(url) if url else None
        if found is None:
            raise Refused(409, f"Moody can no longer open {row['name']}. Disconnect it and connect the channel again.")
        return Webhook(found[0], found[1], row["name"], row["channel_id"], row["guild_id"])

    # Instagram, TikTok, YouTube, and X, through the project's Upload-Post profile (`uploadpost.py`)

    def require_upload_post(self, network: str) -> str:
        """The network, where this deployment connects it through Upload-Post.

        Raises:
            Refused: 400 for a network Moody does not connect through Upload-Post, 503 where the deployment has
                no Upload-Post key.
        """
        if network not in uploadpost.NETWORKS:
            raise Refused(400, f"Moody does not connect {network or 'that network'}.")
        if uploadpost.VIA not in self.config.social_ways.get(network, []):
            raise Refused(503, f"{uploadpost.TITLES[network]} is not switched on here yet.")
        return network

    @staticmethod
    def upload_post_refusal(error: UploadPostError | httpx.HTTPError) -> Refused:
        """What a refusal of Upload-Post's, or its silence, is to the person or the agent, in plain words.

        Its status is never the person's own: a 401 is the deployment's key,
        a 403 its plan (a network or a profile the plan does not include),
        and a 429 its rate, so each is said as what it is and none is a 500.
        X's own codes come first, whatever status carries them: its daily
        limit is a 429 that no retry today mends, and a post X did not
        confirm may be out already, so it is said to be checked on X rather
        than posted again; nothing here posts it again either.
        """
        if isinstance(error, httpx.HTTPError):
            return Refused(502, "Upload-Post did not answer. Try again in a moment.")
        if error.code == uploadpost.PROFILE_LIMIT:
            return Refused(
                409, "This deployment's Upload-Post plan has no profile left for another project. Ask its operator to "
                "upgrade it, or disconnect the accounts of a project that no longer posts there."
            )
        if error.code in uploadpost.X_DAILY_LIMIT:
            return Refused(429, "X's daily post limit is reached, so nothing was sent. Post it again after midnight UTC.")
        if error.code in uploadpost.X_UNKNOWN_OUTCOME:
            return Refused(
                502, "X did not confirm the post: it may or may not have gone out. Check the account on X before posting "
                "again, or it may appear twice."
            )
        if error.status == 401:
            return Refused(502, "Upload-Post refused this deployment's key. Ask its operator to check UPLOAD_POST_API_KEY.")
        if error.status == 403:
            return Refused(409, f"This deployment's Upload-Post plan does not allow it: {error.message}")
        if error.status == 429:
            return Refused(429, "Upload-Post asks for fewer requests just now. Try again in a minute.")
        if error.status in (400, 413, 422):
            return Refused(400, f"Upload-Post refused: {error.message}")
        return Refused(502, f"Upload-Post refused: {error.message}")

    def upload_post_connect(self, user: User, project_id: str, network: str, return_to: str) -> str:
        """The address of Upload-Post's page that connects one network's account to a project, made for 48 hours.

        The project's profile is made here the first time
        (`UploadPost.ensure_profile`), named from the project's id. The page
        returns the person to `return_to` with `social=returned` and the
        network, where the page syncs (`sync_socials`); the link carries no
        state of Moody's, since nothing is kept until the profile is read.

        Raises:
            Refused: 400 for a network not connected through Upload-Post or a `return_to` that is not a page of
                the site, 503 where the deployment has no Upload-Post key, 404 for a project that is not the user's,
                409 where it has `MAX_SOCIALS` socials or the plan has no profile left, and as
                `upload_post_refusal` says.
        """
        self.require_upload_post(network)
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        project = self.owned_project(user, project_id)
        rows = self.social_rows(user.id, project["id"])
        if len(rows) >= MAX_SOCIALS and not any(row["network"] == network for row in rows):
            raise Refused(409, f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first.")
        brand = self.catalog.data["brand"]
        title = uploadpost.TITLES[network]
        username = uploadpost.profile_name(project["id"])
        try:
            self.upload_post.ensure_profile(username, f"{brand}: {project['name']}"[: socials.NAME_MOST])
            return self.upload_post.connect_url(
                username,
                network,
                with_query(return_to, social="returned", network=network),
                f"Connect {title} to {brand}",
                f"Sign in to the {title} account {brand}'s project {project['name']} posts to.",
                f"Back to {brand}",
            )
        except (UploadPostError, httpx.HTTPError) as error:
            raise self.upload_post_refusal(error) from error

    def sync_socials(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """Match a project's Upload-Post socials to its Upload-Post profile, and list all its socials.

        An account newly connected on the profile becomes a social, called by
        its display name, else its handle, else the network's name; one
        already a social keeps the person's name for it and takes its handle
        and whether it needs reconnecting; one whose platform id changed (a
        different account signed in) is a new social in its place; and one no
        longer connected is forgotten. Discord's socials, and every other
        project's, are never touched. A new one past `MAX_SOCIALS` is left on
        the profile and not listed. Where Upload-Post is off here, only lists.

        Raises:
            Refused: 404 as `owned_project` does, and as `upload_post_refusal` says.
        """
        project = self.owned_project(user, project_id)
        offered = [network for network in uploadpost.NETWORKS if uploadpost.VIA in self.config.social_ways.get(network, [])]
        if offered:
            try:
                found = self.upload_post.accounts(uploadpost.profile_name(project["id"]))
            except (UploadPostError, httpx.HTTPError) as error:
                raise self.upload_post_refusal(error) from error
            rows = self.social_rows(user.id, project["id"])
            kept = {row["network"]: row for row in rows if row["via"] == uploadpost.VIA}
            room = MAX_SOCIALS - len(rows)
            for network in uploadpost.NETWORKS:
                row, account = kept.get(network), found.get(network)
                if row is not None and (account is None or account.external_id != row["external_id"]):
                    self.store.delete("social_accounts", id=f"eq.{row['id']}")
                    room += 1
                    row = None
                if account is None:
                    continue
                if row is not None:
                    if (row.get("handle") or "", bool(row.get("needs_reconnect"))) != (account.handle, account.needs_reconnect):
                        self.store.update(
                            "social_accounts",
                            {"handle": account.handle, "needs_reconnect": account.needs_reconnect,
                             "updated_at": datetime.now(timezone.utc).isoformat()},
                            id=f"eq.{row['id']}",
                        )
                elif room > 0:
                    self.keep_upload_post(user.id, project["id"], account)
                    room -= 1
        return [self.social_view(row) for row in self.social_rows(user.id, project["id"])]

    def keep_upload_post(self, user_id: str, project_id: str, account: uploadpost.Account) -> None:
        """Keep an account connected on a project's profile as one of its socials; one kept meanwhile stays as it is."""
        name = account.display_name or account.handle.removeprefix("@") or uploadpost.TITLES[account.network]
        try:
            self.store.insert(
                "social_accounts",
                {
                    "user_id": user_id,
                    "project_id": project_id,
                    "network": account.network,
                    "name": name[: socials.NAME_MOST],
                    "via": uploadpost.VIA,
                    "external_id": account.external_id,
                    "handle": account.handle,
                    "needs_reconnect": account.needs_reconnect,
                    "credential_encrypted": "",
                },
            )
        except Taken:
            pass

    def forget_profile(self, project_id: str) -> None:
        """Delete a project's Upload-Post profile where the deployment has Upload-Post; one left behind is logged."""
        if not self.config.upload_post_key:
            return
        try:
            self.upload_post.delete_profile(uploadpost.profile_name(project_id))
        except (UploadPostError, httpx.HTTPError) as error:
            log.warning("Upload-Post did not delete the profile of project %s: %s", project_id, error)

    def forget_upload_post_account(self, row: dict[str, Any]) -> None:
        """Disconnect a social's account from its project's Upload-Post profile; one Upload-Post keeps is logged."""
        try:
            self.upload_post.disconnect(uploadpost.profile_name(row["project_id"]), row["network"])
        except (UploadPostError, httpx.HTTPError) as error:
            log.warning("Upload-Post did not disconnect %s from project %s: %s", row["network"], row["project_id"], error)

    @staticmethod
    def check_upload_post(row: dict[str, Any], names: list[str], text: str, title: str, privacy: str) -> str:
        """Refuse a post an Upload-Post social cannot take, by its files' names; the kind of post it is (`uploadpost.check_post`).

        Raises:
            Refused: 409 for a social that needs reconnecting, 400 as `uploadpost.check_post` does.
        """
        if row.get("needs_reconnect"):
            raise Refused(
                409, f"{row['name']} on {uploadpost.TITLES[row['network']]} needs signing in again: reconnect it in the Socials panel."
            )
        try:
            return uploadpost.check_post(row["network"], names, text, title, privacy)
        except ValueError as wrong:
            raise Refused(400, str(wrong)) from None

    def post_upload_post(
        self, row: dict[str, Any], text: str, title: str, privacy: str, files: list[uploadpost.Upload]
    ) -> tuple[dict[str, Any], uploadpost.Published]:
        """Post through an Upload-Post social, and return its row as it now is and what came of the post.

        The profile posted to is the one of the project the social belongs
        to, never one a caller names.

        Raises:
            Refused: as `check_upload_post` does, and as `upload_post_refusal` says.
        """
        kind = self.check_upload_post(row, [one.name for one in files], text, title, privacy)
        fields = uploadpost.post_fields(row["network"], kind, text, title, privacy)
        try:
            published = self.upload_post.publish(uploadpost.profile_name(row["project_id"]), row["network"], files, fields, kind)
        except (UploadPostError, httpx.HTTPError) as error:
            raise self.upload_post_refusal(error) from error
        changed = self.store.update(
            "social_accounts", {"last_posted_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{row['id']}"
        )
        self.keep_post(row, published.url)
        return (changed[0] if changed else row), published

    def rename_social(self, user: User, project_id: str, social_id: str, name: str) -> dict[str, Any]:
        """Rename one of the socials of one of the user's projects.

        Raises:
            Refused: 404 as `project_social` does, 400 for an empty name or one too long.
        """
        row = self.project_social(user, project_id, social_id)
        chosen = self.social_name(name)
        if not chosen:
            raise Refused(400, "Give it a name.")
        changed = self.store.update(
            "social_accounts", {"name": chosen, "updated_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{row['id']}"
        )
        return self.social_view(changed[0] if changed else {**row, "name": chosen})

    @staticmethod
    def check_post(text: str, files: int) -> None:
        """Refuse a post Discord would: no words and no files, too many words, or too many files.

        Raises:
            Refused: 400, saying which.
        """
        if not text.strip() and files == 0:
            raise Refused(400, "A post needs words, files, or both.")
        if len(text) > socials.TEXT_MOST:
            raise Refused(400, f"A Discord post holds {socials.TEXT_MOST:,} characters; this has {len(text):,}. Shorten it.")
        if files > socials.FILES_MOST:
            raise Refused(400, f"A Discord post carries up to {socials.FILES_MOST} files; this has {files}.")

    def post_social(
        self, row: dict[str, Any], text: str, files: list[Upload], keep: bool = True
    ) -> tuple[dict[str, Any], str | None]:
        """Post through a social, and return its row as it now is and the post's link in Discord.

        Raises:
            Refused: 400 as `check_post` does; 409 where Discord no longer takes the webhook (deleted in the
                channel) or its address cannot be unsealed; 413 for files past the server's limit; 429 where the
                channel is posted to too fast; 502 for any other refusal, or no answer.
        """
        self.check_post(text, len(files))
        webhook = self.social_webhook(row)
        try:
            message = self.discord.post(webhook, text, files)
        except DiscordError as error:
            raise self.discord_refusal(row["name"], error) from error
        except httpx.HTTPError as error:
            raise Refused(502, "Discord did not answer. Try again in a moment.") from error
        changed = self.store.update(
            "social_accounts", {"last_posted_at": datetime.now(timezone.utc).isoformat()}, id=f"eq.{row['id']}"
        )
        channel = str(message.get("channel_id") or row["channel_id"])
        url = socials.message_url(row["guild_id"], channel, message["id"])
        if keep:
            self.keep_post(row, url)
        return (changed[0] if changed else row), url

    def keep_post(self, row: dict[str, Any], url: str | None) -> None:
        """Keep the link of a post with the scheduled run that made it, where the project's turn is one (`schedule.note_link`)."""
        if url:
            schedule.note_link(self, row["project_id"], {"kind": "post", "label": row["name"], "url": url, "network": row["network"]})

    @staticmethod
    def discord_refusal(name: str, error: DiscordError) -> Refused:
        """What a refusal of a post by Discord is to the person, or to the agent."""
        if error.status in (401, 404):
            return Refused(
                409, f"Discord no longer takes {name}'s webhook: it was deleted in the channel. Disconnect it and connect again."
            )
        if error.status == 413:
            return Refused(
                413, "Discord refused the files as too large for this server (20 MiB a file without boosts). Post a lighter export."
            )
        if error.status == 429:
            return Refused(429, "Discord asks for slower posts to this channel. Try again in a moment.")
        if error.status == 400:
            return Refused(400, f"Discord refused the post: {error.message}")
        return Refused(502, f"Discord refused: {error.message}")

    def test_social(self, user: User, project_id: str, social_id: str) -> dict[str, Any]:
        """Post one line through a social that says it is connected, naming its project; returns it and the message's link.

        Raises:
            Refused: 404 as `project_social` does, 400 for an Upload-Post social, where a post is
                public, and as `post_social` does.
        """
        project = self.owned_project(user, project_id)
        row = self.social_row(user.id, project["id"], social_id)
        if row["via"] == uploadpost.VIA:
            raise Refused(
                400, f"A test post on {uploadpost.TITLES[row['network']]} would be public, so there is none. Ask the agent to post there."
            )
        brand = self.catalog.data["brand"]
        line = f"Connected to {brand}. What the project {project['name']} posts will appear here."
        posted, url = self.post_social(row, line, [], keep=False)
        return {"social": self.social_view(posted), "url": url}

    def forget_social_webhook(self, row: dict[str, Any]) -> None:
        """Delete on Discord the webhook of a social, where Moody made it there; one it cannot unseal is logged and left.

        A webhook the person pasted stays in the channel's settings, where they
        made it and may use it for more than Moody. One Moody made stays too
        while another social still posts through it, as one added to another
        of the person's projects does (`add_socials_from_elsewhere`): the
        last of them to go deletes it.
        """
        if row["via"] != socials.AUTHORIZED:
            return
        if self.store.rows(
            "social_accounts", network=f"eq.{socials.DISCORD}", external_id=f"eq.{row['external_id']}", id=f"neq.{row['id']}"
        ):
            return
        try:
            self.forget_webhook(self.social_webhook(row))
        except Refused:
            log.warning("Social %s could not be unsealed; its webhook stays on Discord", row["id"])

    def disconnect_social(self, user: User, project_id: str, social_id: str) -> None:
        """Forget one of the socials of one of the user's projects, and what Moody made for it elsewhere.

        A webhook Moody made on Discord is deleted there, and an account of
        Upload-Post's networks is disconnected from the project's
        Upload-Post profile; either is best effort, and the social is
        forgotten all the same.

        Raises:
            Refused: 404 as `project_social` does.
        """
        row = self.project_social(user, project_id, social_id)
        if row["via"] == uploadpost.VIA:
            self.forget_upload_post_account(row)
        self.forget_social_webhook(row)
        self.store.delete("social_accounts", id=f"eq.{row['id']}")

    # Socials the person connected in their other projects, offered to a project that has none of them yet

    def opens_social(self, row: dict[str, Any]) -> bool:
        """Whether a Discord social's address still unseals, which one sealed before the deployment's secret changed does not."""
        try:
            self.social_webhook(row)
        except Refused:
            return False
        return True

    def social_offer(self, row: dict[str, Any], here: list[dict[str, Any]]) -> dict[str, Any] | None:
        """What one of the person's socials of another project is to a project with `here`, or nothing where it is no offer.

        A Discord channel is added as it is (`"way": "copy"`). An account of
        Upload-Post's networks is signed in to on its own project's profile
        alone (`uploadpost.py`), so it is offered to be signed in to here
        (`"way": "sign-in"`), and not where this project has an account of
        that network already, which its profile holds one of. None is
        offered that cannot work: a network this deployment does not connect,
        an account its network asks to sign in to again, or a channel whose
        address no longer unseals. The offer carries what the project's own
        list shows of a social, never its credential or its channel's address.
        """
        network = row["network"]
        hosted = row["via"] == uploadpost.VIA
        ways = self.config.social_ways.get(network, [])
        if hosted:
            if uploadpost.VIA not in ways or row.get("needs_reconnect") or any(one["network"] == network for one in here):
                return None
        elif not ways or not self.opens_social(row):
            return None
        return {
            "id": row["id"],
            "network": network,
            "name": row["name"],
            "via": row["via"],
            "server": row.get("guild_name") or None,
            "handle": (row.get("handle") or "").removeprefix("@") or None,
            "way": "sign-in" if hosted else "copy",
        }

    def social_offers(self, user: User, project_id: str) -> list[dict[str, Any]]:
        """The socials the person connected in their other projects that one of their projects has not, newest first.

        Each channel or account is offered once, from the project it was
        connected in last, and only where it can work here (`social_offer`).
        Only the person's own socials are read, so another account's are never
        offered.

        Raises:
            Refused: 404 as `owned_project` does.
        """
        project = self.owned_project(user, project_id)
        here = self.social_rows(user.id, project["id"])
        held = {(row["network"], row["external_id"]) for row in here}
        rows = self.store.rows(
            "social_accounts", user_id=f"eq.{user.id}", project_id=f"neq.{project['id']}", order="created_at.desc"
        )
        offers: list[dict[str, Any]] = []
        for row in rows:
            key = (row["network"], row["external_id"])
            if key in held:
                continue
            offer = self.social_offer(row, here)
            if offer is not None:
                held.add(key)
                offers.append(offer)
        return offers

    def add_socials_from_elsewhere(self, user: User, project_id: str, ids: list[str]) -> dict[str, Any]:
        """Add to one of the person's projects Discord channels they connected in their other projects, in one request.

        Each is a social of this project as one connected here is: its name,
        its channel and server, and how it was connected, its address sealed
        afresh. A webhook Moody made on Discord's page stays on Discord while
        any social posts through it (`forget_social_webhook`), so the copy
        keeps posting when the one it came from is disconnected or its project
        deleted. One the project has already is answered as added, so asking
        twice adds nothing twice. Nothing is added unless all of them can be.

        Returns:
            The project's socials as they now are (`social_view`), and the ids among them of those asked for.

        Raises:
            Refused: 400 for none asked for, or more than `MAX_SOCIALS`; 404 as `owned_project` does, and for an id
                that is none of the person's socials; 409 for an account of Upload-Post's networks, which is signed
                in to for each project, for a channel whose address no longer unseals, and past `MAX_SOCIALS`; 503 as
                `require_social_way` does.
        """
        wanted = list(dict.fromkeys(ids))
        if not wanted:
            raise Refused(400, "Name at least one social to add.")
        if len(wanted) > MAX_SOCIALS:
            raise Refused(400, f"A project connects up to {MAX_SOCIALS} socials.")
        self.me(user)
        project = self.owned_project(user, project_id)
        sources = (
            self.store.rows("social_accounts", id=f"in.({','.join(wanted)})", user_id=f"eq.{user.id}")
            if all(is_id(one) for one in wanted)
            else []
        )
        if len(sources) != len(wanted):
            raise Refused(404, "No such social.")
        here = self.social_rows(user.id, project["id"])
        held = {(row["network"], row["external_id"]) for row in here}
        copies: list[tuple[dict[str, Any], Webhook]] = []
        for source in sources:
            if (source["network"], source["external_id"]) in held:
                continue
            if source["via"] == uploadpost.VIA:
                title = uploadpost.TITLES[source["network"]]
                raise Refused(409, f"{source['name']} on {title} signs in for each project. Connect it here with {title}.")
            self.require_social_way(socials.PASTED)
            copies.append((source, self.social_webhook(source)))
        if len(here) + len(copies) > MAX_SOCIALS:
            raise Refused(409, f"A project connects up to {MAX_SOCIALS} socials. Disconnect one first.")
        for source, webhook in copies:
            try:
                self.store.insert(
                    "social_accounts",
                    {
                        "user_id": user.id,
                        "project_id": project["id"],
                        "network": socials.DISCORD,
                        "name": source["name"],
                        "via": source["via"],
                        "external_id": source["external_id"],
                        "channel_id": source["channel_id"],
                        "guild_id": source["guild_id"],
                        "guild_name": source.get("guild_name") or "",
                        "credential_encrypted": seal(self.config.secret_key, webhook.url, socials.CREDENTIAL),
                    },
                )
            except Taken:
                # Added meanwhile, as from another tab: it is the project's all the same
                continue
        rows = self.social_rows(user.id, project["id"])
        kept = {(row["network"], row["external_id"]): row["id"] for row in rows}
        added = [kept[key] for key in ((one["network"], one["external_id"]) for one in sources) if key in kept]
        return {"socials": [self.social_view(row) for row in rows], "added": added}
