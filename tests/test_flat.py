import re
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from resizing3d.flat import profile_polygon, write_dxf, write_svg
from resizing3d.profile import measure_profile
from resizing3d.shape import build_model, hollow_outline, regenerate, to_millimetres

BOTTLE = [(40.0, 0.0), (40.0, 100.0), (15.0, 160.0), (15.0, 200.0)]


def area(polygon):
    """Area of a polygon by the shoelace formula."""
    xs, ys = np.array(polygon).T
    return abs(np.dot(xs, np.roll(ys, -1)) - np.dot(ys, np.roll(xs, -1))) / 2


def read_dxf(path):
    """Return the header unit and the vertices of the LWPOLYLINE, reading the pairs."""
    lines = path.read_text("utf-8").splitlines()
    pairs = list(zip(lines[0::2], lines[1::2], strict=True))
    unit = int(pairs[pairs.index(("9", "$INSUNITS")) + 1][1])
    xs = [float(v) for c, v in pairs if c == "10"]
    ys = [float(v) for c, v in pairs if c == "20"]
    return unit, list(zip(xs, ys, strict=True)), pairs


def test_the_solid_outline_has_both_sides_mirrored():
    polygon = profile_polygon(BOTTLE)

    assert len(polygon) == 8
    assert min(x for x, _ in polygon) == -40 and max(x for x, _ in polygon) == 40
    assert min(y for _, y in polygon) == 0 and max(y for _, y in polygon) == 200
    # the area of the front view: two halves, each the area under the radius
    half = area(BOTTLE + [(0.0, 200.0), (0.0, 0.0)])
    assert area(polygon) == pytest.approx(2 * half)


def test_the_hollow_outline_is_the_cut_through_the_axis():
    wall = 3.0
    polygon = profile_polygon(BOTTLE, wall)

    # the cut is the wall material only: less area than the solid, same width and height
    assert area(polygon) < area(profile_polygon(BOTTLE))
    assert max(x for x, _ in polygon) == 40 and max(y for _, y in polygon) == 200
    # it matches the half outline that is spun for the 3D model: the same area
    half = area(hollow_outline(BOTTLE, wall))
    assert area(polygon) == pytest.approx(2 * half)
    # the floor is the wall thick: the lowest inner point is `wall` above the base
    inner_floor = min(y for x, y in polygon if abs(x) < 38 and y > 0)
    assert inner_floor == pytest.approx(wall)


def test_the_svg_has_the_real_size_in_millimetres(tmp_path):
    path = write_svg(tmp_path / "bottle.svg", profile_polygon(BOTTLE))

    root = ET.parse(path).getroot()
    assert root.get("width") == "80.0000mm" and root.get("height") == "200.0000mm"
    assert root.get("viewBox") == "-40.0000 0 80.0000 200.0000"
    d = root.find("{http://www.w3.org/2000/svg}path").get("d")
    numbers = [float(n) for n in re.findall(r"-?\d+\.\d+", d)]
    xs, ys = numbers[0::2], numbers[1::2]
    assert d.startswith("M") and d.endswith("Z")
    assert (min(xs), max(xs)) == (-40, 40)
    # SVG grows downward: the base is at the bottom (y = height), the top at 0
    assert (min(ys), max(ys)) == (0, 200)
    assert ys[0] == 200  # the first point is the base of the right side


def test_the_dxf_says_millimetres_and_has_one_closed_outline(tmp_path):
    polygon = profile_polygon(BOTTLE)
    path = write_dxf(tmp_path / "bottle.dxf", polygon)

    unit, vertices, pairs = read_dxf(path)
    assert unit == 4  # millimetres
    assert np.allclose(vertices, polygon)
    assert pairs.count(("0", "LWPOLYLINE")) == 1
    assert ("70", "1") in pairs  # closed flag
    assert ("90", str(len(polygon))) in pairs
    assert pairs[-1] == ("0", "EOF")


def test_the_model_folder_has_the_svg_and_the_dxf(tmp_path):
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True
    profile = measure_profile(mask)

    files = build_model(profile, 320.0, tmp_path / "can")

    root = ET.parse(files["svg"]).getroot()
    assert root.get("width") == "160.0000mm" and root.get("height") == "320.0000mm"
    unit, vertices, _ = read_dxf(files["dxf"])
    assert unit == 4
    assert max(y for _, y in vertices) == pytest.approx(320.0)
    assert np.allclose(vertices, profile_polygon(to_millimetres(profile, 320.0)), atol=1e-3)


def test_regenerating_the_height_rewrites_the_flat_files(tmp_path):
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True
    build_model(measure_profile(mask), 320.0, tmp_path / "can")

    files = regenerate(tmp_path / "can", 160.0)

    assert ET.parse(files["svg"]).getroot().get("height") == "160.0000mm"
