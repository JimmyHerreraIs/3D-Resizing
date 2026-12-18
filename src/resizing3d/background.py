"""Turn a product photo into a silhouette mask and its dominant colour.

LayerKit cuts the product out, using the U2-Net-p model run by ONNX Runtime.
Both are optional dependencies: everything else works without them.
"""

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np

from resizing3d.profile import largest_piece

Colour = tuple[float, float, float]


class BackgroundError(RuntimeError):
    """The background could not be removed."""


@dataclass(frozen=True)
class Cutout:
    """The product cut out of its photo."""

    mask: np.ndarray  # True where the photo shows the product
    colour: Colour  # red, green, blue from 0 to 1


def median_colour(cutout: np.ndarray) -> Colour:
    """Return the median colour of the opaque pixels of an RGBA image.

    The median is the middle value once sorted, so a few very dark edge pixels
    or bright highlights do not pull it, as they would an average.
    """
    opaque = cutout[cutout[:, :, 3] > 127][:, :3]
    if opaque.size == 0:
        raise ValueError("The cut-out has no visible pixels")
    red, green, blue = np.median(opaque, axis=0) / 255
    return float(red), float(green), float(blue)


def silhouette_from_photo(photo: Path, report: Callable[[str], None] = print) -> Cutout:
    """Cut the product out of a photo.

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
        subject = np.array(layerkit.decompose(photo, model=U2NetP()).layers[-1].image)
    except layerkit.LayerkitError as error:
        raise BackgroundError(str(error)) from error
    # Alpha is the opacity of each pixel, from 0 to 255. Keep the mostly opaque ones.
    mask = largest_piece(subject[:, :, 3] > 127)
    return Cutout(mask=mask, colour=median_colour(subject))
