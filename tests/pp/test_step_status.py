"""Tests for Step.status, the temporary text beside a running step."""

from __future__ import annotations

from io import StringIO
from typing import TYPE_CHECKING

import pytest
from rich.cells import cell_len
from rich.console import Console
from rich.padding import Padding
from rich.text import Text

if TYPE_CHECKING:
    from pathlib import Path

    from nclutils.pp.emitter import Step

    from .conftest import RecordingEmitterFactory


def _draw(step: Step, console: Console) -> str:
    """Return what one refresh of the live display shows for the step."""
    # A console that a live display is using also records the display itself
    separate = Console(
        record=True, file=StringIO(), force_terminal=console.is_terminal, width=console.width
    )
    separate.print(step)
    return separate.export_text()


def test_status_replaces_the_previous_one(
    make_recording_emitter: RecordingEmitterFactory,
) -> None:
    """Verify only the latest status shows, on the same line as the title."""
    # Given a running step
    e, out, _ = make_recording_emitter()
    with e.step("compiling") as s:
        # When the status is set twice
        s.status("one")
        s.status("two")
        drawn = _draw(s, out)

    # Then only the second is on the title's line
    title_line = next(line for line in drawn.splitlines() if "compiling" in line)
    assert "two" in title_line
    assert "one" not in drawn


def test_none_clears_and_blank_text_is_ignored(
    make_recording_emitter: RecordingEmitterFactory,
) -> None:
    """Verify blank text keeps the current status and None removes it."""
    # Given a running step with a status
    e, out, _ = make_recording_emitter()
    with e.step("compiling") as s:
        s.status("linking")

        # When blank text arrives, then None
        s.status(" \n")
        after_blank = _draw(s, out)
        s.status(None)
        after_none = _draw(s, out)

    # Then only None cleared it
    assert "linking" in after_blank
    assert "linking" not in after_none


@pytest.mark.parametrize(
    ("status", "shown"),
    [
        pytest.param("\x1b[31mred\x1b[0m", "red", id="color"),
        pytest.param("\x1b[2K\x1b[1Gdone\x07\b", "done", id="cursor-control"),
        pytest.param("\x1b]8;;http://x\x1b\\link\x1b]8;;\x1b\\", "link", id="hyperlink"),
        pytest.param("a\nb\n\n", "b", id="last-line"),
        pytest.param("a\tb", "a b", id="tab"),
        pytest.param("[E501] too long", "[E501] too long", id="literal-brackets"),
        pytest.param(Text("x\ny\x07"), "y", id="text-instance"),
        pytest.param(Text("a\tb"), "a b", id="text-instance-tab"),
    ],
)
def test_status_is_reduced_to_one_plain_line(
    make_recording_emitter: RecordingEmitterFactory, status: str | Text, shown: str
) -> None:
    """Verify raw command output cannot move the cursor or add lines to the display."""
    # Given a running step
    e, out, _ = make_recording_emitter()
    with e.step("compiling") as s:
        # When raw output is used as the status
        s.status(status)
        drawn = _draw(s, out)

    # Then it is one line that ends with the readable text
    assert len(drawn.splitlines()) == 1
    assert drawn.rstrip("\n").endswith(f" {shown}")


def test_status_parses_markup_when_asked(make_recording_emitter: RecordingEmitterFactory) -> None:
    """Verify markup=True renders Rich markup instead of showing the tags."""
    # Given a running step
    e, out, _ = make_recording_emitter()
    with e.step("compiling") as s:
        # When the status holds markup
        s.status("[bold]linking[/]", markup=True)
        drawn = _draw(s, out)

    # Then the tags are gone
    assert "linking" in drawn
    assert "[bold]" not in drawn


@pytest.mark.parametrize(
    "title",
    ["compiling", "compiling\tapi", Padding("compiling", (0, 1))],
    ids=["text", "tab", "renderable"],
)
@pytest.mark.parametrize("character", ["x", "\u754c"], ids=["narrow", "wide"])
def test_long_status_never_wraps(
    make_recording_emitter: RecordingEmitterFactory, title: str | Padding, character: str
) -> None:
    """Verify a status longer than the terminal is cut to one line within its width."""
    # Given a running step
    e, out, _ = make_recording_emitter()
    with e.step(title) as s:
        # When the status is far wider than the console
        s.status(character * 500)
        drawn = _draw(s, out).splitlines()

    # Then it fills one line at most
    assert "compiling" in drawn[0]
    assert sum(character in line for line in drawn) == 1
    assert all(cell_len(line) <= out.width for line in drawn)


def test_status_never_changes_a_title_that_fills_the_line(
    make_recording_emitter: RecordingEmitterFactory,
) -> None:
    """Verify a title with no room beside it is drawn whole, without the status."""
    # Given a running step whose title wraps
    e, out, _ = make_recording_emitter()
    with e.step("word " * 30) as s:
        # When a status is set
        s.status("linking")
        drawn = _draw(s, out)

    # Then the whole title is there and the status is not
    assert drawn.count("word") == 30
    assert "linking" not in drawn


@pytest.mark.parametrize("ending", ["success", "fail", "skip", "exception"])
def test_status_disappears_when_the_step_ends(
    make_recording_emitter: RecordingEmitterFactory, ending: str
) -> None:
    """Verify no ending leaves the status behind, and a late update shows nothing."""
    # Given a step with a status
    e, out, _ = make_recording_emitter()
    steps: list[Step] = []

    def run() -> None:
        with e.step("compiling") as s:
            steps.append(s)
            s.status("linking")
            if ending == "fail":
                s.fail("compiling failed")
            if ending == "skip":
                s.skip("compiling skipped")
            if ending == "exception":
                msg = "boom"
                raise RuntimeError(msg)

    # When it ends
    if ending == "exception":
        with pytest.raises(RuntimeError, match="boom"):
            run()
    else:
        run()
    after_end = _draw(steps[0], out)
    steps[0].status("too late")
    after_late_update = _draw(steps[0], out)

    # Then only the outcome remains
    assert "compiling" in after_end
    assert "linking" not in after_end
    assert "too late" not in after_late_update


@pytest.mark.parametrize(
    "options",
    [{"force_terminal": False}, {"force_terminal": False, "soft_wrap": False}, {"soft_wrap": True}],
    ids=["captured", "captured-no-soft-wrap", "soft-wrap"],
)
def test_status_is_hidden_without_a_live_display(
    make_recording_emitter: RecordingEmitterFactory, options: dict[str, bool]
) -> None:
    """Verify captured or soft-wrapped output never holds the status."""
    # Given an emitter that draws a step once, on completion
    e, out, _ = make_recording_emitter(**options)

    # When a step sets a status
    with e.step("compiling") as s:
        s.status("linking")
        during = _draw(s, out)

    # Then no output holds it
    assert "linking" not in during
    assert "linking" not in out.export_text()


def test_status_is_not_logged(
    make_recording_emitter: RecordingEmitterFactory, tmp_path: Path
) -> None:
    """Verify the logfile records the step but not its status."""
    # Given an emitter with a logfile
    logfile = tmp_path / "app.log"
    e, _, _ = make_recording_emitter(logfile=logfile)

    # When a step sets a status
    with e.step("compiling") as s:
        s.status("linking")

    # Then only the step is on record
    log = logfile.read_text()
    assert "compiling" in log
    assert "linking" not in log
