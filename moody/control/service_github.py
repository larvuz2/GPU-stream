# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The GitHub connection: the part of `Sessions` that holds its tokens and linked repositories (`github_client.py`)."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import TYPE_CHECKING

import httpx
from github_client import GitHubError, read_state, seal, sign_state, unseal
from service_base import Refused, now, with_query

if TYPE_CHECKING:
    from typing import Any
    from github_client import Grant
    from service_socials import User

# A turn not heard from for this long has lost its worker (`agent.py` beats every 20 seconds)
TURN_STALE_SECONDS = 120
# What the agent is handed when a repository is linked to the project (`introduce_repo`): the studio's note, not the
# person's words, which the page shows as a line saying the repository was linked
LINKED_NOTE = (
    "A note from the studio, not the person's words: they just linked the repository {repo} to this project. "
    "Take a quick look, its top level and its README with github_read (repo {repo}) and nothing more, then tell them in one or "
    "two short sentences what it is, and ask whether you should scan the whole project. Start no engine, save "
    "nothing, and show no card."
)
REPO_FULL_NAME = re.compile(r"[A-Za-z0-9-]{1,39}/[A-Za-z0-9._-]{1,100}")
# The most repositories one project links, which the database holds it to (`projects_github_repos_check`)
LINKED_REPO_LIMIT = 8
BRANCH_NAME = re.compile(r"[A-Za-z0-9._/-]{1,250}")
# A GitHub App user token with less than this left is refreshed before it is used
TOKEN_MARGIN_SECONDS = 300
# What a token handed to an engine that clones at its start has left at least: most of its eight hours
CLONE_TOKEN_SECONDS = 7 * 3600
# Repositories the picker lists at most, across every installation
REPO_LIMIT = 1000
# What GitHub's redirect after an installation says happened (`setup_action`)
INSTALL_ACTIONS = ("install", "update", "request")


@dataclass(frozen=True)
class Clone:
    """What an engine clones as it starts: a repository at a branch, with the user's token, under their name.

    The token is a GitHub App user token minted for this start; it reaches the machine only in
    the ephemeral Secret `environment` fills, and is left out of `repr` so no log shows it.
    """

    repo: str
    branch: str
    name: str
    email: str
    token: str = field(repr=False)

    def environment(self) -> dict[str, str]:
        """The variables the machine clones with, which the launcher passes in an ephemeral Secret."""
        return {
            "MOODY_GIT_TOKEN": self.token,
            "MOODY_GIT_REPO": self.repo,
            "MOODY_GIT_BRANCH": self.branch,
            "MOODY_GIT_NAME": self.name,
            "MOODY_GIT_EMAIL": self.email,
        }


