"""Show a model folder in the browser, from a tiny server that only listens on this computer.

The page, the viewer library and the model files are served by name from a fixed list, so
nothing else on the disk can be reached through it.
"""

import argparse
import html
import sys
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from resizing3d.shape import glb_size

ASSETS = Path(__file__).resolve().parent / "web"
LOCAL = "127.0.0.1"
USES = {
    ".glb": ("glb", "for the web and augmented reality (metres)"),
    ".obj": ("obj", "to edit in Blender or other programs (metres)"),
    ".mtl": ("mtl", "colour of the model for the OBJ"),
    ".stl": ("stl", "to 3D print (millimetres, standing up)"),
}
TYPES = {
    ".glb": "model/gltf-binary",
    ".obj": "text/plain; charset=utf-8",
    ".mtl": "text/plain; charset=utf-8",
    ".stl": "model/stl",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


class ViewerError(RuntimeError):
    """The folder cannot be shown."""


def find_files(folder: Path) -> tuple[Path, Path | None]:
    """Return the GLB of the folder and, if it is there, the photo saved with it."""
    if not folder.exists():
        raise ViewerError(f"{folder} does not exist")
    if not folder.is_dir():
        raise ViewerError(f"{folder} is a file, not a folder")
    models = sorted(folder.glob("*.glb"))
    if not models:
        raise ViewerError(f"No model found in {folder}. Make one first: resizing3d photo.jpg")
    glb = models[0]
    photos = sorted(p for p in folder.glob(f"{glb.stem}-photo.*") if p.suffix.lower() in TYPES)
    return glb, (photos[0] if photos else None)


def build_page(folder: Path) -> tuple[str, dict[str, Path]]:
    """Return the page and the files it may serve, keyed by the URL path."""
    glb, photo = find_files(folder)
    name = glb.stem
    files = {f"/{glb.name}": glb}
    width, height, _ = (side * 1000 for side in glb_size(glb))
    photo_panel = ""
    if photo is not None:
        files[f"/{photo.name}"] = photo
        photo_panel = (
            '<section class="panel"><h2 data-t="photo">Photo</h2>'
            f'<img src="/{quote(photo.name)}" alt="Photo of {html.escape(name)}"></section>'
        )
    downloads = []
    for path in sorted(folder.glob(f"{name}.*")):
        key, use = USES.get(path.suffix.lower(), (None, None))
        if key is None:
            continue
        files[f"/{path.name}"] = path
        downloads.append(
            f'<li><a href="/{quote(path.name)}" download>{html.escape(path.name)}</a>'
            f'<span data-t="{key}">{use}</span></li>'
        )
    page = (ASSETS / "index.html").read_text("utf-8")
    for token, value in {
        "{{name}}": html.escape(name),
        "{{size}}": f"{height:.0f} mm high · {width:.0f} mm wide",
        "{{glb}}": "/" + quote(glb.name),
        "{{photo}}": photo_panel,
        "{{downloads}}": "".join(downloads),
    }.items():
        page = page.replace(token, value)
    return page, files


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, page: str, files: dict[str, Path]):
        super().__init__((LOCAL, port), _Handler)  # only this computer can connect
        self.page, self.files = page, files
        self.hosts = {f"{LOCAL}:{self.server_address[1]}", f"localhost:{self.server_address[1]}"}


class _Handler(BaseHTTPRequestHandler):
    server: _Server

    def log_message(self, format, *args):  # keep the terminal quiet
        pass

    def _send(self, status: int, body: bytes, content_type: str = "text/plain; charset=utf-8"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        # A page on the internet can point a made-up name at this computer and ask for
        # files (DNS rebinding). Only our own address is answered.
        if self.headers.get("Host") not in self.server.hosts:
            return self._send(403, b"Forbidden")
        path = unquote(urlsplit(self.path).path)
        if path == "/":
            return self._send(200, self.server.page.encode(), "text/html; charset=utf-8")
        if path == "/model-viewer.min.js":
            script = (ASSETS / "model-viewer.min.js").read_bytes()
            return self._send(200, script, "text/javascript; charset=utf-8")
        # Only names from the list are served, so "../" or any other file finds nothing.
        file = self.server.files.get(path)
        if file is None or not file.is_file():
            return self._send(404, b"Not found")
        kind = TYPES.get(file.suffix.lower(), "application/octet-stream")
        return self._send(200, file.read_bytes(), kind)


def make_server(folder: Path, port: int = 0) -> ThreadingHTTPServer:
    """Prepare the server for a model folder. Port 0 lets the system choose a free one."""
    page, files = build_page(Path(folder).resolve())
    return _Server(port, page, files)


def serve(
    folder: Path,
    port: int = 0,
    open_browser: bool = True,
    report: Callable[[str], None] = print,
) -> None:
    """Show the folder until the person presses Ctrl+C."""
    server = make_server(folder, port)
    url = f"http://{LOCAL}:{server.server_address[1]}/"
    report(f"Showing {Path(folder).resolve().name} at {url}  (Ctrl+C to stop)")
    if open_browser:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        report("Stopped.")
    finally:
        server.server_close()


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        prog="resizing3d view", description="Look at a model folder in your browser."
    )
    parser.add_argument(
        "folder", type=Path, nargs="*", default=[Path(".")], help="model folder (default: here)"
    )
    parser.add_argument("--port", type=int, default=0, help="port to use (default: a free one)")
    parser.add_argument("--no-browser", action="store_true", help="only print the address")
    args = parser.parse_args(argv)
    # A name with spaces typed without quotes arrives as several words: join them back.
    folder = Path(" ".join(str(part) for part in args.folder))
    if len(args.folder) > 1 and not folder.is_dir():
        print(
            f'Error: put a folder name with spaces in quotes: resizing3d view "{folder}"',
            file=sys.stderr,
        )
        return 1
    try:
        serve(folder, args.port, not args.no_browser, lambda m: print(m, file=sys.stderr))
    except (ViewerError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
