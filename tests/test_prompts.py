import sys
import types
from pathlib import Path

import pytest

from resizing3d import prompts
from resizing3d.prompts import PromptError, ask_height, confirm, parse_height, pick_photo


def fake_tk(monkeypatch, chosen, opened=None):
    """Put a pretend tkinter in place, so no window opens during the tests."""

    class Window:
        def withdraw(self):
            pass

        def attributes(self, *args):
            pass

        def destroy(self):
            if opened is not None:
                opened.append("closed")

    filedialog = types.SimpleNamespace(askopenfilename=lambda **options: chosen)
    tkinter = types.SimpleNamespace(Tk=Window, TclError=RuntimeError, filedialog=filedialog)
    monkeypatch.setitem(sys.modules, "tkinter", tkinter)
    monkeypatch.setitem(sys.modules, "tkinter.filedialog", filedialog)


def test_the_chosen_photo_is_returned_and_the_window_closed(monkeypatch):
    opened = []
    fake_tk(monkeypatch, "C:/fotos/vase.jpg", opened)

    assert pick_photo() == Path("C:/fotos/vase.jpg")
    assert opened == ["closed"]


def test_cancelling_the_picker_gives_nothing(monkeypatch):
    fake_tk(monkeypatch, "")

    assert pick_photo() is None


def test_a_python_without_tk_is_explained(monkeypatch):
    monkeypatch.setitem(sys.modules, "tkinter", None)  # makes the import fail

    with pytest.raises(PromptError, match="photo path"):
        pick_photo()


@pytest.mark.parametrize("text,expected", [("300", 300), (" 87,5 ", 87.5), ("0.5", 0.5)])
def test_heights_are_read_with_a_dot_or_a_comma(text, expected):
    assert parse_height(text) == expected


@pytest.mark.parametrize("text", ["", "abc", "0", "-3", "nan"])
def test_a_bad_height_is_refused(text):
    with pytest.raises(ValueError):
        parse_height(text)


def test_a_bad_answer_is_asked_again(capsys):
    answers = iter(["tall", "-2", "250"])

    assert ask_height(lambda question: next(answers)) == 250
    assert capsys.readouterr().err.count("positive number") == 2


def test_nobody_to_ask_is_an_error_and_not_a_hang(monkeypatch):
    monkeypatch.setattr(prompts.sys, "stdin", types.SimpleNamespace(isatty=lambda: False))

    with pytest.raises(PromptError, match="--height"):
        ask_height()


def test_the_input_ending_is_an_error():
    def closed(question):
        raise EOFError

    with pytest.raises(PromptError, match="--height"):
        ask_height(closed)


@pytest.mark.parametrize("answer", ["", "y", "Yes", "s", "sí"])
def test_enter_and_yes_answers_mean_yes(answer):
    assert confirm("Go on?", lambda question: answer) is True


@pytest.mark.parametrize("answer", ["n", "no", "later"])
def test_anything_else_means_no(answer):
    assert confirm("Go on?", lambda question: answer) is False


def test_a_closed_input_means_no():
    def closed(question):
        raise EOFError

    assert confirm("Go on?", closed) is False


def test_a_script_is_never_asked(monkeypatch):
    monkeypatch.setattr(prompts.sys, "stdin", types.SimpleNamespace(isatty=lambda: False))

    assert confirm("Go on?") is False
