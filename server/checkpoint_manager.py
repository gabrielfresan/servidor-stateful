import json
import logging
import os
import tempfile
import time
from pathlib import Path
from threading import Thread
from server.session_manager import finite


def save_checkpoint(store, path):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(versao=1, salvo_em=time.time(), sessoes=store.snapshot())
    tmp = None
    try:
        with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                                         delete=False, suffix=".tmp") as file:
            tmp = Path(file.name)
            json.dump(payload, file, ensure_ascii=False, allow_nan=False)
            file.flush()
            os.fsync(file.fileno())
        os.replace(tmp, path)
    finally:
        if tmp is not None:
            tmp.unlink(missing_ok=True)


def load_checkpoint(store, path):
    try:
        with Path(path).open(encoding="utf-8") as file:
            payload = json.load(file)
    except FileNotFoundError:
        return 0
    if (not isinstance(payload, dict) or type(payload.get("versao")) is not int
            or payload["versao"] != 1 or not finite(payload.get("salvo_em"))):
        raise ValueError("Formato de checkpoint inválido.")
    return store.restore(payload.get("sessoes"))


def start_checkpoint(store, path, interval, stop_event):
    def run():
        while not stop_event.wait(interval):
            try:
                save_checkpoint(store, path)
                logging.info("Checkpoint concluído")
            except (OSError, ValueError, TypeError):
                logging.exception("Falha no checkpoint")
    thread = Thread(target=run, name="checkpoint", daemon=True)
    thread.start()
    return thread
