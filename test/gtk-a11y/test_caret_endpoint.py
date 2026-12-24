"""Navigation from past the last cell of the screen, from review.

The caret sits after the bottom-right cell, or after the last character of
the bottom row, once Shift+End, a word move or Right takes it there. These
check that it moves on from that position like from any other.
"""

import time

import pytest
from gi.repository import Atspi
import harness


def offset(session):
    return Atspi.Text.get_caret_offset(session.terminal)


def press(session, key):
    session.send_key(key)
    time.sleep(0.2)


@pytest.mark.parametrize("line_break", [False, True], ids=["same-row", "next-row"])
def test_right_after_output_is_appended(launch, tmp_path, line_break):
    trigger = tmp_path / "append"
    output = r"\r\nde" if line_break else "de"
    expected = "abc\nde" if line_break else "abcde"
    session = launch(f"""#!/bin/sh
set -- $(stty size)
printf '\\033[H%s\\033[%d;1Habc' '{harness.READY_MARKER}' "$1"
while [ ! -f '{trigger}' ]; do sleep 0.05; done
printf '{output}'
exec cat
""", instance=f"review-append-{int(line_break)}")
    press(session, "F7")
    press(session, "ctrl+End")
    start = session.text().rindex("abc")
    assert offset(session) == start + 2
    press(session, "Right")
    assert offset(session) == start + 3
    trigger.touch()
    text = session.wait_for_text(lambda text: text.endswith(expected + "\n"), "new output")
    start = text.rindex("abc")
    assert offset(session) == start + 3
    for target in (4, 5):
        press(session, "Right")
        assert offset(session) - start == target


def test_reverse_single_letter_final_word(launch):
    session = launch(f"""#!/bin/sh
set -- $(stty size)
printf '\\033[H%s\\033[%d;%dHxy z' '{harness.READY_MARKER}' "$1" "$(($2 - 3))"
exec cat
""", instance="review-backward")
    press(session, "F7")
    press(session, "ctrl+End")
    start = session.text().rindex("xy z")
    assert offset(session) == start + 3
    press(session, "ctrl+Right")
    assert offset(session) == start + 4
    press(session, "ctrl+Left")
    assert offset(session) - start == 3
