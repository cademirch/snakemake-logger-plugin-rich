"""Estimated remaining time of a rule and of the run, from the finished jobs' durations."""

from datetime import timedelta
from time import monotonic
from typing import Protocol

from rich.progress import ProgressColumn, Task
from rich.text import Text


class Estimate(Protocol):
    def remaining(self, now: float) -> tuple[float | None, bool]:
        """Seconds until done (None without data) and whether jobs without data remain."""
        ...


class RuleEstimate:
    """The remaining time of a rule from a slowly moving average of its job durations.

    A job's duration runs from its scheduling (the job_info event) to its
    finish, so with a cluster executor it includes the time in the queue.
    """

    # the weight of the newest duration once more than 1 / SMOOTHING jobs finished
    SMOOTHING = 0.2

    def __init__(self, total: int = 0) -> None:
        self.total = total
        self.finished = 0
        self.failed = 0
        self.average: float | None = None
        self.running: dict[int, float] = {}  # job ID -> start time
        self.concurrency = 0  # the most jobs seen running at once

    def start(self, jobid: int, now: float) -> None:
        self.running[jobid] = now
        self.concurrency = max(self.concurrency, len(self.running))

    def finish(self, jobid: int, now: float) -> None:
        start = self.running.pop(jobid, None)
        self.finished += 1
        if start is None:
            return
        duration = now - start
        if self.average is None:
            self.average = duration
        else:
            # the exact mean of the first few jobs, then an exponential moving
            # average in which the last 1 / SMOOTHING jobs weigh most
            weight = max(1 / self.finished, self.SMOOTHING)
            self.average += weight * (duration - self.average)

    def fail(self, jobid: int) -> None:
        self.running.pop(jobid, None)
        self.failed += 1

    @property
    def waiting(self) -> int:
        """Jobs not scheduled yet."""
        return max(self.total - self.finished - self.failed - len(self.running), 0)

    def work(self, now: float) -> tuple[float, float] | None:
        """The remaining job-seconds and the longest remaining running job.

        None without a finished job to take the average from.
        """
        if self.average is None:
            return None
        left = [
            max(self.average - (now - start), 0.0) for start in self.running.values()
        ]
        return sum(left) + self.waiting * self.average, max(left, default=0.0)

    def remaining(self, now: float) -> tuple[float | None, bool]:
        if not self.running and not self.waiting:
            return None, False
        work = self.work(now)
        if work is None:
            return None, True
        total_work, longest = work
        # the waiting jobs follow at the concurrency the rule has reached
        return max(total_work / max(self.concurrency, 1), longest), False


class TotalEstimate:
    """The remaining time of the run: the rules' remaining work at the run's concurrency.

    A rule without a finished job has no average; its jobs are left out and
    flagged. The concurrency is the most jobs seen running at once.
    """

    def __init__(self, estimates: dict[str, Estimate]) -> None:
        self.estimates = estimates
        self.concurrency = 0

    def remaining(self, now: float) -> tuple[float | None, bool]:
        work = longest = 0.0
        running = 0
        incomplete = False
        for estimate in self.estimates.values():
            if not isinstance(estimate, RuleEstimate):
                continue
            running += len(estimate.running)
            rule_work = estimate.work(now)
            if rule_work is None:
                incomplete = incomplete or bool(estimate.running or estimate.waiting)
                continue
            work += rule_work[0]
            longest = max(longest, rule_work[1])
        self.concurrency = max(self.concurrency, running)
        if work == 0:
            return None, incomplete
        return max(work / max(self.concurrency, 1), longest), incomplete


class RemainingColumn(ProgressColumn):
    """The estimated remaining time of a bar, from the estimate under its ``rule`` field.

    Empty without an estimate; ``~`` marks an estimate, ``≥`` one that leaves
    out jobs of rules that have not finished a job yet.
    """

    def __init__(self, estimates: dict[str, Estimate]) -> None:
        self.estimates = estimates
        super().__init__()

    def render(self, task: Task) -> Text:
        estimate = self.estimates.get(task.fields.get("rule", ""))
        done = task.total is not None and task.completed >= task.total
        if estimate is None or done:
            return Text("")
        seconds, incomplete = estimate.remaining(monotonic())
        if seconds is None:
            return Text("")
        mark = "≥" if incomplete else "~"
        return Text(mark + str(timedelta(seconds=int(seconds))), style="dim")
