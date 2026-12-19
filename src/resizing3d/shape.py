"""Build a true-to-size solid from the outline of a round object.

The outline is measured in pixels. One real dimension, the height, turns it into
millimetres. The mesh module then spins it into a closed mesh and writes the file.
"""

import json
import math
import struct
from pathlib import Path

import numpy as np

from resizing3d.flat import profile_polygon, write_dxf, write_svg
from resizing3d.mesh import (
    MeshError,
    is_closed,
    revolve,
    write_3mf,
    write_glb,
    write_obj,
    write_stl,
)
from resizing3d.profile import Profile, smooth

RECIPE = "model.json"  # what is needed to build the model again at another height
UNITS_MM = {"mm": 1.0, "cm": 10.0, "m": 1000.0, "in": 25.4}
MIN_HEIGHT_MM, MAX_HEIGHT_MM = 1.0, 10_000.0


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
    """Write the model in a folder: 3D files and flat outline, all named after the folder."""
    folder = Path(folder).resolve()
    vertices, normals, triangles = build_mesh(profile, height_mm, wall_mm)
    polygon = profile_polygon(to_millimetres(profile, height_mm), wall_mm)
    try:
        files = {
            "glb": write_glb(folder / f"{folder.name}.glb", vertices, normals, triangles, colour),
            "obj": write_obj(folder / f"{folder.name}.obj", vertices, normals, triangles, colour),
            "stl": write_stl(folder / f"{folder.name}.stl", vertices, triangles),
            "3mf": write_3mf(
                folder / f"{folder.name}.3mf", vertices, triangles, colour, folder.name
            ),
            "svg": write_svg(folder / f"{folder.name}.svg", polygon),
            "dxf": write_dxf(folder / f"{folder.name}.dxf", polygon),
        }
    except MeshError as error:
        raise ShapeError(str(error)) from error
    save_recipe(folder, profile, height_mm, colour, wall_mm)
    return files


def save_recipe(
    folder: Path,
    profile: Profile,
    height_mm: float,
    colour: tuple[float, float, float] | None,
    wall_mm: float | None,
) -> None:
    """Keep the measured outline next to the model, so the height can change later.

    Only numbers are stored, never the photo: the outline is all the model is made from.
    """
    recipe = {
        "radii_px": [float(r) for r in profile.radii_px],
        "axis_px": float(profile.axis_px),
        "height_px": int(profile.height_px),
        "height_mm": float(height_mm),
        "colour": None if colour is None else [float(c) for c in colour],
        "wall_mm": None if wall_mm is None else float(wall_mm),
    }
    (Path(folder) / RECIPE).write_text(json.dumps(recipe), "utf-8")


def load_recipe(folder: Path) -> dict | None:
    """Return the saved recipe of a model folder, or None for a folder made without one."""
    path = Path(folder) / RECIPE
    if not path.is_file():
        return None
    try:
        recipe = json.loads(path.read_text("utf-8"))
        radii = np.array(recipe["radii_px"], dtype=float)
        if radii.ndim != 1 or len(radii) < 2 or not np.isfinite(radii).all():
            raise ValueError("bad outline")
        recipe["profile"] = Profile(radii, float(recipe["axis_px"]), int(recipe["height_px"]))
        recipe["height_mm"] = float(recipe["height_mm"])
        recipe["wall_mm"] = None if recipe.get("wall_mm") is None else float(recipe["wall_mm"])
        colour = recipe.get("colour")
        recipe["colour"] = None if colour is None else tuple(float(c) for c in colour)
    except (ValueError, KeyError, TypeError, OSError) as error:
        raise ShapeError(f"{RECIPE} is damaged, so the height cannot be changed") from error
    return recipe


def height_in_mm(value: float, unit: str) -> float:
    """Turn a height in mm, cm, m or inches into millimetres, within a sane range."""
    if unit not in UNITS_MM:
        raise ValueError(f"The unit must be one of {', '.join(UNITS_MM)}")
    if not isinstance(value, int | float) or isinstance(value, bool) or not math.isfinite(value):
        raise ValueError("The height must be a number")
    height_mm = value * UNITS_MM[unit]
    if not MIN_HEIGHT_MM <= height_mm <= MAX_HEIGHT_MM:
        raise ValueError(
            f"The height must be between {MIN_HEIGHT_MM:g} mm and {MAX_HEIGHT_MM / 1000:g} m"
        )
    return height_mm


def regenerate(folder: Path, height_mm: float) -> dict[str, Path]:
    """Build the model of a folder again at another height, from its saved outline.

    The shape is the same outline scaled, so nothing about the photo is measured again.
    A hollow model keeps its wall thickness in millimetres: a taller object is not
    thicker, only taller.
    """
    recipe = load_recipe(folder)
    if recipe is None:
        raise ShapeError("This model was made without its outline, so the height cannot change")
    try:
        return build_model(
            recipe["profile"], height_mm, folder, recipe["colour"], recipe["wall_mm"]
        )
    except ValueError as error:  # for example a wall that does not fit the new height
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