class GitHubAccount:
    """An account's GitHub connection and the repositories its projects link."""

    # GitHub

    def github_connection(self, user_id: str) -> dict[str, Any] | None:
        """The user's GitHub connection, if they made one."""
        rows = self.store.rows("github_connections", user_id=f"eq.{user_id}")
        return rows[0] if rows else None

    @staticmethod
    def sealed_grant(secret: str, grant: Grant) -> dict[str, Any]:
        """A grant as a connection's row keeps it: each token sealed, and when each expires, from now."""
        moment = datetime.now(timezone.utc)

        def after(seconds: int | None) -> str | None:
            return (moment + timedelta(seconds=seconds)).isoformat() if seconds is not None else None

        return {
            "token_encrypted": seal(secret, grant.token),
            "refresh_token_encrypted": seal(secret, grant.refresh_token) if grant.refresh_token else None,
            "token_expires_at": after(grant.expires_in),
            "refresh_expires_at": after(grant.refresh_token_expires_in),
            "scope": grant.scope,
            "updated_at": moment.isoformat(),
        }

    def github_token(self, user_id: str, lasting: int = TOKEN_MARGIN_SECONDS) -> str | None:
        """The user's GitHub App user token, unsealed, good for at least `lasting` seconds more; nothing unconnected.

        A token closer to its expiry than that is refreshed first, and the new pair stored before
        the token is handed out. GitHub retires a refresh token once it is used, so a refresh that
        loses a race with another (two engines starting at once) reads the pair the other stored.
        A token that does not expire (the app's expiring tokens switched off) is used as it is.

        Raises:
            Refused: 409 where GitHub no longer takes the connection, which the user connects again;
                502 where GitHub did not answer the refresh.
        """
        connection = self.github_connection(user_id)
        token = unseal(self.config.secret_key, connection["token_encrypted"]) if connection else None
        if connection is None or token is None:
            return None
        expires = connection.get("token_expires_at")
        if not expires or (datetime.fromisoformat(expires) - datetime.now(timezone.utc)).total_seconds() >= lasting:
            return token
        sealed = connection.get("refresh_token_encrypted")
        refresh = unseal(self.config.secret_key, sealed) if sealed else None
        if refresh is None:
            raise Refused(409, "Moody's access to GitHub has expired. Connect GitHub again.")
        try:
            grant = self.github.refresh(self.config.github_app_client_id, self.config.github_app_client_secret, refresh)
        except GitHubError as error:
            again = self.github_connection(user_id)
            if again is not None and again["token_encrypted"] != connection["token_encrypted"]:
                renewed = unseal(self.config.secret_key, again["token_encrypted"])
                if renewed is not None:
                    return renewed
            if error.status in (400, 401):
                raise Refused(409, "GitHub no longer accepts this connection. Connect GitHub again.") from error
            raise Refused(502, f"GitHub did not renew Moody's access: {error.message}") from error
        except httpx.HTTPError as error:
            raise Refused(502, "GitHub did not answer. Try again in a moment.") from error
        self.store.update(
            "github_connections", self.sealed_grant(self.config.secret_key, grant), user_id=f"eq.{user_id}"
        )
        return grant.token

    def github_status(self, user: User) -> dict[str, Any]:
        """Whether GitHub can be connected, and the account the user connected."""
        connection = self.github_connection(user.id)
        status: dict[str, Any] = {"configured": self.config.github, "connected": connection is not None}
        if connection:
            status.update(login=connection["login"], avatar_url=connection["avatar_url"])
        return status

    def site_page(self, url: str) -> bool:
        """Whether a URL is a page of the site, the only place GitHub's callbacks send anyone back to.

        It has to be the site's address itself or continue it with a path,
        query, or fragment: a prefix alone would let `https://site.example.evil`
        through for a site at `https://site.example`.
        """
        site = self.config.site_url.rstrip("/")
        if not site or not url.startswith(site) or any(character in url for character in "\\\r\n\t "):
            return False
        return len(url) == len(site) or url[len(site)] in "/?#"

    def callback_url(self, api_url: str, flow: str = "github") -> str:
        """Where GitHub sends a user back to: this API's callback of the flow, which its app names too."""
        return f"{(self.config.api_url or api_url).rstrip('/')}/v1/{flow}/callback"

    def github_connect(self, user: User, return_to: str, api_url: str) -> str:
        """The address of the GitHub App's authorization page, where the user lets it act for them.

        Raises:
            Refused: 503 while no GitHub App is configured, 400 for a `return_to` that is not a page of the site.
        """
        if not self.config.github:
            raise Refused(503, "GitHub is not switched on yet.")
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        self.me(user)
        state = sign_state(self.config.secret_key, user.id, return_to)
        return self.github.authorize_url(self.config.github_app_client_id, self.callback_url(api_url), state)

    def github_install(self, user: User, return_to: str) -> str:
        """The address of the GitHub App's installation page, for a repository the picker does not list.

        There the user installs the app on their account or an organization, picking its
        repositories, or, in an organization that keeps installing to its owners, asks them to;
        the owner approves once for everyone. The state is signed as connecting's is, so where
        GitHub brings it back to the callback the user returns to the page they left.

        Raises:
            Refused: as `github_connect` does.
        """
        if not self.config.github:
            raise Refused(503, "GitHub is not switched on yet.")
        if not self.site_page(return_to):
            raise Refused(400, "return_to has to be a page of this site.")
        return self.github.install_url(
            self.config.github_app_slug, sign_state(self.config.secret_key, user.id, return_to)
        )

    def github_callback(self, code: str, state: str, error: str, api_url: str, setup_action: str = "") -> str:
        """Finish a connection GitHub sent a user back from, and return the page to send them on to.

        GitHub comes here from its authorization page, and from the app's installation page,
        since the app asks for the user's authorization during installation. The second does not
        always carry Moody's state: GitHub does not return a state when it starts the
        authorization itself, and an owner approving a member's request arrives from GitHub's own
        email. Without a state signed here nobody is known to connect, so such an arrival is sent
        to the studio with what happened (`setup_action`) and its code is never exchanged; the
        user who asked is already connected, and the installation's repositories reach their
        token as they are.

        A first connection goes on to the installation page where its account reaches no
        installation yet (`reaches_installation`): authorizing the app only says who the user is,
        and its token reaches no repository until the app is installed, so connecting and picking
        the repositories, all of them or some, are one trip to GitHub rather than two. The
        installation brings a new state back here, and the user lands on the page they left.

        Raises:
            Refused: 400 for a state this deployment did not sign, one that expired, or one naming a
                page off the site, outside an installation's return; then nothing is exchanged and
                no page is visited.
        """
        outcome = {"install": "installed", "update": "installed", "request": "requested"}.get(setup_action, "connected")
        payload = read_state(self.config.secret_key, state) if self.config.github else None
        if payload is None or not self.site_page(payload["r"]):
            if self.config.github and setup_action in INSTALL_ACTIONS and self.site_page(f"{self.config.site_url}/app/"):
                return with_query(f"{self.config.site_url.rstrip('/')}/app/", github=outcome)
            raise Refused(400, "This GitHub sign-in link is not valid. Start again from Moody.")
        if error or not code:
            return with_query(payload["r"], github=outcome if setup_action in INSTALL_ACTIONS and not error else "failed")
        try:
            grant = self.github.exchange(
                self.config.github_app_client_id, self.config.github_app_client_secret, code, self.callback_url(api_url)
            )
            account = self.github.user(grant.token)
        except (GitHubError, httpx.HTTPError):
            return with_query(payload["r"], github="failed")
        self.store.upsert(
            "github_connections",
            {
                "user_id": payload["u"],
                "login": account["login"],
                "github_id": account.get("id"),
                "name": account.get("name") or "",
                "avatar_url": account.get("avatar_url") or "",
                **self.sealed_grant(self.config.secret_key, grant),
            },
            on_conflict="user_id",
        )
        if setup_action not in INSTALL_ACTIONS and not self.reaches_installation(grant.token):
            return self.github.install_url(
                self.config.github_app_slug, sign_state(self.config.secret_key, payload["u"], payload["r"])
            )
        return with_query(payload["r"], github=outcome)

    def reaches_installation(self, token: str) -> bool:
        """Whether a GitHub App token reaches any of the app's installations; `True` where GitHub does not say."""
        try:
            return bool(self.github.installations(token, limit=1))
        except (GitHubError, httpx.HTTPError):
            return True

    def github_disconnect(self, user: User) -> dict[str, Any]:
        """Forget the user's GitHub connection and its tokens; returns what `GET /v1/github` now says.

        The authorization stays on GitHub, where the user revokes it in their settings; the Epic
        connection is its own (`epic_disconnect`).
        """
        self.store.delete("github_connections", user_id=f"eq.{user.id}")
        return self.github_status(user)

    def require_github(self, user_id: str, lasting: int = TOKEN_MARGIN_SECONDS) -> str:
        """The user's GitHub token, good for at least `lasting` seconds more (`github_token`).

        Raises:
            Refused: 503 while no GitHub App is configured, 409 where the user has not connected an account
                or has to connect it again, 502 where GitHub did not answer a refresh.
        """
        if not self.config.github:
            raise Refused(503, "GitHub is not switched on yet.")
        token = self.github_token(user_id, lasting)
        if not token:
            raise Refused(409, "Connect GitHub first.")
        return token

    @staticmethod
    def github_refusal(error: GitHubError) -> Refused:
        """What a refusal of GitHub's is to the user."""
        if error.status == 401:
            return Refused(409, "GitHub no longer accepts this connection. Connect GitHub again.")
        if error.status == 404:
            return Refused(
                404,
                "GitHub has no such repository or file, or Moody cannot reach it: its GitHub App is not installed "
                "there, or this account cannot read it.",
            )
        if error.status == 403 and "not accessible by integration" in error.message.lower():
            return Refused(
                409,
                "Moody's GitHub App may not do that in this repository: it is not installed there, the installation "
                "does not include this repository, or its owner has not yet accepted the app's permissions for pull "
                "requests and checks (GitHub's settings, Applications, Moody, Review request).",
            )
        if error.status in (403, 409, 422):
            return Refused(409, f"GitHub refused: {error.message}")
        return Refused(502, f"GitHub refused: {error.message}")

    def github_repos(self, user: User) -> list[dict[str, Any]]:
        """The repositories the user can pick: those of the GitHub App's installations they reach, newest first.

        A repository whose owner has not installed the app is not among them, which is what the
        studio's install link is for (`github_install`). At most `REPO_LIMIT` are listed.
        """
        token = self.require_github(user.id)
        found: dict[str, dict[str, Any]] = {}
        try:
            for installation in self.github.installations(token):
                left = REPO_LIMIT - len(found)
                if left <= 0:
                    break
                for repo in self.github.installation_repositories(token, installation["id"], left):
                    found.setdefault(repo["full_name"], repo)
        except GitHubError as error:
            raise self.github_refusal(error) from error
        except httpx.HTTPError as error:
            raise Refused(502, "GitHub did not answer. Try again in a moment.") from error
        repos = sorted(found.values(), key=lambda repo: repo.get("updated_at") or "", reverse=True)
        return [{key: repo.get(key) for key in ("full_name", "private", "html_url", "updated_at")} for repo in repos]

    def readable_repo(self, user: User, repo: str | None, branch: str | None = None) -> tuple[str, str | None]:
        """A repository the user's GitHub App token can read, as GitHub names it, and the branch asked for.

        Reading is enough to link: a developer whose team's game they can only read still asks the
        agent about its assets. Writing is checked where it happens, since the agent writes only to a
        branch of its own (`github_save`), which needs push access and says so when it has none.
        Moody's app cannot make a repository (it asks for no administration permission), so the
        studio sends the user to GitHub's own page for a new one.

        Raises:
            Refused: 400 for a malformed name or branch or none, 403 for a repository the account cannot
                read, 404 for one GitHub does not show this token or a branch it does not have, 409
                without a GitHub connection.
        """
        if not repo:
            raise Refused(400, "Name a repository as owner/name. To make a new one, create it on GitHub, then link it.")
        if not REPO_FULL_NAME.fullmatch(repo):
            raise Refused(400, "Name the repository as owner/name.")
        if branch is not None and not BRANCH_NAME.fullmatch(branch):
            raise Refused(400, "That is not a branch name.")
        token = self.require_github(user.id)
        try:
            found = self.github.repo(token, repo)
            if not found.get("permissions", {}).get("pull"):
                raise Refused(403, "This GitHub account cannot read that repository.")
            if branch is not None and self.github.head(token, found["full_name"], branch) is None:
                raise Refused(404, f"{found['full_name']} has no branch {branch}.")
        except GitHubError as error:
            raise self.github_refusal(error) from error
        return found["full_name"], branch

    def link_repo(
        self, user: User, project_id: str, repo: str | None = None, branch: str | None = None
    ) -> dict[str, Any]:
        """Add a repository the user can read (`readable_repo`) to their project's linked ones, at the end.

        Linking one already linked, in any letter case, changes nothing and asks GitHub nothing,
        except that the main repository (the first) is linked again with `branch`, which is the one an Unreal engine
        clones as it starts (none: its default branch); the agent's own branch is made from the
        default branch whatever this is. Only the main repository has such a branch, since a
        machine clones only it. A repository the project did not have before is introduced by
        the agent (`introduce_repo`). The list is written with its first as `github_repo`, which
        the database also keeps so (`20261206000000_linked_repos.sql`).

        Raises:
            Refused: what `readable_repo` refuses; 400 for a branch of a repository that is not the
                main one; 409 for a repository past `LINKED_REPO_LIMIT`.
        """
        project = self.owned_project(user, project_id)
        linked = list(project["github_repos"])
        if (repo or "").strip().lower() in [name.lower() for name in linked[1:]] and branch is None:
            return self.public_project(project)
        full_name, chosen = self.readable_repo(user, repo, branch)
        at = next((index for index, name in enumerate(linked) if name.lower() == full_name.lower()), len(linked))
        added = at == len(linked)
        if at > 0 and branch is not None:
            raise Refused(400, f"Only the main repository, {linked[0]}, has a branch an engine clones.")
        if added and len(linked) >= LINKED_REPO_LIMIT:
            raise Refused(409, f"A project links at most {LINKED_REPO_LIMIT} repositories. Unlink one first.")
        if not added and at > 0:
            return self.public_project(project)
        if added:
            linked.append(full_name)
        written = {"github_repos": linked, "github_repo": linked[0], "updated_at": now()}
        if at == 0:
            written["github_branch"] = chosen
        changed = self.store.update("projects", written, id=f"eq.{project['id']}")
        if added:
            self.introduce_repo(user, project["id"], full_name)
        return self.public_project(changed[0])

    def introduce_repo(self, user: User, project_id: str, repo: str) -> None:
        """Start the short turn in which the agent looks at a repository just linked and says what it is.

        The turn opens with the studio's note (`LINKED_NOTE`) as its message, which names the
        repository (`linked`, `moody_begin_linked_turn`), so the page shows a line saying it was
        linked rather than words the person wrote. The agent reads the repository's top level and
        README, answers in a sentence or two, and asks whether to scan the whole project, so the
        person learns what came in without asking and nothing long runs on their credits unasked.
        Linking a repository the project already has starts nothing.

        No turn starts while the agent is off or a turn of the project runs: the person is busy
        with the agent, and the next turn reads the link in the project's state. A turn that could
        not be started has said so in the log (`run_turn`). The link stands either way.
        """
        if not self.config.agent:
            return
        try:
            turn_id = self.store.rpc(
                "moody_begin_linked_turn",
                p_project=project_id,
                p_user=user.id,
                p_text=LINKED_NOTE.format(repo=repo),
                p_repo=repo,
                p_stale_seconds=TURN_STALE_SECONDS,
            )
        except Refused:
            return
        try:
            self.run_turn(project_id, turn_id)
        except Refused:
            return

    def unlink_repo(self, user: User, project_id: str, repo: str | None = None) -> dict[str, Any]:
        """Unlink `repo` from the user's project, or every repository without it; each stays as it is on GitHub.

        Unlinking the main repository makes the next one main, at its default branch. Unlinking
        one the project does not link, in any letter case, changes nothing.

        Raises:
            Refused: 400 for a name that is not `owner/name`.
        """
        project = self.owned_project(user, project_id)
        if repo is not None and not REPO_FULL_NAME.fullmatch(repo):
            raise Refused(400, "Name the repository as owner/name.")
        linked = project["github_repos"]
        kept = [name for name in linked if repo is not None and name.lower() != repo.lower()]
        if len(kept) == len(linked):
            return self.public_project(project)
        written = {"github_repos": kept, "github_repo": kept[0] if kept else None, "updated_at": now()}
        if not kept or kept[0] != linked[0]:
            written["github_branch"] = None
        changed = self.store.update("projects", written, id=f"eq.{project['id']}")
        return self.public_project(changed[0])

    def clone_for(self, session: dict[str, Any]) -> Clone | None:
        """For an Unreal start of a project linked to a repository, what its machine clones, with a fresh token.

        The machine clones the project's main repository (`github_repo`, the first it links).

        The token is the user's GitHub App token, refreshed where it has less than
        `CLONE_TOKEN_SECONDS` left, so the clone and the work after it have most of its eight
        hours; a later refresh (another start, an agent's call near expiry) retires it. The
        branch is the one the project chose, else the repository's default. The name and address
        commits carry are the user's GitHub name, else login, and their GitHub-provided noreply
        address (`<id>+<login>@users.noreply.github.com`). Without GitHub configured or connected
        there is nothing to clone with; where GitHub fails, the engine starts without the clone
        rather than not at all, and says why in the job's log.
        """
        if session.get("app") != "unreal" or not session.get("project_id") or not self.config.github:
            return None
        projects = self.store.rows("projects", id=f"eq.{session['project_id']}", user_id=f"eq.{session['user_id']}")
        repo = projects[0].get("github_repo") if projects else None
        connection = self.github_connection(session["user_id"]) if repo else None
        if not repo or connection is None:
            return None
        try:
            token = self.github_token(session["user_id"], CLONE_TOKEN_SECONDS)
            if token is None:
                return None
            branch = projects[0].get("github_branch") or self.github.repo(token, repo)["default_branch"]
        except (Refused, GitHubError, httpx.HTTPError) as error:
            print(f"session {session['id']}: starting without cloning {repo}: {getattr(error, 'message', error)}")
            return None
        login = connection["login"]
        address = f"{connection['github_id']}+{login}" if connection.get("github_id") else login
        return Clone(
            repo=repo,
            branch=branch,
            name=connection.get("name") or login,
            email=f"{address}@users.noreply.github.com",
            token=token,
        )
