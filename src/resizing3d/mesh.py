"""Spin an outline into a closed triangle mesh and write it as a GLB file.

The outline is a list of (radius, height) points. Spinning it around the vertical
axis gives a ring of vertices for every point; the triangles join each ring to the
next one. Everything here works in millimetres until the file is written.
"""

import json
import struct
from pathlib import Path

import numpy as np

SEGMENTS = 96
# Two neighbouring outline segments are drawn as a smooth surface when their normals
# differ by less than this angle. Beyond it the corner stays sharp (a base, a rim).
_SMOOTH_COS = np.cos(np.radians(40))
_ON_AXIS = 1e-9


class MeshError(RuntimeError):
    """The mesh could not be built or written."""


def revolve(
    outline: list[tuple[float, float]], segments: int = SEGMENTS
) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Spin the outline and return (vertices, normals, triangles).

    Triangles are listed counter-clockwise seen from outside, so the faces point out
    of the solid. Vertices are in millimetres, with Y as the vertical axis.
    """
    points = [outline[0]]
    for point in outline[1:]:
        if point != points[-1]:  # a repeated point has no direction, so no normal
            points.append(point)
    if len(points) < 2:
        raise MeshError("The outline needs at least two different points")
    if segments < 3:
        raise MeshError("Spinning needs at least 3 segments")

    xy = np.array(points, dtype=float)
    step = np.diff(xy, axis=0)
    # Normal of each outline segment in the (radius, height) plane. Walking up the
    # outer wall it points away from the axis: that is "outside" for the whole solid.
    normals = np.column_stack([step[:, 1], -step[:, 0]])
    normals /= np.linalg.norm(normals, axis=1)[:, None]

    rings: list[tuple[float, float, float, float]] = []  # radius, height, normal r, normal z
    before: list[int] = []  # ring that the segment arriving at each point uses
    after: list[int] = []  # ring that the segment leaving each point uses
    for i, (radius, height) in enumerate(points):
        arriving = normals[i - 1] if i > 0 else None
        leaving = normals[i] if i < len(normals) else None
        if arriving is None or leaving is None:
            sides = [arriving if arriving is not None else leaving]
        elif arriving @ leaving >= _SMOOTH_COS:
            average = arriving + leaving
            sides = [average / np.linalg.norm(average)]
        else:
            sides = [arriving, leaving]  # sharp corner: one ring per side
        first = len(rings)
        for nr, nz in sides:
            rings.append((radius, height, float(nr), float(nz)))
        before.append(first)
        after.append(first + len(sides) - 1)

    angles = np.arange(segments) * (2 * np.pi / segments)
    cosines, sines = np.cos(angles), np.sin(angles)
    vertices, vertex_normals, first_vertex, on_axis = [], [], [], []
    count = 0
    for radius, height, nr, nz in rings:
        axis = radius <= _ON_AXIS  # on the axis a ring collapses into a single vertex
        first_vertex.append(count)
        on_axis.append(axis)
        if axis:
            vertices.append(np.array([[0.0, height, 0.0]]))
            vertex_normals.append(np.array([[0.0, np.sign(nz), 0.0]]))
            count += 1
        else:
            vertices.append(
                np.column_stack([radius * cosines, np.full(segments, height), radius * sines])
            )
            vertex_normals.append(
                np.column_stack([nr * cosines, np.full(segments, nz), nr * sines])
            )
            count += segments

    def index(ring: int, around: np.ndarray) -> np.ndarray:
        if on_axis[ring]:
            return np.full(around.shape, first_vertex[ring])
        return first_vertex[ring] + around

    triangles = []
    around = np.arange(segments)
    next_around = (around + 1) % segments
    for i in range(len(points) - 1):
        low, high = after[i], before[i + 1]
        if on_axis[low] and on_axis[high]:
            continue  # a piece of the axis itself has no surface
        a, d = index(low, around), index(low, next_around)
        b, c = index(high, around), index(high, next_around)
        # Each square of the strip is two triangles. One of them collapses to a line
        # when its ring is on the axis, and is left out.
        triangles.append(np.column_stack([a, b, c])[b != c])
        triangles.append(np.column_stack([a, c, d])[a != d])

    return (
        np.vstack(vertices),
        np.vstack(vertex_normals),
        np.vstack(triangles).astype(np.uint32),
    )


def is_closed(vertices: np.ndarray, triangles: np.ndarray) -> bool:
    """Tell whether the mesh holds water: no holes and every face pointing the same way.

    Vertices that share a position count as one, so a sharp corner (which has two
    rings) still closes. Each edge must be walked once in each direction, by the two
    triangles that share it.
    """
    _, welded = np.unique(np.round(vertices, 6), axis=0, return_inverse=True)
    corners = welded.reshape(-1)[triangles]
    forward = np.concatenate([corners[:, [0, 1]], corners[:, [1, 2]], corners[:, [2, 0]]])
    if (forward[:, 0] == forward[:, 1]).any():
        return False  # a triangle that collapsed into a line
    size = int(corners.max()) + 1
    walked = np.sort(forward[:, 0] * size + forward[:, 1])
    back = np.sort(forward[:, 1] * size + forward[:, 0])
    return bool(len(np.unique(walked)) == len(walked) and np.array_equal(walked, back))


def volume(vertices: np.ndarray, triangles: np.ndarray) -> float:
    """Return the volume enclosed by the mesh, positive when the faces point outward."""
    a, b, c = (vertices[triangles[:, k]] for k in range(3))
    return float(np.einsum("ij,ij->i", a, np.cross(b, c)).sum() / 6)


def _linear(channel: float) -> float:
    """Turn a screen (sRGB) colour channel into the linear value glTF stores."""
    if channel <= 0.04045:
        return channel / 12.92
    return ((channel + 0.055) / 1.055) ** 2.4


def write_glb(
    path: Path,
    vertices_mm: np.ndarray,
    normals: np.ndarray,
    triangles: np.ndarray,
    colour: tuple[float, float, float] | None = None,
) -> Path:
    """Write the mesh as a binary glTF. The format counts in metres, so mm / 1000."""
    positions = (vertices_mm / 1000).astype("<f4")
    # Small meshes fit 16 bit indices, which makes the file a quarter smaller.
    small = len(vertices_mm) <= 65535
    index_type, index_code = ("<u2", 5123) if small else ("<u4", 5125)
    blobs = [
        positions.tobytes(),
        normals.astype("<f4").tobytes(),
        triangles.astype(index_type).tobytes(),
    ]
    padded = [blob + b"\0" * (-len(blob) % 4) for blob in blobs]  # views start on 4 bytes
    offsets = np.cumsum([0] + [len(blob) for blob in padded])
    binary = b"".join(padded)

    primitive = {"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2, "mode": 4}
    gltf = {
        "asset": {"version": "2.0", "generator": "resizing3d"},
        "scene": 0,
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0}],
        "meshes": [{"primitives": [primitive]}],
        "accessors": [
            {
                "bufferView": 0,
                "componentType": 5126,
                "count": len(positions),
                "type": "VEC3",
                "min": positions.min(axis=0).tolist(),
                "max": positions.max(axis=0).tolist(),
            },
            {"bufferView": 1, "componentType": 5126, "count": len(normals), "type": "VEC3"},
            {
                "bufferView": 2,
                "componentType": index_code,
                "count": triangles.size,
                "type": "SCALAR",
            },
        ],
        "bufferViews": [
            {
                "buffer": 0,
                "byteOffset": int(offsets[k]),
                "byteLength": len(blobs[k]),
                "target": target,
            }
            for k, target in enumerate([34962, 34962, 34963])
        ],
        "buffers": [{"byteLength": len(binary)}],
    }
    if colour is not None:
        primitive["material"] = 0
        gltf["materials"] = [
            {
                "pbrMetallicRoughness": {
                    "baseColorFactor": [*(_linear(c) for c in colour), 1.0],
                    "metallicFactor": 0.0,
                    "roughnessFactor": 0.5,
                }
            }
        ]

    text = json.dumps(gltf, separators=(",", ":")).encode()
    text += b" " * (-len(text) % 4)  # chunks must end on a multiple of 4 bytes
    total = 12 + 8 + len(text) + 8 + len(binary)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as file:
        file.write(struct.pack("<III", 0x46546C67, 2, total))  # "glTF", version, length
        file.write(struct.pack("<II", len(text), 0x4E4F534A) + text)  # JSON chunk
        file.write(struct.pack("<II", len(binary), 0x004E4942) + binary)  # BIN chunk
    return out


def write_stl(path: Path, vertices_mm: np.ndarray, triangles: np.ndarray) -> Path:
    """Write the mesh as a binary STL, in millimetres and standing up (Z is vertical).

    Slicers expect Z up and millimetres, while the mesh uses Y up. Turning the model a
    quarter turn around X puts the base on the bed: (x, y, z) becomes (x, -z, y).
    """
    standing = np.column_stack([vertices_mm[:, 0], -vertices_mm[:, 2], vertices_mm[:, 1]])
    corners = standing[triangles].astype("<f4")  # (faces, 3 corners, xyz)
    normal = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    length = np.linalg.norm(normal, axis=1)[:, None]
    normal = np.divide(normal, length, out=np.zeros_like(normal), where=length > 0)
    # One record per face: the normal, the three corners (12 floats) and 2 spare bytes.
    record = np.zeros(len(triangles), dtype=[("data", "<f4", 12), ("spare", "<u2")])
    record["data"] = np.concatenate([normal, corners.reshape(-1, 9)], axis=1)
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("wb") as file:
        file.write(b"resizing3d".ljust(80, b" "))
        file.write(struct.pack("<I", len(triangles)))
        file.write(record.tobytes())
    return out


def write_obj(
    path: Path,
    vertices_mm: np.ndarray,
    normals: np.ndarray,
    triangles: np.ndarray,
    colour: tuple[float, float, float] | None = None,
) -> Path:
    """Write the mesh as an OBJ (Y up, in metres) and, with a colour, its .mtl file.

    Metres are what Blender and most editors assume, so the model opens at real size.
    """
    out = Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    lines = ["# resizing3d, metres, Y up"]
    if colour is not None:
        material = out.with_suffix(".mtl")
        material.write_text("newmtl photo\nKd {:.4f} {:.4f} {:.4f}\n".format(*colour), "utf-8")
        lines += [f"mtllib {material.name}", "usemtl photo"]
    lines += [f"v {x:.6f} {y:.6f} {z:.6f}" for x, y, z in vertices_mm / 1000]
    lines += [f"vn {x:.5f} {y:.5f} {z:.5f}" for x, y, z in normals]
    # Faces name a position and a normal by number, counting from 1.
    lines += [f"f {a}//{a} {b}//{b} {c}//{c}" for a, b, c in triangles.astype(int) + 1]
    out.write_text("\n".join(lines) + "\n", "utf-8")
    return out
