# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The service's `Launcher` over the real thing: Modal Sandboxes through `addons/modal/sandbox.py`.

The Sandbox a session runs in is the launcher's, so a session the service
starts is the one `selkies-modal up` starts. What the service adds is where:
every session mounts its user's own directory of the workspace Volume
(`/users/<user id>`), and an engine of a project opens in that project's folder
of it (`SELKIES_MODAL_PROJECT=projects/<project id>`), so the engines of one
project read and write the same files. A session may run on another app's
machine (`runs_as`): the agent's workspace is the Cut Room's image and
application under a session of its own, which is how it opens in the same
project folder with the same tools and starts no app of its own. Every session also lets the site show
it in a frame (`SELKIES_FRAME_ANCESTORS`, the site's origin): the studio's Screen
panel is that frame, and Selkies otherwise allows only its own origin to frame
the client.

Each app's session image is defined once per container and reused, so no start
waits on a definition another start already made; Modal itself caches what
the definitions build. Nuke's is the exception: it is the image `nuke_image`
makes from the user's own install in their workspace, defined at each start,
since the install a user just made has to be in their next session. Unreal
Engine's is another where the user has linked Epic: the launcher's
`unreal_image` pulls Epic's image with the user's own registry credential,
defined at each start and never kept here, so one user's copy is never
another's image. Without the link, an Unreal engine is the shared
`session_image("unreal")`, the same desktop without the editor, which holds
nothing of Epic's and is kept like any other app's. The credential is a named Modal
Secret per user, `moody-ghcr-<user id>` (`REGISTRY_USERNAME`, their GitHub
login; `REGISTRY_PASSWORD`, their token), rather than one made for each start:
the layer that pulls the engine is identified by the Secret it pulls with, and
a Secret of its own each start would pull about 40 GB again every time, where
the user's named one keeps that layer cached for them. The service writes it
before each start and when the user connects Epic again, and deletes it when
they disconnect (`keep_registry_credential`, `forget_registry_credential`); its
login and token are those of the user's Epic connection, the GitHub account
linked to Epic, which reads packages.

An Unreal engine of a project linked to a repository clones it as it starts.
The repository, its branch, the user's GitHub App token, and the name and
address they commit under reach the Sandbox in an ephemeral Secret made for
that start alone (`Clone.environment`, passed to `start_session` as
`secrets`), never in its environment, its tags, or a named Secret that would
outlive it; what the machine reports of the clone is `clone_status`.

An engine's command channel is the launcher module's function named after its
app, `<app id>_call(sandbox, method, params=None, timeout=60) -> dict`
(`filmcraft_call`, `soundcraft_call`, `cadcraft_call`; a `-` in an id is a `_`
in the name), found by that name alone (`ModalLauncher.channel`). So an app
gains a channel by the launcher module gaining its function, with nothing to
change here or in the agent, and an app without one is simply an engine the
agent drives through its shell and its screen.

Two running engines of a project do not see what the other writes to the
folder they share, since each mounts the Volume as it was when it started, so
a file passes between them through here (`send`, the launcher's `send_file`),
and a file on its way to the person's conversation is read whole (`read_file`).

Modal is imported where it is used, so the service's tests can stand in for
the launcher module and run without Modal installed. The command channels and
Unreal Engine's parts (`unreal_image`, the Unreal view's link
`unreal_view_link`, and the projects a machine found, `unreal_projects`, and
the clone a machine made, `clone_status`) are looked up on the launcher module
when they are needed, so a launcher without them still starts every other app;
so is a machine's idle clock (`session_clock`), which a page reads ahead of a
stop without it counting as use of the session, and every app's project
files a machine lists (`projects`).
"""

from __future__ import annotations

import sys
from typing import Any, Callable
from urllib.parse import urlsplit

from service import IDLE_SECONDS, LIFETIME_SECONDS, READY_SECONDS, WORKSPACE, WORKSPACE_IDLE_SECONDS, OwnCopy
from service_github import Clone

LAUNCHER_DIR = "/root/launcher"
# How long one call of an engine's command channel may take
COMMAND_SECONDS = 60
REGISTRY_SECRET_PREFIX = "moody-ghcr-"
# Cores beyond its tier's that an app's machine may use while it builds, by app. A Modal machine shows as many
# cores as its limit and Unreal sizes its shader compilers from the cores it sees, so a Studio machine that sees 20
# rather than 8 builds a cold shader cache 2.5 times as fast on the same reservation. Modal grants the cores beyond
# the reservation as they are free, and bills them only while they are used. Unreal alone gets them: its builds are
# bursts that end, where a renderer in another app would hold every core it is given for hours. 16 is Modal's own
# default burst beyond a reservation.
BUILD_CORES = {"unreal": 16}


def registry_secret(user_id: str) -> str:
    """The name of the Modal Secret that holds a user's own registry credential."""
    return f"{REGISTRY_SECRET_PREFIX}{user_id}"


def origin(url: str) -> str:
    """The origin of an http(s) URL (`https://example.com`), or an empty string for anything else."""
    parts = urlsplit(url.strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        return ""
    return f"{parts.scheme}://{parts.netloc}"


class ModalLauncher:
    """Starts, links, stops, and acts in session Sandboxes.

    `launcher` is the `sandbox` module of `addons/modal` and `app` the Modal
    app its Sandboxes belong to; both are looked up where not given.
    `site_url` is the site whose pages may frame a session, none where empty.
    `runs_as` names, by a session's app, the app whose image and application
    its machine runs instead (`machine_app`).
    """

    def __init__(self, launcher: Any = None, app: Any = None, site_url: str = "", runs_as: dict[str, str] | None = None) -> None:
        if launcher is None:
            sys.path.insert(0, LAUNCHER_DIR)
            import sandbox as launcher
        if app is None:
            import modal

            app = modal.App.lookup(launcher.APP_NAME, create_if_missing=True)
        self.launcher = launcher
        self.app = app
        self.images: dict[str, Any] = {}
        self.frame_ancestor = origin(site_url)
        self.runs_as = dict(runs_as or {})

    def machine_app(self, session: dict[str, Any]) -> str:
        """The app whose image and application the session's machine runs: its own, or the one `runs_as` names."""
        app = session.get("app") or "blender"
        return self.runs_as.get(app, app)

    @staticmethod
    def sandbox(sandbox_id: str) -> Any:
        import modal

        return modal.Sandbox.from_id(sandbox_id)

    def image(self, session: dict[str, Any], own_copy: OwnCopy | None = None) -> Any:
        """The session image of the session's app: this container's for most apps, the user's own for Nuke and
        for Unreal on a linked account.

        Raises:
            RuntimeError: For the user's own copy of Unreal Engine, a launcher without `unreal_image`.
        """
        app = self.machine_app(session)
        if app == "nuke":
            return self.launcher.nuke_image(f"users/{session['user_id']}")
        if app == "unreal" and own_copy is not None:
            build = getattr(self.launcher, "unreal_image", None)
            if build is None:
                raise RuntimeError("This deployment's launcher cannot build Unreal Engine's image yet.")
            import modal

            return build(
                registry_secret=modal.Secret.from_name(registry_secret(session["user_id"])), version=own_copy.version
            )
        if app not in self.images:
            self.images[app] = self.launcher.session_image(app)
        return self.images[app]

    def start(
        self,
        session: dict[str, Any],
        tier: dict[str, Any],
        region: str | None,
        own_copy: OwnCopy | None = None,
        clone: Clone | None = None,
        env: dict[str, str] | None = None,
    ) -> str:
        """Start the session's Sandbox in its user's own directory of the workspace and wait until it streams.

        A Sandbox that does not come up is ended before the failure is
        reported, so a start that fails leaves nothing running. The machine
        reserves its tier's `cpu_reserved` and may use far more: Modal bills
        what is reserved even while nothing runs, which is most of a machine's
        life, and grants the rest as it is asked for. Measured side by side, a
        machine that reserves a quarter of a core finishes the same work on
        four cores as fast as one that reserves two. `own_copy` is
        the user's registry credential, for an app pulled with it; `clone` is
        the repository the machine clones as it starts, handed over in an
        ephemeral Secret of this start's own.
        """
        project = session.get("project_id")
        env = dict(env or {})
        if project:
            env["SELKIES_MODAL_PROJECT"] = f"projects/{project}"
        if self.frame_ancestor:
            env["SELKIES_FRAME_ANCESTORS"] = self.frame_ancestor
        tags = {"moody_session": session["id"], "moody_user": session["user_id"]}
        if project:
            tags["moody_project"] = project
        extra: dict[str, Any] = {}
        if clone is not None:
            import modal

            extra["secrets"] = [modal.Secret.from_dict(clone.environment())]
        app = self.machine_app(session)
        limit = tier["cpu"] + BUILD_CORES[app] if app in BUILD_CORES else tier["cpu"] * 2
        sandbox = self.launcher.start_session(
            self.app,
            f"moody-{session['id']}",
            gpu=tier["gpu"],
            # Reserved, and the most it may use: Modal bills the higher of the reservation and the use
            cpu=(tier["cpu_reserved"], limit),
            memory=tier["memory_gb"] * 1024,
            idle_seconds=WORKSPACE_IDLE_SECONDS if session.get("app") == WORKSPACE else IDLE_SECONDS,
            lifetime_seconds=LIFETIME_SECONDS,
            env=env or None,
            region=region,
            workspace=f"/users/{session['user_id']}",
            tags=tags,
            image=self.image(session, own_copy),
            application=app,
            **extra,
        )
        try:
            sandbox.wait_until_ready(timeout=READY_SECONDS)
        except Exception:
            sandbox.terminate()
            raise
        return sandbox.object_id

    def keep_registry_credential(self, user_id: str, username: str, token: str, create: bool = True) -> None:
        """Write the user's registry login and token into their own Secret, made first where `create` says to.

        Without `create`, a user with no Secret yet is left without one: connecting GitHub alone
        keeps no token in Modal.
        """
        import modal

        name = registry_secret(user_id)
        values = {"REGISTRY_USERNAME": username, "REGISTRY_PASSWORD": token}
        if create:
            # Made where missing; one that exists keeps its values until the update below
            modal.Secret.objects.create(name, values, allow_existing=True)
        else:
            try:
                modal.Secret.from_name(name).hydrate()
            except modal.exception.NotFoundError:
                return
        modal.Secret.from_name(name).update(values)

    def forget_registry_credential(self, user_id: str) -> None:
        """Delete the user's registry Secret, if they have one."""
        import modal

        modal.Secret.objects.delete(registry_secret(user_id), allow_missing=True)

    def state(self, sandbox_id: str) -> int | None:
        return self.sandbox(sandbox_id).poll()

    def clock(self, sandbox_id: str) -> dict[str, Any] | None:
        """The session's idle clock as its machine measures it (`session_clock`), or nothing where it cannot say.

        Nothing where the launcher module has no such reading, which one from before machines kept
        a clock has not, and where the machine could not be read: the clock is what a page shows
        ahead of a stop, and a machine that cannot say has nothing to show, which is no failure.
        Reading it is not use of the session.
        """
        read = getattr(self.launcher, "session_clock", None)
        if read is None:
            return None
        try:
            found = read(self.sandbox(sandbox_id))
        except Exception:
            return None
        return found if isinstance(found, dict) else None

    def link(self, sandbox_id: str) -> str:
        return self.launcher.session_link(self.sandbox(sandbox_id))

    def unreal_link(self, sandbox_id: str) -> str:
        """A link to the session's Unreal view (`unreal_view_link`).

        Raises:
            RuntimeError: This launcher has no Unreal view.
        """
        return self.unreal_part("unreal_view_link")(self.sandbox(sandbox_id))

    def unreal_projects(self, sandbox_id: str, quick: bool = False) -> list[dict[str, Any]]:
        """The `.uproject` files the session's workspace holds (`unreal_projects`); `quick` without sizes or LFS state.

        Raises:
            RuntimeError: This launcher cannot list them.
        """
        listing = self.unreal_part("unreal_projects")
        return listing(self.sandbox(sandbox_id), quick=True) if quick else listing(self.sandbox(sandbox_id))

    def projects(self, sandbox_id: str, app: str) -> list[dict[str, Any]]:
        """An app's project files in the session's workspace (`projects`), none for an app that has no such files.

        Raises:
            RuntimeError: The machine could not list them, which one started before the listing cannot.
        """
        return self.launcher.projects(self.sandbox(sandbox_id), app)

    def clone_status(self, sandbox_id: str) -> dict[str, Any] | None:
        """What the session's machine reports of the clone it made as it started (`clone_status`), or nothing.

        Nothing where the launcher module cannot say, which a launcher from before cloning at the
        start cannot.
        """
        status = getattr(self.launcher, "clone_status", None)
        return status(self.sandbox(sandbox_id)) if status is not None else None

    def unreal_part(self, name: str) -> Any:
        """One of the launcher module's Unreal functions, which a launcher from before Unreal Engine lacks."""
        found = getattr(self.launcher, name, None)
        if found is None:
            raise RuntimeError(f"This deployment's launcher has no {name} for Unreal Engine yet.")
        return found

    def stop(self, sandbox_id: str) -> None:
        self.launcher.stop_session(self.sandbox(sandbox_id))

    def blender_python(self, sandbox_id: str, code: str) -> tuple[int, str]:
        return self.launcher.blender_python(self.sandbox(sandbox_id), code)

    def screenshot(self, sandbox_id: str) -> bytes:
        return self.launcher.screenshot(self.sandbox(sandbox_id))

    def exec(
        self, sandbox_id: str, command: str, timeout: int, env: dict[str, str] | None = None, *, stdin: bytes | None = None,
        progress: Callable[[str], None] | None = None,
    ) -> tuple[int, str]:
        """Run a bash command in the session's environment (`selkies-modal-run`), which counts as use of it.

        `env` reaches the command alone, in an ephemeral Secret made for this
        call, as a clone's token reaches a start: an account's secrets are in
        no argument, environment, or tag of the Sandbox, and no later command
        has them unless it is given them again. A command that consumes `stdin`
        receives the bytes separately from its shell script and arguments.
        `progress` takes each piece of the standard output as it arrives.
        """
        extra: dict[str, Any] = {}
        if env:
            import modal

            extra["secrets"] = [modal.Secret.from_dict(env)]
        process = self.sandbox(sandbox_id).exec(
            "/usr/local/bin/selkies-modal-run", "bash", "-c", command, timeout=timeout, **extra
        )
        if stdin is not None:
            process.stdin.write(stdin)
            process.stdin.write_eof()
            process.stdin.drain()
        if progress is None:
            output = process.stdout.read()
        else:
            pieces = []
            for piece in process.stdout:
                pieces.append(piece)
                progress(piece)
            output = "".join(pieces)
        status = process.wait()
        return status, output + process.stderr.read()

    def read_file(self, sandbox_id: str, path: str, limit: int) -> bytes:
        """A file of the session, whole (`read_file`); `ValueError` for one over `limit` bytes."""
        return self.launcher.read_file(self.sandbox(sandbox_id), path, limit)

    def send(self, sandbox_id: str, path: str, to_sandbox_id: str, to_path: str, keep_going: Callable[[], bool]) -> int:
        """Copy a file or a folder of one running session to a path of another (`send_file`); the bytes carried."""
        return self.launcher.send_file(self.sandbox(sandbox_id), path, self.sandbox(to_sandbox_id), to_path, keep_going)

    def channel(self, app: str) -> Any:
        """The launcher module's command channel for an app, `<app id>_call`, or nothing where it has none."""
        found = getattr(self.launcher, f"{app.replace('-', '_')}_call", None)
        return found if callable(found) else None

    def has_channel(self, app: str) -> bool:
        return self.channel(app) is not None

    def engine_call(self, sandbox_id: str, app: str, method: str, params: dict[str, Any] | None) -> dict[str, Any]:
        """Call a method of the app's command channel in the session.

        Raises:
            RuntimeError: The app refused or did not answer, or this launcher has no command channel for it.
        """
        call = self.channel(app)
        if call is None:
            raise RuntimeError(f"This deployment's launcher has no command channel for {app}.")
        return call(self.sandbox(sandbox_id), method, params, timeout=COMMAND_SECONDS)
