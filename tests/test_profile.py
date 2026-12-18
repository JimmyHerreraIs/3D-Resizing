import numpy as np
import pytest

from resizing3d.profile import is_round, largest_piece, measure_profile, smooth


def blank(height=200, width=200):
    return np.zeros((height, width), dtype=bool)


def test_cylinder_has_constant_radius_and_centred_axis():
    mask = blank()
    mask[20:180, 60:140] = True

    profile = measure_profile(mask)

    assert profile.height_px == 160
    assert profile.axis_px == 100
    assert np.all(profile.radii_px == 40)


def test_cone_radius_grows_from_top_to_bottom():
    mask = blank()
    for y in range(50, 150):
        half = (y - 50) // 2 + 1
        mask[y, 100 - half : 100 + half] = True

    radii = measure_profile(mask).radii_px

    assert radii[0] == 1
    assert radii[-1] == 50
    assert np.all(np.diff(radii) >= 0)


def test_empty_silhouette_is_rejected():
    with pytest.raises(ValueError):
        measure_profile(blank())


def test_smooth_reduces_jitter_and_keeps_the_ends():
    radii = np.array([10.0, 12.0, 8.0, 12.0, 8.0, 10.0])

    result = smooth(radii)

    assert result[0] == 10 and result[-1] == 10
    assert np.ptp(result) < np.ptp(radii)


def test_plain_shape_is_round():
    mask = blank()
    mask[20:180, 60:140] = True

    assert is_round(mask)


def test_a_small_hole_is_noise():
    mask = blank()
    mask[20:180, 60:140] = True
    mask[20:180, 99:101] = False

    assert is_round(mask)


def test_a_handle_is_not_round():
    mask = blank()
    mask[20:180, 60:120] = True
    mask[60:120, 135:145] = True

    assert not is_round(mask)


def test_a_leaning_shape_is_not_round():
    mask = blank()
    for y in range(20, 180):
        left = 20 + (y - 20) // 2
        mask[y, left : left + 40] = True

    assert not is_round(mask)


def test_loose_fragments_are_dropped():
    mask = blank()
    mask[20:180, 60:140] = True
    mask[90:94, 30:33] = True  # a sliver left beside the product

    cleaned = largest_piece(mask)

    assert cleaned[20:180, 60:140].all()
    assert cleaned.sum() == 160 * 80


def test_a_sliver_no_longer_stretches_the_outline():
    mask = blank()
    mask[20:180, 60:140] = True
    mask[90:94, 30:33] = True

    assert measure_profile(mask).radii_px.max() > 40
    assert measure_profile(largest_piece(mask)).radii_px.max() == 40


def test_diagonal_neighbours_stay_together():
    mask = blank()
    for i in range(50):
        mask[20 + i, 20 + i] = True  # a one pixel diagonal line

    assert largest_piece(mask).sum() == 50


def test_an_empty_mask_stays_empty():
    assert not largest_piece(blank()).any()
