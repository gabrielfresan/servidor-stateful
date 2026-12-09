"""Encerra somente o subprocesso criado pelo próprio teste."""
import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.error import URLError
from urllib.request import ProxyHandler, Request, build_opener

ROOT = Path(__file__).resolve().parents[1]


def wait_for(check, seconds=10):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if check():
            return
        time.sleep(0.03)
    raise AssertionError("Tempo esgotado aguardando a condição do teste")


@contextmanager
def running(path, checkpoint_interval=2):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    env = dict(os.environ, PORT=str(port), CHECKPOINT_PATH=str(path),
               SESSION_TIMEOUT="180", CHECKPOINT_INTERVAL=str(checkpoint_interval))
    proc = subprocess.Popen([sys.executable, "-m", "server.app"], cwd=ROOT, env=env)
    local_http = build_opener(ProxyHandler({}))
    def api(route, data=None, sid=None):
        headers = {"Content-Type":"application/json"}
        if sid:
            headers["X-Session-ID"] = sid
        req = Request(f"http://127.0.0.1:{port}{route}", headers=headers,
                      data=None if data is None else json.dumps(data).encode())
        with local_http.open(req, timeout=2) as response:
            return json.load(response)
    def ready():
        assert proc.poll() is None, "O servidor terminou antes de iniciar"
        try:
            return api("/health") == {"status":"ok"}
        except URLError:
            return False
    try:
        wait_for(ready, seconds=90)
        yield api
    finally:
        if proc.poll() is None:
            proc.kill()
        proc.wait(timeout=10)


def test_crash_between_checkpoints(tmp_path):
    path = tmp_path / "checkpoint.json"
    with running(path) as api:
        a, b = [api("/api/sessions", {"cliente": n})["id"] for n in ("Ana", "Bia")]
        api("/api/cart/items", {"produto":"livro","quantidade":2}, a)
        api("/api/cart/items", {"produto":"mouse","quantidade":1}, b)
        def saved():
            if not path.exists():
                return False
            sessions = json.loads(path.read_text(encoding="utf-8"))["sessoes"]
            return (sessions.get(a, {}).get("carrinho") == {"livro":2}
                    and sessions.get(b, {}).get("carrinho") == {"mouse":1})
        wait_for(saved)
        before = path.read_bytes()
        assert api("/api/cart/items", {"produto":"teclado","quantidade":1}, a)["carrinho"] == {"livro":2,"teclado":1}
    assert path.read_bytes() == before
    with running(path) as api:
        assert api("/api/cart", sid=a)["carrinho"] == {"livro":2}
        assert api("/api/cart", sid=b)["carrinho"] == {"mouse":1}
    print("Após a queda: A recuperou 2 livros; B recuperou 1 mouse. Teclado não persistido.")


def test_crash_before_first_checkpoint(tmp_path):
    path = tmp_path / "empty.json"
    with running(path, checkpoint_interval=180) as api:
        api("/api/sessions", {"cliente":"Ana"})
    assert not path.exists()
    with running(path, checkpoint_interval=180) as api:
        assert api("/health") == {"status":"ok"}
