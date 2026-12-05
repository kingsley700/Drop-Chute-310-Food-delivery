import pytest

from app.repositories import delivery_repo


@pytest.fixture(autouse=True)
def empty_deliveries_by_default(tmp_path, monkeypatch):
    """Order responses now include each order's delivery, so every test reads deliveries.
    Point them at an empty file so no test reads the real data/deliveries.json.
    Tests that set their own deliveries file still override this."""
    path = tmp_path / "default_deliveries.json"
    path.write_text("[]")
    monkeypatch.setattr(delivery_repo, "filep", str(path))
