import json
import threading
import urllib.error
import urllib.request

import numpy as np
import pytest

from resizing3d import cli, viewer
from resizing3d.background import Cutout
from resizing3d.profile import measure_profile
from resizing3d.shape import build_model, glb_size
from resizing3d.viewer import ViewerError, build_page, make_server


def model_folder(tmp_path, photo=True):
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True
    folder = tmp_path / "vase"
    build_model(measure_profile(mask), 300, folder, colour=(0.2, 0.4, 0.8))
    if photo:
        (folder / "vase-photo.png").write_bytes(b"\x89PNG fake")
    (tmp_path / "secret.txt").write_text("do not serve", "utf-8")
    (folder / "notes.txt").write_text("not part of the model", "utf-8")
    return folder


@pytest.fixture
def server(tmp_path):
    server = make_server(model_folder(tmp_path))
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    yield server
    server.shutdown()
    server.server_close()


def get(server, path, host=None):
    port = server.server_address[1]
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}")
    if host:
        request.add_header("Host", host)
    try:
        with urllib.request.urlopen(request, timeout=5) as response:
            return response.status, response.read(), response.headers
    except urllib.error.HTTPError as error:
        return error.code, error.read(), error.headers


def test_it_only_listens_on_this_computer(server):
    assert server.server_address[0] == "127.0.0.1"


def test_the_page_shows_the_name_the_size_and_both_panels(server):
    status, body, headers = get(server, "/")
    page = body.decode()

    assert status == 200
    assert headers["Content-Type"].startswith("text/html")
    assert "<h1>vase</h1>" in page
    assert "300 mm high · 150 mm wide" in page
    assert 'src="/vase.glb"' in page and 'src="/vase-photo.png"' in page
    assert "vase.stl" in page and "vase.3mf" in page and "notes.txt" not in page
    assert "vase.svg" in page and "vase.dxf" in page


def test_the_model_and_the_viewer_are_served_without_the_internet(server, tmp_path):
    status, glb, _ = get(server, "/vase.glb")
    script_status, script, _ = get(server, "/model-viewer.min.js")

    assert status == 200 and glb == (tmp_path / "vase" / "vase.glb").read_bytes()
    assert script_status == 200 and b"Copyright 2019 Google LLC" in script


@pytest.mark.parametrize(
    "path", ["/secret.txt", "/../secret.txt", "/%2e%2e/secret.txt", "/notes.txt", "/vase/vase.glb"]
)
def test_nothing_outside_the_list_is_served(server, path):
    assert get(server, path)[0] == 404


def test_a_made_up_host_name_is_refused(server):
    # A web page can point its own name at 127.0.0.1 to read local servers.
    assert get(server, "/vase.glb", host="evil.example")[0] == 403
    assert get(server, "/", host=f"localhost:{server.server_address[1]}")[0] == 200


def test_a_model_without_a_photo_still_shows(tmp_path):
    page, files = build_page(model_folder(tmp_path, photo=False))

    assert "Photo of" not in page and "/vase.glb" in files


def test_a_folder_without_a_model_is_explained(tmp_path):
    with pytest.raises(ViewerError, match="Make one first"):
        build_page(tmp_path)
    with pytest.raises(ViewerError, match="does not exist"):
        build_page(tmp_path / "missing")
    with pytest.raises(ViewerError, match="is a file"):
        build_page(model_folder(tmp_path) / "vase.glb")


def test_the_view_command_reaches_the_viewer(monkeypatch, tmp_path):
    seen = []
    monkeypatch.setattr(cli, "view_main", lambda argv: seen.append(argv) or 0)

    assert cli.main(["view", "out/vase", "--no-browser"]) == 0
    assert seen == [["out/vase", "--no-browser"]]


def test_a_conversion_keeps_a_copy_of_the_photo_for_the_viewer(monkeypatch, tmp_path):
    mask = np.zeros((200, 200), dtype=bool)
    mask[20:180, 60:140] = True
    monkeypatch.setattr(
        cli, "silhouette_from_photo", lambda p, report: Cutout(mask, (0.5, 0.5, 0.5))
    )
    photo = tmp_path / "Vase.JPG"
    photo.write_bytes(b"photo bytes")

    assert cli.main([str(photo), "--height", "300", "-o", str(tmp_path / "vase")]) == 0

    assert (tmp_path / "vase" / "vase-photo.jpg").read_bytes() == b"photo bytes"


def test_a_folder_with_spaces_typed_without_quotes_still_opens(monkeypatch, tmp_path):
    folder = tmp_path / "Captura de pantalla 2026"
    folder.mkdir()
    opened = []
    monkeypatch.setattr(viewer, "serve", lambda path, *args: opened.append(path))

    # PowerShell hands over one word per space.
    assert viewer.main([str(tmp_path / "Captura"), "de", "pantalla", "2026"]) == 0

    assert opened == [folder]


def test_a_missing_folder_with_spaces_suggests_the_quotes(tmp_path, capsys):
    assert viewer.main(["no", "such", "folder"]) == 1

    assert 'in quotes: resizing3d view "no such folder"' in capsys.readouterr().err


