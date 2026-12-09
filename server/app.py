import logging
import os
from pathlib import Path
from threading import Event
from uuid import UUID
from flask import Flask, jsonify, render_template, request
from server import config
from server.session_manager import SessionNotFound, SessionStore, finite
from server.checkpoint_manager import load_checkpoint, start_checkpoint
from server.timeout_manager import start_timeout


def create_app(store=None):
    store = SessionStore() if store is None else store
    app = Flask(__name__, template_folder=str(config.ROOT / "templates"),
                static_folder=str(config.ROOT / "static"))

    def body():
        data = request.get_json(silent=True)
        if not isinstance(data, dict):
            raise ValueError("Envie um objeto JSON.")
        return data

    def token():
        sid = request.headers.get("X-Session-ID", "")
        try:
            return str(UUID(sid))
        except ValueError:
            raise ValueError("X-Session-ID ausente ou inválido.") from None

    @app.errorhandler(ValueError)
    def invalid(error):
        return jsonify(erro=str(error)), 400

    @app.errorhandler(SessionNotFound)
    def missing(error):
        return jsonify(erro="Sessão inexistente ou expirada."), 404

    @app.get("/health")
    def health():
        return jsonify(status="ok")

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.post("/api/sessions")
    def sessions():
        return jsonify(store.create(body().get("cliente"))), 201

    @app.get("/api/cart")
    def cart():
        return jsonify(store.get(token()))

    @app.route("/api/cart/items", methods=["POST", "DELETE"])
    def items():
        sid, data = token(), body()
        operation = store.add if request.method == "POST" else store.remove
        return jsonify(operation(sid, data.get("produto"), data.get("quantidade")))
    return app


def run():
    logging.basicConfig(level=logging.INFO)
    def seconds(key, default):
        value = float(os.getenv(key, default))
        if not finite(value) or value <= 0:
            raise ValueError(f"{key} deve ser positivo e finito.")
        return value
    store = SessionStore(seconds("SESSION_TIMEOUT", config.TIMEOUT))
    interval = seconds("CHECKPOINT_INTERVAL", config.CHECKPOINT_INTERVAL)
    sweep = seconds("SWEEP_INTERVAL", config.SWEEP_INTERVAL)
    path = Path(os.getenv("CHECKPOINT_PATH", config.CHECKPOINT_PATH))
    logging.info("Sessões recuperadas: %d", load_checkpoint(store, path))
    stop = Event()
    threads = [start_timeout(store, sweep, stop),
               start_checkpoint(store, path, interval, stop)]
    try:
        create_app(store).run(host=config.HOST, port=int(os.getenv("PORT", config.PORT)),
                              threaded=True, use_reloader=False)
    finally:
        stop.set()
        for thread in threads:
            thread.join()


if __name__ == "__main__":
    run()
