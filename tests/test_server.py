# M1 — ampliar com testes das rotas usando store simulado.
from server.app import create_app

def test_health():
    r = create_app().test_client().get('/health')
    assert r.status_code == 200
    assert r.json == {'status': 'ok'}

def test_index():
    assert create_app().test_client().get('/').status_code == 200
