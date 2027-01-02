# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The GitHub tools and the social posting tool.

A project's repository may be a whole team's, shared by everyone who works on
the game, so the agent reads it freely and writes only to a branch of its own
(`tool_github_save`): `moody/`, two words picked from the project's id, and
the id's first eight characters (`github_client.agent_branch`), made from the
default branch's head the first time a file is saved. The id is what makes
the branch this project's:
teammates who each link a project named after the game to the same repository
get a branch each, and a branch someone else made never ends in this
project's id, so the agent never writes to one. It is also how the branch is
found again (`own_branch`), since the project keeps no record of it: by the
id it ends in, whatever the project is called now. Nothing the agent does
writes to the default branch.

Its work reaches the default branch the way an outside contributor's does: a
pull request from its branch, opened when the person asks (`tool_github_pr`),
whose CI the agent reads (`tool_github_checks`), and merged only when the
person says so, every check on its head has passed, and that head is still
the one they looked at (`tool_github_merge`). Opening and merging each wait
for the person's approval, since one notifies the repository's people and the
other changes what the whole team has, and only the agent itself, which can
ask the person, may do either. After a merge the agent's branch is deleted, so
its next save starts a fresh one from the default branch rather than carrying
merged history into a second pull request.

A project may link several repositories; the first is its main one. Every
GitHub tool takes `repo`, one of them, and acts on the main one without it
(`repository`), which reads the links afresh so a repository the person just
unlinked is not reached. The agent's branch has the same name in each
repository it saves to, and its pull request, its checks, and its merge are
each read from that one repository and nothing kept across them, so a head
commit the person agreed to in one repository can only merge that
repository's pull request.

