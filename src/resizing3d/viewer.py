"""Show a model folder in the browser, from a tiny server that only listens on this computer.

The page, the viewer library and the model files are served by name from a fixed list, so
nothing else on the disk can be reached through it. The page can also ask for the model to be
built again at another height; that one request that changes files only answers the page
itself (see `do_POST`).
"""

import argparse
import hmac
import html
import json
import secrets
import sys
import threading
import webbrowser
from collections.abc import Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit

from resizing3d.last import recall, remember
from resizing3d.shape import ShapeError, glb_size, height_in_mm, load_recipe, regenerate

ASSETS = Path(__file__).resolve().parent / "web"
LOCAL = "127.0.0.1"
MAX_BODY = 1024  # bytes a request to change the height may have
DRAIN_LIMIT = 65536  # most that is read from a request before refusing it
USES = {
    ".glb": ("glb", "for the web and augmented reality (metres)"),
    ".obj": ("obj", "to edit in Blender or other programs (metres)"),
    ".mtl": ("mtl", "colour of the model for the OBJ"),
    ".stl": ("stl", "to 3D print (millimetres, standing up)"),
    ".3mf": ("3mf", "to 3D print with colour and units (millimetres, standing up)"),
    ".svg": ("svg", "flat outline at real size, for laser cutting and design (millimetres)"),
    ".dxf": ("dxf", "flat outline at real size, for CAD and CNC (millimetres)"),
}
TYPES = {
    ".glb": "model/gltf-binary",
    ".obj": "text/plain; charset=utf-8",
    ".mtl": "text/plain; charset=utf-8",
    ".stl": "model/stl",
    ".3mf": "model/3mf",
    ".svg": "image/svg+xml",
    ".dxf": "application/dxf",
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


def number(value: float) -> str:
    """Write a measure without useless decimals: 200.0 is 200, 87.456 is 87.46."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def build_page(folder: Path, token: str = "") -> tuple[str, dict[str, Path]]:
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
    try:
        recipe = load_recipe(folder)
    except ShapeError:
        recipe = None  # a damaged recipe only means no edit box
    editor = ""
    if recipe is not None:  # a folder made without its outline has nothing to rebuild from
        editor = (
            (ASSETS / "editor.html")
            .read_text("utf-8")
            .replace("{{height}}", number(recipe["height_mm"]))
        )
    page = (ASSETS / "index.html").read_text("utf-8")
    for placeholder, value in {
        "{{name}}": html.escape(name),
        "{{size}}": f"{height:.0f} mm high · {width:.0f} mm wide",
        "{{height_mm}}": f"{height:.4f}",
        "{{width_mm}}": f"{width:.4f}",
        "{{glb}}": "/" + quote(glb.name),
        "{{photo}}": photo_panel,
        "{{editor}}": editor,
        "{{token}}": html.escape(token),
        "{{downloads}}": "".join(downloads),
    }.items():
        page = page.replace(placeholder, value)
    return page, files


class _Server(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(self, port: int, folder: Path):
        super().__init__((LOCAL, port), _Handler)  # only this computer can connect
        self.folder = folder
        # A secret that only the page we serve knows: other web pages cannot guess it.
        self.token = secrets.token_urlsafe(24)
        self.changing = threading.Lock()  # one rebuild at a time
        self.refresh()
        self.hosts = {f"{LOCAL}:{self.server_address[1]}", f"localhost:{self.server_address[1]}"}

    def refresh(self) -> None:
        """Read the folder again, so the page shows the files as they are now."""
        self.page, self.files = build_page(self.folder, self.token)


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

    def _send_json(self, status: int, data: dict):
        self._send(status, json.dumps(data).encode(), "application/json")

    def do_POST(self):
        """Build the model again at another height. Only our own page may ask for it.

        This changes files, so it is stricter than the pages that only read: a web page on
        the internet can make the browser send a request to this address. It is refused
        unless it comes from our origin, says it is JSON (a form cannot) and carries the
        token that only our page was given.
        """
        server = self.server
        try:
            length = int(self.headers.get("Content-Length", ""))
        except ValueError:
            length = None
        # Read what was sent before answering, even to refuse it. Answering and leaving the
        # body unread makes some systems reset the connection, and the client never sees
        # the answer. The read is capped, so a huge body is not swallowed whole.
        body = self.rfile.read(min(length, DRAIN_LIMIT)) if length and length > 0 else b""
        self.close_connection = True
        if self.headers.get("Host") not in server.hosts:
            return self._send_json(403, {"error": "Forbidden"})
        if self.headers.get("Origin") not in {f"http://{host}" for host in server.hosts}:
            return self._send_json(403, {"error": "Forbidden"})
        if urlsplit(self.path).path != "/regenerate":
            return self._send_json(404, {"error": "Not found"})
        if not hmac.compare_digest(self.headers.get("X-Token", ""), server.token):
            return self._send_json(403, {"error": "Forbidden"})
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._send_json(415, {"error": "Send JSON"})
        if length is None:
            return self._send_json(411, {"error": "Content-Length is needed"})
        if not 0 < length <= MAX_BODY:  # a height and a unit need a few bytes
            return self._send_json(413, {"error": "Request too large"})
        try:
            asked = json.loads(body)
            height_mm = height_in_mm(asked["height"], asked["unit"])
        except (ValueError, KeyError, TypeError) as error:
            message = str(error) if isinstance(error, ValueError) else "Send a height and a unit"
            return self._send_json(400, {"error": message})
        with server.changing:
            try:
                regenerate(server.folder, height_mm)
                server.refresh()
            except (ShapeError, ViewerError, OSError) as error:
                return self._send_json(400, {"error": str(error)})
            glb, _ = find_files(server.folder)
        width, height, _ = (side * 1000 for side in glb_size(glb))
        return self._send_json(200, {"height_mm": height, "width_mm": width})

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
    folder = Path(folder).resolve()
    find_files(folder)  # fails early, with a clear message, if there is nothing to show
    return _Server(port, folder)


def serve(
    folder: Path,
    port: int = 0,
    open_browser: bool = True,
    report: Callable[[str], None] = print,
) -> None:
    """Show the folder until the person presses Ctrl+C."""
    server = make_server(folder, port)
    remember(folder)  # so `resizing3d last` can open it again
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


def last_main(argv: list[str]) -> int:
    """`resizing3d last`: show again the last model that was made or shown."""
    parser = argparse.ArgumentParser(
        prog="resizing3d last", description="Look again at the last model, in your browser."
    )
    parser.add_argument("--port", type=int, default=0, help="port to use (default: a free one)")
    parser.add_argument("--no-browser", action="store_true", help="only print the address")
    args = parser.parse_args(argv)
    folder = recall()
    if folder is None:
        print(
            "Error: there is no last model yet. Make one with: resizing3d photo.jpg",
            file=sys.stderr,
        )
        return 1
    if not folder.is_dir():
        print(
            f"Error: the last model folder is gone: {folder}\n"
            'Make a new one, or open another with: resizing3d view "FOLDER"',
            file=sys.stderr,
        )
        return 1
    try:
        serve(folder, args.port, not args.no_browser, lambda m: print(m, file=sys.stderr))
    except (ViewerError, OSError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0
