"""Tests of the event handler with synthetic log records.

They drive the handler without running a workflow.
"""

import io
import logging

from rich.console import Console
from rich.live import Live
from rich.progress import Progress
from snakemake_interface_logger_plugins.common import LogEvent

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


def test_an_interrupted_run_is_marked():
    """Ctrl+C stops the spinners, keeps the bars and closes with an interrupted rule."""
    handler, out = make_handler(verbose=False)
    handler.handle(record("", event=LogEvent.RUN_INFO, stats={"align": 2, "total": 2}))
    handler.handle(
        record("", event=LogEvent.JOB_INFO, jobid=1, rule_name="align", log=[])
    )
    handler.handle(
        record("Terminating processes on user request, this might take some time.")
    )
    assert handler.interrupted
    assert all(task.fields["interrupted"] for task in handler.progress.tasks)
    assert handler.progress_display.live_display.transient is False

    handler.handle(record("Complete log(s): .snakemake/log/run.log"))
    handler.close()
    output = out.getvalue()
    assert "Interrupted" in output
    assert "Terminating processes on user request" in output
    assert "Workflow interrupted" in output
    assert "Workflow Finished" not in output
