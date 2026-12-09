import pytest
from server.session_manager import SessionStore
from server.checkpoint_manager import save_checkpoint, load_checkpoint


def test_missing_corrupt_and_atomic(tmp_path, monkeypatch):
    path = tmp_path / "state.json"
    store = SessionStore()
    assert load_checkpoint(store, path) == 0
    store.create("Ana")
    save_checkpoint(store, path)
    before = path.read_bytes()
    def fail(*args):
        raise OSError("falha simulada")
    monkeypatch.setattr("server.checkpoint_manager.os.replace", fail)
    with pytest.raises(OSError):
        save_checkpoint(store, path)
    assert path.read_bytes() == before
    assert list(tmp_path.iterdir()) == [path]
    path.write_bytes(b"{")
    with pytest.raises(ValueError):
        load_checkpoint(store, path)
    assert path.read_bytes() == b"{"


def test_expired_during_downtime(tmp_path):
    path = tmp_path / "state.json"
    first = SessionStore(10, lambda: 100)
    first.create("Ana")
    save_checkpoint(first, path)
    restarted = SessionStore(10, lambda: 110)
    assert load_checkpoint(restarted, path) == 0
