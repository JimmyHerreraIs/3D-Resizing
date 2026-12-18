import pytest


@pytest.fixture(autouse=True)
def private_settings(tmp_path, monkeypatch):
    """Keep every test away from the real settings of the person running them."""
    monkeypatch.setenv("RESIZING3D_HOME", str(tmp_path / "settings"))
