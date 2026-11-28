import io

from rich.console import Console
from rich.progress import Progress

from snakemake_logger_plugin_rich.progress_bar import StackedBar, StackedBarColumn


def render(bar: StackedBar, width: int) -> list[tuple[str, str | None]]:
    """The bar's segments as (text, color name)."""
    console = Console(
        file=io.StringIO(), width=width, force_terminal=True, color_system="standard"
    )
    return [
        (
            segment.text,
            segment.style.color.name if segment.style and segment.style.color else None,
        )
        for segment in console.render(bar, console.options)
        if segment.text.strip()
    ]


def stacked_bar(total: float, completed: float, pending: float) -> StackedBar:
    return StackedBar(
        total=total,
        completed=completed,
        pending=pending,
        width=10,
        style="grey37",
        complete_style="green",
        pending_style="yellow",
    )


def test_finished_pending_and_remaining_parts():
    assert render(stacked_bar(10, 3, 2), 10) == [
        ("━━━", "green"),
        ("━━", "yellow"),
        ("━━━━━", "grey37"),
    ]


def test_pending_part_stops_at_the_total():
    assert render(stacked_bar(10, 8, 5), 10) == [
        ("━━━━━━━━", "green"),
        ("━━", "yellow"),
    ]


def test_without_pending_jobs_the_bar_is_the_plain_progress():
    assert render(stacked_bar(10, 4, 0), 10) == [
        ("━━━━", "green"),
        ("━━━━━━", "grey37"),
    ]


def test_the_column_reads_the_active_field():
    column = StackedBarColumn(
        bar_width=10, complete_style="green", pending_style="yellow"
    )
    progress = Progress(disable=True)
    running = progress.add_task("align", total=10, completed=3, active=2)
    finished = progress.add_task("index", total=1, completed=1, active="[dim]-[/]")

    assert render(column.render(progress.tasks[running]), 10)[:2] == [
        ("━━━", "green"),
        ("━━", "yellow"),
    ]
    bar = column.render(progress.tasks[finished])
    assert bar.pending == 0
    assert bar.complete_style == column.finished_style
