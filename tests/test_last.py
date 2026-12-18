import json
from pathlib import Path

import numpy as np
import pytest

from resizing3d import cli, last, viewer
from resizing3d.background import Cutout


def test_the_last_folder_is_remembered_and_read_back(tmp_path):
    folder = tmp_path / "vase"
    folder.mkdir()

    assert last.remember(folder) is True

    assert last.recall() == folder.resolve()


def test_nothing_is_remembered_at_first():
    assert last.recall() is None


def test_only_the_last_one_is_kept(tmp_path):
    last.remember(tmp_path / "first")
    last.remember(tmp_path / "second")

    assert last.recall() == (tmp_path / "second").resolve()


@pytest.mark.parametrize(
    "content", ["", "not json", "[]", '{"other": 1}', '{"folder": 5}', '{"folder": ""}']
)
def test_a_damaged_file_is_read_as_nothing(content):
    directory = last.config_dir()
    directory.mkdir(parents=True)
    (directory / "last.json").write_text(content, "utf-8")

    assert last.recall() is None


def test_a_settings_folder_that_cannot_be_written_never_stops_the_tool(tmp_path, monkeypatch):
    blocker = tmp_path / "a file, not a folder"
    blocker.write_text("x", "utf-8")
    monkeypatch.setenv("RESIZING3D_HOME", str(blocker / "inside"))

    assert last.remember(tmp_path) is False
    assert last.recall() is None


@pytest.mark.parametrize(
    "platform,variables,expected",
    [
        (
            "win32",
            {"LOCALAPPDATA": "C:/Users/me/AppData/Local"},
            "C:/Users/me/AppData/Local/resizing3d",
        ),
        ("linux", {"XDG_CONFIG_HOME": "/home/me/.cfg"}, "/home/me/.cfg/resizing3d"),
    ],
)
def test_the_settings_live_in_the_user_folder_of_each_system(
    monkeypatch, platform, variables, expected
):
    monkeypatch.delenv("RESIZING3D_HOME")
    monkeypatch.setattr(last.sys, "platform", platform)
    for name, value in variables.items():
        monkeypatch.setenv(name, value)

    assert last.config_dir() == Path(expected)


def test_the_file_holds_only_the_folder_path(tmp_path):
    last.remember(tmp_path)

    assert json.loads((last.config_dir() / "last.json").read_text("utf-8")) == {
        "folder": str(tmp_path.resolve())
    }


def fake_server(monkeypatch):
    """Replace the real server, so `serve` returns at once like a Ctrl+C."""

    class Stub:
        server_address = ("127.0.0.1", 9)

        def serve_forever(self):
            raise KeyboardInterrupt

        def server_close(self):
            pass

    monkeypatch.setattr(viewer, "make_server", lambda folder, port: Stub())
    monkeypatch.setattr(viewer.webbrowser, "open", lambda url: True)


def test_showing_a_folder_makes_it_the_last_one(monkeypatch, tmp_path):
    fake_server(monkeypatch)

    viewer.serve(tmp_path, open_browser=False, report=lambda message: None)

    assert last.recall() == tmp_path.resolve()


def test_last_shows_the_remembered_folder_again(monkeypatch, tmp_path):
    shown = []
    monkeypatch.setattr(viewer, "serve", lambda folder, *args: shown.append(folder))
    last.remember(tmp_path)

    assert cli.main(["last", "--no-browser"]) == 0

    assert shown == [tmp_path.resolve()]


def test_last_without_a_model_yet_explains_what_to_do(capsys):
    assert cli.main(["last"]) == 1

    assert "no last model yet" in capsys.readouterr().err


def test_last_with_the_folder_gone_says_so(tmp_path, capsys):
    last.remember(tmp_path / "deleted")

    assert cli.main(["last"]) == 1

    err = capsys.readouterr().err
    assert "folder is gone" in err and "resizing3d view" in err


def test_a_conversion_makes_its_folder_the_last_one(monkeypatch, tmp_path):
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True
    monkeypatch.setattr(
        cli, "silhouette_from_photo", lambda p, report: Cutout(mask, (0.5, 0.5, 0.5))
    )

    assert cli.main(["vase.png", "--height", "300", "-o", str(tmp_path / "vase")]) == 0

    assert last.recall() == (tmp_path / "vase").resolve()
