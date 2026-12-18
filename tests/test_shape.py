import numpy as np
import pytest

from resizing3d.profile import measure_profile
from resizing3d.shape import build_glb, glb_size, sculta_script, to_millimetres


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


def test_script_closes_the_outline_on_the_axis():
    script = sculta_script([(40.0, 0.0), (30.0, 100.0)])

    assert 'units("mm")' in script
    assert "(0.000, 0.000), (40.000, 0.000), (30.000, 100.000), (0.000, 100.000)" in script


def test_glb_has_the_real_size_in_metres(tmp_path):
    output = build_glb(cylinder(), height_mm=300, output=tmp_path / "cylinder.glb")

    width, height, depth = glb_size(output)

    assert height == pytest.approx(0.300, abs=1e-4)
    assert width == pytest.approx(0.150, abs=1e-3)
    assert depth == pytest.approx(0.150, abs=1e-3)


def test_script_can_carry_a_colour():
    script = sculta_script([(40.0, 0.0), (30.0, 100.0)], colour=(0.2, 0.4, 0.8))

    assert script.rstrip().endswith("| color(0.200, 0.400, 0.800)")
