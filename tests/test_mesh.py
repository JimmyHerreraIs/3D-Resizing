import struct

import numpy as np
import pytest

from resizing3d.mesh import (
    MeshError,
    is_closed,
    revolve,
    volume,
    write_glb,
    write_obj,
    write_stl,
)
from resizing3d.shape import glb_size, read_gltf

CYLINDER = [(0.0, 0.0), (40.0, 0.0), (40.0, 100.0), (0.0, 100.0)]


def test_a_spun_cylinder_is_closed_and_has_the_right_volume():
    vertices, _, triangles = revolve(CYLINDER, segments=96)

    assert is_closed(vertices, triangles)
    # A circle drawn with 96 straight sides is a hair smaller than a true circle.
    assert volume(vertices, triangles) == pytest.approx(np.pi * 40**2 * 100, rel=2e-3)


def test_the_faces_point_outward():
    vertices, normals, triangles = revolve(CYLINDER)

    corner = vertices[triangles]
    face = np.cross(corner[:, 1] - corner[:, 0], corner[:, 2] - corner[:, 0])
    centre = corner.mean(axis=1) - np.array([0.0, 50.0, 0.0])
    # A face looks outward when it points away from the middle of the solid.
    assert (np.einsum("ij,ij->i", face, centre) > 0).all()


def test_a_container_is_closed_and_holds_less_than_a_solid():
    container = [(0, 0), (40, 0), (40, 100), (38, 100), (38, 2), (0, 2)]

    solid, _, solid_triangles = revolve(CYLINDER)
    hollow, _, hollow_triangles = revolve(container)

    assert is_closed(hollow, hollow_triangles)
    assert volume(hollow, hollow_triangles) < volume(solid, solid_triangles) / 5


def test_a_sharp_corner_keeps_its_edge_and_a_gentle_one_is_smooth():
    vertices, normals, _ = revolve([(0, 0), (40, 0), (40, 100), (0, 100)], segments=8)

    base_edge = np.where((vertices[:, 1] == 0) & (vertices[:, 0] == 40))[0]
    # The base looks down and the wall looks sideways: two rings, two normals.
    assert {tuple(np.round(normals[i], 3)) for i in base_edge} >= {
        (0.0, -1.0, 0.0),
        (1.0, 0.0, 0.0),
    }

    gentle = revolve([(0, 0), (40, 0), (41, 50), (40, 100), (0, 100)], segments=8)[1]
    assert len(gentle) < len(vertices) + 8 * 2  # no extra rings were needed for the bend


def test_a_mesh_with_a_hole_is_not_closed():
    vertices, _, triangles = revolve(CYLINDER)

    assert not is_closed(vertices, triangles[1:])


def test_a_mesh_with_one_face_flipped_is_not_closed():
    vertices, _, triangles = revolve(CYLINDER)
    flipped = triangles.copy()
    flipped[0] = flipped[0][::-1]

    assert not is_closed(vertices, flipped)


def test_an_outline_needs_two_different_points():
    with pytest.raises(MeshError):
        revolve([(5.0, 5.0), (5.0, 5.0)])


def test_the_file_is_a_valid_glb_in_metres(tmp_path):
    vertices, normals, triangles = revolve(CYLINDER)
    output = write_glb(tmp_path / "cylinder.glb", vertices, normals, triangles)

    data = output.read_bytes()
    gltf = read_gltf(output)

    assert data[:4] == b"glTF"
    assert int.from_bytes(data[8:12], "little") == len(data)
    assert gltf["asset"]["version"] == "2.0"
    assert glb_size(output) == pytest.approx((0.08, 0.1, 0.08), abs=1e-4)
    assert "materials" not in gltf


def read_stl(path):
    """Read a binary STL back into corners, faces and the stored normals."""
    data = path.read_bytes()
    count = struct.unpack_from("<I", data, 80)[0]
    assert len(data) == 84 + 50 * count  # 50 bytes per face
    faces = np.frombuffer(
        data, dtype=[("data", "<f4", 12), ("spare", "<u2")], count=count, offset=84
    )["data"]
    return faces[:, 3:].reshape(-1, 3, 3), faces[:, :3]


def test_the_stl_stands_up_in_millimetres_and_is_closed(tmp_path):
    vertices, _, triangles = revolve(CYLINDER)
    corners, normals = read_stl(write_stl(tmp_path / "cylinder.stl", vertices, triangles))

    flat = corners.reshape(-1, 3)
    # Z is the vertical axis: 100 mm tall, 80 mm across, standing on the bed.
    assert flat[:, 2].min() == pytest.approx(0, abs=1e-4)
    assert flat[:, 2].max() == pytest.approx(100, abs=1e-4)
    assert np.ptp(flat[:, 0]) == pytest.approx(80, abs=1e-3)
    assert len(corners) == len(triangles)
    # The stored normals agree with the winding of the corners, and point outward.
    side = np.cross(corners[:, 1] - corners[:, 0], corners[:, 2] - corners[:, 0])
    assert (np.einsum("ij,ij->i", side, normals) > 0).all()
    volume_mm3 = (
        np.einsum("ij,ij->i", corners[:, 0], np.cross(corners[:, 1], corners[:, 2])).sum() / 6
    )
    assert volume_mm3 == pytest.approx(volume(vertices, triangles), rel=1e-4)


def read_obj(path):
    """Read the positions and faces of an OBJ back (faces count from 1)."""
    positions, faces = [], []
    for line in path.read_text("utf-8").splitlines():
        kind, *values = line.split()
        if kind == "v":
            positions.append([float(v) for v in values])
        elif kind == "f":
            faces.append([int(v.split("//")[0]) - 1 for v in values])
    return np.array(positions), np.array(faces)


def test_the_obj_is_in_metres_and_matches_the_mesh(tmp_path):
    vertices, normals, triangles = revolve(CYLINDER)
    path = write_obj(tmp_path / "cylinder.obj", vertices, normals, triangles, (0.2, 0.4, 0.8))

    positions, faces = read_obj(path)

    assert positions[:, 1].max() == pytest.approx(0.1, abs=1e-6)  # Y is up, 0.1 m
    assert np.ptp(positions[:, 0]) == pytest.approx(0.08, abs=1e-6)
    assert np.array_equal(faces, triangles)
    assert is_closed(positions, faces)
    assert "mtllib cylinder.mtl" in path.read_text("utf-8")
    assert "Kd 0.2000 0.4000 0.8000" in path.with_suffix(".mtl").read_text("utf-8")


def test_an_obj_without_colour_has_no_material_file(tmp_path):
    vertices, normals, triangles = revolve(CYLINDER)

    write_obj(tmp_path / "plain.obj", vertices, normals, triangles)

    assert not (tmp_path / "plain.mtl").exists()
