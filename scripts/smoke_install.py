"""Check an installed copy of the tool end to end, from a drawn bottle of known size.

Run it with the Python of the environment where the tool was installed:

    python scripts/smoke_install.py

It draws a bottle 600 px tall and 200 px wide, so at 300 mm high it must come out
100 mm wide. It calls the installed `resizing3d` command, as a person would.
"""

import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from resizing3d.shape import glb_size

TOLERANCE = 0.03  # the width may differ 3% from the drawing


def draw_bottle(path: Path) -> None:
    image = Image.new("RGB", (600, 800), "white")
    paint = ImageDraw.Draw(image)
    paint.rectangle([270, 100, 330, 300], fill=(30, 60, 140))  # neck
    paint.rounded_rectangle([200, 280, 400, 700], radius=30, fill=(30, 60, 140))  # body
    image.save(path)


def main() -> int:
    command = shutil.which("resizing3d", path=str(Path(sys.executable).parent))
    if command is None:
        print("resizing3d is not installed next to this Python", file=sys.stderr)
        return 1
    with tempfile.TemporaryDirectory() as folder:
        photo, output = Path(folder, "bottle.png"), Path(folder, "bottle")
        model = output / "bottle.glb"
        draw_bottle(photo)
        result = subprocess.run(
            [command, str(photo), "--height", "300", "-o", str(output)],
            capture_output=True,
            text=True,
            timeout=600,
        )
        print(result.stderr + result.stdout)
        missing = [
            name for name in ("glb", "obj", "stl") if not (output / f"bottle.{name}").is_file()
        ]
        if result.returncode != 0 or missing:
            print(f"The command failed (missing: {missing})", file=sys.stderr)
            return 1
        width, height, _ = (side * 1000 for side in glb_size(model))
    ok = abs(height - 300) < 300 * TOLERANCE and abs(width - 100) < 100 * TOLERANCE
    print(
        f"Measured {width:.1f} x {height:.1f} mm, expected 100 x 300 mm: {'ok' if ok else 'FAIL'}"
    )
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