def test_a_missing_folder_says_it_does_not_exist(capsys):
    assert viewer.main(["botella", "--no-browser"]) == 1

    assert "botella does not exist" in capsys.readouterr().err


def post(
    server, body, token=True, origin=True, content_type="application/json", path="/regenerate"
):
    """Send the request the page sends, with each piece optional so it can be left out."""
    port = server.server_address[1]
    data = body if isinstance(body, bytes) else json.dumps(body).encode()
    request = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=data, method="POST")
    request.add_header("Content-Type", content_type)
    if token:
        request.add_header("X-Token", token if isinstance(token, str) else server.token)
    if origin:
        request.add_header(
            "Origin", origin if isinstance(origin, str) else f"http://127.0.0.1:{port}"
        )
    try:
        with urllib.request.urlopen(request, timeout=10) as response:
            return response.status, json.loads(response.read())
    except urllib.error.HTTPError as error:
        return error.code, json.loads(error.read())


def test_the_page_has_the_edit_box_and_the_secret_for_it(server):
    page = get(server, "/")[1].decode()

    assert 'id="editor"' in page and 'data-height="300"' in page
    assert f'name="token" content="{server.token}"' in page
    assert "{{" not in page  # every placeholder was filled


def test_the_page_asks_for_a_new_height_and_gets_the_model_rebuilt(server, tmp_path):
    status, reply = post(server, {"height": 60, "unit": "cm"})

    assert status == 200
    assert reply["height_mm"] == pytest.approx(600, abs=0.1)
    assert reply["width_mm"] == pytest.approx(300, abs=0.2)
    assert glb_size(tmp_path / "vase" / "vase.glb")[1] == pytest.approx(0.6, abs=1e-4)
    # The page, asked again, already shows the new size and height.
    page = get(server, "/")[1].decode()
    assert "600 mm high · 300 mm wide" in page and 'data-height="600"' in page
    assert get(server, "/vase.glb")[1] == (tmp_path / "vase" / "vase.glb").read_bytes()


@pytest.mark.parametrize(
    "options,status",
    [
        ({"token": False}, 403),  # no secret
        ({"token": "wrong"}, 403),
        ({"origin": False}, 403),  # not sent by a page
        ({"origin": "https://evil.example"}, 403),  # sent by another site
        ({"content_type": "text/plain"}, 415),  # what a plain form can send
        ({"path": "/other"}, 404),
    ],
)
def test_only_our_own_page_may_ask_for_a_change(server, tmp_path, options, status):
    before = (tmp_path / "vase" / "vase.glb").read_bytes()

    assert post(server, {"height": 60, "unit": "cm"}, **options)[0] == status

    assert (tmp_path / "vase" / "vase.glb").read_bytes() == before


def test_a_made_up_host_cannot_ask_either(server):
    port = server.server_address[1]
    request = urllib.request.Request(
        f"http://127.0.0.1:{port}/regenerate",
        data=b'{"height": 60, "unit": "cm"}',
        method="POST",
        headers={
            "Host": "evil.example",
            "Origin": "http://evil.example",
            "Content-Type": "application/json",
            "X-Token": server.token,
        },
    )

    with pytest.raises(urllib.error.HTTPError) as refused:
        urllib.request.urlopen(request, timeout=5)

    assert refused.value.code == 403


@pytest.mark.parametrize(
    "body",
    [
        {"height": 0, "unit": "mm"},
        {"height": 99999, "unit": "m"},
        {"height": 20, "unit": "yards"},
        {"height": "20", "unit": "cm"},
        {"unit": "cm"},
        [1, 2],
        b"not json",
    ],
)
def test_a_bad_request_is_explained_and_changes_nothing(server, tmp_path, body):
    before = (tmp_path / "vase" / "vase.glb").read_bytes()

    status, reply = post(server, body)

    assert status == 400 and reply["error"]
    assert (tmp_path / "vase" / "vase.glb").read_bytes() == before


def test_a_big_request_is_refused(server):
    assert post(server, b"x" * 5000)[0] == 413


def test_a_folder_made_before_this_change_opens_without_the_edit_box(tmp_path):
    folder = model_folder(tmp_path)
    (folder / "model.json").unlink()
    server = make_server(folder)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        page = get(server, "/")[1].decode()
        status, reply = post(server, {"height": 60, "unit": "cm"})
    finally:
        server.shutdown()
        server.server_close()

    assert 'id="editor"' not in page and "<h1>vase</h1>" in page
    assert status == 400 and "without its outline" in reply["error"]


def test_a_refused_request_with_a_body_always_gets_its_answer(server):
    # Refusing without reading the body used to reset the connection now and then, so the
    # answer was lost. Repeat the refusals many times: none may fail.
    body = {"height": 60, "unit": "cm", "padding": "x" * 700}
    for _ in range(25):
        assert post(server, body, token="wrong")[0] == 403
        assert post(server, body, path="/other")[0] == 404
        assert post(server, b"x" * 5000)[0] == 413
