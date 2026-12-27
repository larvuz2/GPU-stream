# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The owner's daily mail as a Modal app of its own: `modal deploy moody/control/report_app.py`.

`daily` runs once a day (`AT`, in `ZONE`), reads the day, and mails it
(`daily_report.py`). It is an app apart from the deployed control plane
(`app.py`), whose image it stands on as `trial.py` does, so a deploy of either
leaves the other as it is, and the report's failure is never a customer's.

It is given two Secrets: `moody`, the deployment's own, for the database,
Stripe, Resend, and the model; and `moody-report`, which holds what is only the
report's, the one address it goes to and the domains whose accounts are the
team's (`daily_report.Settings`). A run that fails is tried again twice, and the
day's idempotency key keeps a second run from sending a second mail.

`modal run moody/control/report_app.py::preview` prints the report and sends
nothing. `modal run moody/control/report_app.py::again --attempt <word>` sends
the day's report once more, to the same one address.
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import modal

import app as control

HERE = Path(__file__).resolve().parent
# When the report goes out: early in the owner's morning, off the hour most schedules share
AT, ZONE = "43 7 * * *", "America/Monterrey"

app = modal.App("moody-daily-report")
worker: dict[str, Any] = {
    "image": control.carried(control.packages)
    .add_local_file(HERE / "app.py", "/root/app.py")
    .add_local_file(HERE / "daily_report.py", "/root/daily_report.py"),
    "secrets": [control.secret, modal.Secret.from_name("moody-report")],
    # Room for every conversation a report reads at the longest each may take (`daily_report.PEOPLE_MOST`)
    "timeout": 6000,
}


def reported() -> tuple[Any, Any, Any]:
    """The service, the report's settings, and the report of the hours up to now."""
    import daily_report
    from agent import deployed_providers

    settings = daily_report.Settings.read(os.environ)
    sessions = control.sessions()
    if sessions is None:
        raise RuntimeError("the report needs SUPABASE_URL and SUPABASE_SECRET_KEY in the Secret moody")
    return sessions, settings, daily_report.gather(sessions, deployed_providers(sessions), settings, datetime.now(timezone.utc))


@app.function(**worker, schedule=modal.Cron(AT, timezone=ZONE), retries=modal.Retries(max_retries=2, initial_delay=60.0))
def daily() -> None:
    """Mail the day's report."""
    import daily_report

    sessions, settings, report = reported()
    print(f"daily report: {daily_report.send(sessions, settings, report)}, read for ${report.judging_usd:.2f}")


@app.function(**worker)
def again(attempt: str) -> str:
    """Mail the day's report once more, under a key of its own."""
    import daily_report

    sessions, settings, report = reported()
    return daily_report.send(sessions, settings, report, attempt)


@app.function(**worker)
def written() -> tuple[str, str, float]:
    """The day's report as its plain text and its HTML, and what reading it cost, with nothing sent."""
    import daily_report

    sessions, _, report = reported()
    message = daily_report.write(report, sessions.config.site_url)
    return f"{message.subject}\n\n{message.text}", message.html, report.judging_usd


@app.local_entrypoint()
def preview(html: str = "") -> None:
    """Print the day's report without sending it, and keep its HTML at the path `html` names."""
    text, page, cost = written.remote()
    print(f"{text}\nRead for ${cost:.2f}")
    if html:
        Path(html).write_text(page, encoding="utf-8")
