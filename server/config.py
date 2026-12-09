# M1 — configurações compartilhadas
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
TIMEOUT = 60
SWEEP_INTERVAL = 5
CHECKPOINT_INTERVAL = 10
HOST = "127.0.0.1"
PORT = 5000
CHECKPOINT_PATH = ROOT / "data" / "checkpoint.json"
