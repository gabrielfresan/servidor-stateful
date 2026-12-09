from concurrent.futures import ThreadPoolExecutor
import pytest
from server.session_manager import SessionStore, SessionNotFound


def test_isolation_concurrency_and_copies():
    store = SessionStore()
    a, b = [store.create(user)["id"] for user in ("Ana", "Bia")]
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: store.add(a, "livro", 1), range(100)))
    store.get(a)["carrinho"].clear()
    assert store.get(a)["carrinho"] == {"livro": 100}
    assert store.remove(a, "livro", 100)["carrinho"] == store.get(b)["carrinho"] == {}


def test_invalid_requests_do_not_renew():
    now = [0]
    store = SessionStore(10, lambda: now[0])
    sid = store.create("Ana")["id"]
    now[0] = 9
    with pytest.raises(ValueError):
        store.remove(sid, "livro", 1)
    now[0] = 10
    with pytest.raises(SessionNotFound):
        store.get(sid)
