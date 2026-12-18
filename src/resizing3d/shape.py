"""Build a true-to-size solid from the outline of a round object.

The outline is measured in pixels. One real dimension, the height, turns it into
millimetres. The mesh module then spins it into a closed mesh and writes the file.
"""

import json
import struct
from pathlib import Path

import numpy as np

from resizing3d.mesh import MeshError, is_closed, revolve, write_glb, write_obj, write_stl
from resizing3d.profile import Profile, smooth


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


def closed_outline(
    points: list[tuple[float, float]], wall_mm: float | None = None
) -> list[tuple[float, float]]:
    """Return the outline to spin: solid by default, a container if `wall_mm` is given."""
    if wall_mm is not None:
        return hollow_outline(points, wall_mm)
    # Both ends go back to the axis (radius 0), so the base and the top are closed.
    return [(0.0, points[0][1]), *points, (0.0, points[-1][1])]


def build_mesh(
    profile: Profile, height_mm: float, wall_mm: float | None = None
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Return the closed mesh (vertices in mm, normals, triangles) of the object."""
    outline = closed_outline(to_millimetres(profile, height_mm), wall_mm)
    try:
        vertices, normals, triangles = revolve(outline)
    except MeshError as error:
        raise ShapeError(str(error)) from error
    # A mesh with holes or flipped faces would break in the viewers and printers.
    if not is_closed(vertices, triangles):
        raise ShapeError("The mesh is not closed, so it was not exported")
    return vertices, normals, triangles


def build_glb(
    profile: Profile,
    height_mm: float,
    output: Path,
    colour: tuple[float, float, float] | None = None,
    wall_mm: float | None = None,
) -> Path:
    """Export the solid as a GLB file, in metres as the format requires."""
    vertices, normals, triangles = build_mesh(profile, height_mm, wall_mm)
    try:
        return write_glb(Path(output).resolve(), vertices, normals, triangles, colour)
    except MeshError as error:
        raise ShapeError(str(error)) from error


def build_model(
    profile: Profile,
    height_mm: float,
    folder: Path,
    colour: tuple[float, float, float] | None = None,
    wall_mm: float | None = None,
) -> dict[str, Path]:
    """Write the model in a folder as GLB, OBJ and STL, all named after the folder."""
    folder = Path(folder).resolve()
    vertices, normals, triangles = build_mesh(profile, height_mm, wall_mm)
    try:
        return {
            "glb": write_glb(folder / f"{folder.name}.glb", vertices, normals, triangles, colour),
            "obj": write_obj(folder / f"{folder.name}.obj", vertices, normals, triangles, colour),
            "stl": write_stl(folder / f"{folder.name}.stl", vertices, triangles),
        }
    except MeshError as error:
        raise ShapeError(str(error)) from error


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
