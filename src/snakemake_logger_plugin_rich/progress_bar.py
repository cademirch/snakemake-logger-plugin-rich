"""A progress bar that shows the jobs in flight next to the finished ones."""

from rich.console import Console, ConsoleOptions, RenderResult
from rich.measure import Measurement
from rich.progress import ProgressColumn, Task
from rich.segment import Segment
from rich.style import StyleType


class StackedBar:
    """A bar in three parts: finished, pending and the remaining background.

    Like rich's ProgressBar, the finished part grows from the left; the
    pending part follows it, so the finished part alone remains the true
    progress.
    """

    def __init__(
        self,
        total: float,
        completed: float,
        pending: float,
        width: int | None,
        style: StyleType,
        complete_style: StyleType,
        pending_style: StyleType,
    ) -> None:
        self.total = total
        self.completed = completed
        self.pending = pending
        self.width = width
        self.style = style
        self.complete_style = complete_style
        self.pending_style = pending_style

    def __rich_console__(
        self, console: Console, options: ConsoleOptions
    ) -> RenderResult:
        width = min(self.width or options.max_width, options.max_width)
        bar = "-" if options.legacy_windows or options.ascii_only else "━"
        if self.total > 0:
            completed = min(self.completed, self.total)
            done = int(width * completed / self.total)
            pending = int(
                width * min(completed + self.pending, self.total) / self.total
            )
            pending -= done
        else:
            done = pending = 0
        if done:
            yield Segment(bar * done, console.get_style(self.complete_style))
        if pending:
            yield Segment(bar * pending, console.get_style(self.pending_style))
        remaining = width - done - pending
        if remaining and not console.no_color and console.color_system is not None:
            yield Segment(bar * remaining, console.get_style(self.style))

    def __rich_measure__(
        self, console: Console, options: ConsoleOptions
    ) -> Measurement:
        if self.width is not None:
            return Measurement(self.width, self.width)
        return Measurement(4, options.max_width)


class StackedBarColumn(ProgressColumn):
    """A bar column that also draws the task's pending jobs.

    The pending count is the task's ``active`` field (jobs submitted but not
    finished); a finished task carries a styled string there, which counts as
    none.
    """

    def __init__(
        self,
        bar_width: int | None = 40,
        style: StyleType = "bar.back",
        complete_style: StyleType = "bar.complete",
        finished_style: StyleType = "bar.finished",
        pending_style: StyleType = "bar.pulse",
    ) -> None:
        self.bar_width = bar_width
        self.style = style
        self.complete_style = complete_style
        self.finished_style = finished_style
        self.pending_style = pending_style
        super().__init__()

    def render(self, task: Task) -> StackedBar:
        total = max(0, task.total) if task.total is not None else 0
        finished = task.total is not None and task.completed >= task.total
        active = task.fields.get("active")
        return StackedBar(
            total=total,
            completed=max(0, task.completed),
            pending=active if isinstance(active, int) and active > 0 else 0,
            width=None if self.bar_width is None else max(1, self.bar_width),
            style=self.style,
            complete_style=self.finished_style if finished else self.complete_style,
            pending_style=self.pending_style,
        )
