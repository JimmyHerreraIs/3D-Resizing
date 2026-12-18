"""Remember the last model folder, so the viewer can be opened again with a short command.

Only one path is kept, in a small file in the user's own configuration folder (never in the
project, never sent anywhere).
"""

import json
import os
import sys
from pathlib import Path

FILE = "last.json"


def config_dir() -> Path:
    """Return the folder where the tool keeps its small settings for this user."""
    home = os.environ.get("RESIZING3D_HOME")  # lets tests and curious people choose
    if home:
        return Path(home)
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config")
    return base / "resizing3d"


def remember(folder: Path) -> bool:
    """Keep the folder as the last one. Return False if it cannot be written.

    Not being able to remember must never stop the tool, so errors are swallowed here.
    """
    try:
        directory = config_dir()
        directory.mkdir(parents=True, exist_ok=True)
        (directory / FILE).write_text(json.dumps({"folder": str(Path(folder).resolve())}), "utf-8")
    except OSError:
        return False
    return True


def recall() -> Path | None:
    """Return the last remembered folder, or None if there is none or the file is unreadable."""
    try:
        data = json.loads((config_dir() / FILE).read_text("utf-8"))
        folder = data["folder"]
    except (OSError, ValueError, KeyError, TypeError):
        return None
    return Path(folder) if isinstance(folder, str) and folder else None
