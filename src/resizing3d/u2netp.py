"""Run the U2-Net-p background model directly with ONNX Runtime.

LayerKit accepts any object with a `predict_mask` method, so this replaces its
default model. Calling the network ourselves avoids libraries that take minutes
to prepare on the first run and that are not needed for a plain cut-out.
"""

from pathlib import Path

import numpy as np
from PIL import Image

_WEIGHTS = Path(__file__).parent / "models" / "u2netp.onnx"
_SIZE = 320  # the network was trained on 320 x 320 images
# Average colour and spread of the training images, per channel.
_MEAN = np.array([0.485, 0.456, 0.406], dtype=np.float32)
_STD = np.array([0.229, 0.224, 0.225], dtype=np.float32)


class U2NetP:
    """Foreground model for LayerKit."""

    name = "u2netp"

    def predict_mask(self, image: Image.Image) -> Image.Image:
        """Return a grayscale mask, as large as `image`: white is the product."""
        import onnxruntime

        session = onnxruntime.InferenceSession(str(_WEIGHTS), providers=["CPUExecutionProvider"])
        feed = {session.get_inputs()[0].name: preprocess(image)}
        output = session.run(None, feed)[0][0, 0]
        return postprocess(output, image.size)


def preprocess(image: Image.Image) -> np.ndarray:
    """Turn a photo into the numbers the network expects: (1, 3, 320, 320)."""
    small = image.convert("RGB").resize((_SIZE, _SIZE), Image.Resampling.LANCZOS)
    pixels = np.array(small, dtype=np.float32)
    pixels /= max(pixels.max(), 1e-6)
    pixels = (pixels - _MEAN) / _STD
    # Pillow gives (height, width, colour); the network wants colour first.
    return pixels.transpose(2, 0, 1)[np.newaxis].astype(np.float32)


def postprocess(output: np.ndarray, size: tuple[int, int]) -> Image.Image:
    """Stretch the network's scores to 0-255 and resize them to the photo."""
    low, high = output.min(), output.max()
    scaled = (output - low) / max(high - low, 1e-6)
    mask = Image.fromarray((scaled * 255).astype(np.uint8))
    return mask.resize(size, Image.Resampling.LANCZOS)
