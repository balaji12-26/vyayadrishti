"""Every test gets its own empty storage file, so tests never read or write the
real bills saved on this computer."""
import pytest


@pytest.fixture(autouse=True)
def _own_storage_file(tmp_path, monkeypatch):
    monkeypatch.setenv("VYAYADRISHTI_DB", str(tmp_path / "bills.db"))


def fresh_app():
    """The app as on a computer with no bills saved yet."""
    from pathlib import Path

    from streamlit.testing.v1 import AppTest

    import store
    store.delete_all()
    return AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=30)


def reopened_app():
    """The app opened again on the same computer: whatever was saved is still there."""
    from pathlib import Path

    from streamlit.testing.v1 import AppTest
    return AppTest.from_file(str(Path(__file__).with_name("app.py")), default_timeout=30)
