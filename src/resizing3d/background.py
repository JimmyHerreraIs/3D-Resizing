"""Turn a product photo into a silhouette mask.

LayerKit removes the background. It is an optional dependency because it is a
heavy install, and everything else works without it.
"""

from pathlib import Path

import numpy as np


class BackgroundError(RuntimeError):
    """The background could not be removed."""


def silhouette_from_photo(photo: Path) -> np.ndarray:
    """Return a mask that is True where the photo shows the product."""
    try:
        import layerkit
    except ImportError as error:
        raise BackgroundError('LayerKit is missing. Run `pip install -e ".[photo]"`') from error
    try:
        # The last layer is the subject: the product on a transparent background.
        subject = layerkit.decompose(photo).layers[-1].image
    except layerkit.LayerkitError as error:
        raise BackgroundError(str(error)) from error
    # Alpha is the opacity of each pixel, from 0 to 255. Keep the mostly opaque ones.
    return np.array(subject.getchannel("A")) > 127
