"""Ask the person for what they did not give on the command line."""

import sys
from collections.abc import Callable
from pathlib import Path

PHOTO_TYPES = [("Photos", "*.jpg *.jpeg *.png *.webp"), ("All files", "*.*")]


class PromptError(RuntimeError):
    """The question could not be asked."""


def pick_photo() -> Path | None:
    """Open the file picker of the system. Return None if the person cancels."""
    try:
        import tkinter
        from tkinter import filedialog
    except ImportError as error:
        raise PromptError(
            "This Python has no file picker (Tk). Give the photo path instead"
        ) from error
    try:
        window = tkinter.Tk()
    except tkinter.TclError as error:  # no screen, for example over SSH
        raise PromptError(
            "The file picker cannot open here. Give the photo path instead"
        ) from error
    window.withdraw()  # only the dialog is wanted, not an empty main window
    window.attributes("-topmost", True)  # so it does not hide behind the terminal
    try:
        chosen = filedialog.askopenfilename(title="Choose the photo", filetypes=PHOTO_TYPES)
    finally:
        window.destroy()
    return Path(chosen) if chosen else None


def parse_height(text: str) -> float:
    """Read a height in millimetres. A comma works as a decimal point."""
    value = float(text.strip().replace(",", "."))
    if not value > 0:  # also rejects nan
        raise ValueError("The height must be a positive number")
    return value


def confirm(question: str, ask: Callable[[str], str] = input) -> bool:
    """Ask a yes or no question, where Enter means yes. Without a person it is always no."""
    if ask is input and not sys.stdin.isatty():
        return False  # a script must never wait for an answer
    try:
        answer = ask(f"{question} [Y/n] ").strip().lower()
    except EOFError:
        return False
    return answer in ("", "y", "yes", "s", "si", "sí")


def ask_height(ask: Callable[[str], str] = input) -> float:
    """Ask for the real height until a valid number comes. Needs a person at the keyboard."""
    if ask is input and not sys.stdin.isatty():
        raise PromptError("No height was given and there is nobody to ask. Use --height")
    while True:
        try:
            answer = ask("Real height of the object in millimetres (30 cm is 300): ")
        except EOFError as error:
            raise PromptError("No height was given. Use --height") from error
        try:
            return parse_height(answer)
        except ValueError:
            print("Write a positive number, for example 300 or 87.5", file=sys.stderr)