The agent posts work to the project's socials (`tool_social_post`, `socials.py`,
`uploadpost.py`): a Discord channel, or an Instagram, TikTok, YouTube, or X
account, the person connected in this project, which the project's state lists
by id, network, and name each turn; a social connected in another of their
projects is never listed, named, or posted to here. A post is seen by everyone in
the channel, in the person's name, so it waits for the person's approval as a
pull request does, unless they answered "always" for the project, which is what
a routine that posts each day runs on; only the agent itself, which can ask the
person, may post. The approval is no way of asking: the tool's description and
the state's line tell the agent to post only when the person asks for a post,
and that files the person asks to be sent or shown go to the conversation
(`preview`), because a post the person did not ask for reaches everyone in the
channel the moment they answer "always" once. Its files come from the library or the project's folder as a
connector call's do (`treg_uploads`), read whole up to what one post carries
(`socials.UPLOAD_MOST_BYTES` for Discord, `uploadpost.UPLOAD_MOST_BYTES` for
the others, whose files are checked by name first).
"""

from __future__ import annotations

import json
import shlex
from pathlib import PurePosixPath
from urllib.parse import quote
from typing import TYPE_CHECKING

from github_client import BRANCH_PREFIX, GitHubError, agent_branch
import repository_save
from service import WORKSPACE as WORKSPACE_ID, Refused
import socials
import uploadpost
from agent_base import WORKSPACE, Result, TurnStopped, folder_path, project_folder, readable_size, repository_path
from agent_tools import EXEC_SECONDS

if TYPE_CHECKING:
    from typing import Any
    from agent_base import Turn

# The networks a social may be of, by the names a person knows them by
NETWORK_TITLES = {socials.DISCORD: "Discord", **uploadpost.TITLES}
READ_LIMIT = 100000
# How often a call that waits for the person's approval looks for their answer
# How many names of the nearest folder a read that found nothing lists
NOT_FOUND_LISTED = 40
# The agent's branches in a repository: this, the project's name as a slug, and the start of its id
# How a file Git LFS keeps begins in the repository: its pointer, not the file
LFS_POINTER = b"version https://git-lfs.github.com/spec/"


def pull_verdict(state: str, pull: dict[str, Any], counts: dict[str, int], total: int) -> str:
    """What a pull request's state and checks come to, in a phrase the agent passes on.

    `counts` holds how many checks `passed`, `failed`, are `pending`, and were `skipped`, of `total`.
    """
    if state != "open":
        return state
    if counts["failed"]:
        return f"{counts['failed']} of {total} checks failed"
    if counts["pending"]:
        return f"{counts['pending']} of {total} checks still running"
    if pull.get("mergeable") is False:
        return f"every check passed, but it conflicts with {pull['base']['ref']}"
    return "every check passed" if total else "no checks run on this repository"


class GitHubTools:
    """Where other people see the work: the linked repositories with their pull requests, and posts to socials."""

    # GitHub

    def repository(self, turn: Turn, repo: str | None = None) -> tuple[str, str]:
        """The linked repository a GitHub tool acts in, as the project names it, and the token that reaches it.

        Without `repo` it is the project's main repository, the first it links. The links are read
        from the database at each call, so a repository the person unlinked during the turn is not
        reached; the token is the person's own, so nothing their GitHub connection cannot reach is.
        A call that names none is refused where the main repository is no longer the one the turn
        began with: what the person was shown, an approval's title above all, named that one
        (`title`), and the call must not land in another.

        Raises:
            Refused: 409 where the person has not connected GitHub or linked the project, or the main
                repository changed during the turn and none is named; 400 for a `repo` the project
                does not link, with the ones it does.
        """
        token = self.sessions.require_github(turn.user.id)
        rows = self.store.rows("projects", id=f"eq.{turn.project_id}")
        linked = rows[0]["github_repos"] if rows else []
        if not linked:
            raise Refused(409, "This project is not linked to a GitHub repository; the person links one in the Environment panel.")
        if repo is None:
            if turn.project["github_repos"][:1] != linked[:1]:
                raise Refused(409, f"The project's main repository changed during this turn. Name the one you mean with repo: {', '.join(linked)}.")
            return token, linked[0]
        found = next((name for name in linked if name.lower() == repo.strip().lower()), None)
        if found is None:
            raise Refused(400, f"{repo} is not linked to this project. Its repositories: {', '.join(linked)}.")
        return token, found

    def own_branch(self, turn: Turn, token: str, repo: str) -> str | None:
        """The agent's branch in a linked repository, if it made one there: its own name, else one that ends in the id.

        The second is a branch made before the agent's branches were named by
        their two words (`agent_branch`), which the project keeps working on.
        """
        suffix = f"-{turn.project_id[:8]}"
        branches = [branch for branch in self.sessions.github.branches_under(token, repo, BRANCH_PREFIX) if branch.endswith(suffix)]
        named = agent_branch(turn.project_id)
        return named if named in branches else next(iter(branches), None)

    def tool_github_save(
        self, turn: Turn, path: str, message: str, content: str | None = None, repo: str | None = None, **source: str
    ) -> Result:
        """Commit a text (`content`), or a file or folder of the workspace (`from`, in `source`), to the agent's branch.

        `from` is a Python keyword, so it arrives among `source`, where nothing
        else is taken. Both ways write only the agent's own branch, made from
        the default branch, never a workflow (`repository_save.forbidden`);
        `from` is listed, bounded, and committed as `repository_save` says.

        Raises:
            Refused: as `repository` does; 400 for both or neither of `content` and `from`, an input the tool does
                not have, or no file named; 403 without push access or for a path never written; 409 for a
                repository with no commit; and as `saved_from_workspace` does.
        """
        given = source.pop("from", None)
        if source or (content is None) == (given is None):
            raise Refused(400, "Give exactly one of content (a text) and from (a file or folder in the project's folder).")
        token, repo = self.repository(turn, repo)
        where = "" if given is not None and path.strip() in (".", "/") else repository_path(path)
        if content is not None and not where:
            raise Refused(400, "Name the file to save.")
        if repository_save.forbidden(where):
            raise Refused(403, f"The agent never writes workflows or .git, so {where} was not saved.")
        github = self.sessions.github
        found = github.repo(token, repo)
        if not found.get("permissions", {}).get("push"):
            raise Refused(
                403,
                f"This GitHub account cannot push to {repo}, so the agent cannot keep a branch of its own there and "
                "saved nothing. Reading the repository still works; to save, the repository's owner gives this "
                "account write access.",
            )
        base = found["default_branch"]
        branch = self.own_branch(turn, token, repo)
        made = branch is None
        head = github.head(token, repo, base if branch is None else branch) if made or given is not None else None
        if made and head is None:
            raise Refused(409, f"{repo} has no commit on {base} to branch from yet.")
        branch = branch or agent_branch(turn.project_id)
        message = message.strip() or f"Update {where or 'the files'}"
        if given is not None:
            return self.saved_from_workspace(turn, token, found, branch, made, str(head), given, where, message)
        if made:
            github.create_branch(token, repo, branch, str(head))
        commit = github.save(token, repo, where, content, message, branch)
        compare = f"{found['html_url']}/compare/{quote(base)}...{quote(branch)}?expand=1"
        return Result(
            json.dumps(
                {
                    "repo": repo,
                    "branch": branch,
                    "branch_made_now": made,
                    "default_branch": base,
                    "path": where,
                    "commit": commit.get("html_url"),
                    "compare": compare,
                    "note": f"Saved on {branch}, not on {base}, which is unchanged. Tell the person the branch. When "
                    f"they want it reviewed or brought into {base}, open a pull request with github_pr.",
                }
            ),
            f"Committed {where} to {branch}" + (", a new branch" if made else ""),
        )

    def saved_from_workspace(
        self, turn: Turn, token: str, found: dict[str, Any], branch: str, made: bool, head: str, given: str, where: str,
        message: str,
    ) -> Result:
        """`github_save` with `from`: the file or folder at `given` in the project's folder, saved at `where`, as one commit.

        The workspace is reached as `artifact`'s `path` reaches it
        (`page_on_workspace`): the path is held to the project's folder
        (`folder_path`), then listed there, links resolved.

        Raises:
            Refused: as `folder_path` and `engine_sandbox` do, and with what `repository_save.Unsaved` says.
            TurnStopped: The turn ended while files were being sent; nothing is committed.
        """
        repo, base = found["full_name"], found["default_branch"]
        folder = project_folder(turn.project_id)
        inside = folder_path(given, folder)
        _, sandbox = self.engine_sandbox(turn, WORKSPACE_ID)
        status, output = self.sessions.launcher.exec(sandbox, repository_save.command(folder, inside), turn.within(EXEC_SECONDS))
        if status != 0:
            raise RuntimeError(f"the listing stopped with status {status}: {output[-500:]}")

        def read(file: repository_save.Local) -> bytes:
            try:
                return self.sessions.launcher.read_file(sandbox, f"{folder}/{file.source}", file.size)
            except ValueError:
                raise Refused(409, f"Nothing was saved: {file.source} grew while it was being saved. Save again.") from None

        def alive() -> None:
            if not turn.alive():
                raise TurnStopped()

        try:
            files, single, left = repository_save.parsed(output, inside, where, readable_size)
            saved = repository_save.save(
                self.sessions.github, token, repo, branch=branch, made=made, head=head, files=files, where=where,
                single=single, message=message, read=read, alive=alive,
            )
        except repository_save.Unsaved as error:
            raise Refused(error.status, error.message) from None
        answer: dict[str, Any] = {
            "repo": repo,
            "branch": branch,
            "branch_made_now": made and saved.commit is not None,
            "default_branch": base,
            "path": where or ".",
            "files_saved": saved.changed,
            "files_unchanged": saved.unchanged,
        }
        if saved.commit is None:
            answer["note"] = "Nothing differs from what is there, so no commit was made."
            summary = f"{where or 'The folder'} is already saved"
        else:
            answer["commit"] = saved.commit.get("html_url")
            answer["compare"] = f"{found['html_url']}/compare/{quote(base)}...{quote(branch)}?expand=1"
            answer["note"] = (
                f"Saved on {branch}, not on {base}, which is unchanged. Tell the person the branch. When they want it "
                f"reviewed or brought into {base}, open a pull request with github_pr."
            )
            summary = f"Committed {saved.changed} file{'s' * (saved.changed != 1)} to {branch}" + (", a new branch" if made else "")
        if saved.gone:
            answer["still_in_repository_not_in_folder"] = saved.gone[: repository_save.GONE_NAMES]
            answer["still_in_repository_count"] = len(saved.gone)
        if left:
            answer["left_out"] = left
        return Result(json.dumps(answer), summary[:200])

    def tool_github_read(self, turn: Turn, path: str, ref: str = "default", repo: str | None = None) -> Result:
        token, repo = self.repository(turn, repo)
        where = repository_path(path)
        branch = None
        if ref == "agent":
            branch = self.own_branch(turn, token, repo)
            if branch is None:
                raise Refused(404, f"The agent has no branch in {repo} yet: nothing has been saved there.")
        try:
            found = self.sessions.github.read(token, repo, where, ref=branch)
        except GitHubError as error:
            if error.status != 404:
                raise
            raise Refused(404, self.not_found(token, repo, where, branch, error)) from None
        side = f" on {branch}" if branch else ""
        if "entries" in found:
            return Result(
                "\n".join(found["entries"]) or "(empty)", f"{len(found['entries'])} entries in {where or repo}{side}"
            )
        text = found["text"]
        return Result(text if len(text) <= READ_LIMIT else text[:READ_LIMIT] + "\n[cut]", f"{len(text)} characters{side}")

    def not_found(self, token: str, repo: str, where: str, branch: str | None, error: GitHubError) -> str:
        """Why GitHub found nothing to read, as far as it tells, and what to do next.

        A read that GitHub answers with 404 is one of a repository out of
        reach, a branch that is gone, or a path that is not there, and each
        is asked for in turn. A missing path is answered with the listing of
        the nearest folder of it that is there, so the next call can name one.

        Raises:
            GitHubError: where GitHub fails these further questions with anything but a 404.
        """
        github = self.sessions.github
        try:
            github.repo(token, repo)
        except GitHubError as refused:
            if refused.status != 404:
                raise
            return (f"Moody cannot reach {repo}: its GitHub App is not installed there, this account cannot read it, or "
                    "it was renamed or removed (GitHub answers the same for each). Ask the person to check the app's "
                    "access to it, or to link the repository again in the Environment panel.")
        if branch and github.head(token, repo, branch) is None:
            return f"{repo} has no branch {branch}. Read with ref default."
        if "empty" in error.message.lower():
            return f"{repo} is empty: nothing has been committed to it yet."
        side = f"the branch {branch}" if branch else "the default branch"
        parent = where
        while parent:
            parent = parent.rpartition("/")[0]
            try:
                listed = github.read(token, repo, parent, ref=branch)
            except GitHubError as missing:
                if missing.status != 404:
                    raise
                continue
            if "entries" in listed:
                shown = ", ".join(listed["entries"][:NOT_FOUND_LISTED]) or "nothing"
                more = f", and {len(listed['entries']) - NOT_FOUND_LISTED} more" if len(listed["entries"]) > NOT_FOUND_LISTED else ""
                return f"No {where} on {side} of {repo}. {parent or 'Its top'} holds: {shown}{more}."
        return f"No {where or 'files'} on {side} of {repo}."

    def tool_github_import(self, turn: Turn, path: str, save_to: dict[str, Any], repo: str | None = None) -> Result:
        """Keep a file of the repository's default branch as the newest media of a library entry (`github_import`).

        The entry is held to being one before GitHub is asked (`keeping_in`), the file is read whole up to
        `Config.library_file_limit_bytes` (`GitHub.raw`), and it is stored as a file an engine made is
        (`kept`). A file Git LFS keeps is in the repository as a pointer, which is refused rather than kept.

        Raises:
            Refused: as `repository` and `keeping_in` do; 400 for no path or a folder, 413 for a file over the limit,
                409 for a file Git LFS keeps.
        """
        token, repo = self.repository(turn, repo)
        where = repository_path(path)
        if not where:
            raise Refused(400, "Name the file in the repository to bring in.")
        entry = self.keeping_in(turn, save_to)
        limit = self.sessions.config.library_file_limit_bytes
        try:
            data = self.sessions.github.raw(token, repo, where, limit)
        except GitHubError as error:
            if error.status == 413:
                raise Refused(413, f"{where} is over the {readable_size(limit)} the library keeps from a repository.") from None
            if error.status == 400:
                raise Refused(400, error.message) from None
            raise
        if data.startswith(LFS_POINTER):
            raise Refused(
                409,
                f"{where} is kept in Git LFS, which this does not fetch: the repository holds a pointer to it. The person "
                "can attach the file to a message, or an engine that cloned the repository with Git LFS has it.",
            )
        return self.kept(turn, where, data, save_to, entry)

    def agent_pull(self, turn: Turn, token: str, repo: str, state: str) -> tuple[str, dict[str, Any] | None]:
        """The agent's branch and its newest pull request in `state` (`open` or `all`), with what a listing leaves out.

        Raises:
            Refused: 409 where the agent has no branch yet, so nothing of it can be in a pull request.
        """
        branch = self.own_branch(turn, token, repo)
        if branch is None:
            raise Refused(409, f"The agent has no branch in {repo} yet: nothing has been saved there to review.")
        found = self.sessions.github.pulls(token, repo, branch, state=state)
        return branch, (self.sessions.github.pull(token, repo, found[0]["number"]) if found else None)

    def tool_github_pr(self, turn: Turn, title: str, body: str, repo: str | None = None) -> Result:
        token, repo = self.repository(turn, repo)
        branch, pull = self.agent_pull(turn, token, repo, "open")
        github = self.sessions.github
        made = pull is None
        if pull is None:
            base = github.repo(token, repo)["default_branch"]
            site = self.sessions.config.site_url.rstrip("/")
            footer = f"\n\n---\n_Opened by the agent of a [Moody]({site}) project._" if site else ""
            pull = github.open_pull(token, repo, branch, base, title.strip() or f"Work from {branch}", body.strip() + footer)
        return Result(
            json.dumps(
                {
                    "repo": repo,
                    "number": pull["number"],
                    "url": pull["html_url"],
                    "head": pull["head"]["sha"],
                    "base": pull["base"]["ref"],
                    "branch": branch,
                    "opened_now": made,
                    "note": "Give the person the link. The repository's checks run on it: read them with github_pr.checks. "
                    "Merge only when the person tells you to.",
                }
            ),
            f"{'Opened' if made else 'Found the open'} pull request #{pull['number']} from {branch} in {repo}",
        )

    def tool_github_checks(self, turn: Turn, repo: str | None = None) -> Result:
        token, repo = self.repository(turn, repo)
        branch, pull = self.agent_pull(turn, token, repo, "all")
        if pull is None:
            return Result(
                json.dumps({"repo": repo, "branch": branch, "pull_request": None, "note": "No pull request from the agent's "
                            "branch yet: open one with github_pr when the person asks."}),
                f"No pull request from {branch} in {repo} yet",
            )
        state = "merged" if pull.get("merged") else pull["state"]
        checks = self.sessions.github.checks(token, repo, pull["head"]["sha"]) if state == "open" else []
        counts = {name: sum(check["state"] == name for check in checks) for name in ("passed", "failed", "pending", "skipped")}
        verdict = pull_verdict(state, pull, counts, len(checks))
        return Result(
            json.dumps(
                {
                    "repo": repo,
                    "number": pull["number"],
                    "url": pull["html_url"],
                    "state": state,
                    "head": pull["head"]["sha"],
                    "mergeable_state": pull.get("mergeable_state"),
                    "checks": checks,
                    "verdict": verdict,
                }
            ),
            f"{repo}#{pull['number']}: {verdict}",
        )

    def tool_github_merge(self, turn: Turn, head: str, repo: str | None = None) -> Result:
        token, repo = self.repository(turn, repo)
        branch, pull = self.agent_pull(turn, token, repo, "open")
        if pull is None:
            raise Refused(409, "There is no open pull request from the agent's branch to merge.")
        if pull["head"]["sha"] != head.strip():
            raise Refused(
                409,
                f"Pull request #{pull['number']} has moved on since: its head is now {pull['head']['sha'][:7]}. Read it "
                "again with github_pr.checks and ask the person before merging.",
            )
        if pull.get("draft"):
            raise Refused(409, f"Pull request #{pull['number']} is a draft; it is marked ready on GitHub first.")
        if pull.get("mergeable") is False:
            raise Refused(409, f"Pull request #{pull['number']} conflicts with {pull['base']['ref']}; GitHub cannot merge it as it is.")
        github = self.sessions.github
        checks = github.checks(token, repo, head)
        waiting = [check["name"] for check in checks if check["state"] in ("failed", "pending")]
        if waiting:
            raise Refused(
                409,
                f"Not merged: these checks have not passed yet: {', '.join(waiting)}. A pull request is merged only once "
                "every check passed.",
            )
        merged = github.merge(token, repo, pull["number"], head, github.repo(token, repo))
        kept = True
        try:
            github.delete_branch(token, repo, branch)
        except GitHubError:
            kept = False
        return Result(
            json.dumps(
                {
                    "repo": repo,
                    "number": pull["number"],
                    "url": pull["html_url"],
                    "merge_commit": merged.get("sha"),
                    "method": merged.get("method"),
                    "base": pull["base"]["ref"],
                    "branch_deleted": kept,
                    "note": f"Merged into {pull['base']['ref']}. Tell the person the pull request and the merge commit. "
                    + ("The agent's branch was deleted: the next save starts a new one from the default branch."
                       if kept else f"{branch} could not be deleted; the person deletes it on GitHub."),
                }
            ),
            f"Merged pull request #{pull['number']} into {pull['base']['ref']} of {repo}",
        )

    # Socials

    def socials_state(self, turn: Turn) -> str:
        """The project state's line of the project's socials: each by id, network, and name, or how one is connected.

        Where an X account is among them, the line says X takes text alone,
        as Discord does, where Upload-Post's other networks need a file.
        """
        if not self.sessions.config.social_ways:
            return "Socials: not configured on this deployment"
        connected = self.project_socials(turn)
        if not connected:
            return "Socials: none connected; the person connects one with the + of the Socials panel"
        listed = "; ".join(
            f"{one['id']} ({NETWORK_TITLES[one['network']]}: {one['name']}{', needs reconnecting' if one['needs_reconnect'] else ''})"
            for one in connected
        )
        when = "only when the person asks for a post (files to send or show them go to preview)"
        alone = "; X takes text alone" if any(one["network"] == uploadpost.X for one in connected) else ""
        return f"Socials, which social_post posts to {when}: {listed}{alone}"

    def project_socials(self, turn: Turn) -> list[dict[str, Any]]:
        """The socials connected in the turn's project, oldest first, as the page lists them (`Sessions.social_view`)."""
        rows = self.sessions.social_rows(turn.user.id, turn.project["id"])
        return [self.sessions.social_view(row) for row in rows]

    @staticmethod
    def secrets_state(turn: Turn) -> str:
        """The project state's line of the account's secrets: their names alone, as the turn began, and how each is used."""
        if not turn.secret_names:
            return "Secrets: none; the person adds one in Settings, Secrets, by a name you can tell them"
        return (
            "Secrets the person keeps (names only; http_request takes {{secret:NAME}}, and your commands have each as "
            f"a variable of its name): {', '.join(turn.secret_names)}"
        )

    def social_title(self, turn: Turn, social_id: str) -> str:
        """What a post's title calls its social: its handle or name and its network, or "a social" for an id that is none of the project's."""
        try:
            row = self.sessions.social_row(turn.user.id, turn.project["id"], social_id)
        except Refused:
            return "a social"
        handle = (row.get("handle") or "").removeprefix("@")
        return f"{'@' + handle if handle else row['name']} on {NETWORK_TITLES[row['network']]}"

    def tool_social_post(
        self,
        turn: Turn,
        social: str,
        text: str = "",
        files: list[dict[str, Any]] | None = None,
        title: str = "",
        privacy: str = "public",
    ) -> Result:
        """Post to one of the project's socials, with files from the library or the project's folder.

        The social is read afresh, and only among the turn's project's, so one
        the person disconnected during the turn, or one connected in another
        of their projects, is not posted to. A Discord post is checked against
        what Discord takes (`Sessions.check_post`) before any file is read and
        goes through its webhook (`Sessions.post_social`); an Instagram,
        TikTok, YouTube, or X post through the project's Upload-Post profile
        (`social_post_upload_post`).

        Raises:
            Refused: 404 for an id that is none of the project's socials, naming those that are; and as
                `check_post`, `treg_uploads`, `scheduled_claim`, and `post_social` do.
        """
        given = files or []
        row = self.social_ready(turn, social, text, given, title, privacy)
        if row["via"] == uploadpost.VIA:
            return self.social_post_upload_post(turn, row, text, given, title, privacy)
        named = [{**one, "field": f"files[{index}]"} for index, one in enumerate(given)]
        uploads = self.treg_uploads(turn, named, socials.UPLOAD_MOST_BYTES)
        self.scheduled_claim(turn, row["id"])
        posted, url = self.sessions.post_social(
            row, text, [socials.Upload(one.name, one.data, one.media_type) for one in uploads]
        )
        said = {"posted_to": posted["name"], "network": posted["network"], "url": url, "files": [one.name for one in uploads]}
        return Result(json.dumps(said), f"Posted to {posted['name']}")

    def social_ready(
        self,
        turn: Turn,
        social: str,
        text: str = "",
        files: list[dict[str, Any]] | None = None,
        title: str = "",
        privacy: str = "public",
    ) -> dict[str, Any]:
        """The social a post goes to, once the post is one it can take, reading no file and sending nothing.

        It is asked before the person is (`approved`), so they are never asked
        to approve a post whose social, words, or named files would then be
        refused, and again where the post
        is made, since what it names may have changed while they answered.

        Raises:
            Refused: 404 for an id that is none of the project's socials, naming those that are; and as
                `check_post`, `check_upload_post`, and `social_file_name` do.
        """
        try:
            row = self.sessions.social_row(turn.user.id, turn.project["id"], social)
        except Refused as missing:
            connected = ", ".join(f"{one['id']} ({one['name']})" for one in self.project_socials(turn))
            raise Refused(404, f"No social of this project has the id {social}; connected: {connected or 'none'}.") from missing
        given = files or []
        names = [self.social_file_name(turn, one) for one in given]
        if row["via"] == uploadpost.VIA:
            self.sessions.check_upload_post(row, names, text, title, privacy)
        else:
            self.sessions.check_post(text, len(given))
        return row

    def social_post_upload_post(
        self, turn: Turn, row: dict[str, Any], text: str, given: list[dict[str, Any]], title: str, privacy: str
    ) -> Result:
        """Post to an Instagram, TikTok, YouTube, or X social through the project's Upload-Post profile.

        A social that needs reconnecting, and files or text the network does
        not take (`Sessions.check_upload_post`: an X post's mix of files, its
        fifth image, or its 281st character), are refused before any file is
        read, and an X post may carry no file at all; the files are then read whole up to
        `uploadpost.UPLOAD_MOST_BYTES`. A post Upload-Post is still publishing
        when the tool stops waiting is reported as accepted, with its request
        id, which is no failure.

        Raises:
            Refused: as `Sessions.check_upload_post`, `Sessions.post_upload_post`, `social_file_name`, and
                `treg_uploads` do.
        """
        network = row["network"]
        named = [{**one, "field": f"files[{index}]"} for index, one in enumerate(given)]
        uploads = self.treg_uploads(turn, named, uploadpost.UPLOAD_MOST_BYTES)
        self.scheduled_claim(turn, row["id"])
        posted, published = self.sessions.post_upload_post(
            row, text, title, privacy, [uploadpost.Upload(one.name, one.data, one.media_type) for one in uploads]
        )
        said: dict[str, Any] = {"posted_to": posted["name"], "network": network, "url": published.url,
                                "files": [one.name for one in uploads]}
        where = f"{posted['name']} on {NETWORK_TITLES[network]}"
        if published.pending:
            said |= {"status": "publishing", "request_id": published.request_id,
                     "note": f"{NETWORK_TITLES[network]} accepted the post and is still publishing it; it appears there once done."}
            return Result(json.dumps(said), f"Sent to {where}, still publishing")
        return Result(json.dumps(said), f"Posted to {where}")

    def social_file_name(self, turn: Turn, given: dict[str, Any]) -> str:
        """The name of a file a post names, without reading it: a library entry's media's, or the path's last part.

        Raises:
            Refused: 400 for a file that names neither a tag nor an engine and a path, or an entry without that
                media; and as `assets_by_tags` does.
        """
        if given.get("tag"):
            (row,) = self.sessions.assets_by_tags(turn.project, [str(given["tag"])])
            wanted = str(given.get("name") or "").strip()
            media = row["media"]
            item = next((m for m in media if m["name"] == wanted), None) if wanted else (media[0] if media else None)
            if item is None:
                names = ", ".join(m["name"] for m in media) or "none"
                raise Refused(400, f"{row['tag']} has no media{f' named {wanted}' if wanted else ''}; its media: {names}.")
            return str(item["name"])
        if given.get("engine_id") and given.get("path"):
            return PurePosixPath(str(given["path"])).name
        raise Refused(400, "Each file needs a library tag, or an engine_id and a path on it.")

    # Scheduled tasks (`schedule.py`)

    def call_written(self, turn: Turn, message: str, name: str, arguments: dict[str, Any]) -> None:
        """Keep the `create` calls of `schedule` of each reply of the agent's, before the reply's calls are asked about."""
        if name == "schedule" and arguments.get("action") == "create":
            turn.step_creates.setdefault(message, []).append(arguments)

    def agent_branch_in_clone(self, turn: Turn, sandbox: str, uproject: str) -> str | None:
        """Put the clone a `.uproject` is in on the agent's branch, made from where it stands; returns the branch.

        Nothing is committed or pushed: the branch is the clone's, so what the editor upgrades when
        it saves stays off the branch the developer cloned. A project outside any clone (a new one
        from a template) has no branch, and nothing.

        A branch made where the clone stands, or one already there, is made current by naming it
        HEAD (`git symbolic-ref`), which is all `git switch -c` does to the files: nothing is checked
        out, so the clone's thousands of assets on the Volume are not each looked at again. Only an
        agent's branch that points elsewhere is switched to, comparing files by size and time alone.

        Raises:
            Refused: 409 where the clone cannot switch, such as to an existing branch it has changes against.
        """
        branch = agent_branch(turn.project_id)
        # The machine may name a project by its path in the workspace rather than from the root
        folder = shlex.quote(str((PurePosixPath(WORKSPACE) / uproject).parent))
        quoted = shlex.quote(branch)
        script = "\n".join(
            [
                "set -e",
                f"cd {folder}",
                "git rev-parse --is-inside-work-tree >/dev/null 2>&1 || exit 0",
                f'if [ "$(git branch --show-current)" != {quoted} ]; then',
                f"  if ! git rev-parse -q --verify refs/heads/{quoted} >/dev/null; then",
                f"    git branch {quoted} && git symbolic-ref HEAD refs/heads/{quoted}",
                f'  elif [ "$(git rev-parse refs/heads/{quoted})" = "$(git rev-parse HEAD)" ]; then',
                f"    git symbolic-ref HEAD refs/heads/{quoted}",
                "  else",
                f"    git -c core.checkStat=minimal switch -q {quoted}",
                "  fi",
                "fi",
                'echo "branch=$(git branch --show-current)"',
            ]
        )
        status, output = self.sessions.launcher.exec(sandbox, script, EXEC_SECONDS)
        if status != 0:
            raise Refused(409, f"The clone could not be put on {branch}, so nothing was opened: {output.strip()[-500:]}")
        return next((line[len("branch=") :] for line in output.splitlines() if line.startswith("branch=")), None)
