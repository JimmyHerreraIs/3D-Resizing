"""Command line: one photo and a real height become a GLB."""

import argparse
import sys
from pathlib import Path

from resizing3d.background import BackgroundError, silhouette_from_photo
from resizing3d.profile import is_round, measure_profile
from resizing3d.shape import ShapeError, build_glb, glb_size

EXIT_ERROR = 1
EXIT_NOT_ROUND = 3


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="resizing3d",
        description="Turn a photo of a round object into a true-to-size GLB model.",
    )
    parser.add_argument("photo", type=Path, help="JPEG, PNG or WebP, taken from the side")
    parser.add_argument("--height", type=float, required=True, help="real height in millimetres")
    parser.add_argument("-o", "--output", type=Path, help="GLB to write (default: <photo>.glb)")
    parser.add_argument(
        "--force", action="store_true", help="build even if the object does not look round"
    )
    args = parser.parse_args(argv)
    output = args.output or Path(f"{args.photo.stem}.glb")

    # Printed before the slow step, so the command never looks frozen. It goes to
    # standard error to keep standard output for the result.
    print(
        "Removing the background... the first run can take several minutes.",
        file=sys.stderr,
        flush=True,
    )
    try:
        mask = silhouette_from_photo(args.photo)
        if not is_round(mask) and not args.force:
            print(
                "This object does not look round (handle, legs or asymmetry), so the model "
                "would not be faithful. Use --force to build it anyway.",
                file=sys.stderr,
            )
            return EXIT_NOT_ROUND
        build_glb(measure_profile(mask), args.height, output)
    except (BackgroundError, ShapeError, ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_ERROR

    width, height, _ = (side * 1000 for side in glb_size(output))
    print(f"Saved {output}: {height:.0f} mm high, {width:.0f} mm wide")
    # Always say how the model was made and what it cannot show.
    print("Route: measured outline, no AI shape. No colour or relief; the top is closed.")
    return 0
