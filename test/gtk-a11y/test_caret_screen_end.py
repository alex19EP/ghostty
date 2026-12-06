"""Caret selections that end in the last cell of the screen.

There is no cell after the bottom-right one for the caret to move onto, so
the caret sits after that cell instead. These check that AT-SPI sees it there
and that the selection keeps all of the cell's text, combining marks included.
Each case needs the bottom-right cell to itself, so each has its own Ghostty.
"""

from __future__ import annotations

import time

import gi
import pytest

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi  # noqa: E402

import harness  # noqa: E402


WORD = "abcd"
# "cafe" with U+0301 COMBINING ACUTE ACCENT on the "e": one cell.
GRAPHEME = "cafe\u0301"


def seed(octal: str) -> str:
    """Print four cells of text, `octal` as sh's printf takes it, so that
    they end in the bottom-right cell, and wait."""
    width = 4
    return f"""#!/bin/sh
printf '%s\\n' '{harness.READY_MARKER}'
sleep 0.5
set -- $(stty size)
printf '\\033[%d;%dH{octal}' "$1" $(($2 - {width - 1}))
exec cat
"""


@pytest.fixture(scope="module")
def word(launch):
    return launch(seed(WORD), instance=f"{harness.INSTANCE_NAME}-word")


@pytest.fixture(scope="module")
def grapheme(launch):
    return launch(
        seed("cafe\\314\\201"),
        instance=f"{harness.INSTANCE_NAME}-grapheme",
    )


def caret(session) -> int:
    return Atspi.Text.get_caret_offset(session.terminal)


def selected(session) -> str:
    r = Atspi.Text.get_selection(session.terminal, 0)
    return Atspi.Text.get_text(session.terminal, r.start_offset, r.end_offset)


def start_on(session, text: str) -> int:
    """Enter caret mode on the first character of `text`, the last line."""
    session.wait_for_text(
        lambda t: t.rstrip("\n").endswith(text), f"{text!r} in the last cell"
    )
    session.send_key("F7")
    time.sleep(0.3)
    session.send_key("Home")
    session.send_key("ctrl+Right")
    time.sleep(0.3)
    start = session.text().rstrip("\n").rindex(text)
    assert caret(session) == start, "the caret did not reach the text"
    return start


@pytest.fixture(autouse=True)
def leave_caret_mode(request):
    yield
    for name in ("word", "grapheme"):
        if name in request.fixturenames:
            session = request.getfixturevalue(name)
            session.send_key("Escape")
            time.sleep(0.3)


def test_word_move_selects_a_word_in_the_last_cell(word):
    start = start_on(word, WORD)

    word.send_key("ctrl+shift+Right")
    time.sleep(0.3)

    assert selected(word) == WORD
    assert caret(word) == start + len(WORD)


def test_word_move_after_shift_end_keeps_the_selection(word):
    start = start_on(word, WORD)

    word.send_key("shift+End")
    time.sleep(0.3)
    assert selected(word) == WORD

    word.send_key("ctrl+shift+Right")
    time.sleep(0.3)
    assert selected(word) == WORD, (
        "ctrl+shift+Right with nowhere to go shrank the selection"
    )
    assert caret(word) == start + len(WORD)


def test_plain_word_move_reaches_end_of_screen(word):
    start = start_on(word, WORD)
    for _ in range(2):
        word.send_key("ctrl+Right")
        time.sleep(0.3)
        assert caret(word) == start + len(WORD)


def test_shift_end_goes_past_a_grapheme_in_the_last_cell(grapheme):
    start = start_on(grapheme, GRAPHEME)

    grapheme.send_key("shift+End")
    time.sleep(0.3)

    assert caret(grapheme) == start + len(GRAPHEME), (
        f"shift+End left the caret at offset {caret(grapheme) - start} of "
        f"{GRAPHEME!r}, inside its last cell"
    )
    assert selected(grapheme) == GRAPHEME


# A row filled to its last column, with a row after it.
FULL_SEED = f"""#!/bin/sh
printf '%s\\n' '{harness.READY_MARKER}'
sleep 0.5
set -- $(stty size)
line=''
i=5
while [ $i -lt $2 ]; do line="${{line}}x"; i=$((i + 1)); done
printf '%s word\\nnext\\n' "$line"
exec cat
"""


@pytest.fixture(scope="module")
def full(launch):
    return launch(FULL_SEED, instance=f"{harness.INSTANCE_NAME}-full")


def start_on_full_row(session) -> tuple[int, int]:
    """Enter caret mode at the start of the full row. Returns where the
    row starts and where its line break is."""
    text = session.wait_for_text(lambda t: " word\nnext" in t, "the full row")
    end = text.index(" word\n") + len(" word")
    start = text.rindex("\n", 0, end) + 1
    session.send_key("F7")
    time.sleep(0.3)
    session.send_key("Up")
    session.send_key("Up")
    session.send_key("Home")
    time.sleep(0.3)
    assert caret(session) == start, "the caret did not reach the full row"
    return start, end


def test_shift_end_on_a_full_row_stops_before_its_line_break(full):
    start, end = start_on_full_row(full)

    full.send_key("shift+End")
    time.sleep(0.3)

    assert caret(full) == end, (
        f"shift+End left the caret at {caret(full) - end:+d} from the end of "
        "the row, not on it"
    )
    assert selected(full) == full.text()[start:end]

    full.send_key("shift+Down")
    time.sleep(0.3)
    assert selected(full).startswith(full.text()[start:end] + "\n"), (
        "shift+Down from the end of the row left its line break out"
    )
    full.send_key("Escape")
    time.sleep(0.3)


def test_word_move_to_the_end_of_a_full_row_stops_before_its_line_break(full):
    start, end = start_on_full_row(full)
    full.send_key("ctrl+Right")
    time.sleep(0.3)

    full.send_key("ctrl+shift+Right")
    time.sleep(0.3)

    assert caret(full) == end
    assert selected(full) == " word"
    full.send_key("Escape")
    time.sleep(0.3)
