import numpy as np
import pytest

from resizing3d.background import median_colour


def test_the_colour_is_the_median_of_the_visible_pixels():
    image = np.zeros((10, 10, 4), dtype=np.uint8)
    image[:, :, :3] = (51, 102, 204)
    image[:, :, 3] = 255

    assert median_colour(image) == pytest.approx((0.2, 0.4, 0.8))


def test_a_few_extreme_pixels_do_not_move_it():
    image = np.zeros((10, 10, 4), dtype=np.uint8)
    image[:, :, :3] = 100
    image[:, :, 3] = 255
    image[0, :3, :3] = 255  # three bright highlights

    assert median_colour(image)[0] == pytest.approx(100 / 255)


def test_transparent_pixels_are_ignored():
    image = np.zeros((10, 10, 4), dtype=np.uint8)
    image[:5, :, :] = (255, 0, 0, 255)  # visible red; the rest is transparent black

    assert median_colour(image) == pytest.approx((1.0, 0.0, 0.0))


def test_an_empty_cutout_is_rejected():
    with pytest.raises(ValueError):
        median_colour(np.zeros((4, 4, 4), dtype=np.uint8))
