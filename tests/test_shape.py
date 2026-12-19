import numpy as np
import pytest

from resizing3d.profile import measure_profile
from resizing3d.shape import (
    ShapeError,
    build_glb,
    build_model,
    closed_outline,
    glb_size,
    height_in_mm,
    hollow_outline,
    load_recipe,
    read_gltf,
    regenerate,
    to_millimetres,
)


def cylinder():
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True  # 160 px tall, 80 px wide
    return measure_profile(mask)


def test_pixels_become_millimetres():
    points = to_millimetres(cylinder(), height_mm=320)

    assert points[0] == (80, 0)
    assert points[-1] == (80, 320)


@pytest.mark.parametrize("height", [0, -5, float("nan")])
def test_height_must_be_positive(height):
    with pytest.raises(ValueError):
        to_millimetres(cylinder(), height)


def test_the_outline_is_closed_on_the_axis():
    outline = closed_outline([(40.0, 0.0), (30.0, 100.0)])

    assert outline == [(0, 0), (40, 0), (30, 100), (0, 100)]


def test_glb_has_the_real_size_in_metres(tmp_path):
    output = build_glb(cylinder(), height_mm=300, output=tmp_path / "cylinder.glb")

    width, height, depth = glb_size(output)

    assert height == pytest.approx(0.300, abs=1e-4)
    assert width == pytest.approx(0.150, abs=1e-3)
    assert depth == pytest.approx(0.150, abs=1e-3)


def test_the_model_carries_the_colour_of_the_photo(tmp_path):
    output = build_glb(cylinder(), 300, tmp_path / "blue.glb", colour=(1.0, 0.5, 0.0))

    factor = read_gltf(output)["materials"][0]["pbrMetallicRoughness"]["baseColorFactor"]

    # glTF stores linear light, so the screen value 0.5 becomes about 0.214.
    assert factor == pytest.approx([1.0, 0.2140, 0.0, 1.0], abs=1e-3)


def triangles(path):
    gltf = read_gltf(path)
    return (
        sum(
            gltf["accessors"][p["indices"]]["count"]
            for m in gltf["meshes"]
            for p in m["primitives"]
        )
        // 3
    )


def test_hollow_outline_goes_up_the_outer_wall_and_down_the_inner_one():
    outline = hollow_outline([(40.0, 0.0), (40.0, 100.0)], wall_mm=2)

    assert outline == [(0, 0), (40, 0), (40, 100), (38, 100), (38, 2), (0, 2)]


def test_a_hollow_model_has_an_inner_surface(tmp_path):
    solid = build_glb(cylinder(), height_mm=300, output=tmp_path / "solid.glb")
    hollow = build_glb(cylinder(), height_mm=300, output=tmp_path / "hollow.glb", wall_mm=3)

    assert glb_size(hollow) == pytest.approx(glb_size(solid), abs=1e-4)
    assert triangles(hollow) > triangles(solid)


@pytest.mark.parametrize("wall", [0, -1, 200])
def test_the_wall_must_fit_the_object(wall):
    with pytest.raises(ValueError):
        hollow_outline([(40.0, 0.0), (40.0, 100.0)], wall_mm=wall)


def test_a_wall_thicker_than_the_narrowest_part_is_refused():
    with pytest.raises(ValueError, match="too thick"):
        hollow_outline([(40.0, 0.0), (5.0, 100.0)], wall_mm=4.5)


@pytest.mark.parametrize(
    "value,unit,expected",
    [(200, "mm", 200), (20, "cm", 200), (0.2, "m", 200), (8, "in", 203.2), (30.5, "cm", 305)],
)
def test_heights_in_any_unit_become_millimetres(value, unit, expected):
    assert height_in_mm(value, unit) == pytest.approx(expected)


@pytest.mark.parametrize(
    "value,unit",
    [
        (0.5, "mm"),
        (20_000, "mm"),
        (11, "m"),
        (0, "cm"),
        (-3, "cm"),
        (float("nan"), "mm"),
        (True, "mm"),
        ("20", "cm"),
        (20, "yards"),
    ],
)
def test_a_height_out_of_range_or_with_a_wrong_unit_is_refused(value, unit):
    with pytest.raises(ValueError):
        height_in_mm(value, unit)


def test_a_model_keeps_its_outline_for_a_later_change(tmp_path):
    folder = tmp_path / "vase"
    build_model(cylinder(), 300, folder, colour=(0.2, 0.4, 0.8), wall_mm=3)

    recipe = load_recipe(folder)

    assert recipe["height_mm"] == 300 and recipe["wall_mm"] == 3
    assert recipe["colour"] == (0.2, 0.4, 0.8)
    assert recipe["profile"].height_px == 160
    assert list(recipe["profile"].radii_px) == pytest.approx(list(cylinder().radii_px))


def test_a_folder_without_a_recipe_has_none_and_cannot_change(tmp_path):
    folder = tmp_path / "old"
    folder.mkdir()

    assert load_recipe(folder) is None
    with pytest.raises(ShapeError, match="without its outline"):
        regenerate(folder, 500)


def test_a_damaged_recipe_is_explained(tmp_path):
    folder = tmp_path / "bad"
    folder.mkdir()
    (folder / "model.json").write_text('{"radii_px": "oops"}', "utf-8")

    with pytest.raises(ShapeError, match="damaged"):
        load_recipe(folder)


def test_a_taller_model_is_the_same_shape_scaled(tmp_path):
    folder = tmp_path / "vase"
    files = build_model(cylinder(), 300, folder)
    before = glb_size(files["glb"])

    regenerate(folder, 600)

    after = glb_size(files["glb"])
    assert after == pytest.approx(tuple(2 * side for side in before), rel=1e-4)
    assert load_recipe(folder)["height_mm"] == 600


def test_a_taller_hollow_model_keeps_the_thickness_of_its_walls(tmp_path):
    folder = tmp_path / "bottle"
    files = build_model(cylinder(), 300, folder, wall_mm=3)

    regenerate(folder, 600)

    # The wall is 3 mm at any height, so the hollow volume grows with the object but the
    # material (outer minus inner) does not double in thickness: check the recipe and the
    # inner radius straight from the outline.
    assert load_recipe(folder)["wall_mm"] == 3
    outline = hollow_outline(to_millimetres(cylinder(), 600), 3)
    assert min(r for r, z in outline if r > 0) == pytest.approx(150 - 3)
    assert glb_size(files["glb"])[1] == pytest.approx(0.6, abs=1e-4)


def test_a_wall_that_no_longer_fits_the_new_height_is_refused_and_nothing_changes(tmp_path):
    folder = tmp_path / "bottle"
    files = build_model(cylinder(), 300, folder, wall_mm=3)
    before = files["glb"].read_bytes()

    with pytest.raises(ShapeError, match="wall"):
        regenerate(folder, 5)  # half of 5 mm is less than the 3 mm wall

    assert files["glb"].read_bytes() == before
    assert load_recipe(folder)["height_mm"] == 300


def test_changing_the_height_rebuilds_the_3mf_too(tmp_path):
    import xml.etree.ElementTree as ET
    import zipfile

    folder = tmp_path / "vase"
    files = build_model(cylinder(), 300, folder)

    regenerate(folder, 600)

    with zipfile.ZipFile(files["3mf"]) as package:
        root = ET.fromstring(package.read("3D/3dmodel.model"))
    ns = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
    heights = [float(v.get("z")) for v in root.iterfind(".//m:vertex", ns)]
    assert max(heights) == pytest.approx(600, abs=1e-3)
