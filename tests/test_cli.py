import sys

import numpy as np
import pytest

from resizing3d import cli
from resizing3d.background import BackgroundError, Cutout, silhouette_from_photo
from resizing3d.shape import read_gltf


def round_mask():
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True
    return mask


def mask_with_handle():
    mask = round_mask()
    mask[60:120, 160:175] = True
    return mask


def use_mask(monkeypatch, mask):
    """Replace background removal, so the tests need no model or photo."""
    monkeypatch.setattr(
        cli, "silhouette_from_photo", lambda photo, report: Cutout(mask, (0.2, 0.4, 0.8))
    )


def test_photo_and_height_give_a_model(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())
    output = tmp_path / "vase"

    code = cli.main(["vase.png", "--height", "300", "-o", str(output)])

    assert code == 0
    assert (output / "vase.glb").is_file()
    assert "300 mm high, 150 mm wide" in capsys.readouterr().out


def test_the_slow_step_is_announced_before_it_starts(monkeypatch, capsys):
    seen = []

    def slow_step(photo, report):
        report("Removing the background...")
        seen.append(capsys.readouterr().err)  # what was printed up to this moment
        raise BackgroundError("stop here")

    monkeypatch.setattr(cli, "silhouette_from_photo", slow_step)

    cli.main(["vase.png", "--height", "300"])

    assert "Removing the background" in seen[0]


def test_an_object_that_is_not_round_is_refused(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, mask_with_handle())
    output = tmp_path / "mug"

    code = cli.main(["mug.png", "--height", "90", "-o", str(output)])

    assert code == cli.EXIT_NOT_ROUND
    assert not output.exists()
    assert "--force" in capsys.readouterr().err


def test_force_builds_it_anyway(monkeypatch, tmp_path):
    use_mask(monkeypatch, mask_with_handle())
    output = tmp_path / "mug"

    assert cli.main(["mug.png", "--height", "90", "-o", str(output), "--force"]) == 0
    assert (output / "mug.glb").is_file()


def test_a_wrong_height_is_reported(monkeypatch, capsys):
    use_mask(monkeypatch, round_mask())

    assert cli.main(["vase.png", "--height", "-1"]) == cli.EXIT_ERROR
    assert "positive" in capsys.readouterr().err


def test_missing_layerkit_is_explained(monkeypatch):
    monkeypatch.setitem(sys.modules, "layerkit", None)  # makes the import fail

    with pytest.raises(BackgroundError, match="pip install"):
        silhouette_from_photo("vase.png")


def test_the_photo_colour_reaches_the_model(monkeypatch, tmp_path):
    use_mask(monkeypatch, round_mask())
    output = tmp_path / "blue"

    cli.main(["blue.png", "--height", "300", "-o", str(output)])

    red, green, blue, _ = read_gltf(output / "blue.glb")["materials"][0]["pbrMetallicRoughness"][
        "baseColorFactor"
    ]
    assert blue > green > red


def test_hollow_is_optional_and_announced(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())

    assert cli.main(["a.png", "--height", "300", "-o", str(tmp_path / "a")]) == 0
    assert "the top is closed" in capsys.readouterr().out

    assert cli.main(["a.png", "--height", "300", "--hollow", "3", "-o", str(tmp_path / "b")]) == 0
    assert "hollow, 3 mm walls, open top" in capsys.readouterr().out


def test_a_wall_that_does_not_fit_is_reported(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())

    code = cli.main(["a.png", "--height", "300", "--hollow", "500", "-o", str(tmp_path / "a")])

    assert code == cli.EXIT_ERROR
    assert "wall" in capsys.readouterr().err.lower()


def test_without_a_photo_the_picker_opens_and_the_model_goes_next_to_it(monkeypatch, tmp_path):
    use_mask(monkeypatch, round_mask())
    photo = tmp_path / "vase.jpg"
    monkeypatch.setattr(cli, "pick_photo", lambda: photo)

    assert cli.main(["--height", "300"]) == 0
    assert (tmp_path / "vase" / "vase.glb").is_file()


def test_cancelling_the_picker_ends_quietly(monkeypatch, capsys):
    monkeypatch.setattr(cli, "pick_photo", lambda: None)

    assert cli.main(["--height", "300"]) == 0
    assert "nothing to do" in capsys.readouterr().err


def test_without_a_height_it_is_asked(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())
    monkeypatch.setattr(cli, "ask_height", lambda: 300.0)

    assert cli.main(["vase.png", "-o", str(tmp_path / "vase")]) == 0
    assert "300 mm high" in capsys.readouterr().out


def test_a_picker_that_cannot_open_is_reported(monkeypatch, capsys):
    def broken():
        raise cli.PromptError("The file picker cannot open here. Give the photo path instead")

    monkeypatch.setattr(cli, "pick_photo", broken)

    assert cli.main(["--height", "300"]) == cli.EXIT_ERROR
    assert "photo path" in capsys.readouterr().err


def test_the_folder_gets_the_files_and_says_what_each_is_for(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())
    folder = tmp_path / "vase"

    assert cli.main(["vase.png", "--height", "300", "-o", str(folder)]) == 0

    assert sorted(path.name for path in folder.iterdir()) == [
        "model.json",
        "vase.3mf",
        "vase.dxf",
        "vase.glb",
        "vase.mtl",
        "vase.obj",
        "vase.stl",
        "vase.svg",
    ]
    out = capsys.readouterr().out
    assert "vase.stl  to 3D print" in out
    assert "vase.3mf  to 3D print with colour" in out
    assert "vase.svg  flat outline" in out and "vase.dxf  flat outline" in out
    assert "vase.obj  to edit" in out


def test_after_the_model_the_viewer_opens_if_the_person_says_yes(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())
    opened = []
    monkeypatch.setattr(cli, "confirm", lambda question: True)
    monkeypatch.setattr(cli, "serve", lambda folder, **options: opened.append(folder))

    assert cli.main(["a.png", "--height", "300", "-o", str(tmp_path / "a")]) == 0

    assert opened == [(tmp_path / "a").resolve()]
    assert "See it in your browser" not in capsys.readouterr().out


def test_if_the_person_says_no_the_command_to_see_it_is_printed(monkeypatch, tmp_path, capsys):
    use_mask(monkeypatch, round_mask())
    monkeypatch.setattr(cli, "confirm", lambda question: False)
    monkeypatch.setattr(cli, "serve", lambda *args, **options: pytest.fail("must not open"))

    assert cli.main(["a.png", "--height", "300", "-o", str(tmp_path / "a")]) == 0

    assert 'resizing3d view "' in capsys.readouterr().out


def test_view_opens_the_viewer_without_asking(monkeypatch, tmp_path):
    use_mask(monkeypatch, round_mask())
    opened = []
    monkeypatch.setattr(cli, "confirm", lambda question: pytest.fail("must not ask"))
    monkeypatch.setattr(cli, "serve", lambda folder, **options: opened.append(folder))

    assert cli.main(["a.png", "--height", "300", "--view", "-o", str(tmp_path / "a")]) == 0

    assert len(opened) == 1
