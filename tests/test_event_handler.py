"""Tests of the event handler with synthetic log records.

They drive the handler without running a workflow.
"""

import io
import logging
import time

from rich.console import Console
from rich.live import Live
from rich.progress import Progress
from snakemake_interface_logger_plugins.common import LogEvent

from snakemake_logger_plugin_rich.estimates import RuleEstimate, TotalEstimate
from snakemake_logger_plugin_rich.event_handler import EventHandler


def make_handler(verbose: bool) -> tuple[EventHandler, io.StringIO]:
    out = io.StringIO()
    console = Console(file=out, width=200, force_terminal=False, color_system=None)
    progress = Progress(console=console, disable=True)
    live = Live(console=console, transient=True)
    return EventHandler(console, progress, live, verbose=verbose), out


def record(message: str, **attributes) -> logging.LogRecord:
    rec = logging.LogRecord("snakemake", logging.INFO, __file__, 0, message, (), None)
    for name, value in attributes.items():
        setattr(rec, name, value)
    return rec


def test_finished_jobs_feed_the_remaining_time_estimates():
    handler, _ = make_handler(verbose=False)
    handler.handle(
        record(
            "",
            event=LogEvent.RUN_INFO,
            stats={"align": 2, "total": 2},
        )
    )
    handler.handle(
        record("", event=LogEvent.JOB_INFO, jobid=1, rule_name="align", log=[])
    )
    handler.handle(record("", event=LogEvent.JOB_FINISHED, job_id=1))
    handler.close()

    align = handler.estimates["align"]
    assert isinstance(align, RuleEstimate)
    assert align.total == 2 and align.finished == 1
    assert align.average is not None and align.average >= 0
    total = handler.estimates["Total Progress"]
    assert isinstance(total, TotalEstimate)
    seconds, incomplete = total.remaining(time.monotonic())
    assert seconds is not None and not incomplete
