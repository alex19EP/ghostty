"""Navigation from past the last cell of the screen, from review.

The caret sits after the bottom-right cell, or after the last character of
the bottom row, once Shift+End, a word move or Right takes it there. These
check that it moves on from that position like from any other.
"""

import time
from gi.repository import Atspi
import harness


def offset(session):
    return Atspi.Text.get_caret_offset(session.terminal)


def press(session, key):
    session.send_key(key)
    time.sleep(0.2)


def test_right_after_last_row_grows(launch, tmp_path):
    trigger = tmp_path / "append"
    session = launch(f"""#!/bin/sh
set -- $(stty size)
printf '\\033[H%s\\033[%d;1Habc' '{harness.READY_MARKER}' "$1"
while [ ! -f '{trigger}' ]; do sleep 0.05; done
printf 'de'
exec cat
""", instance="review-append")
    press(session, "F7")
    press(session, "ctrl+End")
    start = session.text().rindex("abc")
    assert offset(session) == start + 2
    press(session, "Right")
    assert offset(session) == start + 3
    trigger.touch()
    session.wait_for_text(lambda text: text.endswith("abcde"), "new output")
    assert offset(session) == start + 3
    press(session, "Right")
    assert offset(session) - start == 4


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
