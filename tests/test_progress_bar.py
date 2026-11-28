from rich.progress import Progress

from snakemake_logger_plugin_rich.progress_bar import StateSpinnerColumn


def test_the_spinner_stops_on_an_interrupted_task():
    column = StateSpinnerColumn(finished_text="[green]✓")
    progress = Progress(disable=True)
    running = progress.add_task("align", total=2, interrupted=True)
    finished = progress.add_task("index", total=1, completed=1, interrupted=True)
    spinning = progress.add_task("call", total=2)
    progress.update(finished, completed=1)

    assert column.render(progress.tasks[running]).plain == "■"
    assert column.render(progress.tasks[finished]).plain == "✓"
    assert column.render(progress.tasks[spinning]) is not column.interrupted_text
