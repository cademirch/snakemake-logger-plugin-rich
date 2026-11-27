"""Progress columns that reflect the state of the run."""

from rich.console import RenderableType
from rich.progress import SpinnerColumn, Task
from rich.text import Text


class StateSpinnerColumn(SpinnerColumn):
    """A spinner that stops on an interrupted task and shows a stop mark instead.

    The event handler sets the ``interrupted`` field of every task when the
    user cancels the run.
    """

    def __init__(self, *args, interrupted_text: str = "[yellow]■", **kwargs) -> None:
        super().__init__(*args, **kwargs)
        self.interrupted_text = Text.from_markup(interrupted_text)

    def render(self, task: Task) -> RenderableType:
        if task.fields.get("interrupted") and not task.finished:
            return self.interrupted_text
        return super().render(task)
