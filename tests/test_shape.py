import numpy as np
import pytest

from resizing3d.profile import measure_profile
from resizing3d.shape import (
    build_glb,
    closed_outline,
    glb_size,
    hollow_outline,
    read_gltf,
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
