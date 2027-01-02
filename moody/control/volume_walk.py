# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One walk of a mounted Modal Volume, every entry with its `lstat`, reading many folders at once.

A Volume answers each folder's reading over the network, so a walk waits far
more than it works: 48 threads (`WALKERS`) read a Volume of 290,000 entries in
about half a minute, where one would take many. The check of how full the
Volume is (`storage_watch.py`) and the copy of it to another (`storage_move.py`)
both stand on this.
"""

from __future__ import annotations

import os
import queue
import stat
import threading

WALKERS = 48


def walk(root: str, under: str = "", walkers: int = WALKERS) -> tuple[list[tuple[str, os.stat_result]], list[str]]:
    """Every entry below `root` (below `under` in it, where one is given), and the folders and entries that could not be read.

    Paths are relative to `root`, in no order, and no link is followed. An
    entry deleted while the walk goes on is passed over; one that fails for
    any other reason is named in the second list, since what lies below it is
    then missing from the first.
    """
    found: list[tuple[str, os.stat_result]] = []
    unread: list[str] = []
    folders: queue.Queue[str | None] = queue.Queue()
    folders.put(under)

    def read(folder: str) -> None:
        try:
            with os.scandir(os.path.join(root, folder)) as entries:
                for entry in entries:
                    path = os.path.join(folder, entry.name)
                    try:
                        facts = entry.stat(follow_symlinks=False)
                    except FileNotFoundError:
                        continue
                    except OSError:
                        unread.append(path)
                        continue
                    found.append((path, facts))
                    if stat.S_ISDIR(facts.st_mode):
                        folders.put(path)
        except FileNotFoundError:
            pass
        except OSError:
            unread.append(folder)

    def work() -> None:
        while (folder := folders.get()) is not None:
            try:
                read(folder)
            finally:
                folders.task_done()

    threads = [threading.Thread(target=work, daemon=True) for _ in range(walkers)]
    for thread in threads:
        thread.start()
    folders.join()
    for _ in threads:
        folders.put(None)
    for thread in threads:
        thread.join()
    return found, unread
