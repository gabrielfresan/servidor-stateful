import math
import time
from copy import deepcopy
from threading import Lock
from uuid import UUID, uuid4


class SessionNotFound(Exception):
    pass


def name(value):
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Informe um nome válido.")
    return value.strip()


def quantity(value):
    if type(value) is not int or value < 1:
        raise ValueError("A quantidade deve ser um inteiro positivo.")
    return value


def finite(value):
    return type(value) in (float, int) and math.isfinite(value)


class SessionStore:
    def __init__(self, timeout=60, clock=time.time):
        self.timeout = timeout
        self.clock = clock
        self._sessions = {}
        self._lock = Lock()

    def create(self, cliente):
        with self._lock:
            now = self.clock()
            sid = str(uuid4())
            session = dict(id=sid, cliente=name(cliente), criada_em=now,
                           ultima_atividade=now, carrinho={})
            self._sessions[sid] = session
            return deepcopy(session)

    def _access(self, sid, delta=0, product=None):
        with self._lock:
            now = self.clock()
            session = self._sessions.get(sid)
            if session is None or now - session["ultima_atividade"] >= self.timeout:
                self._sessions.pop(sid, None)
                raise SessionNotFound()
            if delta:
                cart = session["carrinho"]
                total = cart.get(product, 0) + delta
                if total < 0:
                    raise ValueError("Quantidade indisponível no carrinho.")
                if total:
                    cart[product] = total
                else:
                    del cart[product]
            session["ultima_atividade"] = max(now, session["ultima_atividade"])
            return deepcopy(session)

    def get(self, sid):
        return self._access(sid)

    def add(self, sid, produto, quantidade):
        return self._access(sid, quantity(quantidade), name(produto))

    def remove(self, sid, produto, quantidade):
        return self._access(sid, -quantity(quantidade), name(produto))

    def _purge(self, now):
        expired = [sid for sid, s in self._sessions.items()
                   if now - s["ultima_atividade"] >= self.timeout]
        for sid in expired:
            del self._sessions[sid]
        return expired

    def expire(self):
        with self._lock:
            return self._purge(self.clock())

    def snapshot(self):
        with self._lock:
            self._purge(self.clock())
            return deepcopy(self._sessions)

    def restore(self, sessions):
        if not isinstance(sessions, dict):
            raise ValueError("Mapa de sessões inválido.")
        for sid, s in sessions.items():
            if not isinstance(s, dict) or str(UUID(sid)) != sid or s.get("id") != sid:
                raise ValueError("Identificador inválido.")
            name(s.get("cliente"))
            start, last = s.get("criada_em"), s.get("ultima_atividade")
            if not finite(start) or not finite(last) or start > last:
                raise ValueError("Horários inválidos.")
            if not isinstance(s.get("carrinho"), dict):
                raise ValueError("Carrinho inválido.")
            for product, count in s["carrinho"].items():
                name(product)
                quantity(count)
        with self._lock:
            self._sessions = deepcopy(sessions)
            self._purge(self.clock())
            return len(self._sessions)
