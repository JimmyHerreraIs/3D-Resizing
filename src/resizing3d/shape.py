"""Build a true-to-size solid from the outline of a round object.

The outline is measured in pixels. One real dimension, the height, turns it into
millimetres. Sculta, run as a separate program, spins it into a closed mesh.
"""

import json
import os
import shutil
import struct
import subprocess
from pathlib import Path

import numpy as np

from resizing3d.profile import Profile, smooth

SEGMENTS = 96
_DEFAULT_CLI = Path(__file__).resolve().parents[2] / "node_modules/sculta-3d/bin/sculta.mjs"


class ShapeError(RuntimeError):
    """The solid could not be built."""


def to_millimetres(profile: Profile, height_mm: float) -> list[tuple[float, float]]:
    """Return (radius, z) points in millimetres, from the base up to the top."""
    if not height_mm > 0:
        raise ValueError("The height must be a positive number of millimetres")
    scale = height_mm / profile.height_px
    radii = smooth(profile.radii_px)
    if (radii <= 0).any():
        raise ValueError("The silhouette has empty rows")
    # The profile is stored top to bottom, the solid is built bottom to top.
    last = len(radii) - 1
    return [(float(r) * scale, i / last * height_mm) for i, r in enumerate(radii[::-1])]


def hollow_outline(points: list[tuple[float, float]], wall_mm: float) -> list[tuple[float, float]]:
    """Return a closed outline that goes up the outer wall and down the inner one.

    Spun around the axis it gives a container: walls `wall_mm` thick, a floor of
    the same thickness and an open mouth. The inner wall is the outer one moved
    `wall_mm` toward the axis, so on steep slopes it is a little thinner.
    """
    height = points[-1][1]
    if not 0 < wall_mm < height / 2:
        raise ValueError("The wall must be positive and thinner than half the height")
    radii = [r for r, _ in points]
    heights = [z for _, z in points]
    # The floor ends where the inner wall starts: the outer radius at that height.
    inner = [(np.interp(wall_mm, heights, radii) - wall_mm, wall_mm)]
    inner += [(r - wall_mm, z) for r, z in points if z > wall_mm]
    if min(r for r, _ in inner) < 1:
        raise ValueError("The wall is too thick for the narrowest part of the object")
    return [(0.0, 0.0), *points, *reversed(inner), (0.0, wall_mm)]


def sculta_script(
    points: list[tuple[float, float]],
    colour: tuple[float, float, float] | None = None,
    wall_mm: float | None = None,
) -> str:
    """Write the program that spins the outline around the vertical axis."""
    if wall_mm is None:
        # Both ends go back to the axis (radius 0), so the base and the top are closed.
        outline = [(0.0, points[0][1]), *points, (0.0, points[-1][1])]
    else:
        outline = hollow_outline(points, wall_mm)
    pairs = ", ".join(f"({r:.3f}, {z:.3f})" for r, z in outline)
    script = f'units("mm")\nshape = revolve([{pairs}], segs={SEGMENTS})'
    if colour is not None:
        red, green, blue = colour
        script += f" | color({red:.3f}, {green:.3f}, {blue:.3f})"
    return script + "\n"


def build_glb(
    profile: Profile,
    height_mm: float,
    output: Path,
    colour: tuple[float, float, float] | None = None,
    wall_mm: float | None = None,
) -> Path:
    """Export the solid as a GLB file, in metres as the format requires."""
    script = sculta_script(to_millimetres(profile, height_mm), colour, wall_mm)
    node = shutil.which("node")
    cli = Path(os.environ.get("SCULTA_CLI", _DEFAULT_CLI))
    if node is None or not cli.is_file():
        raise ShapeError("Sculta was not found. Install Node.js and run `npm ci --ignore-scripts`")
    output = Path(output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    # --strict makes Sculta fail instead of exporting a mesh that is not closed.
    result = subprocess.run(
        [node, str(cli), "eval", "--strict", "--out", str(output), "-"],
        input=script,
        capture_output=True,
        text=True,
        timeout=60,
    )
    if result.returncode != 0:
        raise ShapeError(f"Sculta failed: {(result.stderr or result.stdout).strip()}")
    return output


def read_gltf(path: Path) -> dict:
    """Return the JSON description inside a GLB file."""
    data = Path(path).read_bytes()
    # A GLB is a 12 byte header followed by a JSON chunk: length, type, content.
    length = struct.unpack_from("<I", data, 12)[0]
    return json.loads(data[20 : 20 + length])


def glb_size(path: Path) -> tuple[float, float, float]:
    """Return width, height and depth of a GLB in metres (glTF is Y-up)."""
    gltf = read_gltf(path)
    bounds = [
        gltf["accessors"][primitive["attributes"]["POSITION"]]
        for mesh in gltf["meshes"]
        for primitive in mesh["primitives"]
    ]
    return tuple(
        max(b["max"][axis] for b in bounds) - min(b["min"][axis] for b in bounds)
        for axis in range(3)
    )
