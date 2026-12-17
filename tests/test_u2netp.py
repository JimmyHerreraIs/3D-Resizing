import numpy as np
from PIL import Image

from resizing3d.u2netp import postprocess, preprocess


def test_the_photo_becomes_the_input_the_network_expects():
    tensor = preprocess(Image.new("RGB", (640, 480), "white"))

    assert tensor.shape == (1, 3, 320, 320)
    assert tensor.dtype == np.float32
    # A white pixel is 1.0, minus the mean, divided by the spread.
    assert np.isclose(tensor[0, 0, 0, 0], (1 - 0.485) / 0.229)


def test_scores_become_a_mask_as_large_as_the_photo():
    scores = np.zeros((320, 320), dtype=np.float32)
    scores[:, 160:] = 0.5

    mask = postprocess(scores, (64, 32))

    assert mask.size == (64, 32)
    assert mask.getpixel((5, 16)) == 0
    assert mask.getpixel((60, 16)) == 255
