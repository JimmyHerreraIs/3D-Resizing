"""Write the flat profile of the object at real size, as SVG and DXF.

The profile is the outline of the object seen from the front, in millimetres: the axis
of the object is x = 0 and the base sits on y = 0, with y growing upward. A hollow
object gives its cross section instead, so the wall can be seen. Both formats are
plain text, so the standard library is enough.
"""

from pathlib import Path

import numpy as np

Point = tuple[float, float]


def profile_polygon(points: list[Point], wall_mm: float | None = None) -> list[Point]:
    """Return the closed outline (x, y in mm) of the front view, base on y = 0.

    `points` are the (radius, height) pairs of the right side, from base to top. The
    left side is the same mirrored. For a hollow object (`wall_mm` given) the outline
    is the cut through the axis: up the outer wall, down the inner one, across the
    floor, and back up and down the other side. It is one closed U-shaped line.
    """
    right = list(points)
    left = [(-r, z) for r, z in reversed(right)]
    if wall_mm is None:
        return right + left
    # Same inner wall as the 3D model: the outer wall moved `wall_mm` toward the axis,
    # starting on the floor, `wall_mm` above the base.
    heights = [z for _, z in right]
    radii = [r for r, _ in right]
    floor = float(np.interp(wall_mm, heights, radii)) - wall_mm
    inner = [(floor, wall_mm)] + [(r - wall_mm, z) for r, z in right if z > wall_mm]
    return right + [*reversed(inner)] + [(-r, z) for r, z in inner] + left


def write_svg(path: Path, polygon: list[Point]) -> Path:
    """Write the outline as an SVG whose size is the real size, in millimetres.

    `width` and `height` carry the unit, so Inkscape, Illustrator and LightBurn open it
    at real size. SVG has y growing downward, so the heights are flipped. The line is a
    thin outline with no fill, the usual way to mark a cut.
    """
    top = max(y for _, y in polygon)
    left = min(x for x, _ in polygon)
    width = max(x for x, _ in polygon) - left
    path_data = " ".join(
        f"{'M' if i == 0 else 'L'}{x:.4f} {top - y:.4f}" for i, (x, y) in enumerate(polygon)
    )
    svg = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width:.4f}mm" height="{top:.4f}mm" '
        f'viewBox="{left:.4f} 0 {width:.4f} {top:.4f}">\n'
        f'<path d="{path_data} Z" fill="none" stroke="#000000" stroke-width="0.1"/>\n'
        "</svg>\n"
    )
    return _write(path, svg)


def write_dxf(path: Path, polygon: list[Point]) -> Path:
    """Write the outline as an ASCII DXF (AutoCAD 2000) with one closed polyline.

    A DXF file is a list of pairs: a group code on one line and its value on the next.
    The header says the unit is millimetres ($INSUNITS 4), and the outline is one
    LWPOLYLINE with the closed flag, so CAD and laser programs get the real size.
    """
    pairs = [
        (0, "SECTION"),
        (2, "HEADER"),
        (9, "$ACADVER"),
        (1, "AC1015"),
        (9, "$INSUNITS"),
        (70, 4),
        (0, "ENDSEC"),
        (0, "SECTION"),
        (2, "ENTITIES"),
        (0, "LWPOLYLINE"),
        (5, "100"),
        (100, "AcDbEntity"),
        (8, "0"),
        (100, "AcDbPolyline"),
        (90, len(polygon)),
        (70, 1),
    ]
    for x, y in polygon:
        pairs += [(10, f"{x:.4f}"), (20, f"{y:.4f}")]
    pairs += [(0, "ENDSEC"), (0, "EOF")]
    return _write(path, "".join(f"{code}\n{value}\n" for code, value in pairs))


def _write(path: Path, text: str) -> Path:
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(text, "utf-8", newline="\n")
    return out
