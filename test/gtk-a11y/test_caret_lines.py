"""Caret mode on lines whose shape needs care: indentation and wide text.

`test_caret_mode.py` walks plain words. The lines here are the ones where
what Orca hears depends on more than the caret landing on the right cell:
spaces it does not speak, and a character two cells wide that is one
character to AT-SPI.
"""

from __future__ import annotations

import time

import gi
import pytest

gi.require_version("Atspi", "2.0")
from gi.repository import Atspi  # noqa: E402

import harness  # noqa: E402


INDENTED = "    x"
WIDE = "A日"

SEED = f"""#!/bin/sh
printf '%s\\n' '{INDENTED}'
printf '%s\\n' '{WIDE}'
printf '%s\\n' '{harness.READY_MARKER}'
exec cat
"""


@pytest.fixture(scope="module")
def session(launch):
    return launch(SEED)


@pytest.fixture(autouse=True)
def caret_mode(session):
    session.send_key("F7")
    time.sleep(0.3)
    yield session
    session.send_key("Escape")
    time.sleep(0.3)


def caret(session) -> int:
    return Atspi.Text.get_caret_offset(session.terminal)


def line_start(session, row: int) -> int:
    text = session.text()
    start = 0
    for _ in range(row):
        start = text.index("\n", start) + 1
    return start


def test_word_movement_announces_past_the_indentation(session):
    """Crossing only spaces is silent in Orca, so the landing is announced."""
    session.send_key("ctrl+Home")
    time.sleep(0.3)

    with harness.Events("object:announcement") as events:
        session.send_key("ctrl+Right")
        events.pump(1.0)

    print(f"\n  ctrl+Right from the indentation:\n{events.summary()}")
    assert caret(session) == INDENTED.index("x")
    assert [r["data"] for r in events.records] == ["x"], (
        "ctrl+Right out of the indentation should announce the character it "
        "landed on, once"
    )


def test_end_over_the_indentation_is_not_announced(session):
    """End crosses only spaces here too, but its caret event is enough."""
    session.send_key("ctrl+Home")
    time.sleep(0.3)

    with harness.Events("object:announcement", "object:text-caret-moved") as events:
        session.send_key("End")
        events.pump(1.0)

    print(f"\n  End from the indentation:\n{events.summary()}")
    assert caret(session) == INDENTED.index("x")
    assert events.of_type("text-caret-moved"), "End emitted no caret event"
    assert not events.of_type("announcement"), (
        "End announced the character it landed on, on top of its caret event"
    )


def test_shift_end_goes_past_a_wide_character(session):
    """The caret must not stop on the second cell of the last character."""
    session.send_key("ctrl+Home")
    session.send_key("Down")
    session.send_key("Home")
    time.sleep(0.3)
    start = line_start(session, 1)
    assert caret(session) == start

    session.send_key("shift+End")
    time.sleep(0.3)

    assert caret(session) - start == len(WIDE), (
        f"shift+End left the caret at offset {caret(session) - start} of "
        f"{WIDE!r}, inside its last character"
    )
    r = Atspi.Text.get_selection(session.terminal, 0)
    selected = Atspi.Text.get_text(session.terminal, r.start_offset, r.end_offset)
    assert selected == WIDE
