from rich.progress import Progress
from rich.text import Text

from snakemake_logger_plugin_rich.estimates import (
    RemainingColumn,
    RuleEstimate,
    TotalEstimate,
)


def finished_rule(durations: list[float], total: int = 0) -> RuleEstimate:
    """A rule whose first jobs ran one after the other for the given durations."""
    estimate = RuleEstimate(total)
    now = 0.0
    for jobid, duration in enumerate(durations):
        estimate.start(jobid, now)
        now += duration
        estimate.finish(jobid, now)
    return estimate


def test_the_average_is_the_mean_of_the_first_jobs():
    assert finished_rule([10, 20, 30]).average == 20


def test_the_average_then_moves_slowly():
    estimate = finished_rule([20] * 5 + [40])
    assert estimate.average == 20 + 0.2 * 20


def test_remaining_covers_running_and_waiting_jobs():
    estimate = finished_rule([20, 20, 20], total=10)
    estimate.start(10, now=100)
    estimate.start(11, now=100)
    # two jobs run since 5 s (15 s left each), five wait (20 s each), two at a time
    assert estimate.waiting == 5
    assert estimate.remaining(now=105) == ((15 + 15 + 5 * 20) / 2, False)


def test_remaining_is_at_least_the_longest_running_job():
    estimate = finished_rule([20], total=4)
    estimate.start(1, now=100)
    estimate.start(2, now=110)
    estimate.start(3, now=119)
    # 1 s, 11 s and 20 s left: 32 s of work over three slots, but job 3 needs 20 s
    assert estimate.remaining(now=119) == (20, False)


def test_without_a_finished_job_the_remaining_time_is_unknown():
    estimate = RuleEstimate(total=3)
    assert estimate.remaining(now=0) == (None, True)
    estimate.start(1, now=0)
    assert estimate.remaining(now=5) == (None, True)


def test_a_done_rule_has_no_remaining_time():
    estimate = finished_rule([20, 20], total=2)
    assert estimate.remaining(now=100) == (None, False)


def test_failed_jobs_are_not_waiting():
    estimate = finished_rule([20], total=3)
    estimate.start(1, now=100)
    estimate.fail(1)
    assert estimate.waiting == 1
    assert estimate.remaining(now=100) == (20, False)


def test_the_total_spreads_all_work_over_the_running_jobs():
    align = finished_rule([10, 10], total=4)
    align.start(2, now=100)
    align.start(3, now=100)
    call = finished_rule([5], total=5)
    estimates = {"align": align, "call": call}
    total = TotalEstimate(estimates)
    # 20 s of alignment and 20 s of calling over two slots, at least the 10 s of a running job
    assert total.remaining(now=100) == (20, False)
    estimates["annotate"] = RuleEstimate(total=2)
    assert total.remaining(now=100) == (20, True)


def test_the_total_is_unknown_without_data():
    total = TotalEstimate({"align": RuleEstimate(total=2)})
    assert total.remaining(now=0) == (None, True)


class FixedEstimate:
    def __init__(self, seconds: float | None, incomplete: bool = False) -> None:
        self.seconds = seconds
        self.incomplete = incomplete

    def remaining(self, now: float) -> tuple[float | None, bool]:
        return self.seconds, self.incomplete


def render(column: RemainingColumn, **fields) -> str:
    progress = Progress(disable=True)
    task_id = progress.add_task("x", total=fields.pop("total", 10), **fields)
    text = column.render(progress.tasks[task_id])
    assert isinstance(text, Text)
    return text.plain


def test_the_column_formats_the_estimate_of_the_bar_s_rule():
    column = RemainingColumn(
        {"a": FixedEstimate(90), "b": FixedEstimate(3600, incomplete=True)}
    )
    assert render(column, rule="a") == "~0:01:30"
    assert render(column, rule="b") == "≥1:00:00"
    assert render(column, rule="unknown") == ""
    assert render(column, rule="a", total=1, completed=1) == ""
