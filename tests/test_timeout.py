from threading import Event
from server.timeout_manager import start_timeout


def test_worker_runs_and_stops():
    called, stop = Event(), Event()
    class Probe:
        expire = staticmethod(called.set)
    worker = start_timeout(Probe(), 0.01, stop)
    try:
        assert called.wait(2)
    finally:
        stop.set()
        worker.join(2)
    assert not worker.is_alive()
