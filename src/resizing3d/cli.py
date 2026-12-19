"""Command line: one photo and a real height become a GLB."""

import argparse
import shutil
import sys
from pathlib import Path

from resizing3d.background import BackgroundError, silhouette_from_photo
from resizing3d.last import remember
from resizing3d.profile import is_round, measure_profile
from resizing3d.prompts import PromptError, ask_height, confirm, pick_photo
from resizing3d.shape import ShapeError, build_model, glb_size
from resizing3d.viewer import ViewerError, last_main, serve
from resizing3d.viewer import main as view_main

FILE_USES = {
    "glb": "for the web and augmented reality (metres)",
    "obj": "to edit in Blender or other programs (metres)",
    "stl": "to 3D print (millimetres, standing up)",
    "3mf": "to 3D print with colour and units (millimetres, standing up)",
    "svg": "flat outline at real size, for laser cutting and design (millimetres)",
    "dxf": "flat outline at real size, for CAD and CNC (millimetres)",
}
EXIT_ERROR = 1
EXIT_NOT_ROUND = 3


def report(message: str) -> None:
    """Say what is happening now, so a slow step never looks frozen.

    Progress goes to standard error to keep standard output for the result, and
    is flushed so it appears before the step starts.
    """
    print(message, file=sys.stderr, flush=True)


def keep_photo(photo: Path, folder: Path) -> None:
    """Save a copy of the photo in the model folder, so the viewer can show it beside the model."""
    target = folder.resolve() / f"{folder.resolve().name}-photo{photo.suffix.lower()}"
    if photo.is_file() and photo.resolve() != target:
        shutil.copy2(photo, target)


def main(argv: list[str] | None = None) -> int:
    args_list = sys.argv[1:] if argv is None else argv
    if args_list[:1] == ["view"]:  # `resizing3d view FOLDER` shows a finished model
        return view_main(args_list[1:])
    if args_list[:1] == ["last"]:  # `resizing3d last` shows the last one again
        return last_main(args_list[1:])
    parser = argparse.ArgumentParser(
        prog="resizing3d",
        description="Turn a photo of a round object into a true-to-size GLB model.",
    )
    parser.add_argument(
        "photo",
        type=Path,
        nargs="?",
        help="JPEG, PNG or WebP, taken from the side (if missing, a file picker opens)",
    )
    parser.add_argument(
        "--height", type=float, help="real height in millimetres (if missing, it is asked)"
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="folder for the model files (default: named after the photo, next to a picked one)",
    )
    parser.add_argument(
        "--hollow",
        type=float,
        metavar="WALL_MM",
        help="make it a container with this wall thickness in millimetres and an open top",
    )
    parser.add_argument(
        "--view", action="store_true", help="open the model in your browser when it is ready"
    )
    parser.add_argument(
        "--force", action="store_true", help="build even if the object does not look round"
    )
    args = parser.parse_args(args_list)
    photo, height_mm = args.photo, args.height
    try:
        if photo is None:
            photo = pick_photo()
            if photo is None:
                report("No photo chosen, nothing to do.")
                return 0
            # The person did not type a path, so the result goes where they can find it.
            default_output = photo.with_suffix("")
        else:
            default_output = Path(photo.stem)
        if height_mm is None:
            height_mm = ask_height()
    except PromptError as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_ERROR
    output = args.output or default_output

    try:
        cutout = silhouette_from_photo(photo, report)
        mask = cutout.mask
        if not is_round(mask) and not args.force:
            print(
                "This object does not look round (handle, legs or asymmetry), so the model "
                "would not be faithful. Use --force to build it anyway.",
                file=sys.stderr,
            )
            return EXIT_NOT_ROUND
        report("Measuring the outline and building the model...")
        files = build_model(measure_profile(mask), height_mm, output, cutout.colour, args.hollow)
        keep_photo(photo, output)
    except (BackgroundError, ShapeError, ValueError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return EXIT_ERROR

    width, height, _ = (side * 1000 for side in glb_size(files["glb"]))
    print(f"Saved in {files['glb'].parent}: {height:.0f} mm high, {width:.0f} mm wide")
    for kind, use in FILE_USES.items():
        print(f"  {files[kind].name}  {use}")
    # Always say how the model was made and what it cannot show.
    body = (
        "solid, the top is closed"
        if args.hollow is None
        else f"hollow, {args.hollow:g} mm walls, open top"
    )
    print(f"Route: measured outline, no AI shape. One flat colour, no relief; {body}.")
    print("Assumes it is round seen from above: flat or pierced objects come out solid.")
    folder = files["glb"].parent
    remember(folder)
    # On a terminal the person decides now; in a script the hint is all that is printed.
    if args.view or confirm("Look at it in your browser now?"):
        try:
            serve(folder, report=report)
        except (ViewerError, OSError) as error:
            print(f"Error: {error}", file=sys.stderr)
            return EXIT_ERROR
    else:
        print(f'See it in your browser: resizing3d view "{folder}"')
    return 0
