"""Turn a product photo into a silhouette mask.

LayerKit cuts the product out, using the U2-Net-p model run by ONNX Runtime.
Both are optional dependencies: everything else works without them.
"""

from collections.abc import Callable
from pathlib import Path

import numpy as np


class BackgroundError(RuntimeError):
    """The background could not be removed."""


def silhouette_from_photo(photo: Path, report: Callable[[str], None] = print) -> np.ndarray:
    """Return a mask that is True where the photo shows the product.

    `report` receives a short message before each slow step.
    """
    report("Loading the image tools (slower the first time)...")
    try:
        import layerkit
        import onnxruntime  # noqa: F401  (loaded here so the wait is announced)

        from resizing3d.u2netp import U2NetP
    except ImportError as error:
        raise BackgroundError(
            'The photo tools are missing. Run `pip install -e ".[photo]"`'
        ) from error
    report("Removing the background...")
    try:
        # The last layer is the subject: the product on a transparent background.
        subject = layerkit.decompose(photo, model=U2NetP()).layers[-1].image
    except layerkit.LayerkitError as error:
        raise BackgroundError(str(error)) from error
    # Alpha is the opacity of each pixel, from 0 to 255. Keep the mostly opaque ones.
    return np.array(subject.getchannel("A")) > 127
